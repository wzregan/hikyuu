"""
测试 ExpWeightedReturnImp 指数加权收益率因子（简版）
"""

from hikyuu import *
import numpy as np
import time
import sys


class ExpWeightedReturnImp2(IndicatorImp):
    """直接在本文件中定义，避免 exec 作用域问题"""
    
    def __init__(self, n=60):
        super(ExpWeightedReturnImp2, self).__init__("EXP_WGT_RET")
        self._n = n
        self.set_param("n", n)
    
    def _clone(self):
        return ExpWeightedReturnImp2(self._n)
    
    def _calculate(self, ind):
        k = ind.get_context()
        if k.empty():
            return
        
        total = len(k)
        n = self._n
        
        self._ready_buffer(total, 1)
        self.set_discard(n)
        
        np_data = k.to_np()
        close = np_data['close'].astype(np.float64)
        vol = np_data['volume'].astype(np.float64)
        
        # 获取换手率
        try:
            hsl_np = HSL(k).to_np()
            turnover = hsl_np['value0'].astype(np.float64)
        except Exception:
            mean_vol = np.mean(vol[vol > 0]) if np.any(vol > 0) else 1.0
            turnover = vol / (mean_vol + 1e-10)
        
        turnover = np.nan_to_num(turnover, nan=0.0)
        
        # 日收益率
        day_return = np.zeros(total, dtype=np.float64)
        day_return[1:] = (close[1:] - close[:-1]) / (close[:-1] + 1e-10)
        
        tau = n / 4.0
        
        for i in range(n, total):
            start_idx = i - n + 1
            window_vol = vol[start_idx:i + 1]
            window_turnover = turnover[start_idx:i + 1]
            window_ret = day_return[start_idx:i + 1]
            
            valid_mask = (window_vol > 0) & (window_turnover > 0)
            if not np.any(valid_mask):
                continue
            
            valid_turnover = window_turnover[valid_mask]
            valid_ret = window_ret[valid_mask]
            valid_indices = np.where(valid_mask)[0]
            x_i = (n - 1 - valid_indices).astype(np.float64)
            weights = valid_turnover * np.exp(-x_i / tau)
            weight_sum = np.sum(weights)
            if weight_sum > 1e-15:
                weighted_ret = np.sum(weights * valid_ret) / weight_sum
                self._set(weighted_ret, i)


def create_factor(n=60):
    """创建因子：返回 Indicator 包装，使用时传入 CLOSE(k) 以获取上下文"""
    imp = ExpWeightedReturnImp2(n)
    return Indicator(imp)


def test_basic():
    """测试1：基本创建"""
    print("=" * 60)
    print("测试1：基本创建和参数检查")
    print("=" * 60)
    
    imp = ExpWeightedReturnImp2(60)
    print(f"  指标名称: {imp.name}")
    print(f"  参数 n: {imp.get_param('n')}")
    
    imp2 = imp._clone()
    print(f"  克隆后名称: {imp2.name}")
    print(f"  克隆后参数 n: {imp2.get_param('n')}")
    
    factor = create_factor(20)
    print(f"  因子类型: {type(factor)}")
    print("  ✅ 测试通过\n")


def test_calculation(stk_code="sz000001", n=20):
    """测试2：对真实股票数据计算"""
    print("=" * 60)
    print(f"测试2：对 {stk_code} 计算 {n} 日指数加权收益率")
    print("=" * 60)
    
    stk = sm[stk_code]
    if stk.is_null():
        print(f"  ⚠️ 股票 {stk_code} 不存在，跳过")
        return
    
    k = stk.get_kdata(Query(-200))
    print(f"  K线数据量: {len(k)}")
    print(f"  日期范围: {k[0].datetime} ~ {k[-1].datetime}")
    
    factor = create_factor(n)
    
    t0 = time.time()
    result = factor(CLOSE(k))
    elapsed = time.time() - t0
    
    print(f"  计算耗时: {elapsed:.4f}s")
    print(f"  结果长度: {len(result)}")
    print(f"  discard: {result.discard}")
    
    valid_count = sum(1 for i in range(result.discard, len(result)) if not np.isnan(result[i]))
    nan_count = sum(1 for i in range(result.discard, len(result)) if np.isnan(result[i]))
    print(f"  有效值: {valid_count}, NaN: {nan_count}")
    
    print(f"\n  最后10个值:")
    for i in range(max(0, len(result) - 10), len(result)):
        val = result[i]
        dt = k[i].datetime
        val_str = f"{val:.8f}" if not np.isnan(val) else "NaN"
        print(f"    {dt}: {val_str}")
    
    assert valid_count > 0, "应该有有效计算结果"
    print("  ✅ 测试通过\n")


