#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
INDNEUTRALIZE 大规模精确验证测试（pytest 版）
  - 100 只目标股票 × 1 年（~500 个交易日）
  - 逐股票、逐交易日对比 Python 手工 OLS vs C++ INDNEUTRALIZE
  - 验证 3 种方法：demean / regression(纯dummy) / regression+ln(市值)
  - 按 ref_dates 分组以复用截面数据
"""
import math
import numpy as np
import pytest
from collections import defaultdict

from hikyuu.interactive import *

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from industry_mapping import INDUSTRY_TO_SW1


TOL = 1e-4  # 容差


def get_sw1(sub_industry):
    return INDUSTRY_TO_SW1.get(sub_industry, sub_industry)


def py_demean(target_code, cross):
    """Python 手工去均值"""
    target_val, target_sw1 = None, None
    for code, cv, sw1 in cross:
        if code == target_code:
            target_val, target_sw1 = cv, sw1
            break
    if target_val is None:
        return float('nan')
    group_vals = [cv for _, cv, sw1 in cross if sw1 == target_sw1]
    if not group_vals:
        return float('nan')
    return target_val - sum(group_vals) / len(group_vals)


def py_regression_dummy(target_code, cross):
    """Python 手工 OLS 回归残差（纯行业 dummy）"""
    y_list, group_list = [], []
    target_idx = -1
    for code, cv, sw1 in cross:
        y_list.append(cv)
        group_list.append(sw1)
        if code == target_code:
            target_idx = len(y_list) - 1
    if target_idx < 0 or len(y_list) < 2:
        return float('nan')
    y = np.array(y_list)
    n = len(y)
    unique_groups = sorted(set(group_list))
    K = len(unique_groups)
    n_cols = 1 + (K - 1)
    if n <= n_cols:
        return float('nan')
    group_to_idx = {g: i for i, g in enumerate(unique_groups)}
    X = np.zeros((n, n_cols))
    X[:, 0] = 1.0
    for i in range(n):
        gi = group_to_idx[group_list[i]]
        if gi > 0:
            X[i, gi] = 1.0
    try:
        return float((y - X @ np.linalg.solve(X.T @ X, X.T @ y))[target_idx])
    except np.linalg.LinAlgError:
        return float('nan')


def py_regression_extra(target_code, cross_ex):
    """Python 手工 OLS 回归残差（行业 dummy + ln(市值)）"""
    y_list, group_list, lnmcap_list = [], [], []
    target_idx = -1
    for code, cv, sw1, lnm in cross_ex:
        y_list.append(cv)
        group_list.append(sw1)
        lnmcap_list.append(lnm)
        if code == target_code:
            target_idx = len(y_list) - 1
    if target_idx < 0 or len(y_list) < 2:
        return float('nan')
    y = np.array(y_list)
    n = len(y)
    unique_groups = sorted(set(group_list))
    K = len(unique_groups)
    n_cols = 1 + (K - 1) + 1
    if n <= n_cols:
        return float('nan')
    group_to_idx = {g: i for i, g in enumerate(unique_groups)}
    X = np.zeros((n, n_cols))
    X[:, 0] = 1.0
    for i in range(n):
        gi = group_to_idx[group_list[i]]
        if gi > 0:
            X[i, gi] = 1.0
    X[:, -1] = np.array(lnmcap_list)
    try:
        return float((y - X @ np.linalg.solve(X.T @ X, X.T @ y))[target_idx])
    except np.linalg.LinAlgError:
        return float('nan')


def _load_and_build_cross_section(stk_list, ref_dates, q, ln_mcap_ind):
    """加载所有股票的对齐数据并构建每天截面"""
    days_total = len(ref_dates)
    all_close_d = {}
    all_ind_d = {}
    all_lnm_d = {}

    for stk in stk_list:
        code = stk.market_code
        try:
            k = stk.get_kdata(q)
            ci = ALIGN(CLOSE(k), ref_dates, True)
            ii = ALIGN(DAILY_INFO(k, "industry"), ref_dates, True)
            li = ALIGN(ln_mcap_ind.clone(), ref_dates, True)(k)

            cd, id_, ld = {}, {}, {}
            for d in range(len(ci)):
                if not math.isnan(ci[d]):
                    cd[d] = ci[d]
            for d in range(len(ii)):
                if not math.isnan(ii[d]):
                    name = DAILY_INFO_STR(ii[d])
                    if name:
                        id_[d] = get_sw1(name)
            for d in range(len(li)):
                if not math.isnan(li[d]):
                    ld[d] = li[d]

            all_close_d[code] = cd
            all_ind_d[code] = id_
            all_lnm_d[code] = ld
        except Exception:
            pass

    cross_base = [[] for _ in range(days_total)]
    cross_extra = [[] for _ in range(days_total)]
    for code in all_close_d:
        for d, cv in all_close_d[code].items():
            if d >= days_total:
                continue
            if d not in all_ind_d.get(code, {}):
                continue
            sw1 = all_ind_d[code][d]
            cross_base[d].append((code, cv, sw1))
            if d in all_lnm_d.get(code, {}):
                cross_extra[d].append((code, cv, sw1, all_lnm_d[code][d]))

    return cross_base, cross_extra


class TestIndNeutralizeVerify:
    """INDNEUTRALIZE 大规模精确验证（100 只股票 × 1 年 × 3 种方法）"""

    @pytest.fixture(scope="class")
    def verify_data(self):
        """准备所有验证数据（按 ref_dates 分组）"""
        sm = StockManager.instance()
        pool_size = 200
        num_targets = 100

        stks = [s for s in sm if s.valid and s.type == constant.STOCKTYPE_A][:pool_size]
        q = Query(Datetime(20240101))

        # 选择目标股票
        target_stk_list = []
        for stk in stks:
            try:
                k = stk.get_kdata(q)
                if len(k) > 100:
                    target_stk_list.append(stk)
                    if len(target_stk_list) >= num_targets:
                        break
            except Exception:
                pass

        # 按 ref_dates 分组
        groups = defaultdict(list)
        for stk in target_stk_list:
            target_k = stk.get_kdata(q)
            ref_dates = target_k.get_datetime_list()
            key = tuple(ref_dates)
            groups[key].append((stk, target_k, ref_dates))

        return {
            'stks': stks,
            'q': q,
            'target_stk_list': target_stk_list,
            'groups': groups,
        }

    def test_demean_100stk_1year(self, verify_data):
        """demean (method=0): 100 只股票 × 1 年，逐值与 Python 手工对比"""
        stks = verify_data['stks']
        q = verify_data['q']
        groups = verify_data['groups']
        ln_mcap_ind = LN(CLOSE() * DAILY_INFO("total_share"))

        total_match = 0
        total_mismatch = 0
        total_nan = 0
        mismatch_details = []

        for dates_key, members in groups.items():
            ref_dates = DatetimeList(list(dates_key))
            days_total = len(ref_dates)

            pool_codes = {s.market_code for s in stks}
            extra_stks = [stk for stk, _, _ in members if stk.market_code not in pool_codes]
            all_stk_list = list(stks) + extra_stks

            cross_base, _ = _load_and_build_cross_section(all_stk_list, ref_dates, q, ln_mcap_ind)

            for target_stk, target_k, _ in members:
                target_code = target_stk.market_code
                cpp_result = INDNEUTRALIZE(stks, CLOSE(target_k), level=1, method=0, fill_null=True)

                for d in range(days_total):
                    py_val = py_demean(target_code, cross_base[d])
                    cpp_val = cpp_result[d] if d < len(cpp_result) else float('nan')
                    if math.isnan(py_val) and math.isnan(cpp_val):
                        total_nan += 1
                    elif math.isnan(py_val) != math.isnan(cpp_val):
                        total_mismatch += 1
                        if len(mismatch_details) < 5:
                            mismatch_details.append(
                                f"{target_code} d={d}: py={py_val}, cpp={cpp_val}")
                    elif abs(py_val - cpp_val) < TOL:
                        total_match += 1
                    else:
                        total_mismatch += 1
                        if len(mismatch_details) < 5:
                            mismatch_details.append(
                                f"{target_code} d={d}: py={py_val:.8f}, cpp={cpp_val:.8f}")

        assert total_match > 10000, f"匹配数太少: {total_match}"
        assert total_mismatch == 0, \
            f"demean: {total_mismatch} 不匹配 / {total_match} 匹配\n" + "\n".join(mismatch_details)

    def test_regression_dummy_100stk_1year(self, verify_data):
        """regression 纯 dummy (method=1): 100 只股票 × 1 年，逐值对比"""
        stks = verify_data['stks']
        q = verify_data['q']
        groups = verify_data['groups']
        ln_mcap_ind = LN(CLOSE() * DAILY_INFO("total_share"))

        total_match = 0
        total_mismatch = 0
        total_nan = 0
        mismatch_details = []

        for dates_key, members in groups.items():
            ref_dates = DatetimeList(list(dates_key))
            days_total = len(ref_dates)

            pool_codes = {s.market_code for s in stks}
            extra_stks = [stk for stk, _, _ in members if stk.market_code not in pool_codes]
            all_stk_list = list(stks) + extra_stks

            cross_base, _ = _load_and_build_cross_section(all_stk_list, ref_dates, q, ln_mcap_ind)

            for target_stk, target_k, _ in members:
                target_code = target_stk.market_code
                cpp_result = INDNEUTRALIZE(stks, CLOSE(target_k), level=1, method=1, fill_null=True)

                for d in range(days_total):
                    py_val = py_regression_dummy(target_code, cross_base[d])
                    cpp_val = cpp_result[d] if d < len(cpp_result) else float('nan')
                    if math.isnan(py_val) and math.isnan(cpp_val):
                        total_nan += 1
                    elif math.isnan(py_val) != math.isnan(cpp_val):
                        total_mismatch += 1
                        if len(mismatch_details) < 5:
                            mismatch_details.append(
                                f"{target_code} d={d}: py={py_val}, cpp={cpp_val}")
                    elif abs(py_val - cpp_val) < TOL:
                        total_match += 1
                    else:
                        total_mismatch += 1
                        if len(mismatch_details) < 5:
                            mismatch_details.append(
                                f"{target_code} d={d}: py={py_val:.8f}, cpp={cpp_val:.8f}")

        assert total_match > 10000
        assert total_mismatch == 0, \
            f"regression: {total_mismatch} 不匹配 / {total_match} 匹配\n" + "\n".join(mismatch_details)

    def test_regression_extra_100stk_1year(self, verify_data):
        """regression + ln(市值) (method=1, extra_vars): 100 只股票 × 1 年，逐值对比"""
        stks = verify_data['stks']
        q = verify_data['q']
        groups = verify_data['groups']
        ln_mcap_ind = LN(CLOSE() * DAILY_INFO("total_share"))

        total_match = 0
        total_mismatch = 0
        total_nan = 0
        mismatch_details = []

        for dates_key, members in groups.items():
            ref_dates = DatetimeList(list(dates_key))
            days_total = len(ref_dates)

            pool_codes = {s.market_code for s in stks}
            extra_stks = [stk for stk, _, _ in members if stk.market_code not in pool_codes]
            all_stk_list = list(stks) + extra_stks

            _, cross_extra = _load_and_build_cross_section(all_stk_list, ref_dates, q, ln_mcap_ind)

            for target_stk, target_k, _ in members:
                target_code = target_stk.market_code
                cpp_result = INDNEUTRALIZE(stks, CLOSE(target_k), level=1, method=1,
                                            fill_null=True, extra_vars=[ln_mcap_ind])

                for d in range(days_total):
                    py_val = py_regression_extra(target_code, cross_extra[d])
                    cpp_val = cpp_result[d] if d < len(cpp_result) else float('nan')
                    if math.isnan(py_val) and math.isnan(cpp_val):
                        total_nan += 1
                    elif math.isnan(py_val) != math.isnan(cpp_val):
                        total_mismatch += 1
                        if len(mismatch_details) < 5:
                            mismatch_details.append(
                                f"{target_code} d={d}: py={py_val}, cpp={cpp_val}")
                    elif abs(py_val - cpp_val) < TOL:
                        total_match += 1
                    else:
                        total_mismatch += 1
                        if len(mismatch_details) < 5:
                            mismatch_details.append(
                                f"{target_code} d={d}: py={py_val:.8f}, cpp={cpp_val:.8f}")

        assert total_match > 10000
        assert total_mismatch == 0, \
            f"regression+extra: {total_mismatch} 不匹配 / {total_match} 匹配\n" + "\n".join(mismatch_details)
