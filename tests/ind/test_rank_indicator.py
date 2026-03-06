#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
RANK 截面排名指标测试（pytest 版）
覆盖：降序/升序排名、百分比排名、手动对比、截面一致性、大股票池
"""
import math
import random
import pytest

from hikyuu.interactive import *


def get_test_stocks(n=10):
    """获取有充足数据的测试股票"""
    all_stks = blocka.get_stock_list()
    stks = []
    for stk in all_stks:
        if len(stks) >= n:
            break
        if stk.is_null():
            continue
        k = stk.get_kdata(Query(-100))
        if len(k) > 50:
            stks.append(stk)
    return stks


def manual_rank_at_date(stks, ind, query, ref_dates, date_idx, current_stk, mode=0, fill_null=True):
    """手动计算某一天截面上 current_stk 的排名"""
    values = []
    current_val = None
    for stk in stks:
        if stk.is_null():
            values.append(float('nan'))
            continue
        try:
            k = stk.get_kdata(query)
            aligned = ALIGN(ind(k), ref_dates, fill_null)
            if len(aligned) != len(ref_dates):
                values.append(float('nan'))
                continue
            val = aligned[date_idx]
            values.append(val)
            if stk == current_stk:
                current_val = val
        except Exception:
            values.append(float('nan'))

    if current_val is None or math.isnan(current_val):
        return None

    valid_vals = [v for v in values if not math.isnan(v)]
    valid_count = len(valid_vals)
    if valid_count < 1:
        return None

    if mode == 0:
        rank = sum(1 for v in valid_vals if v > current_val) + 1
    elif mode == 1:
        rank = sum(1 for v in valid_vals if v < current_val) + 1
    elif mode == 2:
        rank_val = sum(1 for v in valid_vals if v > current_val) + 1
        rank = rank_val / valid_count
    elif mode == 3:
        rank_val = sum(1 for v in valid_vals if v < current_val) + 1
        rank = rank_val / valid_count
    else:
        return None
    return rank


@pytest.fixture(scope="module")
def rank_stks_20():
    return get_test_stocks(20)


@pytest.fixture(scope="module")
def rank_stks_100():
    return get_test_stocks(100)


@pytest.fixture(scope="module")
def rank_query():
    return Query(Datetime(20240101), Datetime(20250101))


class TestRankBasic:
    """RANK 基本功能测试"""

    def test_descending_rank(self, rank_stks_20, rank_query):
        """降序排名 mode=0: 排名在 [1, N] 范围"""
        stks = rank_stks_20[:10]
        target_stk = stks[0]
        rank_ind = RANK(stks, CLOSE(), mode=0, fill_null=True)
        k = target_stk.get_kdata(rank_query)
        result = rank_ind(k)

        assert len(result) > 0
        assert result.name == "RANK"

        valid_count = 0
        for i in range(result.discard, len(result)):
            if not math.isnan(result[i]):
                assert 1 <= result[i] <= len(stks), f"排名 {result[i]} 超出范围"
                valid_count += 1
        assert valid_count > 0

    def test_ascending_rank(self, rank_stks_20, rank_query):
        """升序排名 mode=1"""
        stks = rank_stks_20[:10]
        target_stk = stks[0]
        rank_desc = RANK(stks, CLOSE(), mode=0)
        rank_asc = RANK(stks, CLOSE(), mode=1)
        k = target_stk.get_kdata(rank_query)
        r_desc = rank_desc(k)
        r_asc = rank_asc(k)

        checked = 0
        for i in range(max(r_desc.discard, r_asc.discard), min(len(r_desc), len(r_asc))):
            d, a = r_desc[i], r_asc[i]
            if math.isnan(d) or math.isnan(a):
                continue
            assert d >= 1 and a >= 1
            checked += 1
            if checked >= 10:
                break
        assert checked > 0

    def test_descending_percentile(self, rank_stks_20, rank_query):
        """降序百分比排名 mode=2: 值在 (0, 1]"""
        stks = rank_stks_20[:10]
        target_stk = stks[0]
        rank_pct = RANK(stks, CLOSE(), mode=2)
        k = target_stk.get_kdata(rank_query)
        result = rank_pct(k)

        checked = 0
        for i in range(result.discard, len(result)):
            if not math.isnan(result[i]):
                assert 0 < result[i] <= 1.0
                checked += 1
                if checked >= 10:
                    break
        assert checked > 0

    def test_ascending_percentile(self, rank_stks_20, rank_query):
        """升序百分比排名 mode=3: 值在 (0, 1]"""
        stks = rank_stks_20[:10]
        target_stk = stks[0]
        rank_pct = RANK(stks, CLOSE(), mode=3)
        k = target_stk.get_kdata(rank_query)
        result = rank_pct(k)

        checked = 0
        for i in range(result.discard, len(result)):
            if not math.isnan(result[i]):
                assert 0 < result[i] <= 1.0
                checked += 1
                if checked >= 10:
                    break
        assert checked > 0


class TestRankCorrectness:
    """RANK 与手工计算对比"""

    def test_rank_vs_manual(self, rank_stks_20, rank_query):
        """mode=0 与手动计算对比"""
        stks = rank_stks_20[:10]
        target_stk = stks[0]
        ind = CLOSE()
        rank_ind = RANK(stks, ind, mode=0, fill_null=True)
        k = target_stk.get_kdata(rank_query)
        result = rank_ind(k)
        ref_dates = k.get_datetime_list()

        test_dates = [i for i in range(result.discard, len(result)) if not math.isnan(result[i])][:5]
        for d_idx in test_dates:
            cpp_rank = result[d_idx]
            py_rank = manual_rank_at_date(stks, ind, rank_query, ref_dates, d_idx, target_stk, mode=0)
            if py_rank is not None:
                assert abs(cpp_rank - py_rank) < 0.5, \
                    f"idx={d_idx}: C++={cpp_rank}, Python={py_rank}"

    def test_percentile_vs_manual(self, rank_stks_20, rank_query):
        """mode=2 百分比排名与手动计算对比"""
        stks = rank_stks_20[:10]
        target_stk = stks[0]
        ind = CLOSE()
        rank_ind = RANK(stks, ind, mode=2, fill_null=True)
        k = target_stk.get_kdata(rank_query)
        result = rank_ind(k)
        ref_dates = k.get_datetime_list()

        test_dates = [i for i in range(result.discard, len(result)) if not math.isnan(result[i])][:5]
        for d_idx in test_dates:
            cpp_rank = result[d_idx]
            py_rank = manual_rank_at_date(stks, ind, rank_query, ref_dates, d_idx, target_stk, mode=2)
            if py_rank is not None:
                assert cpp_rank == pytest.approx(py_rank), \
                    f"idx={d_idx}: C++={cpp_rank}, Python={py_rank}"

    def test_cross_section_consistency(self, rank_stks_20, rank_query):
        """同一截面上多只股票的排名应覆盖 1~N"""
        stks = rank_stks_20[:5]
        ind = CLOSE()

        all_ranks = {}
        for stk in stks:
            rank_ind = RANK(stks, ind, mode=0)
            k = stk.get_kdata(rank_query)
            result = rank_ind(k)
            all_ranks[stk.market_code] = result

        # 找一天所有股票都有排名的截面
        first_result = list(all_ranks.values())[0]
        test_idx = None
        for i in range(first_result.discard, len(first_result)):
            if all(not math.isnan(r[i]) if i < len(r) else False for r in all_ranks.values()):
                test_idx = i
                break

        if test_idx is not None:
            ranks_at_date = sorted([all_ranks[stk.market_code][test_idx] for stk in stks])
            assert ranks_at_date[0] >= 1
            assert ranks_at_date[-1] <= len(stks)


class TestRankAdvanced:
    """RANK 进阶测试"""

    def test_stock_not_in_list(self, rank_stks_20, rank_query):
        """目标股票不在列表中时应正常工作"""
        stks = rank_stks_20[:5]
        target_stk = None
        for stk in rank_stks_20[5:]:
            if stk not in stks:
                target_stk = stk
                break
        if target_stk is None:
            pytest.skip("无法找到不在列表中的股票")

        rank_ind = RANK(stks, CLOSE(), mode=0)
        k = target_stk.get_kdata(rank_query)
        result = rank_ind(k)

        assert len(result) > 0
        valid = sum(1 for i in range(result.discard, len(result)) if not math.isnan(result[i]))
        assert valid > 0

    def test_different_indicators(self, rank_stks_20, rank_query):
        """不同指标应都能正常计算"""
        stks = rank_stks_20[:10]
        target_stk = stks[0]
        k = target_stk.get_kdata(rank_query)

        for name, ind in [("CLOSE", CLOSE()), ("MA(CLOSE,20)", MA(CLOSE(), 20)),
                           ("ROCP(CLOSE,20)", ROCP(CLOSE(), 20))]:
            rank_ind = RANK(stks, ind, mode=0)
            result = rank_ind(k)
            valid = sum(1 for i in range(result.discard, len(result)) if not math.isnan(result[i]))
            assert valid > 0, f"指标 {name} 无有效排名"

    def test_block_vs_stocklist(self, rank_stks_20, rank_query):
        """Block 输入与 StockList 输入结果应一致"""
        stks = rank_stks_20[:5]
        blk = Block("temp", "test")
        for stk in stks:
            blk.add(stk)

        target_stk = stks[0]
        ind = CLOSE()
        k = target_stk.get_kdata(rank_query)

        result_blk = RANK(blk, ind, mode=0)(k)
        result_stks = RANK(stks, ind, mode=0)(k)

        assert len(result_blk) == len(result_stks)
        checked = 0
        for i in range(max(result_blk.discard, result_stks.discard), len(result_blk)):
            v1, v2 = result_blk[i], result_stks[i]
            if math.isnan(v1) and math.isnan(v2):
                continue
            assert v1 == pytest.approx(v2, abs=1e-10)
            checked += 1
            if checked >= 10:
                break

    def test_mode_0_vs_2_relationship(self, rank_stks_20, rank_query):
        """mode=0 和 mode=2 的关系: 都应有有效值"""
        stks = rank_stks_20[:10]
        target_stk = stks[0]
        k = target_stk.get_kdata(rank_query)

        r_abs = RANK(stks, CLOSE(), mode=0)(k)
        r_pct = RANK(stks, CLOSE(), mode=2)(k)

        checked = 0
        for i in range(max(r_abs.discard, r_pct.discard), min(len(r_abs), len(r_pct))):
            a, p = r_abs[i], r_pct[i]
            if math.isnan(a) or math.isnan(p):
                continue
            assert a >= 1
            assert 0 < p <= 1
            checked += 1
            if checked >= 10:
                break


class TestRankLargePool:
    """RANK 大股票池测试"""

    def test_100_stocks(self, rank_stks_100, rank_query):
        """100 只股票排名应有有效结果"""
        stks = rank_stks_100
        target_stk = stks[0]
        rank_ind = RANK(stks, CLOSE(), mode=0)
        k = target_stk.get_kdata(rank_query)
        result = rank_ind(k)

        valid = sum(1 for i in range(result.discard, len(result)) if not math.isnan(result[i]))
        assert valid > 100, f"100 只股票应有足够有效排名，实际 {valid}"

    def test_100_stocks_multi_target_manual_verify(self, rank_stks_100, rank_query):
        """100 只股票，抽样 10 只目标股票、每只 5 个日期，手动对比"""
        stks = rank_stks_100
        ind = CLOSE()

        random.seed(42)
        target_indices = random.sample(range(len(stks)), min(10, len(stks)))

        mismatch = 0
        checked = 0

        for ti in target_indices:
            target_stk = stks[ti]
            rank_ind = RANK(stks, ind, mode=0, fill_null=True)
            k = target_stk.get_kdata(rank_query)
            result = rank_ind(k)
            ref_dates = k.get_datetime_list()

            # 选 5 个有效日期
            valid_dates = [i for i in range(result.discard, len(result)) if not math.isnan(result[i])]
            if len(valid_dates) > 5:
                test_dates = random.sample(valid_dates, 5)
            else:
                test_dates = valid_dates

            for d_idx in test_dates:
                cpp_rank = result[d_idx]
                py_rank = manual_rank_at_date(stks, ind, rank_query, ref_dates, d_idx, target_stk, mode=0)
                if py_rank is not None:
                    checked += 1
                    if abs(cpp_rank - py_rank) >= 0.5:
                        mismatch += 1

        assert checked > 20, f"验证样本太少: {checked}"
        assert mismatch == 0, f"{mismatch}/{checked} 不匹配"
