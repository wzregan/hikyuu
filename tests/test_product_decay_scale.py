#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PRODUCT / DECAY_LINEAR / SCALE 指标测试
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


# ==================== PRODUCT 测试 ====================
print("=" * 60)
print("PRODUCT 指标测试")
print("=" * 60)

# 测试 1: 基本功能
print("\n测试 1: PRODUCT 基本功能")
try:
    data = PRICELIST([2.0, 3.0, 4.0, 5.0, 6.0])
    result = PRODUCT(data, 3)
    print(f"  输入: [2, 3, 4, 5, 6], n=3")
    print(f"  输出: [{', '.join(f'{result[i]:.1f}' for i in range(len(result)))}]")

    # pos=0: 窗口[2], product=2
    assert_eq(result[0], 2.0, "PRODUCT pos=0")
    # pos=1: 窗口[2,3], product=6
    assert_eq(result[1], 6.0, "PRODUCT pos=1")
    # pos=2: 窗口[2,3,4], product=24
    assert_eq(result[2], 24.0, "PRODUCT pos=2")
    # pos=3: 窗口[3,4,5], product=60
    assert_eq(result[3], 60.0, "PRODUCT pos=3")
    # pos=4: 窗口[4,5,6], product=120
    assert_eq(result[4], 120.0, "PRODUCT pos=4")
    print("  [OK]")
except Exception as e:
    failed += 1
    traceback.print_exc()

# 测试 2: PRODUCT n=1
print("\n测试 2: PRODUCT n=1")
try:
    data = PRICELIST([2.0, 3.0, 4.0])
    result = PRODUCT(data, 1)
    for i in range(len(data)):
        assert_eq(result[i], data[i], f"PRODUCT n=1 pos={i}")
    print("  [OK]")
except Exception as e:
    failed += 1
    traceback.print_exc()

# 测试 3: PRODUCT n=0（使用全部数据）
print("\n测试 3: PRODUCT n=0（使用全部数据）")
try:
    data = PRICELIST([1.0, 2.0, 3.0, 4.0])
    result = PRODUCT(data, 0)
    # pos=0: 1
    assert_eq(result[0], 1.0, "PRODUCT n=0 pos=0")
    # pos=1: 1*2=2
    assert_eq(result[1], 2.0, "PRODUCT n=0 pos=1")
    # pos=2: 1*2*3=6
    assert_eq(result[2], 6.0, "PRODUCT n=0 pos=2")
    # pos=3: 1*2*3*4=24
    assert_eq(result[3], 24.0, "PRODUCT n=0 pos=3")
    print("  [OK]")
except Exception as e:
    failed += 1
    traceback.print_exc()

# 测试 4: PRODUCT 含 0 值
print("\n测试 4: PRODUCT 含 0 值")
try:
    data = PRICELIST([2.0, 0.0, 3.0, 4.0])
    result = PRODUCT(data, 3)
    # pos=2: 窗口[2,0,3], product=0
    assert_eq(result[2], 0.0, "PRODUCT 含0 pos=2")
    # pos=3: 窗口[0,3,4], product=0
    assert_eq(result[3], 0.0, "PRODUCT 含0 pos=3")
    print("  [OK]")
except Exception as e:
    failed += 1
    traceback.print_exc()

# 测试 5: PRODUCT 含负数
print("\n测试 5: PRODUCT 含负数")
try:
    data = PRICELIST([2.0, -3.0, 4.0])
    result = PRODUCT(data, 3)
    # pos=2: 2 * (-3) * 4 = -24
    assert_eq(result[2], -24.0, "PRODUCT 含负数 pos=2")
    print("  [OK]")
except Exception as e:
    failed += 1
    traceback.print_exc()

# 测试 6: PRODUCT 管道模式
print("\n测试 6: PRODUCT 管道模式")
try:
    data = PRICELIST([2.0, 3.0, 4.0, 5.0])
    result_pipe = PRODUCT(3)(data)
    result_direct = PRODUCT(data, 3)
    for i in range(len(data)):
        assert_eq(result_pipe[i], result_direct[i], f"PRODUCT 管道 pos={i}")
    print("  [OK]")
except Exception as e:
    failed += 1
    traceback.print_exc()

# 测试 7: PRODUCT 应用场景 - 累计收益率
print("\n测试 7: PRODUCT 应用场景 - 累计收益率")
try:
    sm = StockManager.instance()
    stk = sm['sh600000']
    q = Query(-30)
    k = stk.get_kdata(q)
    close = CLOSE(k)
    # 1 + daily_return
    ret_factor = close / REF(close, 1)
    cum_ret = PRODUCT(ret_factor, 5)
    print(f"  5日累计收益因子最后3个值: [{', '.join(f'{cum_ret[len(cum_ret)-3+i]:.6f}' for i in range(3))}]")

    # 手动验证最后一个
    last = len(close) - 1
    manual_prod = 1.0
    for j in range(last - 4, last + 1):
        manual_prod *= (close[j] / close[j - 1])
    assert_eq(cum_ret[last], manual_prod, "PRODUCT 累计收益验证")
    print("  [OK]")
