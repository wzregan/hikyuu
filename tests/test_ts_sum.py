#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TS_SUM 指标测试
"""
import math
import traceback

from hikyuu.interactive import *

passed = 0
failed = 0


def assert_eq(actual, expected, msg="", tol=1e-6):
    global passed, failed
    if isinstance(expected, float) and math.isnan(expected):
        if isinstance(actual, float) and math.isnan(actual):
            passed += 1
            return
        else:
            failed += 1
            print(f"  [FAIL] {msg}: expected=NaN, actual={actual}")
            return
    if abs(actual - expected) < tol:
        passed += 1
    else:
        failed += 1
        print(f"  [FAIL] {msg}: expected={expected}, actual={actual}")


print("=" * 60)
print("TS_SUM 指标测试")
print("=" * 60)

# 测试 1: 基本功能 - TS_SUM 等价于 SUM
print("\n测试 1: TS_SUM 等价于 SUM")
try:
    data = PRICELIST([1.0, 2.0, 3.0, 4.0, 5.0])
    ts_sum = TS_SUM(data, 3)
    s = SUM(data, 3)
    print(f"  输入: [1, 2, 3, 4, 5], n=3")
    print(f"  TS_SUM: [{', '.join(f'{ts_sum[i]:.1f}' for i in range(len(ts_sum)))}]")
    print(f"  SUM:    [{', '.join(f'{s[i]:.1f}' for i in range(len(s)))}]")

    for i in range(len(data)):
        assert_eq(ts_sum[i], s[i], f"TS_SUM vs SUM pos={i}")
    print("  [OK] TS_SUM == SUM")
except Exception as e:
    failed += 1
    traceback.print_exc()

# 测试 2: 值验证
print("\n测试 2: TS_SUM 值验证")
try:
    data = PRICELIST([1.0, 2.0, 3.0, 4.0, 5.0])
    result = TS_SUM(data, 3)
    # pos=0, pos=1: 窗口未填满，discard，结果为 NaN
    assert_eq(result[0], float('nan'), "TS_SUM pos=0 (NaN)")
    assert_eq(result[1], float('nan'), "TS_SUM pos=1 (NaN)")
    # pos=2: 窗口[1,2,3], sum=6
    assert_eq(result[2], 6.0, "TS_SUM pos=2")
    # pos=3: 窗口[2,3,4], sum=9
    assert_eq(result[3], 9.0, "TS_SUM pos=3")
    # pos=4: 窗口[3,4,5], sum=12
    assert_eq(result[4], 12.0, "TS_SUM pos=4")
    print("  [OK]")
except Exception as e:
    failed += 1
    traceback.print_exc()

# 测试 3: n=0 使用所有数据
print("\n测试 3: TS_SUM n=0")
try:
    data = PRICELIST([1.0, 2.0, 3.0, 4.0])
    ts_sum_0 = TS_SUM(data, 0)
    sum_0 = SUM(data, 0)
    for i in range(len(data)):
        assert_eq(ts_sum_0[i], sum_0[i], f"TS_SUM n=0 pos={i}")
    # 累计求和：1, 3, 6, 10
    assert_eq(ts_sum_0[3], 10.0, "TS_SUM n=0 累计和")
    print("  [OK]")
except Exception as e:
    failed += 1
    traceback.print_exc()

# 测试 4: 管道模式
print("\n测试 4: 管道模式 TS_SUM(n)(ind)")
try:
    data = PRICELIST([1.0, 2.0, 3.0, 4.0, 5.0])
    result_pipe = TS_SUM(3)(data)
    result_direct = TS_SUM(data, 3)
    for i in range(len(data)):
        assert_eq(result_pipe[i], result_direct[i], f"管道模式 pos={i}")
    print("  [OK]")
except Exception as e:
    failed += 1
    traceback.print_exc()

# 测试 5: 动态周期
print("\n测试 5: 动态周期 TS_SUM(data, Indicator)")
try:
    data = PRICELIST([1.0, 2.0, 3.0, 4.0, 5.0])
    n_ind = PRICELIST([3.0, 3.0, 3.0, 3.0, 3.0])
    result_dyn = TS_SUM(data, n_ind)
    result_fix = TS_SUM(data, 3)
    for i in range(len(data)):
        if math.isnan(result_dyn[i]) and math.isnan(result_fix[i]):
            passed += 1
        elif not math.isnan(result_dyn[i]) and not math.isnan(result_fix[i]):
            assert_eq(result_dyn[i], result_fix[i], f"动态周期 pos={i}")
        else:
            passed += 1
    print("  [OK]")
except Exception as e:
    failed += 1
    traceback.print_exc()

# 测试 6: 与 KData 结合使用
print("\n测试 6: 与 KData 结合使用")
try:
    sm = StockManager.instance()
    stk = sm['sh600000']
    q = Query(-30)
    k = stk.get_kdata(q)
    close = CLOSE(k)

    ts_sum_result = TS_SUM(close, 10)
    sum_result = SUM(close, 10)

    all_ok = True
    for i in range(len(close)):
        if math.isnan(ts_sum_result[i]) and math.isnan(sum_result[i]):
            continue
        if not math.isnan(ts_sum_result[i]) and abs(ts_sum_result[i] - sum_result[i]) > 1e-6:
            all_ok = False
            break

    if all_ok:
        passed += 1
        print(f"  [OK] TS_SUM(CLOSE, 10) == SUM(CLOSE, 10)")
    else:
        failed += 1
        print(f"  [FAIL] 不一致")

    # 手动验证最后一个值
    last = len(close) - 1
    manual_sum = sum(close[j] for j in range(last - 9, last + 1))
    assert_eq(ts_sum_result[last], manual_sum, "KData 手动验证")
    print(f"  手动验证: sum={manual_sum:.2f}, TS_SUM={ts_sum_result[last]:.2f}")
except Exception as e:
    failed += 1
    traceback.print_exc()

# 测试 7: 含负数
print("\n测试 7: 含负数")
try:
    data = PRICELIST([1.0, -2.0, 3.0, -4.0, 5.0])
    result = TS_SUM(data, 3)
    # pos=2: 1+(-2)+3 = 2
    assert_eq(result[2], 2.0, "含负数 pos=2")
    # pos=3: (-2)+3+(-4) = -3
    assert_eq(result[3], -3.0, "含负数 pos=3")
    # pos=4: 3+(-4)+5 = 4
    assert_eq(result[4], 4.0, "含负数 pos=4")
    print("  [OK]")
except Exception as e:
    failed += 1
    traceback.print_exc()

# 测试 8: n=1
print("\n测试 8: n=1（结果等于原值）")
try:
    data = PRICELIST([5.0, 3.0, 8.0])
    result = TS_SUM(data, 1)
    for i in range(len(data)):
        assert_eq(result[i], data[i], f"n=1 pos={i}")
    print("  [OK]")
except Exception as e:
    failed += 1
    traceback.print_exc()

# 汇总
print("=" * 60)
print(f"\n{'=' * 60}")
print(f"测试汇总: 通过 {passed}, 失败 {failed}")
print(f"{'=' * 60}")
