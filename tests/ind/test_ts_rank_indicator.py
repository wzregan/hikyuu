#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TS_RANK 时间序列排名指标测试（pytest 版）
TS_RANK(X, N) 计算当前值在过去 N 个周期窗口中的排名百分比
输出值范围 (0, 1]（percent=True）或 [1, N]（percent=False）
"""
import math
import random
import pytest

from hikyuu.interactive import *


def compute_ts_rank_manual(values, n, percent=True):
    """手动计算 TS_RANK 参考值"""
    result = [float('nan')] * len(values)
    for i in range(len(values)):
        if math.isnan(values[i]):
            continue
        start = max(0, i + 1 - n) if n > 0 else 0
        count = 0
        rank = 0
        for j in range(start, i + 1):
            if not math.isnan(values[j]):
                count += 1
                if values[j] <= values[i]:
                    rank += 1
        if percent:
            result[i] = rank / count if count > 0 else 1.0
        else:
            result[i] = float(rank)
    return result


class TestTsRankBasic:
    """TS_RANK 基本功能测试"""

    def test_ascending_sequence(self):
        """递增序列：每个值都是窗口内最大值，排名均为 1.0"""
        data = PRICELIST([1.0, 2.0, 3.0, 4.0, 5.0])
        result = TS_RANK(data, 3)
        for i in range(5):
            assert result[i] == pytest.approx(1.0)

    def test_descending_sequence(self):
        """递减序列"""
        data = PRICELIST([5.0, 4.0, 3.0, 2.0, 1.0])
        result = TS_RANK(data, 3)
        assert result[0] == pytest.approx(1.0)
        assert result[1] == pytest.approx(0.5)
        assert result[2] == pytest.approx(1.0 / 3.0)
        assert result[3] == pytest.approx(1.0 / 3.0)
        assert result[4] == pytest.approx(1.0 / 3.0)

    def test_duplicates(self):
        """含重复值"""
        data = PRICELIST([3.0, 1.0, 3.0, 2.0, 3.0])
        result = TS_RANK(data, 3)
        assert result[0] == pytest.approx(1.0)
        assert result[1] == pytest.approx(0.5)
        assert result[2] == pytest.approx(1.0)
        assert result[3] == pytest.approx(2.0 / 3.0)
        assert result[4] == pytest.approx(1.0)

    def test_n1(self):
        """n=1: 窗口只有自身，排名始终 1.0"""
        data = PRICELIST([5.0, 3.0, 8.0, 1.0, 6.0])
        result = TS_RANK(data, 1)
        for i in range(5):
            assert result[i] == pytest.approx(1.0)

    def test_n0_all_history(self):
        """n=0: 使用全部历史数据"""
        data = PRICELIST([1.0, 3.0, 2.0, 5.0, 4.0])
        result = TS_RANK(data, 0)
        assert result[0] == pytest.approx(1.0)
        assert result[1] == pytest.approx(1.0)
        assert result[2] == pytest.approx(2.0 / 3.0)
        assert result[3] == pytest.approx(1.0)
        assert result[4] == pytest.approx(4.0 / 5.0)

    def test_v_shape(self):
        """V 型反转场景"""
        values = [10.0, 8.0, 6.0, 4.0, 2.0, 4.0, 6.0, 8.0, 10.0]
        data = PRICELIST(values)
        result = TS_RANK(data, 5)
        expected = compute_ts_rank_manual(values, 5)
        for i in range(len(values)):
            assert result[i] == pytest.approx(expected[i])


class TestTsRankPipeAndDynamic:
    """TS_RANK 管道模式与动态周期"""

    def test_pipe_mode(self):
        """管道模式 TS_RANK(n)(data)"""
        data = PRICELIST([1.0, 2.0, 3.0, 4.0, 5.0])
        result_pipe = TS_RANK(3)(data)
        result_direct = TS_RANK(data, 3)
        for i in range(len(data)):
            assert result_pipe[i] == pytest.approx(result_direct[i])

    def test_dynamic_n(self):
        """动态周期: n 为 Indicator"""
        data = PRICELIST([1.0, 3.0, 2.0, 5.0, 4.0, 6.0, 3.0, 7.0])
        n_ind = PRICELIST([3.0] * 8)
        result_dyn = TS_RANK(data, n_ind)
        result_fix = TS_RANK(data, 3)
        for i in range(len(data)):
            if not math.isnan(result_dyn[i]) and not math.isnan(result_fix[i]):
                assert result_dyn[i] == pytest.approx(result_fix[i])


class TestTsRankAbsolute:
    """TS_RANK percent=False（绝对排名）"""

    def test_ascending(self):
        """递增序列"""
        data = PRICELIST([1.0, 2.0, 3.0, 4.0, 5.0])
        result = TS_RANK(data, 3, False)
        assert result[0] == pytest.approx(1.0)
        assert result[1] == pytest.approx(2.0)
        assert result[2] == pytest.approx(3.0)
        assert result[3] == pytest.approx(3.0)
        assert result[4] == pytest.approx(3.0)

    def test_descending(self):
        """递减序列"""
        data = PRICELIST([5.0, 4.0, 3.0, 2.0, 1.0])
        result = TS_RANK(data, 3, False)
        for i in range(5):
            assert result[i] == pytest.approx(1.0)

    def test_pct_vs_abs_relationship(self):
        """percent=True 与 percent=False 的关系: pct = abs_rank / count"""
        data = PRICELIST([3.0, 1.0, 4.0, 1.0, 5.0, 9.0, 2.0, 6.0])
        values = [3.0, 1.0, 4.0, 1.0, 5.0, 9.0, 2.0, 6.0]
        n = 4
        result_pct = TS_RANK(data, n, True)
        result_abs = TS_RANK(data, n, False)
        for i in range(len(data)):
            if not math.isnan(result_pct[i]) and not math.isnan(result_abs[i]):
                start = max(0, i + 1 - n)
                count = sum(1 for j in range(start, i + 1) if not math.isnan(values[j]))
                expected_pct = result_abs[i] / count
                assert result_pct[i] == pytest.approx(expected_pct)

    def test_pipe_mode_abs(self):
        """管道模式 percent=False"""
        data = PRICELIST([1.0, 2.0, 3.0, 4.0, 5.0])
        result_pipe = TS_RANK(3, False)(data)
        result_direct = TS_RANK(data, 3, False)
        for i in range(len(data)):
            assert result_pipe[i] == pytest.approx(result_direct[i])


class TestTsRankEdge:
    """TS_RANK 边界情况"""

    def test_empty(self):
        """空数据"""
        data = PRICELIST([])
        result = TS_RANK(data, 5)
        assert len(result) == 0

    def test_single_value(self):
        """单个值"""
        data = PRICELIST([42.0])
        result = TS_RANK(data, 5)
        assert result[0] == pytest.approx(1.0)


class TestTsRankLargeScale:
    """TS_RANK 大规模验证"""

    def test_random_manual_verify(self):
        """1000 条随机数据与手动计算对比"""
        random.seed(42)
        values = [random.uniform(0, 100) for _ in range(1000)]
        data = PRICELIST(values)
        n = 20
        result = TS_RANK(data, n)
        expected = compute_ts_rank_manual(values, n)

        for i in range(len(values)):
            if math.isnan(expected[i]):
                assert math.isnan(result[i])
            else:
                assert result[i] == pytest.approx(expected[i]), \
                    f"pos={i}: got {result[i]}, expected {expected[i]}"

    def test_random_abs_manual_verify(self):
        """1000 条随机数据 percent=False 与手动计算对比"""
        random.seed(99)
        values = [random.uniform(0, 100) for _ in range(1000)]
        data = PRICELIST(values)
        n = 15
        result = TS_RANK(data, n, False)
        expected = compute_ts_rank_manual(values, n, percent=False)

        for i in range(len(values)):
            if math.isnan(expected[i]):
                assert math.isnan(result[i])
            else:
                assert result[i] == pytest.approx(expected[i]), \
                    f"pos={i}: got {result[i]}, expected {expected[i]}"

    def test_kdata_manual_verify(self, sm):
        """KData: TS_RANK(CLOSE, 20) 最后一个值手动验证"""
        stk = sm['sh600000']
        k = stk.get_kdata(Query(-50))
        close = CLOSE(k)
        n = 20
        result = TS_RANK(close, n)

        last_idx = len(close) - 1
        start_idx = last_idx + 1 - n
        count = 0
        rank = 0
        for j in range(start_idx, last_idx + 1):
            count += 1
            if close[j] <= close[last_idx]:
                rank += 1
        expected = rank / count
        assert result[last_idx] == pytest.approx(expected)

    def test_kdata_combination(self, sm):
        """KData: TS_RANK(MA(CLOSE,5), 10) 值域验证"""
        stk = sm['sh600000']
        k = stk.get_kdata(Query(-50))
        ma5 = MA(CLOSE(k), 5)
        result = TS_RANK(ma5, 10)

        for i in range(len(result)):
            if not math.isnan(result[i]):
                assert 0 < result[i] <= 1.0

    def test_alpha4_scenario(self, sm):
        """Alpha#4 场景: TS_RANK(LOW, 9) 手动验证"""
        stk = sm['sh600000']
        k = stk.get_kdata(Query(-30))
        low = LOW(k)
        result = TS_RANK(low, 9)

        last_idx = len(low) - 1
        start_idx = last_idx + 1 - 9
        count = 0
        rank = 0
        for j in range(start_idx, last_idx + 1):
            count += 1
            if low[j] <= low[last_idx]:
                rank += 1
        assert result[last_idx] == pytest.approx(rank / count)

    def test_100_stocks_1year(self, stk_pool_100):
        """100 只股票 × 1 年，逐值与手工计算对比"""
        q = Query(Datetime(20240101))
        n = 20
        mismatch_total = 0
        checked_total = 0

        for stk in stk_pool_100:
            k = stk.get_kdata(q)
            if len(k) < n + 10:
                continue
            close = CLOSE(k)
            result = TS_RANK(close, n)

            # 抽样检查 10 个位置
            check_positions = list(range(n - 1, len(close)))
            if len(check_positions) > 10:
                random.seed(hash(stk.market_code))
                check_positions = random.sample(check_positions, 10)

            for idx in check_positions:
                start = max(0, idx + 1 - n)
                count = 0
                rank = 0
                for j in range(start, idx + 1):
                    if not math.isnan(close[j]):
                        count += 1
                        if close[j] <= close[idx]:
                            rank += 1
                if count > 0:
                    expected = rank / count
                    checked_total += 1
                    if abs(result[idx] - expected) > 1e-6:
                        mismatch_total += 1

        assert checked_total > 500
        assert mismatch_total == 0, f"{mismatch_total}/{checked_total} 不匹配"
