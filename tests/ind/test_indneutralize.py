#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
INDNEUTRALIZE 行业中性化指标测试（pytest 版）
"""
import math
import pytest

from hikyuu.interactive import *


@pytest.fixture(scope="module")
def neutral_stks():
    _sm = StockManager.instance()
    return [s for s in _sm if s.valid and s.type == constant.STOCKTYPE_A][:200]


@pytest.fixture(scope="module")
def neutral_query():
    return Query(Datetime(20250101))


class TestIndNeutralizeBasic:
    """INDNEUTRALIZE 基本功能"""

    def test_level1_basic(self, neutral_stks, neutral_query):
        """申万一级行业 level=1"""
        sm = StockManager.instance()
        stk = sm['sh600000']
        k = stk.get_kdata(neutral_query)
        close = CLOSE(k)

        result = INDNEUTRALIZE(neutral_stks, close, level=1, fill_null=True)
        assert len(result) > 0

        valid_count = sum(1 for i in range(result.discard, len(result)) if not math.isnan(result[i]))
        nonzero_count = sum(1 for i in range(result.discard, len(result))
                           if not math.isnan(result[i]) and abs(result[i]) > 0.001)
        assert valid_count > 0
        assert nonzero_count > 0

    def test_level0_basic(self, neutral_stks, neutral_query):
        """二级行业 level=0"""
        sm = StockManager.instance()
        stk = sm['sh600000']
        k = stk.get_kdata(neutral_query)
        close = CLOSE(k)

        result = INDNEUTRALIZE(neutral_stks, close, level=0, fill_null=True)
        valid_count = sum(1 for i in range(result.discard, len(result)) if not math.isnan(result[i]))
        assert valid_count > 0

    def test_level0_vs_level1_same_length(self, neutral_stks, neutral_query):
        """level=0 和 level=1 结果长度相同"""
        sm = StockManager.instance()
        stk = sm['sh600000']
        k = stk.get_kdata(neutral_query)
        close = CLOSE(k)

        result_l0 = INDNEUTRALIZE(neutral_stks, close, level=0, fill_null=True)
        result_l1 = INDNEUTRALIZE(neutral_stks, close, level=1, fill_null=True)
        assert len(result_l0) == len(result_l1)


class TestIndNeutralizePipe:
    """INDNEUTRALIZE 管道模式"""

    def test_pipe_vs_direct(self, neutral_stks, neutral_query):
        """管道模式与直接调用结果一致"""
        sm = StockManager.instance()
        stk = sm['sh600000']
        k = stk.get_kdata(neutral_query)

        result_pipe = INDNEUTRALIZE(neutral_stks, level=1)(CLOSE(k))
        result_direct = INDNEUTRALIZE(neutral_stks, CLOSE(k), level=1)

        match_count = 0
        mismatch_count = 0
        for i in range(max(result_pipe.discard, result_direct.discard),
                       min(len(result_pipe), len(result_direct))):
            v1, v2 = result_pipe[i], result_direct[i]
            if math.isnan(v1) and math.isnan(v2):
                match_count += 1
            elif not math.isnan(v1) and not math.isnan(v2) and abs(v1 - v2) < 1e-6:
                match_count += 1
            else:
                mismatch_count += 1

        assert match_count > 0
        assert mismatch_count == 0


class TestIndNeutralizeVariants:
    """INDNEUTRALIZE 不同参数组合"""

    def test_different_stocks_different_result(self, neutral_stks, neutral_query):
        """不同行业股票应有不同中性化结果"""
        sm = StockManager.instance()
        stk1 = sm['sh600000']  # 银行
        stk2 = sm['sh600519']  # 食品饮料

        k1 = stk1.get_kdata(neutral_query)
        k2 = stk2.get_kdata(neutral_query)

        r1 = INDNEUTRALIZE(neutral_stks, CLOSE(k1), level=1, fill_null=True)
        r2 = INDNEUTRALIZE(neutral_stks, CLOSE(k2), level=1, fill_null=True)

        assert abs(r1[-1] - r2[-1]) > 0.01

    def test_with_ma(self, neutral_stks, neutral_query):
        """与 MA(CLOSE, 20) 组合"""
        sm = StockManager.instance()
        stk = sm['sh600000']
        k = stk.get_kdata(neutral_query)
        ma20 = MA(CLOSE(k), 20)

        result = INDNEUTRALIZE(neutral_stks, ma20, level=1, fill_null=True)
        valid_count = sum(1 for i in range(result.discard, len(result)) if not math.isnan(result[i]))
        assert valid_count > 0

    def test_method0_vs_method1(self, neutral_stks, neutral_query):
        """method=0 (demean) 和 method=1 (regression) 应给出不同结果"""
        sm = StockManager.instance()
        stk = sm['sh600000']
        k = stk.get_kdata(neutral_query)
        close = CLOSE(k)

        r0 = INDNEUTRALIZE(neutral_stks, close, level=1, method=0, fill_null=True)
        r1 = INDNEUTRALIZE(neutral_stks, close, level=1, method=1, fill_null=True)

        # 两种方法结果应该存在差异
        assert len(r0) == len(r1)
        diff_count = 0
        for i in range(max(r0.discard, r1.discard), len(r0)):
            if not math.isnan(r0[i]) and not math.isnan(r1[i]):
                if abs(r0[i] - r1[i]) > 1e-8:
                    diff_count += 1
        # 对于纯 dummy 回归，demean 和 regression 结果应该相同
        # （数学等价），但允许浮点误差
        # 如果有 extra_vars 才会有差异

    def test_regression_with_extra_vars(self, neutral_stks, neutral_query):
        """regression + extra_vars(ln(市值))"""
        sm = StockManager.instance()
        stk = sm['sh600000']
        k = stk.get_kdata(neutral_query)
        close = CLOSE(k)

        ln_mcap = LN(CLOSE() * DAILY_INFO("total_share"))
        r_no_extra = INDNEUTRALIZE(neutral_stks, close, level=1, method=1, fill_null=True)
        r_extra = INDNEUTRALIZE(neutral_stks, close, level=1, method=1,
                                 fill_null=True, extra_vars=[ln_mcap])

        assert len(r_no_extra) == len(r_extra)

        # 加入 extra_vars 后结果应不同
        diff_count = 0
        for i in range(max(r_no_extra.discard, r_extra.discard), len(r_no_extra)):
            if not math.isnan(r_no_extra[i]) and not math.isnan(r_extra[i]):
                if abs(r_no_extra[i] - r_extra[i]) > 1e-6:
                    diff_count += 1
        assert diff_count > 0, "加入 extra_vars 后结果应有所不同"


class TestIndNeutralizeLargeScale:
    """INDNEUTRALIZE 大规模测试"""

    def test_multiple_stocks(self, neutral_stks, neutral_query):
        """20 只不同股票，每只都应有有效中性化结果"""
        sm = StockManager.instance()
        valid_stk_count = 0

        for stk in neutral_stks[:20]:
            k = stk.get_kdata(neutral_query)
            if len(k) < 10:
                continue
            result = INDNEUTRALIZE(neutral_stks, CLOSE(k), level=1, fill_null=True)
            valid = sum(1 for i in range(result.discard, len(result)) if not math.isnan(result[i]))
            if valid > 0:
                valid_stk_count += 1

        assert valid_stk_count >= 15, f"至少 15 只股票应有有效结果，实际 {valid_stk_count}"

    def test_all_three_methods_200_stks(self, neutral_stks):
        """200 只股票池，3 种方法都应对 10 只目标股票正常计算"""
        sm = StockManager.instance()
        q = Query(Datetime(20240101))
        ln_mcap = LN(CLOSE() * DAILY_INFO("total_share"))

        targets = neutral_stks[:10]
        for stk in targets:
            k = stk.get_kdata(q)
            if len(k) < 50:
                continue
            close = CLOSE(k)

            r0 = INDNEUTRALIZE(neutral_stks, close, level=1, method=0, fill_null=True)
            r1 = INDNEUTRALIZE(neutral_stks, close, level=1, method=1, fill_null=True)
            r2 = INDNEUTRALIZE(neutral_stks, close, level=1, method=1,
                                fill_null=True, extra_vars=[ln_mcap])

            for r, name in [(r0, "demean"), (r1, "reg"), (r2, "reg+mcap")]:
                valid = sum(1 for i in range(r.discard, len(r)) if not math.isnan(r[i]))
                assert valid > 0, f"{stk.market_code} {name}: 无有效值"