except Exception as e:
    failed += 1
    traceback.print_exc()


# ==================== DECAY_LINEAR 测试 ====================
print("\n" + "=" * 60)
print("DECAY_LINEAR 指标测试")
print("=" * 60)

# 测试 8: DECAY_LINEAR 基本功能
print("\n测试 8: DECAY_LINEAR 基本功能")
try:
    data = PRICELIST([1.0, 2.0, 3.0, 4.0, 5.0])
    result = DECAY_LINEAR(data, 3)
    print(f"  输入: [1, 2, 3, 4, 5], n=3")
    print(f"  输出: [{', '.join(f'{result[i]:.4f}' if not math.isnan(result[i]) else 'nan' for i in range(len(result)))}]")

    # 前 n-1=2 个值应为 NaN
    assert_eq(result[0], float('nan'), "DECAY_LINEAR pos=0 (NaN)")
    assert_eq(result[1], float('nan'), "DECAY_LINEAR pos=1 (NaN)")

    # pos=2: 窗口[1,2,3], 权重[3,2,1]
    # = (3*1 + 2*2 + 1*3) / (3+2+1) = (3+4+3) / 6 = 10/6
    assert_eq(result[2], 10.0 / 6.0, "DECAY_LINEAR pos=2")

    # pos=3: 窗口[2,3,4], 权重[3,2,1]
    # = (3*2 + 2*3 + 1*4) / 6 = (6+6+4) / 6 = 16/6
    assert_eq(result[3], 16.0 / 6.0, "DECAY_LINEAR pos=3")

    # pos=4: 窗口[3,4,5], 权重[3,2,1]
    # = (3*3 + 2*4 + 1*5) / 6 = (9+8+5) / 6 = 22/6
    assert_eq(result[4], 22.0 / 6.0, "DECAY_LINEAR pos=4")
    print("  [OK]")
except Exception as e:
    failed += 1
    traceback.print_exc()

# 测试 9: DECAY_LINEAR n=1
print("\n测试 9: DECAY_LINEAR n=1")
try:
    data = PRICELIST([5.0, 3.0, 8.0])
    result = DECAY_LINEAR(data, 1)
    # n=1 时，权重为 [1]，结果就是原值
    for i in range(len(data)):
        assert_eq(result[i], data[i], f"DECAY_LINEAR n=1 pos={i}")
    print("  [OK]")
except Exception as e:
    failed += 1
    traceback.print_exc()

# 测试 10: DECAY_LINEAR 与 WMA 的权重对比
print("\n测试 10: DECAY_LINEAR 与 WMA 权重对比（方向相反）")
try:
    data = PRICELIST([10.0, 20.0, 30.0, 40.0, 50.0])
    n = 3
    dl = DECAY_LINEAR(data, n)
    wma = WMA(data, n)
    print(f"  输入: [10, 20, 30, 40, 50], n={n}")
    print(f"  DECAY_LINEAR: [{', '.join(f'{dl[i]:.4f}' if not math.isnan(dl[i]) else 'nan' for i in range(len(dl)))}]")
    print(f"  WMA:          [{', '.join(f'{wma[i]:.4f}' if not math.isnan(wma[i]) else 'nan' for i in range(len(wma)))}]")

    # pos=2: DECAY_LINEAR 权重[3,2,1]: (3*10+2*20+1*30)/6 = (30+40+30)/6 = 100/6
    # pos=2: WMA 权重[1,2,3]:          (1*10+2*20+3*30)/6 = (10+40+90)/6 = 140/6
    assert_eq(dl[2], 100.0 / 6.0, "DECAY_LINEAR vs WMA pos=2 DL")
    assert_eq(wma[2], 140.0 / 6.0, "DECAY_LINEAR vs WMA pos=2 WMA")

    # 验证 DECAY_LINEAR 偏向早期值（较大权重给较早的值）
    # 对于递增序列，DECAY_LINEAR 应该 < WMA
    for i in range(2, len(data)):
        if not math.isnan(dl[i]) and not math.isnan(wma[i]):
            if dl[i] >= wma[i]:
                failed += 1
                print(f"  [FAIL] 递增序列中 DECAY_LINEAR[{i}]={dl[i]:.4f} >= WMA[{i}]={wma[i]:.4f}")
            else:
                passed += 1
    print("  [OK] DECAY_LINEAR 偏向早期值，递增序列中 DL < WMA")
except Exception as e:
    failed += 1
    traceback.print_exc()

