"""
完善测试：export_performance_curves 函数
包含真实交易数据的回测测试
"""
from multifactor_template import export_performance_curves, plot_performance_curves
from hikyuu import *
import hikyuu
import pandas as pd

# ============================================================
# 1. 初始化环境
# ============================================================
print("=" * 60)
print("完善测试：export_performance_curves 函数")
print("=" * 60)

print("\n[1/6] 初始化 Hikyuu...")
load_hikyuu(ktype_list=['day'])

# ============================================================
# 2. 设置回测参数
# ============================================================
start_date = Datetime(20200101)
end_date = Datetime(20231231)
init_cash = 1000000  # 初始资金100万
benchmark_code = 'sh000300'  # 沪深300作为基准

print(f"\n[2/6] 回测参数设置:")
print(f"  - 起始日期: {start_date}")
print(f"  - 结束日期: {end_date}")
print(f"  - 初始资金: {init_cash:,} 元")
print(f"  - 基准指数: {benchmark_code}")

# ============================================================
# 3. 创建交易账户
# ============================================================
print(f"\n[3/6] 创建交易账户...")
tm = crtTM(Datetime(20191201), init_cash=init_cash, cost_func=TC_Zero(), name="测试账户")
print(f"  - 账户名称: {tm.name}")
print(f"  - 初始资金: {tm.init_cash:,.2f} 元")

# ============================================================
# 4. 构建交易策略并运行回测
# ============================================================
print(f"\n[4/6] 构建策略并运行回测...")

# 选择测试股票
test_stocks = ['sz000001', 'sz000002', 'sh600000', 'sh600036']
print(f"  - 测试股票: {test_stocks}")

# 创建简单的均线交叉策略
# 信号：短期均线上穿长期均线买入，下穿卖出
my_sg = SG_Cross(MA(CLOSE(), n=5), MA(CLOSE(), n=20))

# 固定每次买入1000股
my_mm = MM_FixedCount(1000)

# 创建交易系统并运行回测
query = Query(start_date, end_date, ktype=Query.DAY)

for stock_code in test_stocks:
    stock = sm[stock_code]
    print(f"\n  正在回测: {stock.market_code} {stock.name}")
    
    # 创建交易系统
    my_sys = SYS_Simple(tm=tm, sg=my_sg, mm=my_mm)
    
    # 运行回测
    my_sys.run(stock, query)

# 显示回测结果
print(f"\n  回测完成!")
print(f"  - 交易记录数: {len(tm.get_trade_list())}")

# ============================================================
# 5. 导出绩效曲线
# ============================================================
print(f"\n[5/6] 导出绩效曲线...")
curves = export_performance_curves(tm, query, benchmark_code=benchmark_code, save_csv=True)

# ============================================================
# 6. 显示测试结果
# ============================================================
print(f"\n[6/6] 测试结果汇总:")
print("=" * 60)

if curves and curves.get('df') is not None:
    df = curves['df']
    
    # 将 date 列转换为 datetime 并设置为索引
    df['date'] = pd.to_datetime(df['date'])
    df = df.set_index('date')
    
    print(f"\n数据概览:")
    print(f"  - 交易日数量: {len(df)}")
    print(f"  - 数据列: {list(df.columns)}")
    
    # 计算关键指标
    first_row = df.iloc[0]
    last_row = df.iloc[-1]
    
    print(f"\n起始状态 ({df.index[0].strftime('%Y-%m-%d')}):")
    print(f"  - 策略累计收益率: {first_row['strategy_return']:.2f}%")
    print(f"  - 基准累计收益率: {first_row['benchmark_return']:.2f}%")
    print(f"  - 持仓净值: {first_row['market_value']:,.2f} 元")
    print(f"  - 现金余额: {first_row['cash']:,.2f} 元")
    print(f"  - 总资产: {first_row['total_assets']:,.2f} 元")
    
    print(f"\n结束状态 ({df.index[-1].strftime('%Y-%m-%d')}):")
    print(f"  - 策略累计收益率: {last_row['strategy_return']:.2f}%")
    print(f"  - 基准累计收益率: {last_row['benchmark_return']:.2f}%")
    print(f"  - 超额收益率: {last_row['excess_return']:.2f}%")
    print(f"  - 持仓净值: {last_row['market_value']:,.2f} 元")
    print(f"  - 现金余额: {last_row['cash']:,.2f} 元")
    print(f"  - 总资产: {last_row['total_assets']:,.2f} 元")
    
    # 计算最大回撤
    cummax = df['strategy_return'].cummax()
    drawdown = df['strategy_return'] - cummax
    max_drawdown = drawdown.min()
    print(f"\n风险指标:")
    print(f"  - 最大回撤: {max_drawdown:.2f}%")
    
    # 显示前5行数据
    print(f"\n前5行数据:")
    print(df.head().to_string())
    
    # 显示后5行数据
    print(f"\n后5行数据:")
    print(df.tail().to_string())
    
    print(f"\n" + "=" * 60)
    print("✅ 测试通过!")
    print("=" * 60)
    
    # 显示CSV文件信息
    import os
    csv_file = os.path.join(sm.tmpdir(), f"performance_curves_{benchmark_code}.csv")
    if os.path.exists(csv_file):
        print(f"\nCSV 文件已保存:")
        print(f"  - 路径: {csv_file}")
        print(f"  - 大小: {os.path.getsize(csv_file):,} bytes")
    
    # 显示交易记录
    trade_list = tm.get_trade_list()
    if trade_list:
        print(f"\n交易记录 (共 {len(trade_list)} 条):")
        for i, trade in enumerate(trade_list[:10]):  # 只显示前10条
            print(f"  {i+1}. {trade.datetime} | {trade.stock.market_code} | "
                  f"{'买入' if trade.business == BUSINESS.BUY else '卖出'} | "
                  f"价格: {trade.real_price:.2f} | 数量: {trade.number}")
        if len(trade_list) > 10:
            print(f"  ... 还有 {len(trade_list) - 10} 条记录")
    
else:
    print("❌ 测试失败: 函数返回空数据")