def test_manual_verify(stk_code="sz000001", n=20):
    """测试3：与手动计算对比"""
    print("=" * 60)
    print(f"测试3：手动验证 {stk_code} N={n}")
    print("=" * 60)
    
    stk = sm[stk_code]
    if stk.is_null():
        print(f"  ⚠️ 股票不存在，跳过")
        return
    
    k = stk.get_kdata(Query(-100))
    total = len(k)
    
    factor = create_factor(n)
    result = factor(CLOSE(k))
    
    np_data = k.to_np()
    close = np_data['close'].astype(np.float64)
    vol = np_data['volume'].astype(np.float64)
    
    try:
        hsl_np = HSL(k).to_np()
        turnover = hsl_np['value0'].astype(np.float64)
    except Exception:
        mean_vol = np.mean(vol[vol > 0]) if np.any(vol > 0) else 1.0
        turnover = vol / (mean_vol + 1e-10)
    
    turnover = np.nan_to_num(turnover, nan=0.0)
    
    day_return = np.zeros(total, dtype=np.float64)
    day_return[1:] = (close[1:] - close[:-1]) / (close[:-1] + 1e-10)
    tau = n / 4.0
    
    print(f"\n  {'日期':<22} {'因子值':<16} {'手动值':<16} {'差异':<12} 状态")
    print(f"  {'-'*72}")
    
    mismatch = 0
    for idx in range(max(n, total - 5), total):
        start_idx = idx - n + 1
        w_vol = vol[start_idx:idx + 1]
        w_turn = turnover[start_idx:idx + 1]
        w_ret = day_return[start_idx:idx + 1]
        
        valid = (w_vol > 0) & (w_turn > 0)
        if not np.any(valid):
            manual = np.nan
        else:
            vt = w_turn[valid]
            vr = w_ret[valid]
            vi = np.where(valid)[0]
            xi = (n - 1 - vi).astype(np.float64)
            w = vt * np.exp(-xi / tau)
            ws = np.sum(w)
            manual = np.sum(w * vr) / ws if ws > 1e-15 else np.nan
        
        fv = result[idx]
        
        if np.isnan(manual) and np.isnan(fv):
            status = "✅"
            diff = 0.0
        elif np.isnan(manual) or np.isnan(fv):
            status = "❌"
            diff = float('inf')
            mismatch += 1
        else:
            diff = abs(fv - manual)
            status = "✅" if diff < 1e-10 else ("⚠️" if diff < 1e-6 else "❌")
            if diff >= 1e-6:
                mismatch += 1
        
        dt = k[idx].datetime
        f_s = f"{fv:.10f}" if not np.isnan(fv) else "NaN"
        m_s = f"{manual:.10f}" if not np.isnan(manual) else "NaN"
        d_s = f"{diff:.2e}" if not np.isinf(diff) else "inf"
        print(f"  {str(dt):<22} {f_s:<16} {m_s:<16} {d_s:<12} {status}")
    
    if mismatch == 0:
        print("\n  ✅ 手动验证全部通过\n")
    else:
        print(f"\n  ❌ 存在 {mismatch} 个不匹配\n")


def test_periods():
    """测试4：不同周期"""
    print("=" * 60)
    print("测试4：不同周期参数")
    print("=" * 60)
    
    stk = sm["sz000001"]
    if stk.is_null():
        return
    
    k = stk.get_kdata(Query(-300))
    
    for n in [5, 10, 20, 60, 120]:
        if n >= len(k):
            continue
        factor = create_factor(n)
        result = factor(CLOSE(k))
        valid = sum(1 for i in range(result.discard, len(result)) if not np.isnan(result[i]))
        last = result[len(result) - 1]
        ls = f"{last:.6f}" if not np.isnan(last) else "NaN"
        print(f"  N={n:<4}: discard={result.discard:<4}, 有效值={valid:<4}, 最新={ls}")
    
    print("  ✅ 测试通过\n")


def test_perf(n=60, repeat=3):
    """测试5：性能"""
    print("=" * 60)
    print(f"测试5：性能测试 N={n}")
    print("=" * 60)
    
    stk = sm["sz000001"]
    if stk.is_null():
        return
    
    k = stk.get_kdata(Query(-1000))
    print(f"  数据量: {len(k)} 条")
    
    factor = create_factor(n)
    close_k = CLOSE(k)
    times = []
    for _ in range(repeat):
        t0 = time.time()
        result = factor(close_k)
        times.append(time.time() - t0)
    
    print(f"  平均耗时: {np.mean(times):.4f}s")
    print(f"  最快: {min(times):.4f}s, 最慢: {max(times):.4f}s")
    print("  ✅ 测试通过\n")


if __name__ == "__main__":
    print("\n" + "=" * 60)
    print("ExpWeightedReturnImp 因子完整测试")
    print("=" * 60 + "\n")
    
    try:
        load_hikyuu(ktype_list=["day"])
    except Exception as e:
        print(f"初始化失败: {e}")
        sys.exit(1)
    
    test_basic()
    test_calculation()
    test_manual_verify()
    test_periods()
    test_perf()
    
    print("=" * 60)
    print("所有测试完成！")
    print("=" * 60)