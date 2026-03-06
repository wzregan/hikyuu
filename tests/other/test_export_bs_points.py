#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试 export_stock_bs_points 函数 - 导出股票买卖点K线数据
"""

import os
import pandas as pd
from hikyuu import *

# 导入 export_stock_bs_points 函数
from export_data import export_stock_bs_points


def test_export_bs_points():
    """测试 export_stock_bs_points 函数"""
    hku_info("=" * 60)
    hku_info("开始测试 export_stock_bs_points 函数")
    hku_info("=" * 60)

    # 1. 初始化环境
    hku_info("[1/5] 初始化 Hikyuu...")
    load_hikyuu(ktype_list=['day'])

    # 2. 设置回测参数
    start_date = Datetime(20200101)
    end_date = Datetime(20231231)
    init_cash = 1000000  # 初始资金100万
    query = Query(start_date, end_date, ktype=Query.DAY)
    
    hku_info(f"[2/5] 回测参数设置:")
    hku_info(f"  - 起始日期: {start_date}")
    hku_info(f"  - 结束日期: {end_date}")
    hku_info(f"  - 初始资金: {init_cash:,} 元")
    
    # 3. 创建交易账户并运行回测
    hku_info("[3/5] 构建策略并运行回测...")
    
    tm = crtTM(Datetime(20191201), init_cash=init_cash, cost_func=TC_Zero(), name="测试账户")
    
    # 选择测试股票
    test_stocks = ['sz000001', 'sz000002', 'sh600000', 'sh600036']
    hku_info(f"  - 测试股票: {test_stocks}")
    
    # 创建简单的均线交叉策略
    my_sg = SG_Cross(MA(CLOSE(), n=5), MA(CLOSE(), n=20))
    my_mm = MM_FixedCount(1000)
    
    # 创建交易系统并运行回测
    for stock_code in test_stocks:
        stock = sm[stock_code]
        hku_info(f"  正在回测: {stock.market_code} {stock.name}")
        my_sys = SYS_Simple(tm=tm, sg=my_sg, mm=my_mm)
        my_sys.run(stock, query)
    
    trade_list = tm.get_trade_list()
    hku_info(f"  回测完成! 交易记录数: {len(trade_list)}")
    
    # 4. 调用 export_stock_bs_points 导出买卖点数据
    hku_info("[4/5] 调用 export_stock_bs_points 导出买卖点数据...")
    
    output_path = sm.tmpdir()
    
    result = export_stock_bs_points(
        tm=tm,
        query=query,
        output_path=output_path,
        save_csv=True
    )
    
    # 5. 验证导出结果
    hku_info("[5/5] 验证导出结果...")
    
    # 检查返回结构
    hku_info("  返回结构验证:")
    if 'stocks' in result:
        hku_info(f"    ✓ 'stocks' 字段存在，包含 {len(result['stocks'])} 只股票")
    else:
        hku_error("    ✗ 'stocks' 字段缺失")
    
    if 'bs_data' in result:
        hku_info(f"    ✓ 'bs_data' 字段存在，包含 {len(result['bs_data'])} 只股票数据")
    else:
        hku_error("    ✗ 'bs_data' 字段缺失")
    
    if 'files' in result:
        hku_info(f"    ✓ 'files' 字段存在，包含 {len(result['files'])} 个文件")
    else:
        hku_error("    ✗ 'files' 字段缺失")
    
    # 检查文件是否存在
    hku_info("")
    hku_info("  文件验证:")
    
    # 检查子目录是否存在
    bs_dir = os.path.join(output_path, "stock_bs_points")
    if os.path.exists(bs_dir):
        hku_info(f"    ✓ 买卖点目录存在: {bs_dir}")
    else:
        hku_error(f"    ✗ 买卖点目录不存在: {bs_dir}")
        return False
    
    # 检查汇总文件
    summary_file = os.path.join(bs_dir, "_summary.csv")
    if os.path.exists(summary_file):
        hku_info(f"    ✓ 汇总文件存在: _summary.csv")
        summary_df = pd.read_csv(summary_file)
        hku_info(f"      汇总记录数: {len(summary_df)}")
        hku_info(f"      汇总列: {list(summary_df.columns)}")
    else:
        hku_warn(f"    ✗ 汇总文件不存在: _summary.csv")
    
    # 检查交易记录文件
    trade_file = os.path.join(bs_dir, "_trade_records.csv")
    if os.path.exists(trade_file):
        hku_info(f"    ✓ 交易记录文件存在: _trade_records.csv")
        trade_df = pd.read_csv(trade_file)
        hku_info(f"      交易记录数: {len(trade_df)}")
        
        # 统计买卖次数
        buy_count = len(trade_df[trade_df['type'] == 'BUY'])
        sell_count = len(trade_df[trade_df['type'] == 'SELL'])
        hku_info(f"      买入次数: {buy_count}")
        hku_info(f"      卖出次数: {sell_count}")
    else:
        hku_warn(f"    ✗ 交易记录文件不存在: _trade_records.csv")
    
    # 检查每只股票的K线文件
    hku_info("")
    hku_info("  股票K线文件验证:")
    
    for stock_code in result['stocks']:
        csv_file = os.path.join(bs_dir, f"{stock_code}.csv")
        if os.path.exists(csv_file):
            df = pd.read_csv(csv_file)
            
            # 统计买卖点
            buy_points = len(df[df['bs_point'] == 'B'])
            sell_points = len(df[df['bs_point'] == 'S'])
            
            hku_info(f"    ✓ {stock_code}: {len(df)} 条K线, {buy_points} 个买点, {sell_points} 个卖点")
            
            # 验证列名
            expected_cols = ['date', 'open', 'high', 'low', 'close', 'volume', 'amount', 'bs_point']
            actual_cols = list(df.columns)
            if set(expected_cols) == set(actual_cols):
                hku_info(f"      列名正确: {actual_cols}")
            else:
                hku_warn(f"      列名不匹配: 期望 {expected_cols}, 实际 {actual_cols}")
            
            # 显示买卖点样例
            if buy_points > 0:
                buy_sample = df[df['bs_point'] == 'B'].head(2)
                hku_info(f"      买点样例:")
                for _, row in buy_sample.iterrows():
                    hku_info(f"        {row['date']}: 收盘价 {row['close']:.2f}")
            
            if sell_points > 0:
                sell_sample = df[df['bs_point'] == 'S'].head(2)
                hku_info(f"      卖点样例:")
                for _, row in sell_sample.iterrows():
                    hku_info(f"        {row['date']}: 收盘价 {row['close']:.2f}")
        else:
            hku_error(f"    ✗ {stock_code}: 文件不存在")
    
    # 列出所有文件
    hku_info("")
    hku_info("  导出的所有文件:")
    all_files = os.listdir(bs_dir)
    all_files.sort()
    total_size = 0
    for f in all_files:
        filepath = os.path.join(bs_dir, f)
        if os.path.isfile(filepath):
            size = os.path.getsize(filepath)
            total_size += size
            hku_info(f"    {f}: {size:,} bytes")
    
    hku_info(f"  总大小: {total_size:,} bytes ({total_size/1024:.2f} KB)")
    
    # 验证买卖点数据正确性
    hku_info("")
    hku_info("  数据正确性验证:")
    
    # 从原始交易记录获取买卖点数量
    original_buys = len([t for t in trade_list if t.business.name == 'BUY'])
    original_sells = len([t for t in trade_list if t.business.name == 'SELL'])
    
    # 从导出文件统计买卖点
    exported_buys = 0
    exported_sells = 0
    for stock_code in result['stocks']:
        csv_file = os.path.join(bs_dir, f"{stock_code}.csv")
        if os.path.exists(csv_file):
            df = pd.read_csv(csv_file)
            exported_buys += len(df[df['bs_point'] == 'B'])
            exported_sells += len(df[df['bs_point'] == 'S'])
    
    hku_info(f"    原始买入次数: {original_buys}")
    hku_info(f"    导出买入次数: {exported_buys}")
    hku_info(f"    原始卖出次数: {original_sells}")
    hku_info(f"    导出卖出次数: {exported_sells}")
    
    if original_buys == exported_buys:
        hku_info("    ✓ 买入次数匹配")
    else:
        hku_warn(f"    ✗ 买入次数不匹配 (差异: {original_buys - exported_buys})")
    
    if original_sells == exported_sells:
        hku_info("    ✓ 卖出次数匹配")
    else:
        hku_warn(f"    ✗ 卖出次数不匹配 (差异: {original_sells - exported_sells})")
    
    # 最终结果
    hku_info("")
    hku_info("=" * 60)
    if len(result['stocks']) > 0 and original_buys == exported_buys and original_sells == exported_sells:
        hku_info("✓ 测试通过！买卖点数据已成功导出")
        hku_info("=" * 60)
        return True
    else:
        hku_error("✗ 测试失败！请检查上述错误信息")
        hku_info("=" * 60)
        return False


def test_empty_trades():
    """测试空交易记录的情况"""
    hku_info("")
    hku_info("=" * 60)
    hku_info("测试空交易记录场景")
    hku_info("=" * 60)
    
    load_hikyuu(ktype_list=['day'])
    
    # 创建没有交易的账户
    tm = crtTM(Datetime(20200101), init_cash=1000000, cost_func=TC_Zero(), name="空账户")
    
    query = Query(Datetime(20200101), Datetime(20201231), ktype=Query.DAY)
    
    result = export_stock_bs_points(
        tm=tm,
        query=query,
        output_path=sm.tmpdir(),
        save_csv=True
    )
    
    if len(result['stocks']) == 0:
        hku_info("✓ 空交易记录测试通过")
        return True
    else:
        hku_error("✗ 空交易记录测试失败")
        return False


if __name__ == "__main__":
    # 运行主测试
    success = test_export_bs_points()
    
    # 运行空交易测试
    empty_success = test_empty_trades()
    
    if success and empty_success:
        print("\n✓ export_stock_bs_points 函数测试成功！")
    else:
        print("\n✗ export_stock_bs_points 函数测试失败！")
