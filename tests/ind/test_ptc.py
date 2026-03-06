"""
PTC（量价相关性因子）测试脚本
===============================

测试 PTC(IndicatorImp) 的各项功能：
1. 基本创建和参数检查
2. 真实数据计算
3. 手动验证（与 scipy.stats.pearsonr 对比）
4. 不同周期参数测试
5. 性能测试
"""

from hikyuu import *
import numpy as np
from scipy import stats
import time
import sys

# 从 multifactor_template 导入 PTC
sys.path.insert(0, '/Users/regan/quant/hikyuu')
from multifactor_template import PTC


def create_ptc_factor(n=60):
    """创建 PTC 因子：返回 Indicator 包装，使用时传入 CLOSE(k) 以获取上下文"""
    imp = PTC(n)
    return Indicator(imp)


def test_1_basic_creation():
    """测试1：基本创建和参数检查"""
    print("【测试1】基本创建和参数检查")
    
    # 测试默认参数
    imp = PTC()
    assert imp.name == "PTC_60", f"默认名称错误: {imp.name}"
    assert imp.get_param("n") == 60, f"默认参数错误: {imp.get_param('n')}"
    print(f"  默认参数: n={imp.get_param('n')}, name={imp.name}")
    
    # 测试自定义参数
    imp2 = PTC(20)
    assert imp2.name == "PTC_20", f"自定义名称错误: {imp2.name}"
    assert imp2.get_param("n") == 20, f"自定义参数错误: {imp2.get_param('n')}"
    print(f"  自定义参数: n={imp2.get_param('n')}, name={imp2.name}")
    
    # 测试 clone
    cloned = imp2._clone()
    assert cloned.get_param("n") == 20, f"clone 参数错误: {cloned.get_param('n')}"
    assert cloned.name == "PTC_20", f"clone 名称错误: {cloned.name}"
    print(f"  clone 正常: n={cloned.get_param('n')}, name={cloned.name}")
    
    # 测试 Indicator 包装
    factor = create_ptc_factor(30)
    assert factor is not None
    print(f"  Indicator 包装: type={type(factor)}")
    
    print("  ✅ 测试通过\n")


def test_2_real_data():
    """测试2：真实数据计算"""
    print("【测试2】真实数据计算")
    
    stk = sm["sz000001"]
    k = stk.get_kdata(Query(-200))
    print(f"  股票: {stk.name}, 数据量: {len(k)}")
    
    n = 60
    factor = create_ptc_factor(n)
    
    t0 = time.time()
    result = factor(CLOSE(k))
    elapsed = time.time() - t0
    
    total = len(result)
    print(f"  结果长度: {total}")
    print(f"  discard: {result.discard}")
    print(f"  计算耗时: {elapsed:.4f}s")
    
    # 检查 discard 设置
    assert result.discard == n, f"discard 应为 {n}, 实际为 {result.discard}"
    
    # 检查有效值数量
    valid_count = 0
    for i in range(n, total):
        if not np.isnan(result[i]):
            valid_count += 1
    print(f"  有效值数量: {valid_count} / {total - n}")
    
    # 检查值的范围（相关系数应在 [-1, 1]）
    all_in_range = True
    for i in range(n, total):
        v = result[i]
        if not np.isnan(v) and (v < -1.001 or v > 1.001):
            all_in_range = False
            print(f"  ⚠️ 异常值: result[{i}] = {v}")
            break
    assert all_in_range, "存在超出 [-1, 1] 范围的值"
    
    # 打印部分结果
    print(f"  前5个有效值:")
    count = 0
    for i in range(n, total):
        if not np.isnan(result[i]):
            print(f"    [{i}] = {result[i]:.6f}")
            count += 1
            if count >= 5:
                break
    
    print("  ✅ 测试通过\n")


