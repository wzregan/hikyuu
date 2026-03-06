"""
测试 export_rolling_returns 函数
导出策略和基准的滚动收益率数据
"""
from multifactor_template import export_rolling_returns
from hikyuu import *
import hikyuu
import pandas as pd
import os

# ============================================================
# 1. 初始化环境
# ============================================================
print("=" * 60)
print("测试 export_rolling_returns 函数")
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
# 4. 导出滚动收益率
# ============================================================
print(f"\n[4/5] 导出滚动收益率...")
rolling = export_rolling_returns(
    tm, 
    query, 
    benchmark_code=benchmark_code,
    periods=[1, 3, 6, 12],
    save_csv=True
)

# ============================================================
# 5. 显示测试结果
# ============================================================
print(f"\n[5/5] 测试结果详情:")
print("=" * 60)

if rolling and rolling.get('strategy_df') is not None:
    strategy_df = rolling['strategy_df']
    benchmark_df = rolling['benchmark_df']
    
    # 显示策略滚动收益率
    print("\n【策略滚动收益率】")
    print(f"数据形状: {strategy_df.shape}")
    print(f"列名: {list(strategy_df.columns)}")
    print("\n前10条数据:")
    print(strategy_df.head(10).to_string(index=False))
    
    print("\n后10条数据:")
    print(strategy_df.tail(10).to_string(index=False))
    
    # 显示基准滚动收益率
    print("\n【基准滚动收益率】")
    print(f"数据形状: {benchmark_df.shape}")
    print(f"列名: {list(benchmark_df.columns)}")
    print("\n前10条数据:")
    print(benchmark_df.head(10).to_string(index=False))
    
    print("\n后10条数据:")
    print(benchmark_df.tail(10).to_string(index=False))
    
    # 统计信息
    print("\n【数据统计】")
    print("\n策略滚动收益率统计:")
    for col in strategy_df.columns[1:]:  # 跳过日期列
        valid_data = strategy_df[col].dropna()
        print(f"  {col}:")
        print(f"    有效数据: {len(valid_data)} 条")
        print(f"    均值: {valid_data.mean()*100:.4f}%")
        print(f"    最大值: {valid_data.max()*100:.4f}%")
        print(f"    最小值: {valid_data.min()*100:.4f}%")
    
    print("\n基准滚动收益率统计:")
    for col in benchmark_df.columns[1:]:  # 跳过日期列
        valid_data = benchmark_df[col].dropna()
        print(f"  {col}:")
        print(f"    有效数据: {len(valid_data)} 条")
        print(f"    均值: {valid_data.mean()*100:.4f}%")
        print(f"    最大值: {valid_data.max()*100:.4f}%")
        print(f"    最小值: {valid_data.min()*100:.4f}%")
    
    # 验证 CSV 文件
    strategy_file = os.path.join(sm.tmpdir(), "strategy_rolling_returns.csv")
    benchmark_file = os.path.join(sm.tmpdir(), "benchmark_rolling_returns.csv")
    
    print("\n" + "=" * 60)
    print("\n【CSV 文件验证】")
    
    if os.path.exists(strategy_file):
        print(f"\n✅ 策略 CSV 文件: {strategy_file}")
        print(f"   文件大小: {os.path.getsize(strategy_file):,} bytes")
        # 验证文件内容
        df_check = pd.read_csv(strategy_file)
        print(f"   数据行数: {len(df_check)}")
        print(f"   数据列数: {len(df_check.columns)}")
        print(f"   列名: {list(df_check.columns)}")
    else:
        print(f"\n❌ 策略 CSV 文件不存在: {strategy_file}")
    
    if os.path.exists(benchmark_file):
        print(f"\n✅ 基准 CSV 文件: {benchmark_file}")
        print(f"   文件大小: {os.path.getsize(benchmark_file):,} bytes")
        # 验证文件内容
        df_check = pd.read_csv(benchmark_file)
        print(f"   数据行数: {len(df_check)}")
        print(f"   数据列数: {len(df_check.columns)}")
        print(f"   列名: {list(df_check.columns)}")
    else:
        print(f"\n❌ 基准 CSV 文件不存在: {benchmark_file}")
    
    # 显示完整数据样例（按照用户要求的格式）
    print("\n" + "=" * 60)
    print("\n【格式验证 - 策略滚动收益率】")
    print("日期\t\t1个月\t\t3个月\t\t6个月\t\t12个月")
    for idx, row in strategy_df.head(15).iterrows():
        date = row['日期']
        m1 = f"{row['1个月']*100:.4f}%" if pd.notna(row['1个月']) else "NaN"
        m3 = f"{row['3个月']*100:.4f}%" if pd.notna(row['3个月']) else "NaN"
        m6 = f"{row['6个月']*100:.4f}%" if pd.notna(row['6个月']) else "NaN"
        m12 = f"{row['12个月']*100:.4f}%" if pd.notna(row['12个月']) else "NaN"
        print(f"{date}\t{m1}\t\t{m3}\t\t{m6}\t\t{m12}")
    
    print("\n" + "=" * 60)
    print("✅ 测试通过!")
    print("=" * 60)
    
else:
    print("❌ 测试失败: 函数返回空数据")