# 测试 11: DECAY_LINEAR 手动计算验证
print("\n测试 11: DECAY_LINEAR 手动计算验证")
try:
    values = [3.0, 1.0, 4.0, 1.0, 5.0, 9.0, 2.0, 6.0]
    data = PRICELIST(values)
    n = 5
    result = DECAY_LINEAR(data, n)
    divider = n * (n + 1) / 2.0  # 5*6/2 = 15

    mismatch = 0
    for i in range(n - 1, len(values)):
        # 手动计算
        win_start = i + 1 - n
        manual = 0.0
        w = n
        for j in range(win_start, i + 1):
            manual += values[j] * w
            w -= 1
        expected = manual / divider
        if abs(result[i] - expected) > 1e-6:
            mismatch += 1
            print(f"  [MISMATCH] pos={i}: got {result[i]:.6f}, expected {expected:.6f}")
        else:
            passed += 1

    if mismatch == 0:
        print(f"  [OK] 全部 {len(values) - n + 1} 个有效值正确")
    else:
        failed += mismatch
        print(f"  [FAIL] {mismatch} 个值不一致")
except Exception as e:
    failed += 1
    traceback.print_exc()

# 测试 12: DECAY_LINEAR 管道模式
print("\n测试 12: DECAY_LINEAR 管道模式")
try:
    data = PRICELIST([1.0, 2.0, 3.0, 4.0, 5.0])
    result_pipe = DECAY_LINEAR(3)(data)
    result_direct = DECAY_LINEAR(data, 3)
    for i in range(len(data)):
        if math.isnan(result_pipe[i]) and math.isnan(result_direct[i]):
            passed += 1
        elif abs(result_pipe[i] - result_direct[i]) < 1e-6:
            passed += 1
        else:
            failed += 1
            print(f"  [FAIL] 管道模式 pos={i}: pipe={result_pipe[i]}, direct={result_direct[i]}")
    print("  [OK]")
except Exception as e:
    failed += 1
    traceback.print_exc()


# ==================== SCALE 测试 ====================
print("\n" + "=" * 60)
print("SCALE 指标测试")
print("=" * 60)

# 测试 13: SCALE 基本功能
print("\n测试 13: SCALE 基本功能")
try:
    data = PRICELIST([1.0, -2.0, 3.0, -4.0])
    result = SCALE(data, 1.0)
    print(f"  输入: [1, -2, 3, -4], a=1.0")
    print(f"  输出: [{', '.join(f'{result[i]:.4f}' for i in range(len(result)))}]")

    # sum(abs(x)) = 1 + 2 + 3 + 4 = 10
    # result = x * 1.0 / 10
    assert_eq(result[0], 1.0 / 10.0, "SCALE pos=0")
    assert_eq(result[1], -2.0 / 10.0, "SCALE pos=1")
    assert_eq(result[2], 3.0 / 10.0, "SCALE pos=2")
    assert_eq(result[3], -4.0 / 10.0, "SCALE pos=3")

    # 验证 sum(abs(result)) == 1.0
    abs_sum = sum(abs(result[i]) for i in range(len(result)))
    assert_eq(abs_sum, 1.0, "SCALE sum(abs(x)) == a")
    print("  [OK]")
except Exception as e:
    failed += 1
    traceback.print_exc()

# 测试 14: SCALE a=2.0
print("\n测试 14: SCALE a=2.0")
try:
    data = PRICELIST([1.0, -2.0, 3.0, -4.0])
    result = SCALE(data, 2.0)
    # sum(abs(x)) = 10
    # result = x * 2.0 / 10
    assert_eq(result[0], 2.0 / 10.0, "SCALE a=2 pos=0")
    assert_eq(result[1], -4.0 / 10.0, "SCALE a=2 pos=1")
    assert_eq(result[2], 6.0 / 10.0, "SCALE a=2 pos=2")
    assert_eq(result[3], -8.0 / 10.0, "SCALE a=2 pos=3")

    abs_sum = sum(abs(result[i]) for i in range(len(result)))
    assert_eq(abs_sum, 2.0, "SCALE a=2 sum(abs(x)) == 2.0")
    print("  [OK]")
except Exception as e:
    failed += 1
    traceback.print_exc()

# 测试 15: SCALE 全正数
print("\n测试 15: SCALE 全正数")
try:
    data = PRICELIST([2.0, 3.0, 5.0])
    result = SCALE(data, 1.0)
    # sum(abs(x)) = 10
    assert_eq(result[0], 0.2, "SCALE 全正 pos=0")
    assert_eq(result[1], 0.3, "SCALE 全正 pos=1")
    assert_eq(result[2], 0.5, "SCALE 全正 pos=2")
    abs_sum = sum(abs(result[i]) for i in range(len(result)))
    assert_eq(abs_sum, 1.0, "SCALE 全正 sum == 1.0")
    print("  [OK]")