def test_3_manual_verify():
    """测试3：手动验证 — 与 scipy.stats.pearsonr 直接计算结果对比"""
    print("【测试3】手动验证（与 scipy 结果对比）")
    
    stk = sm["sz000001"]
    k = stk.get_kdata(Query(-200))
    n = 60
    
    # 用 PTC 指标计算
    factor = create_ptc_factor(n)
    result = factor(CLOSE(k))
    
    # 手动计算
    np_data = k.to_np()
    close = np_data['close'].astype(np.float64)
    vol = np_data['volume'].astype(np.float64)
    total = len(k)
    
    price_change = (close[1:] - close[:-1]) / (close[:-1] + 1e-10)
    vol_change = (vol[1:] - vol[:-1]) / (vol[:-1] + 1e-10)
    
    # 选取 5 个时间点进行验证
    test_points = [n, n + 10, n + 30, n + 50, total - 1]
    
    max_diff = 0.0
    all_pass = True
    for i in test_points:
        if i >= total:
            continue
        
        # 手动计算
        window_start = i - n
        window_end = i
        pc_window = price_change[window_start:window_end]
        vc_window = vol_change[window_start:window_end]
        
        # 过滤 nan 和 inf
        mask = ~(np.isnan(pc_window) | np.isnan(vc_window) | 
                 np.isinf(pc_window) | np.isinf(vc_window))
        pc_valid = pc_window[mask]
        vc_valid = vc_window[mask]
        
        if len(pc_valid) < 2:
            manual_val = float('nan')
        else:
            manual_val, _ = stats.pearsonr(pc_valid, vc_valid)
        
        indicator_val = result[i]
        
        if np.isnan(manual_val) and np.isnan(indicator_val):
            diff = 0.0
        elif np.isnan(manual_val) or np.isnan(indicator_val):
            diff = float('inf')
            all_pass = False
        else:
            diff = abs(indicator_val - manual_val)
            max_diff = max(max_diff, diff)
            if diff > 1e-10:
                all_pass = False
        
        print(f"  [{i}] 指标={indicator_val:.8f}, 手动={manual_val:.8f}, 差异={diff:.2e}")
    
    print(f"  最大差异: {max_diff:.2e}")
    assert all_pass, "手动验证未通过"
    print("  ✅ 测试通过\n")


def test_4_different_periods():
    """测试4：不同周期参数测试"""
    print("【测试4】不同周期参数测试")
    
    stk = sm["sz000001"]
    k = stk.get_kdata(Query(-300))
    total = len(k)
    print(f"  数据量: {total}")
    
    for n in [5, 10, 20, 60, 120]:
        if n >= total:
            print(f"  N={n}: 数据不足，跳过")
            continue
        
        factor = create_ptc_factor(n)
        result = factor(CLOSE(k))
        
        # 统计有效值
        valid_count = 0
        val_sum = 0.0
        for i in range(n, total):
            v = result[i]
            if not np.isnan(v):
                valid_count += 1
                val_sum += v
        
        mean_val = val_sum / valid_count if valid_count > 0 else float('nan')
        print(f"  N={n:3d}: 有效值={valid_count}/{total-n}, 均值={mean_val:+.6f}")
        
        assert result.discard == n, f"N={n}: discard 应为 {n}, 实际为 {result.discard}"
    
    print("  ✅ 测试通过\n")


def test_5_performance():
    """测试5：性能测试"""
    print("【测试5】性能测试")
    
    stk = sm["sz000001"]
    k = stk.get_kdata(Query(-1000))
    total = len(k)
    n = 60
    repeat = 5
    print(f"  数据量: {total}, N={n}, 重复: {repeat}次")
    
    factor = create_ptc_factor(n)
    close_k = CLOSE(k)
    times = []
    for _ in range(repeat):
        t0 = time.time()
        result = factor(close_k)
        elapsed = time.time() - t0
        times.append(elapsed)
    
    avg_time = np.mean(times)
    min_time = np.min(times)
    max_time = np.max(times)
    print(f"  平均耗时: {avg_time:.4f}s")
    print(f"  最小耗时: {min_time:.4f}s")
    print(f"  最大耗时: {max_time:.4f}s")
    print("  ✅ 测试通过\n")


def test_6_edge_cases():
    """测试6：边界情况测试"""
    print("【测试6】边界情况测试")
    
    # 测试 n 等于数据长度的情况
    stk = sm["sz000001"]
    k = stk.get_kdata(Query(-100))
    total = len(k)
    
    # n = total，此时没有有效值（全部被 discard）
    factor = create_ptc_factor(total)
    result = factor(CLOSE(k))
    print(f"  N=数据长度({total}): discard={result.discard}")
    
    # n > total
    factor2 = create_ptc_factor(total + 10)
    result2 = factor2(CLOSE(k))
    print(f"  N>数据长度({total+10}): discard={result2.discard}")
    
    # 非常小的 n
    factor3 = create_ptc_factor(3)
    result3 = factor3(CLOSE(k))
    valid_count = 0
    for i in range(3, total):
        if not np.isnan(result3[i]):
            valid_count += 1
    print(f"  N=3: 有效值={valid_count}/{total-3}")
    
    print("  ✅ 测试通过\n")


if __name__ == "__main__":
    print("=" * 60)
    print("PTC（量价相关性因子）测试")
    print("=" * 60)
    
    # 初始化 hikyuu
    print("\n正在初始化 hikyuu...")
    load_hikyuu(ktype_list=["day"])
    print("初始化完成\n")
    
    try:
        test_1_basic_creation()
        test_2_real_data()
        test_3_manual_verify()
        test_4_different_periods()
        test_5_performance()
        test_6_edge_cases()
        
        print("=" * 60)
        print("🎉 所有测试全部通过！")
        print("=" * 60)
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
