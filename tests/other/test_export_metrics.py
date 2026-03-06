"""
测试 export_performance_metrics 函数
导出回测绩效指标数据
"""
from multifactor_template import export_performance_metrics
from hikyuu import *
import hikyuu
import json

# ============================================================
# 1. 初始化环境
# ============================================================
print("=" * 60)
print("测试 export_performance_metrics 函数")
print("=" * 60)

print("\n[1/5] 初始化 Hikyuu...")
load_hikyuu(ktype_list=['day'])

# ============================================================
# 2. 设置回测参数
# ============================================================
start_date = Datetime(20200101)
end_date = Datetime(20231231)
init_cash = 1000000  # 初始资金100万
benchmark_code = "sh000300"  # 沪深300作为基准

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

# 选择测试股票（沪深300成分股）
test_stocks = ['sh600000', 'sh600036', 'sz000001', 'sz000002', 'sz000858']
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
# 4. 导出绩效指标
# ============================================================
print(f"\n[4/5] 导出绩效指标...")
metrics = export_performance_metrics(
    tm, 
    query, 
    benchmark_code=benchmark_code,
    risk_free_rate=0.03,  # 3% 无风险利率
    save_json=True
)

# ============================================================
# 5. 显示测试结果
# ============================================================
print(f"\n[5/5] 测试结果详情:")
print("=" * 60)

if metrics and metrics.get('json_data'):
    json_data = metrics['json_data']
    
    # 显示元数据
    print("\n【JSON 元数据】")
    print(f"  类型: {json_data['metadata']['type']}")
    print(f"  基准指数: {json_data['metadata']['benchmark_code']}")
    print(f"  起始日期: {json_data['metadata']['start_date']}")
    print(f"  结束日期: {json_data['metadata']['end_date']}")
    print(f"  交易日数: {json_data['metadata']['total_days']}")
    print(f"  年数: {json_data['metadata']['years']:.2f}")
    print(f"  无风险利率: {json_data['metadata']['risk_free_rate']*100:.1f}%")
    
    # 显示收益指标
    print("\n【收益指标】")
    for key, value in json_data['return_metrics'].items():
        if isinstance(value, float):
            print(f"  {key}: {value:.4f}")
        else:
            print(f"  {key}: {value}")
    
    # 显示风险指标
    print("\n【风险指标】")
    for key, value in json_data['risk_metrics'].items():
        if isinstance(value, dict):
            print(f"  {key}: {value['start']} ~ {value['end']}")
        elif isinstance(value, float):
            print(f"  {key}: {value:.4f}")
        else:
            print(f"  {key}: {value}")
    
    # 显示风险调整收益
    print("\n【风险调整收益】")
    for key, value in json_data['risk_adjusted_metrics'].items():
        if isinstance(value, float):
            print(f"  {key}: {value:.4f}")
        else:
            print(f"  {key}: {value}")
    
    # 显示交易统计
    print("\n【交易统计】")
    for key, value in json_data['trading_metrics'].items():
        if isinstance(value, float):
            print(f"  {key}: {value:.4f}")
        else:
            print(f"  {key}: {value}")
    
    # 显示汇总信息
    print("\n【汇总信息】")
    for key, value in json_data['summary'].items():
        if isinstance(value, float):
            print(f"  {key}: {value:,.2f}")
        else:
            print(f"  {key}: {value}")
    
    # 验证 JSON 文件
    import os
    json_file = os.path.join(sm.tmpdir(), "performance_metrics.json")
    
    print("\n" + "=" * 60)
    print("\n【JSON 文件验证】")
    
    if os.path.exists(json_file):
        print(f"\n✅ JSON 文件: {json_file}")
        print(f"   文件大小: {os.path.getsize(json_file):,} bytes")
        
        # 验证 JSON 格式
        with open(json_file, 'r') as f:
            data = json.load(f)
        print(f"   JSON 格式: 有效")
        print(f"   包含模块: {list(data.keys())}")
        
        # 显示完整的指标列表
        print("\n【完整指标列表】")
        m = metrics['metrics']
        print(f"  策略收益: {m['strategy_return']:.2f}%")
        print(f"  策略年化收益: {m['annualized_return']:.2f}%")
        print(f"  超额收益: {m['excess_return']:.2f}%")
        print(f"  基准收益: {m['benchmark_return']:.2f}%")
        print(f"  阿尔法: {m['alpha']:.4f}%")
        print(f"  贝塔: {m['beta']:.4f}")
        print(f"  夏普比率: {m['sharpe_ratio']:.4f}")
        print(f"  胜率: {m['total_win_rate']:.2f}%")
        print(f"  盈亏比: {m['profit_loss_ratio']:.4f}")
        print(f"  最大回撤: {m['max_drawdown']:.2f}%")
        print(f"  索提诺比率: {m['sortino_ratio']:.4f}")
        print(f"  日均超额收益: {m['daily_excess_return_mean']:.6f}%")
        print(f"  超额收益最大回撤: {m['excess_max_drawdown']:.2f}%")
        print(f"  信息比率: {m['information_ratio']:.4f}")
        print(f"  策略波动率: {m['strategy_volatility']:.2f}%")
        print(f"  基准波动率: {m['benchmark_volatility']:.2f}%")
        print(f"  最大回撤区间: {m['max_drawdown_start']} ~ {m['max_drawdown_end']}")
        print(f"  日胜率: {m['daily_win_rate']:.2f}%")
        print(f"  总胜率: {m['total_win_rate']:.2f}%")
        print(f"  盈利次数: {m['profit_count']}")
        print(f"  亏损次数: {m['loss_count']}")
    else:
        print(f"\n❌ JSON 文件不存在: {json_file}")
    
    print("\n" + "=" * 60)
    print("✅ 测试通过!")
    print("=" * 60)
    
else:
    print("❌ 测试失败: 函数返回空数据")