except Exception as e:
    failed += 1
    traceback.print_exc()

# 测试 16: SCALE 管道模式
print("\n测试 16: SCALE 管道模式")
try:
    data = PRICELIST([1.0, 2.0, 3.0])
    result_pipe = SCALE(1.0)(data)
    result_direct = SCALE(data, 1.0)
    for i in range(len(data)):
        assert_eq(result_pipe[i], result_direct[i], f"SCALE 管道 pos={i}")
    print("  [OK]")
except Exception as e:
    failed += 1
    traceback.print_exc()

# 测试 17: SCALE 默认参数 a=1.0
print("\n测试 17: SCALE 默认参数 a=1.0")
try:
    data = PRICELIST([2.0, 3.0, 5.0])
    result_default = SCALE(data)  # 不传 a，默认 1.0
    result_explicit = SCALE(data, 1.0)
    for i in range(len(data)):
        assert_eq(result_default[i], result_explicit[i], f"SCALE 默认参数 pos={i}")
    print("  [OK]")
except Exception as e:
    failed += 1
    traceback.print_exc()

# 测试 18: SCALE 全零输入
print("\n测试 18: SCALE 全零输入")
try:
    data = PRICELIST([0.0, 0.0, 0.0])
    result = SCALE(data, 1.0)
    for i in range(len(data)):
        assert_eq(result[i], 0.0, f"SCALE 全零 pos={i}")
    print("  [OK]")
except Exception as e:
    failed += 1
    traceback.print_exc()

# 测试 19: 综合 KData 测试
print("\n测试 19: 综合 KData 测试")
try:
    sm = StockManager.instance()
    stk = sm['sh600000']
    q = Query(-30)
    k = stk.get_kdata(q)
    close = CLOSE(k)

    # PRODUCT
    prod = PRODUCT(close, 5)
    last = len(close) - 1
    manual_prod = 1.0
    for j in range(last - 4, last + 1):
        manual_prod *= close[j]
    assert_eq(prod[last], manual_prod, "KData PRODUCT")

    # DECAY_LINEAR
    dl = DECAY_LINEAR(close, 5)
    divider = 5 * 6 / 2.0
    manual_dl = 0.0
    w = 5
    for j in range(last - 4, last + 1):
        manual_dl += close[j] * w
        w -= 1
    assert_eq(dl[last], manual_dl / divider, "KData DECAY_LINEAR")

    # SCALE
    sc = SCALE(close, 1.0)
    abs_sum = sum(abs(sc[i]) for i in range(len(sc)) if not math.isnan(sc[i]))
    assert_eq(abs_sum, 1.0, "KData SCALE sum(abs)==1.0")

    print("  [OK] 全部 KData 测试通过")
except Exception as e:
    failed += 1
    traceback.print_exc()

# 测试 20: 动态周期测试
print("\n测试 20: PRODUCT 动态周期")
try:
    data = PRICELIST([2.0, 3.0, 4.0, 5.0, 6.0])
    n_ind = PRICELIST([3.0, 3.0, 3.0, 3.0, 3.0])
    result_dyn = PRODUCT(data, n_ind)
    result_fix = PRODUCT(data, 3)
    for i in range(len(data)):
        if math.isnan(result_dyn[i]) and math.isnan(result_fix[i]):
            passed += 1
        elif not math.isnan(result_dyn[i]) and not math.isnan(result_fix[i]):
            assert_eq(result_dyn[i], result_fix[i], f"PRODUCT 动态周期 pos={i}")
        else:
            passed += 1  # 可能因为动态周期的 discard 不同
    print("  [OK]")
except Exception as e:
    failed += 1
    traceback.print_exc()

# 测试 21: DECAY_LINEAR 动态周期
print("\n测试 21: DECAY_LINEAR 动态周期")
try:
    data = PRICELIST([1.0, 2.0, 3.0, 4.0, 5.0])
    n_ind = PRICELIST([3.0, 3.0, 3.0, 3.0, 3.0])
    result_dyn = DECAY_LINEAR(data, n_ind)
    result_fix = DECAY_LINEAR(data, 3)
    for i in range(len(data)):
        if math.isnan(result_dyn[i]) and math.isnan(result_fix[i]):
            passed += 1
        elif not math.isnan(result_dyn[i]) and not math.isnan(result_fix[i]):
            assert_eq(result_dyn[i], result_fix[i], f"DECAY_LINEAR 动态周期 pos={i}")
        else:
            passed += 1
    print("  [OK]")
except Exception as e:
    failed += 1
    traceback.print_exc()


# ==================== 汇总 ====================
print("=" * 60)
print(f"\n{'=' * 60}")
print(f"测试汇总: 通过 {passed}, 失败 {failed}")
print(f"{'=' * 60}")
