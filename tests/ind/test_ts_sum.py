#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TS_SUM 指标测试（pytest 版）
"""
import math
import random
import pytest

from hikyuu.interactive import *


class TestTsSum:
    """TS_SUM 指标测试"""

    def test_equal_to_sum(self):
        """TS_SUM 等价于 SUM"""
        data = PRICELIST([1.0, 2.0, 3.0, 4.0, 5.0])
        ts_sum = TS_SUM(data, 3)
        s = SUM(data, 3)
        for i in range(len(data)):
            if math.isnan(ts_sum[i]) and math.isnan(s[i]):
                continue
            assert ts_sum[i] == pytest.approx(s[i])

    def test_values(self):
        """值验证"""
        data = PRICELIST([1.0, 2.0, 3.0, 4.0, 5.0])
        result = TS_SUM(data, 3)
        assert math.isnan(result[0])
        assert math.isnan(result[1])
        assert result[2] == pytest.approx(6.0)
        assert result[3] == pytest.approx(9.0)
        assert result[4] == pytest.approx(12.0)

    def test_n0_cumulative(self):
        """n=0 累计求和"""
        data = PRICELIST([1.0, 2.0, 3.0, 4.0])
        ts_sum_0 = TS_SUM(data, 0)
        sum_0 = SUM(data, 0)
        for i in range(len(data)):
            if math.isnan(ts_sum_0[i]) and math.isnan(sum_0[i]):
                continue
            assert ts_sum_0[i] == pytest.approx(sum_0[i])
        assert ts_sum_0[3] == pytest.approx(10.0)

    def test_pipe_mode(self):
        """管道模式"""
        data = PRICELIST([1.0, 2.0, 3.0, 4.0, 5.0])
        result_pipe = TS_SUM(3)(data)
        result_direct = TS_SUM(data, 3)
        for i in range(len(data)):
            if math.isnan(result_pipe[i]) and math.isnan(result_direct[i]):
                continue
            assert result_pipe[i] == pytest.approx(result_direct[i])

    def test_dynamic_n(self):
        """动态周期"""
        data = PRICELIST([1.0, 2.0, 3.0, 4.0, 5.0])
        n_ind = PRICELIST([3.0, 3.0, 3.0, 3.0, 3.0])
        result_dyn = TS_SUM(data, n_ind)
        result_fix = TS_SUM(data, 3)
        for i in range(len(data)):
            if math.isnan(result_dyn[i]) and math.isnan(result_fix[i]):
                continue
            if not math.isnan(result_dyn[i]) and not math.isnan(result_fix[i]):
                assert result_dyn[i] == pytest.approx(result_fix[i])

    def test_negative_values(self):
        """含负数"""
        data = PRICELIST([1.0, -2.0, 3.0, -4.0, 5.0])
        result = TS_SUM(data, 3)
        assert result[2] == pytest.approx(2.0)
        assert result[3] == pytest.approx(-3.0)
        assert result[4] == pytest.approx(4.0)

    def test_n1(self):
        """n=1 结果等于原值"""
        data = PRICELIST([5.0, 3.0, 8.0])
        result = TS_SUM(data, 1)
        for i in range(len(data)):
            assert result[i] == pytest.approx(data[i])

    def test_large_scale_manual_verify(self):
        """大规模验证：1000 条随机数据，逐值手工对比"""
        random.seed(77)
        values = [random.uniform(-100.0, 100.0) for _ in range(1000)]
        data = PRICELIST(values)
        n = 20
        result = TS_SUM(data, n)

        for i in range(n - 1, len(values)):
            manual = sum(values[i + 1 - n: i + 1])
            assert result[i] == pytest.approx(manual, abs=1e-6), \
                f"pos={i}: got {result[i]}, expected {manual}"

    def test_kdata_consistency(self, sm):
        """KData: TS_SUM(CLOSE, 10) == SUM(CLOSE, 10)"""
        stk = sm['sh600000']
        k = stk.get_kdata(Query(-100))
        close = CLOSE(k)
        ts_sum_result = TS_SUM(close, 10)
        sum_result = SUM(close, 10)

        for i in range(len(close)):
            if math.isnan(ts_sum_result[i]) and math.isnan(sum_result[i]):
                continue
            assert ts_sum_result[i] == pytest.approx(sum_result[i], abs=1e-6)

        # 手动验证最后一个值
        last = len(close) - 1
        manual_sum = sum(close[j] for j in range(last - 9, last + 1))
        assert ts_sum_result[last] == pytest.approx(manual_sum, abs=1e-4)

    def test_100_stocks_1year(self, stk_pool_100):
        """100 只股票 × 1 年数据，全量验证 TS_SUM == SUM"""
        q = Query(Datetime(20240101))
        mismatch_total = 0
        checked_total = 0

        for stk in stk_pool_100:
            k = stk.get_kdata(q)
            if len(k) < 20:
                continue
            close = CLOSE(k)
            ts_sum_result = TS_SUM(close, 10)
            sum_result = SUM(close, 10)

            for i in range(len(close)):
                if math.isnan(ts_sum_result[i]) and math.isnan(sum_result[i]):
                    continue
                checked_total += 1
                if not math.isnan(ts_sum_result[i]) and not math.isnan(sum_result[i]):
                    if abs(ts_sum_result[i] - sum_result[i]) > 1e-4:
                        mismatch_total += 1

        assert checked_total > 10000, f"检查样本数应足够大，实际 {checked_total}"
        assert mismatch_total == 0, f"{mismatch_total}/{checked_total} 个值不匹配"
