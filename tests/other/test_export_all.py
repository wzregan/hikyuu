#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试 export_all 函数 - 一次性导出所有回测数据
"""

import os
import json
import hikyuu
from hikyuu import *

# 导入 export_all 函数
from export_data import export_all


def test_export_all():
    """测试 export_all 函数"""
    hku_info("=" * 60)
    hku_info("开始测试 export_all 函数")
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
    
    hku_info(f"  回测完成! 交易记录数: {len(tm.get_trade_list())}")
    
    # 准备股票列表
    stocks = [sm[code] for code in test_stocks]
    
    # 4. 调用 export_all 导出所有数据
    hku_info("[4/5] 调用 export_all 导出所有数据...")
    
    output_dir = sm.tmpdir()
    backtest_name = "test_strategy"
    
    hku_info(f"  输出目录: {output_dir}")
    hku_info(f"  回测名称: {backtest_name}")
    
    result = export_all(
        tm=tm,
        query=query,
        output_dir=output_dir,
        backtest_name=backtest_name,
        benchmark_code="sh000300",
        risk_free_rate=0.03,
        stock_list=stocks,
        rolling_periods=[1, 3, 6, 12],
        enable_performance_curves=True,
        enable_returns_data=True,
        enable_daily_positions=True,
        enable_performance_metrics=True,
        enable_rolling_returns=True,
        enable_rolling_metrics=True,
        enable_stock_bs_points=True,
    )
    
    # 5. 验证导出结果
    hku_info("[5/5] 验证导出结果...")
    
    actual_output_path = result['output_path']
    hku_info(f"  实际输出目录: {actual_output_path}")
    
    # 检查目录是否存在
    if os.path.exists(actual_output_path):
        hku_info("  ✓ 输出目录存在")
    else:
        hku_error("  ✗ 输出目录不存在")
        return False
    
    # 预期的文件列表
    expected_files = [
        'performance_curves_sh000300.csv',
        'strategy_returns_sh000300.json',
        'benchmark_returns_sh000300.json',
        'daily_positions.json',
        'performance_metrics.json',
        'strategy_rolling_returns.csv',
        'benchmark_rolling_returns.csv',
        'rolling_alpha.csv',
        'rolling_beta.csv',
        'rolling_sharpe.csv',
        'rolling_ir.csv',
        'rolling_max_drawdown.csv',
        'export_summary.json',
        'stock_bs_points/',  # 股票买卖点K线数据目录
    ]
    
    # 检查每个文件/目录
    files_found = 0
    files_missing = 0
    
    for expected_file in expected_files:
        # 检查是否是目录
        if expected_file.endswith('/'):
            dir_path = os.path.join(actual_output_path, expected_file.rstrip('/'))
            found = os.path.isdir(dir_path)
            if found:
                # 列出目录内容
                dir_contents = os.listdir(dir_path)
                hku_info(f"    ✓ {expected_file} ({len(dir_contents)} items)")
        # 有些文件名带通配符，需要特殊处理
        elif '*' in expected_file:
            prefix = expected_file.replace('*', '')
            found = any(f.startswith(prefix) for f in os.listdir(actual_output_path))
        else:
            filepath = os.path.join(actual_output_path, expected_file)
            found = os.path.exists(filepath)
        
        if found:
            files_found += 1
            if not expected_file.endswith('/'):
                hku_info(f"    ✓ {expected_file}")
        else:
            files_missing += 1
            hku_warn(f"    ✗ {expected_file} (未找到)")
    
    # 统计信息
    hku_info("")
    hku_info(f"  找到文件: {files_found}/{len(expected_files)}")
    hku_info(f"  缺失文件: {files_missing}/{len(expected_files)}")
    
    # 列出目录中的所有文件
    hku_info("")
    hku_info("  目录中的所有文件:")
    all_files = os.listdir(actual_output_path)
    all_files.sort()
    total_size = 0
    for f in all_files:
        filepath = os.path.join(actual_output_path, f)
        if os.path.isfile(filepath):
            size = os.path.getsize(filepath)
            total_size += size
            hku_info(f"    {f}: {size:,} bytes")
    
    hku_info(f"  总大小: {total_size:,} bytes ({total_size/1024/1024:.2f} MB)")
    
    # 读取 export_summary.json 验证内容
    hku_info("")
    hku_info("  导出摘要内容:")
    summary_file = os.path.join(actual_output_path, "export_summary.json")
    if os.path.exists(summary_file):
        with open(summary_file, 'r', encoding='utf-8') as f:
            summary = json.load(f)
        for key, value in summary.items():
            if key == 'files':
                hku_info(f"    {key}:")
                for v in value:
                    hku_info(f"      - {v}")
            else:
                hku_info(f"    {key}: {value}")
    
    # 验证结果
    if files_missing == 0:
        hku_info("")
        hku_info("=" * 60)
        hku_info("✓ 测试通过！所有文件均已成功导出")
        hku_info("=" * 60)
        return True
    else:
        hku_error("✗ 测试失败！部分文件缺失")
        return False


if __name__ == "__main__":
    success = test_export_all()
    if success:
        print("\n✓ export_all 函数测试成功！")
    else:
        print("\n✗ export_all 函数测试失败！")
