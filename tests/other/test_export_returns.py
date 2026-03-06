"""
测试 export_returns_data 函数
导出策略和基准的收益率数据（日/月/年）
"""
from multifactor_template import export_returns_data
from hikyuu import *
import hikyuu
import pandas as pd
import json

# ============================================================
# 1. 初始化环境
# ============================================================
print("=" * 60)
print("测试 export_returns_data 函数")
print("=" * 60)

print("\n[1/5] 初始化 Hikyuu...")
load_hikyuu(ktype_list=['day'])

# ============================================================
# 2. 设置回测参数
# ============================================================
start_date = Datetime(20200101)
end_date = Datetime(20231231)
init_cash = 1000000  # 初始资金100万
benchmark_code = 'sh000300'  # 沪深300作为基准

print(f"\n[2/5] 回测参数设置:")
print(f"  - 起始日期: {start_date}")
print(f"  - 结束日期: {end_date}")
print(f"  - 初始资金: {init_cash:,} 元")
print(f"  - 基准指数: {benchmark_code}")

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
# 4. 导出收益率数据
# ============================================================
print(f"\n[4/5] 导出收益率数据...")
returns = export_returns_data(tm, query, benchmark_code=benchmark_code, save_json=True)

# ============================================================
# 5. 显示测试结果
# ============================================================
print(f"\n[5/5] 测试结果:")
print("=" * 60)

if returns and returns.get('strategy_json') and returns.get('benchmark_json'):
    
    # 显示策略数据
    print("\n【策略收益率数据】")
    
    # 日收益率
    daily = returns['strategy']['daily']
    print(f"\n日收益率 (共 {len(daily)} 天):")
    print(f"  前5天: {daily.head().to_string(index=False)}")
    print(f"  后5天: {daily.tail().to_string(index=False)}")
    
    # 月收益率
    monthly = returns['strategy']['monthly']
    print(f"\n月收益率 (共 {len(monthly)} 个月):")
    print(monthly.to_string(index=False))
    
    # 年收益率
    yearly = returns['strategy']['yearly']
    print(f"\n年收益率 (共 {len(yearly)} 年):")
    print(yearly.to_string(index=False))
    
    # 显示基准数据
    print("\n" + "=" * 60)
    print("\n【基准收益率数据】")
    
    # 日收益率
    daily_bm = returns['benchmark']['daily']
    print(f"\n日收益率 (共 {len(daily_bm)} 天):")
    print(f"  前5天: {daily_bm.head().to_string(index=False)}")
    
    # 月收益率
    monthly_bm = returns['benchmark']['monthly']
    print(f"\n月收益率 (共 {len(monthly_bm)} 个月):")
    print(monthly_bm.to_string(index=False))
    
    # 年收益率
    yearly_bm = returns['benchmark']['yearly']
    print(f"\n年收益率 (共 {len(yearly_bm)} 年):")
    print(yearly_bm.to_string(index=False))
    
    # 显示 JSON 结构
    print("\n" + "=" * 60)
    print("\n【JSON 文件结构预览】")
    
    strategy_json = returns['strategy_json']
    print(f"\n策略 JSON 元数据:")
    print(f"  类型: {strategy_json['metadata']['type']}")
    print(f"  基准: {strategy_json['metadata']['benchmark']}")
    print(f"  起始日期: {strategy_json['metadata']['start_date']}")
    print(f"  结束日期: {strategy_json['metadata']['end_date']}")
    print(f"  总收益率: {strategy_json['metadata']['total_return']:.2f}%")
    print(f"  日收益率数量: {len(strategy_json['daily_returns']['dates'])}")
    print(f"  月收益率数量: {len(strategy_json['monthly_returns']['dates'])}")
    print(f"  年收益率数量: {len(strategy_json['yearly_returns']['years'])}")
    
    benchmark_json = returns['benchmark_json']
    print(f"\n基准 JSON 元数据:")
    print(f"  类型: {benchmark_json['metadata']['type']}")
    print(f"  代码: {benchmark_json['metadata']['code']}")
    print(f"  总收益率: {benchmark_json['metadata']['total_return']:.2f}%")
    
    # 验证 JSON 文件
    import os
    strategy_file = os.path.join(sm.tmpdir(), f"strategy_returns_{benchmark_code}.json")
    benchmark_file = os.path.join(sm.tmpdir(), f"benchmark_returns_{benchmark_code}.json")
    
    print("\n" + "=" * 60)
    print("\n【JSON 文件验证】")
    
    if os.path.exists(strategy_file):
        print(f"\n✅ 策略 JSON 文件: {strategy_file}")
        print(f"   文件大小: {os.path.getsize(strategy_file):,} bytes")
        
        # 验证 JSON 格式
        with open(strategy_file, 'r') as f:
            data = json.load(f)
        print(f"   JSON 格式: 有效")
        print(f"   年度收益率数据: {list(zip(data['yearly_returns']['years'], data['yearly_returns']['returns']))}")
    
    if os.path.exists(benchmark_file):
        print(f"\n✅ 基准 JSON 文件: {benchmark_file}")
        print(f"   文件大小: {os.path.getsize(benchmark_file):,} bytes")
        
        # 验证 JSON 格式
        with open(benchmark_file, 'r') as f:
            data = json.load(f)
        print(f"   JSON 格式: 有效")
        print(f"   年度收益率数据: {list(zip(data['yearly_returns']['years'], data['yearly_returns']['returns']))}")
    
    print("\n" + "=" * 60)
    print("✅ 测试通过!")
    print("=" * 60)
    
else:
    print("❌ 测试失败: 函数返回空数据")
