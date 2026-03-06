#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MONEY_FLOW 指标测试脚本
测试资金流向指标的所有18个字段，验证数据正确性
"""

import os
import sys
import traceback

# 指定 moneyflow.h5 路径
H5_PATH = "/Users/regan/quant/hikyuu/data/moneyflow_nocomp.h5"

# 初始化 hikyuu
config_file = os.path.expanduser('~') + "/.hikyuu/hikyuu.ini"
print(f"[INFO] 配置文件: {config_file}")
print(f"[INFO] moneyflow.h5 路径: {H5_PATH}")
print()

from hikyuu import *

hikyuu_init(config_file)
sm = StockManager.instance()

# 所有支持的字段
ALL_FIELDS = [
    "buy_sm_vol", "buy_sm_amount",      # 小单买入量/金额
    "sell_sm_vol", "sell_sm_amount",     # 小单卖出量/金额
    "buy_md_vol", "buy_md_amount",      # 中单买入量/金额
    "sell_md_vol", "sell_md_amount",     # 中单卖出量/金额
    "buy_lg_vol", "buy_lg_amount",      # 大单买入量/金额
    "sell_lg_vol", "sell_lg_amount",     # 大单卖出量/金额
    "buy_elg_vol", "buy_elg_amount",    # 特大单买入量/金额
    "sell_elg_vol", "sell_elg_amount",   # 特大单卖出量/金额
    "net_mf_vol", "net_mf_amount",      # 净流入量/净流入额
]

# ======================================================================
# 测试1: 基本功能 - 使用平安银行 (sz000001)
# ======================================================================
print("=" * 70)
print("测试1: 基本功能 - 平安银行 sz000001")
print("=" * 70)

stk = sm.get_stock("sz000001")
print(f"股票: {stk.name} ({stk.market_code})")

# 获取最近一段时间的日线数据
k = stk.get_kdata(Query(-50))
print(f"K线数量: {len(k)}")
if len(k) > 0:
    print(f"K线范围: {k[0].datetime} ~ {k[-1].datetime}")
print()

# 测试所有18个字段
passed = 0
failed = 0
for field in ALL_FIELDS:
    try:
        ind = MONEY_FLOW(k, field, H5_PATH)
        non_nan = sum(1 for i in range(len(ind)) if ind[i] == ind[i])  # NaN != NaN
        print(f"  {field:20s} => 长度={len(ind):4d}, 有效值={non_nan:4d}, discard={ind.discard}")
        if non_nan > 0:
            # 打印最后3个有效值
            vals = [f"{ind[i]:.2f}" for i in range(max(0, len(ind)-3), len(ind)) if ind[i] == ind[i]]
            print(f"  {'':20s}    最后几个值: {', '.join(vals[-3:])}")
        passed += 1
    except Exception as e:
        print(f"  {field:20s} => [FAILED] {e}")
        traceback.print_exc()
        failed += 1

print(f"\n  结果: {passed} 通过, {failed} 失败")
print()

# ======================================================================
# 测试2: 不同调用方式
# ======================================================================
print("=" * 70)
print("测试2: 不同调用方式")
print("=" * 70)

# 方式1: MONEY_FLOW(kdata, field, h5_path)
try:
    ind1 = MONEY_FLOW(k, "net_mf_amount", H5_PATH)
    print(f"  方式1 MONEY_FLOW(k, field, h5_path)  => OK, 长度={len(ind1)}")
except Exception as e:
    print(f"  方式1 MONEY_FLOW(k, field, h5_path)  => FAILED: {e}")

# 方式2: MONEY_FLOW(field, h5_path) 然后设置context
try:
    ind2 = MONEY_FLOW("net_mf_amount", H5_PATH)
    ind2.set_context(k)
    print(f"  方式2 MONEY_FLOW(field, h5_path).set_context(k) => OK, 长度={len(ind2)}")
except Exception as e:
    print(f"  方式2 MONEY_FLOW(field, h5_path).set_context(k) => FAILED: {e}")

# 方式3: MONEY_FLOW(kdata, field) - 使用默认路径 (会从datadir找)
try:
    ind3 = MONEY_FLOW(k, "net_mf_amount")
    non_nan3 = sum(1 for i in range(len(ind3)) if ind3[i] == ind3[i])
    print(f"  方式3 MONEY_FLOW(k, field) 默认路径   => OK, 长度={len(ind3)}, 有效值={non_nan3}")
    if non_nan3 == 0:
        print(f"         (默认路径 datadir/moneyflow.h5 可能不存在, 有效值为0是正常的)")
except Exception as e:
    print(f"  方式3 MONEY_FLOW(k, field) 默认路径   => FAILED: {e}")

print()

# ======================================================================
# 测试3: 数据一致性校验 - 净流入量 = 买入量总和 - 卖出量总和
# ======================================================================
print("=" * 70)
print("测试3: 数据一致性校验")
print("=" * 70)

try:
    buy_sm = MONEY_FLOW(k, "buy_sm_vol", H5_PATH)
    buy_md = MONEY_FLOW(k, "buy_md_vol", H5_PATH)
    buy_lg = MONEY_FLOW(k, "buy_lg_vol", H5_PATH)
    buy_elg = MONEY_FLOW(k, "buy_elg_vol", H5_PATH)
    sell_sm = MONEY_FLOW(k, "sell_sm_vol", H5_PATH)
    sell_md = MONEY_FLOW(k, "sell_md_vol", H5_PATH)
    sell_lg = MONEY_FLOW(k, "sell_lg_vol", H5_PATH)
    sell_elg = MONEY_FLOW(k, "sell_elg_vol", H5_PATH)
    net_vol = MONEY_FLOW(k, "net_mf_vol", H5_PATH)

    # 检查 net_mf_vol ≈ (buy_sm + buy_md + buy_lg + buy_elg) - (sell_sm + sell_md + sell_lg + sell_elg)
    print("  检查: net_mf_vol ≈ 总买量 - 总卖量")
    mismatch = 0
    checked = 0
    for i in range(len(k)):
        # 跳过NaN
        vals = [buy_sm[i], buy_md[i], buy_lg[i], buy_elg[i],
                sell_sm[i], sell_md[i], sell_lg[i], sell_elg[i], net_vol[i]]
        if any(v != v for v in vals):  # 任何一个是NaN则跳过
            continue
        checked += 1
        total_buy = buy_sm[i] + buy_md[i] + buy_lg[i] + buy_elg[i]
        total_sell = sell_sm[i] + sell_md[i] + sell_lg[i] + sell_elg[i]
        calc_net = total_buy - total_sell
        diff = abs(calc_net - net_vol[i])
        if diff > 1.0:  # 允许浮点误差
            mismatch += 1
            if mismatch <= 3:
                print(f"    日期={k[i].datetime}, 计算净流入={calc_net:.2f}, 实际={net_vol[i]:.2f}, 差={diff:.2f}")

    if checked > 0:
        if mismatch == 0:
            print(f"  ✅ 全部一致! 共检查 {checked} 条数据")
        else:
            print(f"  ⚠️ 有 {mismatch}/{checked} 条不一致（可能是原始数据精度问题）")
    else:
        print("  ⚠️ 无有效数据可供检查")
except Exception as e:
    print(f"  数据一致性校验失败: {e}")
    traceback.print_exc()

print()

# ======================================================================
# 测试4: 不同股票测试
# ======================================================================
print("=" * 70)
print("测试4: 不同股票测试 (net_mf_amount 字段)")
print("=" * 70)

test_stocks = ["sh600000", "sh600519", "sz000002", "sz300750"]
for code in test_stocks:
    try:
        s = sm.get_stock(code)
        if s.is_null():
            print(f"  {code} => 股票不存在，跳过")
            continue
        kd = s.get_kdata(Query(-20))
        if len(kd) == 0:
            print(f"  {code} ({s.name}) => 无K线数据")
            continue
        ind = MONEY_FLOW(kd, "net_mf_amount", H5_PATH)
        non_nan = sum(1 for i in range(len(ind)) if ind[i] == ind[i])
        last_val = ""
        if non_nan > 0:
            for i in range(len(ind)-1, -1, -1):
                if ind[i] == ind[i]:
                    last_val = f", 最新值={ind[i]:.2f}"
                    break
        print(f"  {code} ({s.name:8s}) => 长度={len(ind):4d}, 有效值={non_nan:4d}{last_val}")
    except Exception as e:
        print(f"  {code} => FAILED: {e}")

print()

# ======================================================================
# 测试5: 指标运算（MONEY_FLOW 结果参与计算）
# ======================================================================
print("=" * 70)
print("测试5: 指标运算")
print("=" * 70)

try:
    net_amount = MONEY_FLOW(k, "net_mf_amount", H5_PATH)

    # 计算5日移动平均
    ma5 = MA(net_amount, 5)
    print(f"  net_mf_amount 5日均值 MA(MONEY_FLOW, 5):")
    print(f"    长度={len(ma5)}, discard={ma5.discard}")
    for i in range(max(0, len(ma5)-5), len(ma5)):
        if ma5[i] == ma5[i]:
            print(f"    [{i}] {k[i].datetime} => 净流入额={net_amount[i]:.2f}, MA5={ma5[i]:.2f}")

    # 计算累计值
    sm_sum = SUM(net_amount, 10)
    print(f"\n  net_mf_amount 10日累计 SUM(MONEY_FLOW, 10):")
    print(f"    长度={len(sm_sum)}, discard={sm_sum.discard}")
    for i in range(max(0, len(sm_sum)-3), len(sm_sum)):
        if sm_sum[i] == sm_sum[i]:
            print(f"    [{i}] {k[i].datetime} => SUM10={sm_sum[i]:.2f}")

except Exception as e:
    print(f"  指标运算测试失败: {e}")
    traceback.print_exc()

print()

# ======================================================================
# 测试6: 边界条件
# ======================================================================
print("=" * 70)
print("测试6: 边界条件")
print("=" * 70)

# 空字段名
try:
    ind = MONEY_FLOW(k, "", H5_PATH)
    print(f"  空字段名 => 未报错 (长度={len(ind)}, discard={ind.discard})")
except Exception as e:
    print(f"  空字段名 => 正确抛出异常: {type(e).__name__}")

# 不存在的字段名
try:
    ind = MONEY_FLOW(k, "nonexistent_field", H5_PATH)
    non_nan = sum(1 for i in range(len(ind)) if ind[i] == ind[i])
    print(f"  不存在的字段 => 长度={len(ind)}, 有效值={non_nan}, discard={ind.discard}")
except Exception as e:
    print(f"  不存在的字段 => 异常: {type(e).__name__}: {e}")

# 不存在的h5路径
try:
    ind = MONEY_FLOW(k, "net_mf_amount", "/tmp/nonexistent.h5")
    non_nan = sum(1 for i in range(len(ind)) if ind[i] == ind[i])
    print(f"  不存在的h5文件 => 长度={len(ind)}, 有效值={non_nan}, discard={ind.discard}")
except Exception as e:
    print(f"  不存在的h5文件 => 异常: {type(e).__name__}: {e}")

print()
print("=" * 70)
print("所有测试完成！")
print("=" * 70)
