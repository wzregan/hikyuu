"""
测试 export_rolling_metrics 函数
导出策略的滚动阿尔法、贝塔、夏普比率、信息比率、最大回撤
"""
from multifactor_template import export_rolling_metrics
from hikyuu import *
import hikyuu
import pandas as pd
import os

# ============================================================
# 1. 初始化环境
# ============================================================
print("=" * 60)
print("测试 export_rolling_metrics 函数")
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
# 4. 导出滚动指标
# ============================================================
print(f"\n[4/5] 导出滚动指标...")
metrics = export_rolling_metrics(
    tm, 
    query, 
    benchmark_code=benchmark_code,
    periods=[1, 3, 6, 12],
    risk_free_rate=0.03,
    save_csv=True
)

# ============================================================
# 5. 显示测试结果
# ============================================================
print(f"\n[5/5] 测试结果详情:")
print("=" * 60)

if metrics and metrics.get('alpha_df') is not None:
    alpha_df = metrics['alpha_df']
    beta_df = metrics['beta_df']
    sharpe_df = metrics['sharpe_df']
    ir_df = metrics['ir_df']
    mdd_df = metrics['max_drawdown_df']
    
    # 1. 显示滚动阿尔法
    print("\n【滚动阿尔法（Alpha）】")
    print(f"数据形状: {alpha_df.shape}")
    print("前10条数据:")
    print(alpha_df.head(10).to_string(index=False))
    
    # 2. 显示滚动贝塔
    print("\n【滚动贝塔（Beta）】")
    print(f"数据形状: {beta_df.shape}")
    print("前10条数据:")
    print(beta_df.head(10).to_string(index=False))
    
    # 3. 显示滚动夏普比率
    print("\n【滚动夏普比率（Sharpe Ratio）】")
    print(f"数据形状: {sharpe_df.shape}")
    print("前10条数据:")
    print(sharpe_df.head(10).to_string(index=False))
    
    # 4. 显示滚动信息比率
    print("\n【滚动信息比率（Information Ratio）】")
    print(f"数据形状: {ir_df.shape}")
    print("前10条数据:")
    print(ir_df.head(10).to_string(index=False))
    
    # 5. 显示滚动最大回撤
    print("\n【滚动最大回撤（Max Drawdown）】")
    print(f"数据形状: {mdd_df.shape}")
    print("前10条数据:")
    print(mdd_df.head(10).to_string(index=False))
    
    # 统计信息
    print("\n" + "=" * 60)
    print("\n【数据统计】")
    
    print("\n1. 滚动阿尔法统计:")
    for col in alpha_df.columns[1:]:
        valid_data = alpha_df[col].dropna()
        if len(valid_data) > 0:
            print(f"  {col}:")
            print(f"    有效数据: {len(valid_data)} 条")
            print(f"    均值: {valid_data.mean()*100:.4f}%")
            print(f"    最大值: {valid_data.max()*100:.4f}%")
            print(f"    最小值: {valid_data.min()*100:.4f}%")
    
    print("\n2. 滚动贝塔统计:")
    for col in beta_df.columns[1:]:
        valid_data = beta_df[col].dropna()
        if len(valid_data) > 0:
            print(f"  {col}:")
            print(f"    有效数据: {len(valid_data)} 条")
            print(f"    均值: {valid_data.mean():.4f}")
            print(f"    最大值: {valid_data.max():.4f}")
            print(f"    最小值: {valid_data.min():.4f}")
    
    print("\n3. 滚动夏普比率统计:")
    for col in sharpe_df.columns[1:]:
        valid_data = sharpe_df[col].dropna()
        if len(valid_data) > 0:
            print(f"  {col}:")
            print(f"    有效数据: {len(valid_data)} 条")
            print(f"    均值: {valid_data.mean():.4f}")
            print(f"    最大值: {valid_data.max():.4f}")
            print(f"    最小值: {valid_data.min():.4f}")
    
    print("\n4. 滚动信息比率统计:")
    for col in ir_df.columns[1:]:
        valid_data = ir_df[col].dropna()
        if len(valid_data) > 0:
            print(f"  {col}:")
            print(f"    有效数据: {len(valid_data)} 条")
            print(f"    均值: {valid_data.mean():.4f}")
            print(f"    最大值: {valid_data.max():.4f}")
            print(f"    最小值: {valid_data.min():.4f}")
    
    print("\n5. 滚动最大回撤统计:")
    for col in mdd_df.columns[1:]:
        valid_data = mdd_df[col].dropna()
        if len(valid_data) > 0:
            print(f"  {col}:")
            print(f"    有效数据: {len(valid_data)} 条")
            print(f"    均值: {valid_data.mean()*100:.4f}%")
            print(f"    最大值: {valid_data.max()*100:.4f}%")
            print(f"    最小值: {valid_data.min()*100:.4f}%")
    
    # 验证 CSV 文件
    print("\n" + "=" * 60)
    print("\n【CSV 文件验证】")
    
    csv_files = {
        'rolling_alpha.csv': alpha_df,
        'rolling_beta.csv': beta_df,
        'rolling_sharpe.csv': sharpe_df,
        'rolling_ir.csv': ir_df,
        'rolling_max_drawdown.csv': mdd_df
    }
    
    all_files_ok = True
    for filename, expected_df in csv_files.items():
        filepath = os.path.join(sm.tmpdir(), filename)
        
        if os.path.exists(filepath):
            file_size = os.path.getsize(filepath)
            df_check = pd.read_csv(filepath)
            
            print(f"\n✅ {filename}")
            print(f"   路径: {filepath}")
            print(f"   文件大小: {file_size:,} bytes")
            print(f"   数据行数: {len(df_check)}")
            print(f"   数据列数: {len(df_check.columns)}")
            print(f"   列名: {list(df_check.columns)}")
            
            # 验证数据一致性
            if len(df_check) == len(expected_df):
                print(f"   ✅ 数据行数一致")
            else:
                print(f"   ❌ 数据行数不一致: 文件 {len(df_check)}, 预期 {len(expected_df)}")
                all_files_ok = False
        else:
            print(f"\n❌ 文件不存在: {filepath}")
            all_files_ok = False
    
    # 显示格式样例（按照用户要求的格式）
    print("\n" + "=" * 60)
    print("\n【格式验证 - 滚动阿尔法】")
    print("日期\t\t1个月\t\t3个月\t\t6个月\t\t12个月")
    for idx, row in alpha_df.head(15).iterrows():
        date = row['日期']
        m1 = f"{row['1个月']*100:.4f}%" if pd.notna(row['1个月']) else "NaN"
        m3 = f"{row['3个月']*100:.4f}%" if pd.notna(row['3个月']) else "NaN"
        m6 = f"{row['6个月']*100:.4f}%" if pd.notna(row['6个月']) else "NaN"
        m12 = f"{row['12个月']*100:.4f}%" if pd.notna(row['12个月']) else "NaN"
        print(f"{date}\t{m1}\t\t{m3}\t\t{m6}\t\t{m12}")
    
    print("\n" + "=" * 60)
    print("\n【格式验证 - 滚动贝塔】")
    print("日期\t\t1个月\t\t3个月\t\t6个月\t\t12个月")
    for idx, row in beta_df.head(15).iterrows():
        date = row['日期']
        m1 = f"{row['1个月']:.4f}" if pd.notna(row['1个月']) else "NaN"
        m3 = f"{row['3个月']:.4f}" if pd.notna(row['3个月']) else "NaN"
        m6 = f"{row['6个月']:.4f}" if pd.notna(row['6个月']) else "NaN"
        m12 = f"{row['12个月']:.4f}" if pd.notna(row['12个月']) else "NaN"
        print(f"{date}\t{m1}\t\t{m3}\t\t{m6}\t\t{m12}")
    
    print("\n" + "=" * 60)
    print("\n【格式验证 - 滚动最大回撤】")
    print("日期\t\t1个月\t\t3个月\t\t6个月\t\t12个月")
    for idx, row in mdd_df.head(15).iterrows():
        date = row['日期']
        m1 = f"{row['1个月']*100:.4f}%" if pd.notna(row['1个月']) else "NaN"
        m3 = f"{row['3个月']*100:.4f}%" if pd.notna(row['3个月']) else "NaN"
        m6 = f"{row['6个月']*100:.4f}%" if pd.notna(row['6个月']) else "NaN"
        m12 = f"{row['12个月']*100:.4f}%" if pd.notna(row['12个月']) else "NaN"
        print(f"{date}\t{m1}\t\t{m3}\t\t{m6}\t\t{m12}")
    
    # 最终结果
    print("\n" + "=" * 60)
    if all_files_ok:
        print("✅ 所有测试通过!")
    else:
        print("⚠️ 部分测试存在问题，请检查上述输出")
    print("=" * 60)
    
else:
    print("❌ 测试失败: 函数返回空数据")
