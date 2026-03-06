#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TS_MAX / TS_MIN / TS_ARGMAX / TS_ARGMIN 指标测试（pytest 版）
"""
import math
import random
import pytest

from hikyuu.interactive import *


class TestTsMax:
    """TS_MAX 指标测试（等价于 HHV）"""

    def test_equal_to_hhv(self):
        """TS_MAX == HHV"""
        data = PRICELIST([1.0, 3.0, 2.0, 5.0, 4.0])
        ts_max = TS_MAX(data, 3)
        hhv = HHV(data, 3)
        for i in range(len(data)):
            assert ts_max[i] == pytest.approx(hhv[i])

    def test_values(self):
        """值验证"""
        data = PRICELIST([1.0, 3.0, 2.0, 5.0, 4.0])
        result = TS_MAX(data, 3)
        assert result[0] == pytest.approx(1.0)
        assert result[1] == pytest.approx(3.0)
        assert result[2] == pytest.approx(3.0)
        assert result[3] == pytest.approx(5.0)
        assert result[4] == pytest.approx(5.0)

    def test_pipe_mode(self):
        """管道模式"""
        data = PRICELIST([1.0, 3.0, 2.0, 5.0, 4.0])
        result_pipe = TS_MAX(3)(data)
        result_direct = TS_MAX(data, 3)
        for i in range(len(data)):
            assert result_pipe[i] == pytest.approx(result_direct[i])

    def test_n0(self):
        """n=0 使用所有数据"""
        data = PRICELIST([3.0, 1.0, 4.0, 1.0, 5.0, 9.0, 2.0, 6.0])
        ts_max_0 = TS_MAX(data, 0)
        hhv_0 = HHV(data, 0)
        for i in range(len(data)):
            assert ts_max_0[i] == pytest.approx(hhv_0[i])

    def test_large_scale(self):
        """大规模验证：1000 条随机数据"""
        random.seed(42)
        values = [random.uniform(0, 1000) for _ in range(1000)]
        data = PRICELIST(values)
        n = 20
        result = TS_MAX(data, n)

        for i in range(len(values)):
            start = max(0, i + 1 - n)
            expected = max(values[start:i + 1])
            assert result[i] == pytest.approx(expected), \
                f"pos={i}: got {result[i]}, expected {expected}"

    def test_100_stocks_1year(self, stk_pool_100):
        """100 只股票 × 1 年，TS_MAX == HHV"""
        q = Query(Datetime(20240101))
        mismatch = 0
        checked = 0
        for stk in stk_pool_100:
            k = stk.get_kdata(q)
            if len(k) < 20:
                continue
            close = CLOSE(k)
            ts_max = TS_MAX(close, 10)
            hhv = HHV(close, 10)
            for i in range(len(close)):
                if math.isnan(ts_max[i]) and math.isnan(hhv[i]):
                    continue
                checked += 1
                if abs(ts_max[i] - hhv[i]) > 1e-6:
                    mismatch += 1
        assert checked > 10000
        assert mismatch == 0, f"{mismatch}/{checked} 不匹配"


class TestTsMin:
    """TS_MIN 指标测试（等价于 LLV）"""

    def test_equal_to_llv(self):
        """TS_MIN == LLV"""
        data = PRICELIST([5.0, 3.0, 4.0, 1.0, 2.0])
        ts_min = TS_MIN(data, 3)
        llv = LLV(data, 3)
        for i in range(len(data)):
            assert ts_min[i] == pytest.approx(llv[i])

    def test_values(self):
        """值验证"""
        data = PRICELIST([5.0, 3.0, 4.0, 1.0, 2.0])
        result = TS_MIN(data, 3)
        assert result[0] == pytest.approx(5.0)
        assert result[1] == pytest.approx(3.0)
        assert result[2] == pytest.approx(3.0)
        assert result[3] == pytest.approx(1.0)
        assert result[4] == pytest.approx(1.0)

    def test_pipe_mode(self):
        """管道模式"""
        data = PRICELIST([5.0, 3.0, 4.0, 1.0, 2.0])
        result_pipe = TS_MIN(3)(data)
        result_direct = TS_MIN(data, 3)
        for i in range(len(data)):
            assert result_pipe[i] == pytest.approx(result_direct[i])

    def test_n0(self):
        """n=0 使用所有数据"""
        data = PRICELIST([3.0, 1.0, 4.0, 1.0, 5.0, 9.0, 2.0, 6.0])
        ts_min_0 = TS_MIN(data, 0)
        llv_0 = LLV(data, 0)
        for i in range(len(data)):
            assert ts_min_0[i] == pytest.approx(llv_0[i])

    def test_large_scale(self):
        """大规模验证：1000 条随机数据"""
        random.seed(42)
        values = [random.uniform(0, 1000) for _ in range(1000)]
        data = PRICELIST(values)
        n = 20
        result = TS_MIN(data, n)

        for i in range(len(values)):
            start = max(0, i + 1 - n)
            expected = min(values[start:i + 1])
            assert result[i] == pytest.approx(expected), \
                f"pos={i}: got {result[i]}, expected {expected}"

    def test_100_stocks_1year(self, stk_pool_100):
        """100 只股票 × 1 年，TS_MIN == LLV"""
        q = Query(Datetime(20240101))
        mismatch = 0
        checked = 0
        for stk in stk_pool_100:
            k = stk.get_kdata(q)
            if len(k) < 20:
                continue
            close = CLOSE(k)
            ts_min = TS_MIN(close, 10)
            llv = LLV(close, 10)
            for i in range(len(close)):
                if math.isnan(ts_min[i]) and math.isnan(llv[i]):
                    continue
                checked += 1
                if abs(ts_min[i] - llv[i]) > 1e-6:
                    mismatch += 1
        assert checked > 10000
        assert mismatch == 0, f"{mismatch}/{checked} 不匹配"


class TestTsArgmax:
    """TS_ARGMAX 指标测试（等价于 HHVBARS）"""

    def test_equal_to_hhvbars(self):
        """TS_ARGMAX == HHVBARS"""
        data = PRICELIST([1.0, 3.0, 2.0, 5.0, 4.0])
        ts_argmax = TS_ARGMAX(data, 3)
        hhvbars = HHVBARS(data, 3)
        for i in range(len(data)):
            assert ts_argmax[i] == pytest.approx(hhvbars[i])

    def test_values(self):
        """值验证"""
        data = PRICELIST([1.0, 3.0, 2.0, 5.0, 4.0])
        result = TS_ARGMAX(data, 3)
        assert result[0] == pytest.approx(0.0)
        assert result[1] == pytest.approx(0.0)
        assert result[2] == pytest.approx(1.0)
        assert result[3] == pytest.approx(0.0)
        assert result[4] == pytest.approx(1.0)

    def test_pipe_mode(self):
        """管道模式"""
        data = PRICELIST([1.0, 3.0, 2.0, 5.0, 4.0])
        result_pipe = TS_ARGMAX(3)(data)
        result_direct = TS_ARGMAX(data, 3)
        for i in range(len(data)):
            assert result_pipe[i] == pytest.approx(result_direct[i])

    def test_100_stocks_1year(self, stk_pool_100):
        """100 只股票 × 1 年，TS_ARGMAX == HHVBARS"""
        q = Query(Datetime(20240101))
        mismatch = 0
        checked = 0
        for stk in stk_pool_100:
            k = stk.get_kdata(q)
            if len(k) < 20:
                continue
            close = CLOSE(k)
            ts_argmax = TS_ARGMAX(close, 10)
            hhvbars = HHVBARS(close, 10)
            for i in range(len(close)):
                if math.isnan(ts_argmax[i]) and math.isnan(hhvbars[i]):
                    continue
                checked += 1
                if abs(ts_argmax[i] - hhvbars[i]) > 1e-6:
                    mismatch += 1
        assert checked > 10000
        assert mismatch == 0, f"{mismatch}/{checked} 不匹配"


class TestTsArgmin:
    """TS_ARGMIN 指标测试（等价于 LLVBARS）"""

    def test_equal_to_llvbars(self):
        """TS_ARGMIN == LLVBARS"""
        data = PRICELIST([5.0, 3.0, 4.0, 1.0, 2.0])
        ts_argmin = TS_ARGMIN(data, 3)
        llvbars = LLVBARS(data, 3)
        for i in range(len(data)):
            assert ts_argmin[i] == pytest.approx(llvbars[i])

    def test_values(self):
        """值验证"""
        data = PRICELIST([5.0, 3.0, 4.0, 1.0, 2.0])
        result = TS_ARGMIN(data, 3)
        assert result[0] == pytest.approx(0.0)
        assert result[1] == pytest.approx(0.0)
        assert result[2] == pytest.approx(1.0)
        assert result[3] == pytest.approx(0.0)
        assert result[4] == pytest.approx(1.0)

    def test_pipe_mode(self):
        """管道模式"""
        data = PRICELIST([5.0, 3.0, 4.0, 1.0, 2.0])
        result_pipe = TS_ARGMIN(3)(data)
        result_direct = TS_ARGMIN(data, 3)
        for i in range(len(data)):
            assert result_pipe[i] == pytest.approx(result_direct[i])

    def test_100_stocks_1year(self, stk_pool_100):
        """100 只股票 × 1 年，TS_ARGMIN == LLVBARS"""
        q = Query(Datetime(20240101))
        mismatch = 0
        checked = 0
        for stk in stk_pool_100:
            k = stk.get_kdata(q)
            if len(k) < 20:
                continue
            close = CLOSE(k)
            ts_argmin = TS_ARGMIN(close, 10)
            llvbars = LLVBARS(close, 10)
            for i in range(len(close)):
                if math.isnan(ts_argmin[i]) and math.isnan(llvbars[i]):
                    continue
                checked += 1
                if abs(ts_argmin[i] - llvbars[i]) > 1e-6:
                    mismatch += 1
        assert checked > 10000
        assert mismatch == 0, f"{mismatch}/{checked} 不匹配"


class TestTsSeriesKData:
    """TS_* 系列指标与 KData 综合测试"""

    def test_kdata_all_consistent(self, sm):
        """全部 TS_* 与对应的原始指标完全一致"""
        stk = sm['sh600000']
        k = stk.get_kdata(Query(-100))
        close = CLOSE(k)
        n = 10

        ts_max = TS_MAX(close, n)
        hhv = HHV(close, n)
        ts_min = TS_MIN(close, n)
        llv = LLV(close, n)
        ts_argmax = TS_ARGMAX(close, n)
        hhvbars = HHVBARS(close, n)
        ts_argmin = TS_ARGMIN(close, n)
        llvbars = LLVBARS(close, n)

        for i in range(len(close)):
            if not math.isnan(ts_max[i]):
                assert ts_max[i] == pytest.approx(hhv[i], abs=1e-6)
            if not math.isnan(ts_min[i]):
                assert ts_min[i] == pytest.approx(llv[i], abs=1e-6)
            if not math.isnan(ts_argmax[i]):
                assert ts_argmax[i] == pytest.approx(hhvbars[i], abs=1e-6)
            if not math.isnan(ts_argmin[i]):
                assert ts_argmin[i] == pytest.approx(llvbars[i], abs=1e-6)
