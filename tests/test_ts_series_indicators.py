#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TS_MAX / TS_MIN / TS_ARGMAX / TS_ARGMIN 指标测试
"""
import sys
import os
import math
import traceback

from hikyuu.interactive import *

passed = 0
failed = 0

def assert_eq(actual, expected, msg="", tol=1e-6):
    global passed, failed
    if math.isnan(actual) and math.isnan(expected):
        passed += 1
        return
    if abs(actual - expected) < tol:
        passed += 1
    else:
        failed += 1
        print(f"  [FAIL] {msg}: expected={expected}, actual={actual}")


print("=" * 60)
print("TS_MAX / TS_MIN / TS_ARGMAX / TS_ARGMIN 指标测试")
print("=" * 60)

# ==================== 测试 1: TS_MAX 基本功能 ====================
print("\n测试 1: TS_MAX 基本功能（等价于 HHV）")
try:
    data = PRICELIST([1.0, 3.0, 2.0, 5.0, 4.0])
    ts_max = TS_MAX(data, 3)
    hhv = HHV(data, 3)
    print(f"  输入: [1, 3, 2, 5, 4], n=3")
    print(f"  TS_MAX: [{', '.join(f'{ts_max[i]:.1f}' for i in range(len(ts_max)))}]")
    print(f"  HHV:    [{', '.join(f'{hhv[i]:.1f}' for i in range(len(hhv)))}]")

    for i in range(len(data)):
        assert_eq(ts_max[i], hhv[i], f"TS_MAX vs HHV pos={i}")
    print("  [OK] TS_MAX == HHV")
except Exception as e:
    failed += 1
    traceback.print_exc()

# ==================== 测试 2: TS_MIN 基本功能 ====================
print("\n测试 2: TS_MIN 基本功能（等价于 LLV）")
try:
    data = PRICELIST([5.0, 3.0, 4.0, 1.0, 2.0])
    ts_min = TS_MIN(data, 3)
    llv = LLV(data, 3)
    print(f"  输入: [5, 3, 4, 1, 2], n=3")
    print(f"  TS_MIN: [{', '.join(f'{ts_min[i]:.1f}' for i in range(len(ts_min)))}]")
    print(f"  LLV:    [{', '.join(f'{llv[i]:.1f}' for i in range(len(llv)))}]")

    for i in range(len(data)):
        assert_eq(ts_min[i], llv[i], f"TS_MIN vs LLV pos={i}")
    print("  [OK] TS_MIN == LLV")
except Exception as e:
    failed += 1
    traceback.print_exc()

# ==================== 测试 3: TS_ARGMAX 基本功能 ====================
print("\n测试 3: TS_ARGMAX 基本功能（等价于 HHVBARS）")
try:
    data = PRICELIST([1.0, 3.0, 2.0, 5.0, 4.0])
    ts_argmax = TS_ARGMAX(data, 3)
    hhvbars = HHVBARS(data, 3)
    print(f"  输入: [1, 3, 2, 5, 4], n=3")
    print(f"  TS_ARGMAX: [{', '.join(f'{ts_argmax[i]:.1f}' for i in range(len(ts_argmax)))}]")
    print(f"  HHVBARS:   [{', '.join(f'{hhvbars[i]:.1f}' for i in range(len(hhvbars)))}]")

    for i in range(len(data)):
        assert_eq(ts_argmax[i], hhvbars[i], f"TS_ARGMAX vs HHVBARS pos={i}")
    print("  [OK] TS_ARGMAX == HHVBARS")
except Exception as e:
    failed += 1
    traceback.print_exc()

# ==================== 测试 4: TS_ARGMIN 基本功能 ====================
print("\n测试 4: TS_ARGMIN 基本功能（等价于 LLVBARS）")
try:
    data = PRICELIST([5.0, 3.0, 4.0, 1.0, 2.0])
    ts_argmin = TS_ARGMIN(data, 3)
    llvbars = LLVBARS(data, 3)
    print(f"  输入: [5, 3, 4, 1, 2], n=3")
    print(f"  TS_ARGMIN: [{', '.join(f'{ts_argmin[i]:.1f}' for i in range(len(ts_argmin)))}]")
    print(f"  LLVBARS:   [{', '.join(f'{llvbars[i]:.1f}' for i in range(len(llvbars)))}]")

    for i in range(len(data)):
        assert_eq(ts_argmin[i], llvbars[i], f"TS_ARGMIN vs LLVBARS pos={i}")
    print("  [OK] TS_ARGMIN == LLVBARS")
except Exception as e:
    failed += 1
    traceback.print_exc()

# ==================== 测试 5: TS_MAX 管道模式 ====================
print("\n测试 5: TS_MAX 管道模式")
try:
    data = PRICELIST([1.0, 3.0, 2.0, 5.0, 4.0])
    result_pipe = TS_MAX(3)(data)
    result_direct = TS_MAX(data, 3)
    for i in range(len(data)):
        assert_eq(result_pipe[i], result_direct[i], f"TS_MAX 管道模式 pos={i}")
    print("  [OK] 管道模式与直接调用一致")
except Exception as e:
    failed += 1
    traceback.print_exc()

# ==================== 测试 6: TS_MIN 管道模式 ====================
print("\n测试 6: TS_MIN 管道模式")
try:
    data = PRICELIST([5.0, 3.0, 4.0, 1.0, 2.0])
    result_pipe = TS_MIN(3)(data)
    result_direct = TS_MIN(data, 3)
    for i in range(len(data)):
        assert_eq(result_pipe[i], result_direct[i], f"TS_MIN 管道模式 pos={i}")
    print("  [OK] 管道模式与直接调用一致")
except Exception as e:
    failed += 1
    traceback.print_exc()

# ==================== 测试 7: TS_ARGMAX 管道模式 ====================
print("\n测试 7: TS_ARGMAX 管道模式")
try:
    data = PRICELIST([1.0, 3.0, 2.0, 5.0, 4.0])
    result_pipe = TS_ARGMAX(3)(data)
    result_direct = TS_ARGMAX(data, 3)
    for i in range(len(data)):
        assert_eq(result_pipe[i], result_direct[i], f"TS_ARGMAX 管道模式 pos={i}")
    print("  [OK] 管道模式与直接调用一致")
except Exception as e:
    failed += 1
    traceback.print_exc()

# ==================== 测试 8: TS_ARGMIN 管道模式 ====================
print("\n测试 8: TS_ARGMIN 管道模式")
try:
    data = PRICELIST([5.0, 3.0, 4.0, 1.0, 2.0])
    result_pipe = TS_ARGMIN(3)(data)
    result_direct = TS_ARGMIN(data, 3)
    for i in range(len(data)):
        assert_eq(result_pipe[i], result_direct[i], f"TS_ARGMIN 管道模式 pos={i}")
    print("  [OK] 管道模式与直接调用一致")
except Exception as e:
    failed += 1
    traceback.print_exc()

# ==================== 测试 9: n=0 使用所有数据 ====================
print("\n测试 9: n=0 使用所有数据")
try:
    data = PRICELIST([3.0, 1.0, 4.0, 1.0, 5.0, 9.0, 2.0, 6.0])
    ts_max_0 = TS_MAX(data, 0)
    ts_min_0 = TS_MIN(data, 0)
    hhv_0 = HHV(data, 0)
    llv_0 = LLV(data, 0)

    for i in range(len(data)):
        assert_eq(ts_max_0[i], hhv_0[i], f"TS_MAX n=0 pos={i}")
        assert_eq(ts_min_0[i], llv_0[i], f"TS_MIN n=0 pos={i}")
    print("  [OK] n=0 模式正确")
except Exception as e:
    failed += 1
    traceback.print_exc()

# ==================== 测试 10: 与 KData 结合使用 ====================
print("\n测试 10: 与 KData 结合使用")
try:
    sm = StockManager.instance()
    stk = sm['sh600000']
    q = Query(-30)
    k = stk.get_kdata(q)

    close = CLOSE(k)
    n = 10

    ts_max_result = TS_MAX(close, n)
    hhv_result = HHV(close, n)
    ts_min_result = TS_MIN(close, n)
    llv_result = LLV(close, n)
    ts_argmax_result = TS_ARGMAX(close, n)
    hhvbars_result = HHVBARS(close, n)
    ts_argmin_result = TS_ARGMIN(close, n)
    llvbars_result = LLVBARS(close, n)

    all_ok = True
    for i in range(len(close)):
        if not math.isnan(ts_max_result[i]) and abs(ts_max_result[i] - hhv_result[i]) > 1e-6:
            all_ok = False
        if not math.isnan(ts_min_result[i]) and abs(ts_min_result[i] - llv_result[i]) > 1e-6:
            all_ok = False
        if not math.isnan(ts_argmax_result[i]) and abs(ts_argmax_result[i] - hhvbars_result[i]) > 1e-6:
            all_ok = False
        if not math.isnan(ts_argmin_result[i]) and abs(ts_argmin_result[i] - llvbars_result[i]) > 1e-6:
            all_ok = False

    if all_ok:
        passed += 1
        print(f"  [OK] 所有 TS_* 指标与对应的 HHV/LLV/HHVBARS/LLVBARS 完全一致")
    else:
        failed += 1
        print(f"  [FAIL] 存在不一致")

    # 打印最后5个值
    l = len(close)
    print(f"  TS_MAX 最后5个:    [{', '.join(f'{ts_max_result[l-5+i]:.2f}' for i in range(5))}]")
    print(f"  TS_MIN 最后5个:    [{', '.join(f'{ts_min_result[l-5+i]:.2f}' for i in range(5))}]")
    print(f"  TS_ARGMAX 最后5个: [{', '.join(f'{ts_argmax_result[l-5+i]:.0f}' for i in range(5))}]")
    print(f"  TS_ARGMIN 最后5个: [{', '.join(f'{ts_argmin_result[l-5+i]:.0f}' for i in range(5))}]")
except Exception as e:
    failed += 1
    traceback.print_exc()

# ==================== 测试 11: TS_MAX 值验证 ====================
print("\n测试 11: TS_MAX 值验证")
try:
    data = PRICELIST([1.0, 3.0, 2.0, 5.0, 4.0])
    result = TS_MAX(data, 3)
    # pos=0: 窗口[1], max=1
    assert_eq(result[0], 1.0, "TS_MAX pos=0")
    # pos=1: 窗口[1,3], max=3
    assert_eq(result[1], 3.0, "TS_MAX pos=1")
    # pos=2: 窗口[1,3,2], max=3
    assert_eq(result[2], 3.0, "TS_MAX pos=2")
    # pos=3: 窗口[3,2,5], max=5
    assert_eq(result[3], 5.0, "TS_MAX pos=3")
    # pos=4: 窗口[2,5,4], max=5
    assert_eq(result[4], 5.0, "TS_MAX pos=4")
    print("  [OK] 值验证通过")
except Exception as e:
    failed += 1
    traceback.print_exc()

# ==================== 测试 12: TS_MIN 值验证 ====================
print("\n测试 12: TS_MIN 值验证")
try:
    data = PRICELIST([5.0, 3.0, 4.0, 1.0, 2.0])
    result = TS_MIN(data, 3)
    # pos=0: 窗口[5], min=5
    assert_eq(result[0], 5.0, "TS_MIN pos=0")
    # pos=1: 窗口[5,3], min=3
    assert_eq(result[1], 3.0, "TS_MIN pos=1")
    # pos=2: 窗口[5,3,4], min=3
    assert_eq(result[2], 3.0, "TS_MIN pos=2")
    # pos=3: 窗口[3,4,1], min=1
    assert_eq(result[3], 1.0, "TS_MIN pos=3")
    # pos=4: 窗口[4,1,2], min=1
    assert_eq(result[4], 1.0, "TS_MIN pos=4")
    print("  [OK] 值验证通过")
except Exception as e:
    failed += 1
    traceback.print_exc()

# ==================== 测试 13: TS_ARGMAX 值验证 ====================
print("\n测试 13: TS_ARGMAX 值验证")
try:
    data = PRICELIST([1.0, 3.0, 2.0, 5.0, 4.0])
    result = TS_ARGMAX(data, 3)
    # pos=0: 窗口[1], max在pos=0, 距今0
    assert_eq(result[0], 0.0, "TS_ARGMAX pos=0")
    # pos=1: 窗口[1,3], max在pos=1, 距今0
    assert_eq(result[1], 0.0, "TS_ARGMAX pos=1")
    # pos=2: 窗口[1,3,2], max在pos=1, 距今1
    assert_eq(result[2], 1.0, "TS_ARGMAX pos=2")
    # pos=3: 窗口[3,2,5], max在pos=3, 距今0
    assert_eq(result[3], 0.0, "TS_ARGMAX pos=3")
    # pos=4: 窗口[2,5,4], max在pos=3, 距今1
    assert_eq(result[4], 1.0, "TS_ARGMAX pos=4")
    print("  [OK] 值验证通过")
except Exception as e:
    failed += 1
    traceback.print_exc()

# ==================== 测试 14: TS_ARGMIN 值验证 ====================
print("\n测试 14: TS_ARGMIN 值验证")
try:
    data = PRICELIST([5.0, 3.0, 4.0, 1.0, 2.0])
    result = TS_ARGMIN(data, 3)
    # pos=0: 窗口[5], min在pos=0, 距今0
    assert_eq(result[0], 0.0, "TS_ARGMIN pos=0")
    # pos=1: 窗口[5,3], min在pos=1, 距今0
    assert_eq(result[1], 0.0, "TS_ARGMIN pos=1")
    # pos=2: 窗口[5,3,4], min在pos=1, 距今1
    assert_eq(result[2], 1.0, "TS_ARGMIN pos=2")
    # pos=3: 窗口[3,4,1], min在pos=3, 距今0
    assert_eq(result[3], 0.0, "TS_ARGMIN pos=3")
    # pos=4: 窗口[4,1,2], min在pos=3, 距今1
    assert_eq(result[4], 1.0, "TS_ARGMIN pos=4")
    print("  [OK] 值验证通过")
except Exception as e:
    failed += 1
    traceback.print_exc()

# ==================== 汇总 ====================
print("=" * 60)
print(f"\n{'=' * 60}")
print(f"测试汇总: 通过 {passed}, 失败 {failed}")
print(f"{'=' * 60}")
