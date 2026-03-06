#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
TS_RANK 时间序列排名指标 全面测试
TS_RANK(X, N) 计算当前值在过去N个周期窗口中的排名百分比
输出值范围 (0, 1], 值越大表示当前值在历史窗口中越大
"""

import math
import traceback
from hikyuu.interactive import *

passed = 0
failed = 0


def assert_eq(val, expected, msg="", tol=1e-6):
    global passed, failed
    if isinstance(expected, float) and math.isnan(expected):
        if isinstance(val, float) and math.isnan(val):
            passed += 1
            return
        else:
            failed += 1
            print(f"  [FAIL] {msg}: got {val}, expected NaN")
            return
    if abs(val - expected) < tol:
        passed += 1
    else:
        failed += 1
        print(f"  [FAIL] {msg}: got {val}, expected {expected}")


def compute_ts_rank_manual(values, n):
    """手动计算 TS_RANK 参考值"""
    result = [float('nan')] * len(values)
    for i in range(len(values)):
        if math.isnan(values[i]):
            continue
        # 确定窗口起始位置
        start = max(0, i + 1 - n) if n > 0 else 0
        # 收集窗口内的有效值
        count = 0
        rank = 0
        for j in range(start, i + 1):
            if not math.isnan(values[j]):
                count += 1
                if values[j] <= values[i]:
                    rank += 1
        result[i] = rank / count if count > 0 else 1.0
    return result


# ==================== 测试 1: 基本功能 ====================
print("=" * 60)
print("测试 1: 基本功能 - 递增序列")
try:
    # 递增序列 [1, 2, 3, 4, 5]，每个值都是窗口内最大值
    data = PRICELIST([1.0, 2.0, 3.0, 4.0, 5.0])
    result = TS_RANK(data, 3)
    print(f"  输入: [1, 2, 3, 4, 5], n=3")
    print(f"  输出: [{', '.join(f'{result[i]:.4f}' for i in range(len(result)))}]")

    # 第0个: 窗口[1], rank=1/1=1.0
    assert_eq(result[0], 1.0, "递增序列 pos=0")
    # 第1个: 窗口[1,2], rank=2/2=1.0
    assert_eq(result[1], 1.0, "递增序列 pos=1")
    # 第2个: 窗口[1,2,3], rank=3/3=1.0
    assert_eq(result[2], 1.0, "递增序列 pos=2")
    # 第3个: 窗口[2,3,4], rank=3/3=1.0
    assert_eq(result[3], 1.0, "递增序列 pos=3")
    # 第4个: 窗口[3,4,5], rank=3/3=1.0
    assert_eq(result[4], 1.0, "递增序列 pos=4")
    print("  [OK]")
except Exception as e:
    failed += 1
    traceback.print_exc()

# ==================== 测试 2: 递减序列 ====================
print("=" * 60)
print("测试 2: 递减序列")
try:
    data = PRICELIST([5.0, 4.0, 3.0, 2.0, 1.0])
    result = TS_RANK(data, 3)
    print(f"  输入: [5, 4, 3, 2, 1], n=3")
    print(f"  输出: [{', '.join(f'{result[i]:.4f}' for i in range(len(result)))}]")

    # 第0个: 窗口[5], rank=1/1=1.0
    assert_eq(result[0], 1.0, "递减序列 pos=0")
    # 第1个: 窗口[5,4], 4<=4的有1个, count=2, rank=1/2=0.5
    assert_eq(result[1], 0.5, "递减序列 pos=1")
    # 第2个: 窗口[5,4,3], 3<=3的有1个, count=3, rank=1/3
    assert_eq(result[2], 1.0 / 3.0, "递减序列 pos=2")
    # 第3个: 窗口[4,3,2], 2<=2的有1个, count=3, rank=1/3
    assert_eq(result[3], 1.0 / 3.0, "递减序列 pos=3")
    # 第4个: 窗口[3,2,1], 1<=1的有1个, count=3, rank=1/3
    assert_eq(result[4], 1.0 / 3.0, "递减序列 pos=4")
    print("  [OK]")
except Exception as e:
    failed += 1
    traceback.print_exc()

# ==================== 测试 3: 含重复值 ====================
print("=" * 60)
print("测试 3: 含重复值")
try:
    data = PRICELIST([3.0, 1.0, 3.0, 2.0, 3.0])
    result = TS_RANK(data, 3)
    print(f"  输入: [3, 1, 3, 2, 3], n=3")
    print(f"  输出: [{', '.join(f'{result[i]:.4f}' for i in range(len(result)))}]")

    # 第0个: 窗口[3], rank=1/1=1.0
    assert_eq(result[0], 1.0, "重复值 pos=0")
    # 第1个: 窗口[3,1], 1<=1的有1个, count=2, rank=1/2=0.5
    assert_eq(result[1], 0.5, "重复值 pos=1")
    # 第2个: 窗口[3,1,3], 值<=3的有3个(3,1,3), count=3, rank=3/3=1.0
    assert_eq(result[2], 1.0, "重复值 pos=2")
    # 第3个: 窗口[1,3,2], 值<=2的有2个(1,2), count=3, rank=2/3
    assert_eq(result[3], 2.0 / 3.0, "重复值 pos=3")
    # 第4个: 窗口[3,2,3], 值<=3的有3个(3,2,3), count=3, rank=3/3=1.0
    assert_eq(result[4], 1.0, "重复值 pos=4")
    print("  [OK]")
except Exception as e:
    failed += 1
    traceback.print_exc()

# ==================== 测试 4: n=1 ====================
print("=" * 60)
print("测试 4: n=1（每个值在自身窗口中排名始终为1.0）")
try:
    data = PRICELIST([5.0, 3.0, 8.0, 1.0, 6.0])
    result = TS_RANK(data, 1)
    print(f"  输入: [5, 3, 8, 1, 6], n=1")
    print(f"  输出: [{', '.join(f'{result[i]:.4f}' for i in range(len(result)))}]")

    for i in range(5):
        assert_eq(result[i], 1.0, f"n=1 pos={i}")
    print("  [OK]")
except Exception as e:
    failed += 1
    traceback.print_exc()

# ==================== 测试 5: n=0（使用全部历史数据） ====================
print("=" * 60)
print("测试 5: n=0（使用全部历史数据）")
try:
    data = PRICELIST([1.0, 3.0, 2.0, 5.0, 4.0])
    result = TS_RANK(data, 0)
    print(f"  输入: [1, 3, 2, 5, 4], n=0")
    print(f"  输出: [{', '.join(f'{result[i]:.4f}' for i in range(len(result)))}]")

    # 第0个: 窗口[1], rank=1/1=1.0
    assert_eq(result[0], 1.0, "n=0 pos=0")
    # 第1个: 窗口[1,3], 3<=3的有2个, count=2, rank=2/2=1.0
    assert_eq(result[1], 1.0, "n=0 pos=1")
    # 第2个: 窗口[1,3,2], 2<=2的有2个(1,2), count=3, rank=2/3
    assert_eq(result[2], 2.0 / 3.0, "n=0 pos=2")
    # 第3个: 窗口[1,3,2,5], 5<=5的有4个, count=4, rank=4/4=1.0
    assert_eq(result[3], 1.0, "n=0 pos=3")
    # 第4个: 窗口[1,3,2,5,4], 4<=4的有4个(1,3,2,4), count=5, rank=4/5=0.8
    assert_eq(result[4], 4.0 / 5.0, "n=0 pos=4")
    print("  [OK]")
except Exception as e:
    failed += 1
    traceback.print_exc()

# ==================== 测试 6: 与手动计算对比 ====================
print("=" * 60)
print("测试 6: 随机数据与手动计算对比")
try:
    import random
    random.seed(42)
    values = [random.uniform(0, 100) for _ in range(50)]
    data = PRICELIST(values)
    n = 10
    result = TS_RANK(data, n)
    expected = compute_ts_rank_manual(values, n)
    print(f"  数据长度: {len(values)}, n={n}")

    mismatch = 0
    for i in range(len(values)):
        if math.isnan(expected[i]):
            if not math.isnan(result[i]):
                mismatch += 1
        elif abs(result[i] - expected[i]) > 1e-6:
            mismatch += 1
            if mismatch <= 3:
                print(f"  [MISMATCH] pos={i}: got {result[i]:.6f}, expected {expected[i]:.6f}")

    if mismatch == 0:
        passed += 1
        print(f"  [OK] 全部 {len(values)} 个值一致")
    else:
        failed += 1
        print(f"  [FAIL] {mismatch} 个值不一致")
except Exception as e:
    failed += 1
    traceback.print_exc()

# ==================== 测试 7: 管道模式 TS_RANK(n)(ind) ====================
print("=" * 60)
print("测试 7: 管道模式调用 TS_RANK(n)(ind)")
try:
    data = PRICELIST([1.0, 2.0, 3.0, 4.0, 5.0])
    result_pipe = TS_RANK(3)(data)
    result_direct = TS_RANK(data, 3)
    print(f"  管道模式: [{', '.join(f'{result_pipe[i]:.4f}' for i in range(len(result_pipe)))}]")
    print(f"  直接调用: [{', '.join(f'{result_direct[i]:.4f}' for i in range(len(result_direct)))}]")

    for i in range(len(data)):
        assert_eq(result_pipe[i], result_direct[i], f"管道模式 pos={i}")
    print("  [OK]")
except Exception as e:
    failed += 1
    traceback.print_exc()

# ==================== 测试 8: 与 KData 结合使用 ====================
print("=" * 60)
print("测试 8: 与 KData 结合使用")
try:
    sm = StockManager.instance()
    stk = sm['sh600000']
    q = Query(-50)
    k = stk.get_kdata(q)
    print(f"  股票: {stk.market_code}, K线数量: {len(k)}")

    close = CLOSE(k)
    result = TS_RANK(close, 20)
    print(f"  TS_RANK(CLOSE, 20) 最后5个值: [{', '.join(f'{result[len(result)-5+i]:.4f}' for i in range(5))}]")

    # 验证最后一个值的正确性
    n = 20
    last_idx = len(close) - 1
    start_idx = last_idx + 1 - n
    count = 0
    rank = 0
    for j in range(start_idx, last_idx + 1):
        count += 1
        if close[j] <= close[last_idx]:
            rank += 1
    expected_last = rank / count
    assert_eq(result[last_idx], expected_last, "KData最后一个值手动验证")
    print(f"  手动验证: rank={rank}/{count} = {expected_last:.4f}, C++ 结果: {result[last_idx]:.4f}")
    print("  [OK]")
except Exception as e:
    failed += 1
    traceback.print_exc()

# ==================== 测试 9: 组合使用 TS_RANK + 其他指标 ====================
print("=" * 60)
print("测试 9: 组合使用 TS_RANK(MA(CLOSE, 5), 10)")
try:
    sm = StockManager.instance()
    stk = sm['sh600000']
    q = Query(-50)
    k = stk.get_kdata(q)

    ma5 = MA(CLOSE(k), 5)
    result = TS_RANK(ma5, 10)
    print(f"  TS_RANK(MA(CLOSE,5), 10) 最后5个值: [{', '.join(f'{result[len(result)-5+i]:.4f}' for i in range(5))}]")

    # 验证值在 (0, 1] 范围内
    valid_count = 0
    out_of_range = 0
    for i in range(len(result)):
        if not math.isnan(result[i]):
            valid_count += 1
            if result[i] <= 0 or result[i] > 1.0:
                out_of_range += 1

    if out_of_range == 0:
        passed += 1
        print(f"  [OK] 全部 {valid_count} 个有效值在 (0, 1] 范围内")
    else:
        failed += 1
        print(f"  [FAIL] {out_of_range} 个值超出范围")
except Exception as e:
    failed += 1
    traceback.print_exc()

# ==================== 测试 10: V 型反转场景 ====================
print("=" * 60)
print("测试 10: V 型反转场景")
try:
    # 先跌后涨: [10, 8, 6, 4, 2, 4, 6, 8, 10]
    data = PRICELIST([10.0, 8.0, 6.0, 4.0, 2.0, 4.0, 6.0, 8.0, 10.0])
    result = TS_RANK(data, 5)
    values = [10.0, 8.0, 6.0, 4.0, 2.0, 4.0, 6.0, 8.0, 10.0]
    expected = compute_ts_rank_manual(values, 5)
    print(f"  输入: {values}, n=5")
    print(f"  输出: [{', '.join(f'{result[i]:.4f}' for i in range(len(result)))}]")
    print(f"  预期: [{', '.join(f'{expected[i]:.4f}' for i in range(len(expected)))}]")

    for i in range(len(values)):
        assert_eq(result[i], expected[i], f"V型反转 pos={i}")
    print("  [OK]")
except Exception as e:
    failed += 1
    traceback.print_exc()

# ==================== 测试 11: 大数据性能 ====================
print("=" * 60)
print("测试 11: 性能测试")
try:
    import time
    import random
    random.seed(123)
    values = [random.uniform(0, 1000) for _ in range(10000)]
    data = PRICELIST(values)

    t0 = time.time()
    result = TS_RANK(data, 20)
    t1 = time.time()
    print(f"  10000 条数据, n=20: {(t1-t0)*1000:.1f} ms")

    t0 = time.time()
    result = TS_RANK(data, 100)
    t1 = time.time()
    print(f"  10000 条数据, n=100: {(t1-t0)*1000:.1f} ms")

    t0 = time.time()
    result = TS_RANK(data, 500)
    t1 = time.time()
    print(f"  10000 条数据, n=500: {(t1-t0)*1000:.1f} ms")

    passed += 1
    print("  [OK]")
except Exception as e:
    failed += 1
    traceback.print_exc()

# ==================== 测试 12: 动态周期支持 ====================
print("=" * 60)
print("测试 12: 动态周期支持 TS_RANK(data, Indicator)")
try:
    data = PRICELIST([1.0, 3.0, 2.0, 5.0, 4.0, 6.0, 3.0, 7.0])
    # 动态窗口: 使用固定值作为窗口大小
    n_ind = PRICELIST([3.0, 3.0, 3.0, 3.0, 3.0, 3.0, 3.0, 3.0])
    result_dyn = TS_RANK(data, n_ind)
    result_fix = TS_RANK(data, 3)
    print(f"  输入: [1, 3, 2, 5, 4, 6, 3, 7]")
    print(f"  动态n=[3,3,...]: [{', '.join(f'{result_dyn[i]:.4f}' for i in range(len(result_dyn)))}]")
    print(f"  固定n=3:        [{', '.join(f'{result_fix[i]:.4f}' for i in range(len(result_fix)))}]")

    # 当动态窗口为常数时，结果应该与固定窗口一致
    for i in range(len(data)):
        if not math.isnan(result_dyn[i]) and not math.isnan(result_fix[i]):
            assert_eq(result_dyn[i], result_fix[i], f"动态周期 pos={i}")
    print("  [OK]")
except Exception as e:
    failed += 1
    traceback.print_exc()

# ==================== 测试 13: 边界情况 - 空数据 ====================
print("=" * 60)
print("测试 13: 边界情况 - 空数据和单值")
try:
    # 空数据
    data_empty = PRICELIST([])
    result_empty = TS_RANK(data_empty, 5)
    assert_eq(len(result_empty), 0, "空数据长度")

    # 单个值
    data_single = PRICELIST([42.0])
    result_single = TS_RANK(data_single, 5)
    assert_eq(result_single[0], 1.0, "单值排名")

    print("  [OK]")
except Exception as e:
    failed += 1
    traceback.print_exc()

# ==================== 测试 14: Alpha#4 场景模拟 ====================
print("=" * 60)
print("测试 14: Alpha#4 场景模拟 - TS_RANK(LOW, 9)")
try:
    sm = StockManager.instance()
    stk = sm['sh600000']
    q = Query(-30)
    k = stk.get_kdata(q)

    low = LOW(k)
    result = TS_RANK(low, 9)
    print(f"  TS_RANK(LOW, 9) 最后5个值: [{', '.join(f'{result[len(result)-5+i]:.4f}' for i in range(5))}]")

    # 验证最后一个值
    last_idx = len(low) - 1
    start_idx = last_idx + 1 - 9
    count = 0
    rank = 0
    for j in range(start_idx, last_idx + 1):
        count += 1
        if low[j] <= low[last_idx]:
            rank += 1
    expected_last = rank / count
    assert_eq(result[last_idx], expected_last, "Alpha#4 LOW 排名验证")
    print(f"  手动验证: rank={rank}/{count} = {expected_last:.4f}")
    print("  [OK]")
except Exception as e:
    failed += 1
    traceback.print_exc()

# ==================== 测试 15: percent=False 基本功能 ====================
print("=" * 60)
print("测试 15: percent=False - 返回绝对排名")
try:
    # 递增序列 [1, 2, 3, 4, 5]，每个值都是窗口内最大值
    data = PRICELIST([1.0, 2.0, 3.0, 4.0, 5.0])
    result = TS_RANK(data, 3, False)
    print(f"  输入: [1, 2, 3, 4, 5], n=3, percent=False")
    print(f"  输出: [{', '.join(f'{result[i]:.1f}' for i in range(len(result)))}]")

    # 第0个: 窗口[1], rank=1（只有自己，<=1的有1个）
    assert_eq(result[0], 1.0, "abs rank 递增 pos=0")
    # 第1个: 窗口[1,2], <=2的有2个
    assert_eq(result[1], 2.0, "abs rank 递增 pos=1")
    # 第2个: 窗口[1,2,3], <=3的有3个
    assert_eq(result[2], 3.0, "abs rank 递增 pos=2")
    # 第3个: 窗口[2,3,4], <=4的有3个
    assert_eq(result[3], 3.0, "abs rank 递增 pos=3")
    # 第4个: 窗口[3,4,5], <=5的有3个
    assert_eq(result[4], 3.0, "abs rank 递增 pos=4")
    print("  [OK]")
except Exception as e:
    failed += 1
    traceback.print_exc()

# ==================== 测试 16: percent=False 递减序列 ====================
print("=" * 60)
print("测试 16: percent=False - 递减序列")
try:
    data = PRICELIST([5.0, 4.0, 3.0, 2.0, 1.0])
    result = TS_RANK(data, 3, False)
    print(f"  输入: [5, 4, 3, 2, 1], n=3, percent=False")
    print(f"  输出: [{', '.join(f'{result[i]:.1f}' for i in range(len(result)))}]")

    # 第0个: 窗口[5], <=5的有1个
    assert_eq(result[0], 1.0, "abs rank 递减 pos=0")
    # 第1个: 窗口[5,4], <=4的有1个
    assert_eq(result[1], 1.0, "abs rank 递减 pos=1")
    # 第2个: 窗口[5,4,3], <=3的有1个
    assert_eq(result[2], 1.0, "abs rank 递减 pos=2")
    # 第3个: 窗口[4,3,2], <=2的有1个
    assert_eq(result[3], 1.0, "abs rank 递减 pos=3")
    # 第4个: 窗口[3,2,1], <=1的有1个
    assert_eq(result[4], 1.0, "abs rank 递减 pos=4")
    print("  [OK]")
except Exception as e:
    failed += 1
    traceback.print_exc()

# ==================== 测试 17: percent=True vs percent=False 关系验证 ====================
print("=" * 60)
print("测试 17: percent=True 与 percent=False 的关系验证")
try:
    data = PRICELIST([3.0, 1.0, 4.0, 1.0, 5.0, 9.0, 2.0, 6.0])
    n = 4
    result_pct = TS_RANK(data, n, True)
    result_abs = TS_RANK(data, n, False)
    print(f"  输入: [3, 1, 4, 1, 5, 9, 2, 6], n={n}")
    print(f"  百分比: [{', '.join(f'{result_pct[i]:.4f}' for i in range(len(result_pct)))}]")
    print(f"  绝对值: [{', '.join(f'{result_abs[i]:.1f}' for i in range(len(result_abs)))}]")

    # 对于窗口已填满的部分，percent = abs_rank / n
    all_ok = True
    for i in range(len(data)):
        if not math.isnan(result_pct[i]) and not math.isnan(result_abs[i]):
            # 窗口内有效值数量
            start = max(0, i + 1 - n)
            count = sum(1 for j in range(start, i + 1) if not math.isnan(data[j]))
            expected_pct = result_abs[i] / count
            if abs(result_pct[i] - expected_pct) > 1e-6:
                all_ok = False
                print(f"  [MISMATCH] pos={i}: pct={result_pct[i]:.6f}, abs={result_abs[i]:.1f}, "
                      f"count={count}, expected_pct={expected_pct:.6f}")

    if all_ok:
        passed += 1
        print(f"  [OK] percent = abs_rank / count 关系验证通过")
    else:
        failed += 1
        print(f"  [FAIL] 关系验证失败")
except Exception as e:
    failed += 1
    traceback.print_exc()

# ==================== 测试 18: percent=False 与 KData 结合 ====================
print("=" * 60)
print("测试 18: percent=False 与 KData 结合使用")
try:
    sm = StockManager.instance()
    stk = sm['sh600000']
    q = Query(-30)
    k = stk.get_kdata(q)

    close = CLOSE(k)
    result_pct = TS_RANK(close, 10, True)
    result_abs = TS_RANK(close, 10, False)
    print(f"  TS_RANK(CLOSE, 10, True)  最后5个: [{', '.join(f'{result_pct[len(result_pct)-5+i]:.4f}' for i in range(5))}]")
    print(f"  TS_RANK(CLOSE, 10, False) 最后5个: [{', '.join(f'{result_abs[len(result_abs)-5+i]:.1f}' for i in range(5))}]")

    # 验证绝对排名值域 [1, 10]
    valid_count = 0
    out_of_range = 0
    for i in range(len(result_abs)):
        if not math.isnan(result_abs[i]):
            valid_count += 1
            if result_abs[i] < 1.0 or result_abs[i] > 10.0:
                out_of_range += 1

    if out_of_range == 0:
        passed += 1
        print(f"  [OK] 全部 {valid_count} 个有效值在 [1, 10] 范围内")
    else:
        failed += 1
        print(f"  [FAIL] {out_of_range} 个值超出范围")
except Exception as e:
    failed += 1
    traceback.print_exc()

# ==================== 测试 19: percent=False 管道模式 ====================
print("=" * 60)
print("测试 19: percent=False 管道模式")
try:
    data = PRICELIST([1.0, 2.0, 3.0, 4.0, 5.0])
    result_pipe = TS_RANK(3, False)(data)
    result_direct = TS_RANK(data, 3, False)
    print(f"  管道模式: [{', '.join(f'{result_pipe[i]:.1f}' for i in range(len(result_pipe)))}]")
    print(f"  直接调用: [{', '.join(f'{result_direct[i]:.1f}' for i in range(len(result_direct)))}]")

    for i in range(len(data)):
        assert_eq(result_pipe[i], result_direct[i], f"percent=False 管道模式 pos={i}")
    print("  [OK]")
except Exception as e:
    failed += 1
    traceback.print_exc()

# ==================== 汇总 ====================
print("=" * 60)
print(f"\n{'=' * 60}")
print(f"测试汇总: 通过 {passed}, 失败 {failed}")
print(f"{'=' * 60}")
