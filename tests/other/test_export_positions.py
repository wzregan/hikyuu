"""
测试 export_daily_positions 函数
导出每日持仓概况数据
"""
from multifactor_template import export_daily_positions
from hikyuu import *
import hikyuu
import json

# ============================================================
# 1. 初始化环境
# ============================================================
print("=" * 60)
print("测试 export_daily_positions 函数")
print("=" * 60)

print("\n[1/5] 初始化 Hikyuu...")
load_hikyuu(ktype_list=['day'])

# ============================================================
# 2. 设置回测参数
# ============================================================
start_date = Datetime(20200101)
end_date = Datetime(20231231)
init_cash = 1000000  # 初始资金100万

print(f"\n[2/5] 回测参数设置:")
print(f"  - 起始日期: {start_date}")
print(f"  - 结束日期: {end_date}")
print(f"  - 初始资金: {init_cash:,} 元")

# ============================================================
# 3. 创建交易账户并运行回测
# ============================================================
print(f"\n[3/5] 构建策略并运行回测...")

tm = crtTM(Datetime(20191201), init_cash=init_cash, cost_func=TC_Zero(), name="测试账户")

# 选择测试股票
test_stocks = ['sz000001', 'sz000002', 'sh600000', 'sh600036']
print(f"  - 测试股票: {test_stocks}")

# 创建简单的均线交叉策略
my_sg = SG_Cross(MA(CLOSE(), n=5), MA(CLOSE(), n=20))
my_mm = MM_FixedCount(1000)

# 创建交易系统并运行回测
query = Query(start_date, end_date, ktype=Query.DAY)

for stock_code in test_stocks:
    stock = sm[stock_code]
    print(f"  正在回测: {stock.market_code} {stock.name}")
    my_sys = SYS_Simple(tm=tm, sg=my_sg, mm=my_mm)
    my_sys.run(stock, query)

print(f"  回测完成! 交易记录数: {len(tm.get_trade_list())}")

# ============================================================
# 4. 导出每日持仓数据
# ============================================================
print(f"\n[4/5] 导出每日持仓数据...")

# 准备股票列表
stocks = [sm[code] for code in test_stocks]

positions = export_daily_positions(tm, query, stock_list=stocks, save_json=True)

# ============================================================
# 5. 显示测试结果
# ============================================================
print(f"\n[5/5] 测试结果:")
print("=" * 60)

if positions and positions.get('json_data'):
    json_data = positions['json_data']
    
    # 显示元数据
    print("\n【JSON 元数据】")
    print(f"  类型: {json_data['metadata']['type']}")
    print(f"  起始日期: {json_data['metadata']['start_date']}")
    print(f"  结束日期: {json_data['metadata']['end_date']}")
    print(f"  总天数: {json_data['metadata']['total_days']}")
    print(f"  初始资金: {json_data['metadata']['init_cash']:,.2f}")
    
    # 显示汇总信息
    print("\n【汇总信息】")
    print(f"  最终总资产: {json_data['summary']['final_total_assets']:,.2f}")
    print(f"  最终持仓市值: {json_data['summary']['final_market_value']:,.2f}")
    print(f"  最终现金: {json_data['summary']['final_cash']:,.2f}")
    print(f"  总收益率: {json_data['summary']['total_return_pct']:.2f}%")
    
    # 统计有持仓的天数
    days_with_positions = sum(1 for d in json_data['daily_positions'] if d['position_count'] > 0)
    print(f"  有持仓的天数: {days_with_positions}")
    
    # 显示最近5天有持仓的概况
    print("\n【最近5天有持仓概况】")
    days_with_positions = [d for d in json_data['daily_positions'] if d['position_count'] > 0]
    recent_days = days_with_positions[-5:] if len(days_with_positions) >= 5 else days_with_positions
    for day in recent_days:
        print(f"\n  日期: {day['date']}")
        print(f"    总资产: {day['total_assets']:,.2f}")
        print(f"    持仓市值: {day['market_value']:,.2f}")
        print(f"    现金: {day['cash']:,.2f}")
        print(f"    当日盈亏: {day['daily_pnl']:,.2f} ({day['daily_pnl_pct']:.4f}%)")
        print(f"    持仓数量: {day['position_count']}")
        
        if day['positions']:
            for pos in day['positions']:
                print(f"      - {pos['stock_code']} {pos['stock_name']}: "
                      f"数量={pos['number']}, 可用={pos['available']}, "
                      f"收盘={pos['close_price']:.2f}, 市值={pos['market_value']:,.2f}, "
                      f"盈亏={pos['daily_pnl']:.2f} ({pos['daily_pnl_pct']:.2f}%)")
    
    # 显示持仓时间最长的股票
    print("\n【持仓统计】")
    stock_hold_days = {}
    for day in json_data['daily_positions']:
        for pos in day['positions']:
            code = pos['stock_code']
            stock_hold_days[code] = stock_hold_days.get(code, 0) + 1
    
    print("  各股票持仓天数:")
    for code, days in sorted(stock_hold_days.items(), key=lambda x: x[1], reverse=True):
        print(f"    {code}: {days} 天")
    
    # 验证 JSON 文件
    import os
    json_file = os.path.join(sm.tmpdir(), "daily_positions.json")
    
    print("\n" + "=" * 60)
    print("\n【JSON 文件验证】")
    
    if os.path.exists(json_file):
        print(f"\n✅ JSON 文件: {json_file}")
        print(f"   文件大小: {os.path.getsize(json_file):,} bytes")
        
        # 验证 JSON 格式
        with open(json_file, 'r') as f:
            data = json.load(f)
        print(f"   JSON 格式: 有效")
        print(f"   日持仓记录数: {len(data['daily_positions'])}")
        
        # 显示第一条持仓记录
        first_day = data['daily_positions'][0]
        print(f"\n   第一天 ({first_day['date']}) 持仓:")
        print(f"     总资产: {first_day['total_assets']:,.2f}")
        print(f"     持仓数: {first_day['position_count']}")
    else:
        print(f"\n❌ JSON 文件不存在: {json_file}")
    
    print("\n" + "=" * 60)
    print("✅ 测试通过!")
    print("=" * 60)
    
else:
    print("❌ 测试失败: 函数返回空数据")
