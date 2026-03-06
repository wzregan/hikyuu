#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PRODUCT / DECAY_LINEAR / SCALE 指标测试（pytest 版）
使用大规模随机数据与手工计算对比验证
"""
import math
import random
import numpy as np
import pytest

from hikyuu.interactive import *


# ==================== PRODUCT 测试 ====================

class TestProduct:
    """PRODUCT 指标测试"""

    def test_basic(self):
        """基本功能: PRODUCT([2,3,4,5,6], 3)"""
        data = PRICELIST([2.0, 3.0, 4.0, 5.0, 6.0])
        result = PRODUCT(data, 3)
        assert result[0] == pytest.approx(2.0)
        assert result[1] == pytest.approx(6.0)
        assert result[2] == pytest.approx(24.0)
        assert result[3] == pytest.approx(60.0)
        assert result[4] == pytest.approx(120.0)

    def test_n1(self):
        """n=1 时结果等于原值"""
        data = PRICELIST([2.0, 3.0, 4.0])
        result = PRODUCT(data, 1)
        for i in range(len(data)):
            assert result[i] == pytest.approx(data[i])

    def test_n0_cumulative(self):
        """n=0 使用全部数据（累积乘积）"""
        data = PRICELIST([1.0, 2.0, 3.0, 4.0])
        result = PRODUCT(data, 0)
        assert result[0] == pytest.approx(1.0)
        assert result[1] == pytest.approx(2.0)
        assert result[2] == pytest.approx(6.0)
        assert result[3] == pytest.approx(24.0)

    def test_contains_zero(self):
        """含 0 值"""
        data = PRICELIST([2.0, 0.0, 3.0, 4.0])
        result = PRODUCT(data, 3)
        assert result[2] == pytest.approx(0.0)
        assert result[3] == pytest.approx(0.0)

    def test_contains_negative(self):
        """含负数"""
        data = PRICELIST([2.0, -3.0, 4.0])
        result = PRODUCT(data, 3)
        assert result[2] == pytest.approx(-24.0)

    def test_pipe_mode(self):
        """管道模式 PRODUCT(n)(data)"""
        data = PRICELIST([2.0, 3.0, 4.0, 5.0])
        result_pipe = PRODUCT(3)(data)
        result_direct = PRODUCT(data, 3)
        for i in range(len(data)):
            assert result_pipe[i] == pytest.approx(result_direct[i])

    def test_dynamic_n(self):
        """动态周期: n 为 Indicator"""
        data = PRICELIST([2.0, 3.0, 4.0, 5.0, 6.0])
        n_ind = PRICELIST([3.0, 3.0, 3.0, 3.0, 3.0])
        result_dyn = PRODUCT(data, n_ind)
        result_fix = PRODUCT(data, 3)
        for i in range(len(data)):
            if math.isnan(result_dyn[i]) and math.isnan(result_fix[i]):
                continue
            if not math.isnan(result_dyn[i]) and not math.isnan(result_fix[i]):
                assert result_dyn[i] == pytest.approx(result_fix[i])

    def test_large_scale_manual_verify(self):
        """大规模验证：1000 条随机数据，逐值与手工计算对比"""
        random.seed(42)
        values = [random.uniform(0.5, 2.0) for _ in range(1000)]
        data = PRICELIST(values)
        n = 20
        result = PRODUCT(data, n)

        for i in range(n - 1, len(values)):
            manual = 1.0
            for j in range(i + 1 - n, i + 1):
                manual *= values[j]
            assert result[i] == pytest.approx(manual, rel=1e-8), \
                f"pos={i}: got {result[i]}, expected {manual}"

    def test_kdata_cumulative_return(self, sm):
        """KData 场景：5日累计收益率"""
        stk = sm['sh600000']
        k = stk.get_kdata(Query(-100))
        close = CLOSE(k)
        ret_factor = close / REF(close, 1)
        cum_ret = PRODUCT(ret_factor, 5)

        last = len(close) - 1
        manual_prod = 1.0
        for j in range(last - 4, last + 1):
            manual_prod *= (close[j] / close[j - 1])
        assert cum_ret[last] == pytest.approx(manual_prod, rel=1e-8)

    def test_100_stocks_1year(self, stk_pool_100):
        """100 只股票 × 1 年数据，逐值验证 PRODUCT(CLOSE, 10)"""
        q = Query(Datetime(20240101))
        n = 10
        mismatch_total = 0
        checked_total = 0

        for stk in stk_pool_100:
            k = stk.get_kdata(q)
            if len(k) < n + 1:
                continue
            close = CLOSE(k)
            result = PRODUCT(close, n)

            # 抽样检查：每只股票检查 10 个随机位置
            check_positions = list(range(n - 1, len(close)))
            if len(check_positions) > 10:
                random.seed(hash(stk.market_code))
                check_positions = random.sample(check_positions, 10)

            for i in check_positions:
                manual = 1.0
                for j in range(i + 1 - n, i + 1):
                    manual *= close[j]
                checked_total += 1
                if abs(result[i] - manual) > abs(manual) * 1e-6:
                    mismatch_total += 1

        assert checked_total > 500, f"检查样本数应足够大，实际 {checked_total}"
        assert mismatch_total == 0, f"{mismatch_total}/{checked_total} 个值不匹配"


# ==================== DECAY_LINEAR 测试 ====================

class TestDecayLinear:
    """DECAY_LINEAR 指标测试"""

    def test_basic(self):
        """基本功能：权重 [n, n-1, ..., 1]"""
        data = PRICELIST([1.0, 2.0, 3.0, 4.0, 5.0])
        result = DECAY_LINEAR(data, 3)
        assert math.isnan(result[0])
        assert math.isnan(result[1])
        assert result[2] == pytest.approx(10.0 / 6.0)
        assert result[3] == pytest.approx(16.0 / 6.0)
        assert result[4] == pytest.approx(22.0 / 6.0)

    def test_n1(self):
        """n=1 时结果等于原值"""
        data = PRICELIST([5.0, 3.0, 8.0])
        result = DECAY_LINEAR(data, 1)
        for i in range(len(data)):
            assert result[i] == pytest.approx(data[i])

    def test_vs_wma_direction(self):
        """DECAY_LINEAR 偏向早期值，递增序列中 DL < WMA"""
        data = PRICELIST([10.0, 20.0, 30.0, 40.0, 50.0])
        dl = DECAY_LINEAR(data, 3)
        wma = WMA(data, 3)
        for i in range(2, len(data)):
            if not math.isnan(dl[i]) and not math.isnan(wma[i]):
                assert dl[i] < wma[i]

    def test_pipe_mode(self):
        """管道模式"""
        data = PRICELIST([1.0, 2.0, 3.0, 4.0, 5.0])
        result_pipe = DECAY_LINEAR(3)(data)
        result_direct = DECAY_LINEAR(data, 3)
        for i in range(len(data)):
            if math.isnan(result_pipe[i]) and math.isnan(result_direct[i]):
                continue
            assert result_pipe[i] == pytest.approx(result_direct[i])

    def test_dynamic_n(self):
        """动态周期"""
        data = PRICELIST([1.0, 2.0, 3.0, 4.0, 5.0])
        n_ind = PRICELIST([3.0, 3.0, 3.0, 3.0, 3.0])
        result_dyn = DECAY_LINEAR(data, n_ind)
        result_fix = DECAY_LINEAR(data, 3)
        for i in range(len(data)):
            if math.isnan(result_dyn[i]) and math.isnan(result_fix[i]):
                continue
            if not math.isnan(result_dyn[i]) and not math.isnan(result_fix[i]):
                assert result_dyn[i] == pytest.approx(result_fix[i])

    def test_large_scale_manual_verify(self):
        """大规模验证：1000 条随机数据，逐值手工对比"""
        random.seed(123)
        values = [random.uniform(-10.0, 10.0) for _ in range(1000)]
        data = PRICELIST(values)
        n = 15
        result = DECAY_LINEAR(data, n)
        divider = n * (n + 1) / 2.0

        for i in range(n - 1, len(values)):
            manual = 0.0
            w = n
            for j in range(i + 1 - n, i + 1):
                manual += values[j] * w
                w -= 1
            expected = manual / divider
            assert result[i] == pytest.approx(expected, abs=1e-6), \
                f"pos={i}: got {result[i]}, expected {expected}"

    def test_100_stocks_1year(self, stk_pool_100):
        """100 只股票 × 1 年数据，逐值验证 DECAY_LINEAR(CLOSE, 10)"""
        q = Query(Datetime(20240101))
        n = 10
        divider = n * (n + 1) / 2.0
        mismatch_total = 0
        checked_total = 0

        for stk in stk_pool_100:
            k = stk.get_kdata(q)
            if len(k) < n + 1:
                continue
            close = CLOSE(k)
            result = DECAY_LINEAR(close, n)

            check_positions = list(range(n - 1, len(close)))
            if len(check_positions) > 10:
                random.seed(hash(stk.market_code))
                check_positions = random.sample(check_positions, 10)

            for i in check_positions:
                manual = 0.0
                w = n
                for j in range(i + 1 - n, i + 1):
                    manual += close[j] * w
                    w -= 1
                expected = manual / divider
                checked_total += 1
                if abs(result[i] - expected) > 1e-4:
                    mismatch_total += 1

        assert checked_total > 500
        assert mismatch_total == 0, f"{mismatch_total}/{checked_total} 个值不匹配"


# ==================== SCALE 测试 ====================

class TestScale:
    """SCALE 指标测试"""

    def test_basic(self):
        """基本功能: sum(abs(result)) == a"""
        data = PRICELIST([1.0, -2.0, 3.0, -4.0])
        result = SCALE(data, 1.0)
        assert result[0] == pytest.approx(0.1)
        assert result[1] == pytest.approx(-0.2)
        assert result[2] == pytest.approx(0.3)
        assert result[3] == pytest.approx(-0.4)
        abs_sum = sum(abs(result[i]) for i in range(len(result)))
        assert abs_sum == pytest.approx(1.0)

    def test_a2(self):
        """a=2.0"""
        data = PRICELIST([1.0, -2.0, 3.0, -4.0])
        result = SCALE(data, 2.0)
        abs_sum = sum(abs(result[i]) for i in range(len(result)))
        assert abs_sum == pytest.approx(2.0)

    def test_all_positive(self):
        """全正数"""
        data = PRICELIST([2.0, 3.0, 5.0])
        result = SCALE(data, 1.0)
        assert result[0] == pytest.approx(0.2)
        assert result[1] == pytest.approx(0.3)
        assert result[2] == pytest.approx(0.5)

    def test_pipe_mode(self):
        """管道模式"""
        data = PRICELIST([1.0, 2.0, 3.0])
        result_pipe = SCALE(1.0)(data)
        result_direct = SCALE(data, 1.0)
        for i in range(len(data)):
            assert result_pipe[i] == pytest.approx(result_direct[i])

    def test_default_a(self):
        """默认 a=1.0"""
        data = PRICELIST([2.0, 3.0, 5.0])
        result_default = SCALE(data)
        result_explicit = SCALE(data, 1.0)
        for i in range(len(data)):
            assert result_default[i] == pytest.approx(result_explicit[i])

    def test_all_zero(self):
        """全零输入"""
        data = PRICELIST([0.0, 0.0, 0.0])
        result = SCALE(data, 1.0)
        for i in range(len(data)):
            assert result[i] == pytest.approx(0.0)

    def test_large_scale(self):
        """大规模验证：1000 条随机数据"""
        random.seed(999)
        values = [random.uniform(-100.0, 100.0) for _ in range(1000)]
        data = PRICELIST(values)
        result = SCALE(data, 1.0)

        total_abs = sum(abs(v) for v in values)
        for i in range(len(values)):
            expected = values[i] / total_abs
            assert result[i] == pytest.approx(expected, abs=1e-10)

        abs_sum = sum(abs(result[i]) for i in range(len(result)))
        assert abs_sum == pytest.approx(1.0, abs=1e-10)

    def test_100_stocks_1year(self, stk_pool_100):
        """100 只股票 × 1 年数据，验证 SCALE(CLOSE, 1.0) 的 sum(abs)==1"""
        q = Query(Datetime(20240101))
        for stk in stk_pool_100:
            k = stk.get_kdata(q)
            if len(k) < 10:
                continue
            close = CLOSE(k)
            result = SCALE(close, 1.0)
            abs_sum = sum(abs(result[i]) for i in range(len(result)) if not math.isnan(result[i]))
            assert abs_sum == pytest.approx(1.0, abs=1e-6), \
                f"{stk.market_code}: sum(abs)={abs_sum}"


# ==================== KData 综合测试 ====================

class TestKDataCombined:
    """PRODUCT / DECAY_LINEAR / SCALE 在 KData 上的综合测试"""

    def test_kdata_combined(self, sm):
        """综合验证最后一个值"""
        stk = sm['sh600000']
        k = stk.get_kdata(Query(-100))
        close = CLOSE(k)
        last = len(close) - 1

        # PRODUCT
        prod = PRODUCT(close, 5)
        manual_prod = 1.0
        for j in range(last - 4, last + 1):
            manual_prod *= close[j]
        assert prod[last] == pytest.approx(manual_prod, rel=1e-8)

        # DECAY_LINEAR
        dl = DECAY_LINEAR(close, 5)
        divider = 5 * 6 / 2.0
        manual_dl = 0.0
        w = 5
        for j in range(last - 4, last + 1):
            manual_dl += close[j] * w
            w -= 1
        assert dl[last] == pytest.approx(manual_dl / divider, abs=1e-6)

        # SCALE
        sc = SCALE(close, 1.0)
        abs_sum = sum(abs(sc[i]) for i in range(len(sc)) if not math.isnan(sc[i]))
        assert abs_sum == pytest.approx(1.0, abs=1e-6)
