#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
export_all 函数完整单元测试脚本

测试覆盖：
1. 功能完整性测试 - 验证所有导出文件是否按预期生成
2. 数据准确性测试 - 检查每个指标的计算逻辑是否正确
3. 边界条件测试   - 测试不同参数组合下的函数行为
4. 异常处理测试   - 验证函数在异常输入下的容错能力
"""

import os
import json
import math
import shutil
import traceback
import numpy as np
import pandas as pd
from datetime import datetime
from hikyuu import *
from export_data import (
    export_all,
    export_performance_curves,
    export_returns_data,
    export_performance_metrics,
    export_rolling_returns,
    export_rolling_metrics,
)

# ============================================================
# 全局测试状态
# ============================================================
_pass_count = 0
_fail_count = 0
_test_results = []


def assert_true(condition, msg, detail=""):
    """断言为真"""
    global _pass_count, _fail_count
    if condition:
        _pass_count += 1
        _test_results.append(("PASS", msg))
        print(f"  ✓ {msg}")
    else:
        _fail_count += 1
        _test_results.append(("FAIL", msg, detail))
        print(f"  ✗ {msg}")
        if detail:
            print(f"    详情: {detail}")


def assert_equal(actual, expected, msg, tol=None):
    """断言相等（支持浮点容差）"""
    if tol is not None:
        ok = abs(actual - expected) <= tol
        detail = f"实际={actual}, 期望={expected}, 容差={tol}"
    else:
        ok = actual == expected
        detail = f"实际={actual!r}, 期望={expected!r}"
    assert_true(ok, msg, detail if not ok else "")


def assert_in_range(value, lo, hi, msg):
    """断言值在范围内"""
    ok = lo <= value <= hi
    assert_true(ok, msg, f"值={value}, 期望范围=[{lo}, {hi}]")


def section(title):
    print(f"\n{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}")


def subsection(title):
    print(f"\n  --- {title} ---")


# ============================================================
# 全局回测环境（只初始化一次）
# ============================================================
_env = {}


def setup_backtest_env():
    """初始化回测环境，返回 tm / query / stocks / output_dir"""
    if _env:
        return _env

    print("\n[初始化] 加载 Hikyuu 数据...")
    load_hikyuu(ktype_list=['day'])

    start_date = Datetime(20200101)
    end_date   = Datetime(20231231)
    init_cash  = 1_000_000
    query = Query(start_date, end_date, ktype=Query.DAY)

    tm = crtTM(Datetime(20191201), init_cash=init_cash,
               cost_func=TC_Zero(), name="单元测试账户")

    test_codes = ['sz000001', 'sz000002', 'sh600000', 'sh600036']
    stocks = [sm[c] for c in test_codes]

    sg = SG_Cross(MA(CLOSE(), n=5), MA(CLOSE(), n=20))
    mm = MM_FixedCount(1000)

    for stock in stocks:
        sys_ = SYS_Simple(tm=tm, sg=sg, mm=mm)
        sys_.run(stock, query)

    print(f"[初始化] 回测完成，交易记录数: {len(tm.get_trade_list())}")

    output_dir = os.path.join(sm.tmpdir(), "export_all_unit_test")
    os.makedirs(output_dir, exist_ok=True)

    _env.update({
        'tm': tm,
        'query': query,
        'stocks': stocks,
        'init_cash': init_cash,
        'start_date': start_date,
        'end_date': end_date,
        'output_dir': output_dir,
    })
    return _env


# ============================================================
# 1. 功能完整性测试
# ============================================================
def test_file_completeness(result, output_path):
    """验证所有预期文件均已生成"""
    section("1. 功能完整性测试 - 文件生成验证")

    # 1.1 输出目录存在
    assert_true(os.path.isdir(output_path), "输出子目录已创建")

    # 1.2 子目录命名格式：backtest_name_YYYYMMDD
    dirname = os.path.basename(output_path)
    parts = dirname.rsplit('_', 1)
    assert_true(len(parts) == 2 and len(parts[1]) == 8 and parts[1].isdigit(),
                f"子目录命名格式正确 ({dirname})")

    # 1.3 逐一检查预期文件
    expected = [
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
    ]
    subsection("预期文件检查")
    for fname in expected:
        fpath = os.path.join(output_path, fname)
        assert_true(os.path.isfile(fpath), f"文件存在: {fname}")
        assert_true(os.path.getsize(fpath) > 0, f"文件非空: {fname}")

    # 1.4 返回值结构
    subsection("返回值结构检查")
    for key in ['output_path', 'performance_curves', 'returns_data',
                'daily_positions', 'performance_metrics',
                'rolling_returns', 'rolling_metrics', 'export_summary']:
        assert_true(key in result, f"返回值包含键: {key}")

    # 1.5 export_summary.json 内容
    subsection("export_summary.json 内容检查")
    with open(os.path.join(output_path, 'export_summary.json'), encoding='utf-8') as f:
        summary = json.load(f)
    for key in ['backtest_name', 'output_path', 'benchmark_code', 'export_time', 'files']:
        assert_true(key in summary, f"export_summary 包含字段: {key}")
    assert_true(len(summary['files']) > 0, "export_summary.files 非空")


# ============================================================
# 2. 数据准确性测试
# ============================================================
def test_data_accuracy(env, output_path):
    """验证各文件的数据计算正确性"""
    section("2. 数据准确性测试")
    tm    = env['tm']
    query = env['query']

    # ---- 2.1 绩效曲线 CSV ----
    subsection("2.1 绩效曲线 CSV 准确性")
    curves_file = os.path.join(output_path, 'performance_curves_sh000300.csv')
    df_curves = pd.read_csv(curves_file)

    assert_true('date' in df_curves.columns, "绩效曲线包含 date 列")
    for col in ['strategy_return', 'benchmark_return', 'excess_return',
                'market_value', 'cash', 'total_assets']:
        assert_true(col in df_curves.columns, f"绩效曲线包含 {col} 列")

    # 超额收益 = 策略收益 - 基准收益
    diff = (df_curves['strategy_return'] - df_curves['benchmark_return']
            - df_curves['excess_return']).abs().max()
    assert_true(diff < 1e-6, "超额收益 = 策略收益 - 基准收益", f"最大误差={diff}")

    # 总资产 = 持仓市值 + 现金（允许小误差）
    asset_diff = (df_curves['total_assets']
                  - df_curves['market_value']
                  - df_curves['cash']).abs().max()
    assert_true(asset_diff < 1.0, "总资产 ≈ 持仓市值 + 现金", f"最大误差={asset_diff}")

    # 初始收益率应接近 0
    assert_true(abs(df_curves['strategy_return'].iloc[0]) < 1.0,
                "第一天策略收益率接近 0")

    # ---- 2.2 收益率 JSON ----
    subsection("2.2 收益率 JSON 准确性")
    with open(os.path.join(output_path, 'strategy_returns_sh000300.json'), encoding='utf-8') as f:
        strat_json = json.load(f)
    with open(os.path.join(output_path, 'benchmark_returns_sh000300.json'), encoding='utf-8') as f:
        bench_json = json.load(f)

    # 元数据字段
    for key in ['type', 'benchmark', 'start_date', 'end_date', 'total_days', 'total_return']:
        assert_true(key in strat_json['metadata'], f"策略JSON metadata 包含 {key}")

    # 日/月/年收益率数组长度一致
    daily_dates  = strat_json['daily_returns']['dates']
    daily_rets   = strat_json['daily_returns']['returns']
    assert_equal(len(daily_dates), len(daily_rets), "日收益率 dates/returns 长度一致")

    monthly_dates = strat_json['monthly_returns']['dates']
    monthly_rets  = strat_json['monthly_returns']['returns']
    assert_equal(len(monthly_dates), len(monthly_rets), "月收益率 dates/returns 长度一致")

    yearly_years = strat_json['yearly_returns']['years']
    yearly_rets  = strat_json['yearly_returns']['returns']
    assert_equal(len(yearly_years), len(yearly_rets), "年收益率 years/returns 长度一致")

    # 月份格式 YYYY-MM
    assert_true(all(len(d) == 7 and d[4] == '-' for d in monthly_dates),
                "月收益率日期格式为 YYYY-MM")

    # 年份为整数
    assert_true(all(isinstance(y, int) for y in yearly_years),
                "年收益率年份为整数")

    # 策略与基准日收益率数组长度相同
    assert_equal(len(strat_json['daily_returns']['dates']),
                 len(bench_json['daily_returns']['dates']),
                 "策略与基准日收益率数组长度相同")

    # ---- 2.3 绩效指标 JSON ----
    subsection("2.3 绩效指标 JSON 准确性")
    with open(os.path.join(output_path, 'performance_metrics.json'), encoding='utf-8') as f:
        metrics_json = json.load(f)

    rm = metrics_json['return_metrics']
    risk = metrics_json['risk_metrics']
    ra = metrics_json['risk_adjusted_metrics']
    trade = metrics_json['trading_metrics']

    # 超额收益 = 策略收益 - 基准收益
    excess_diff = abs(rm['excess_return'] - (rm['strategy_return'] - rm['benchmark_return']))
    assert_true(excess_diff < 1e-4, "超额收益 = 策略收益 - 基准收益", f"误差={excess_diff}")

    # 最大回撤应为负数
    assert_true(risk['max_drawdown'] <= 0, "最大回撤 ≤ 0")

    # 贝塔通常在合理范围内
    assert_in_range(ra['beta'], -5.0, 5.0, "贝塔在合理范围 [-5, 5]")

    # 胜率在 [0, 100]
    assert_in_range(trade['total_win_rate'], 0, 100, "总胜率在 [0, 100]")
    assert_in_range(trade['daily_win_rate'], 0, 100, "日胜率在 [0, 100]")

    # 盈利次数 + 亏损次数 = 总交易次数
    assert_equal(trade['profit_count'] + trade['loss_count'],
                 trade['total_trades'],
                 "盈利次数 + 亏损次数 = 总交易次数")

    # 手动验证夏普比率方向（正收益策略夏普应 > -10）
    assert_in_range(ra['sharpe_ratio'], -10, 10, "夏普比率在合理范围 [-10, 10]")

    # ---- 2.4 滚动收益率 CSV ----
    subsection("2.4 滚动收益率 CSV 准确性")
    df_strat_roll = pd.read_csv(os.path.join(output_path, 'strategy_rolling_returns.csv'))
    df_bench_roll = pd.read_csv(os.path.join(output_path, 'benchmark_rolling_returns.csv'))

    assert_true('日期' in df_strat_roll.columns, "策略滚动收益率包含 日期 列")
    for col in ['1个月', '3个月', '6个月', '12个月']:
        assert_true(col in df_strat_roll.columns, f"策略滚动收益率包含 {col} 列")

    # 行数相同
    assert_equal(len(df_strat_roll), len(df_bench_roll),
                 "策略与基准滚动收益率行数相同")

    # 1个月滚动收益率的非NaN值应在合理范围
    valid_1m = df_strat_roll['1个月'].dropna()
    assert_true(len(valid_1m) > 0, "1个月滚动收益率有有效数据")
    assert_true(valid_1m.between(-1.0, 5.0).all(),
                "1个月滚动收益率在合理范围 [-100%, 500%]",
                f"min={valid_1m.min():.4f}, max={valid_1m.max():.4f}")

    # 12个月的NaN数量应多于1个月（前期数据不足）
    nan_1m  = df_strat_roll['1个月'].isna().sum()
    nan_12m = df_strat_roll['12个月'].isna().sum()
    assert_true(nan_12m >= nan_1m, "12个月滚动收益率NaN数量 ≥ 1个月")

    # ---- 2.5 滚动指标 CSV ----
    subsection("2.5 滚动指标 CSV 准确性")
    for fname in ['rolling_alpha.csv', 'rolling_beta.csv',
                  'rolling_sharpe.csv', 'rolling_ir.csv', 'rolling_max_drawdown.csv']:
        df_roll = pd.read_csv(os.path.join(output_path, fname))
        assert_true('日期' in df_roll.columns, f"{fname} 包含 日期 列")
        for col in ['1个月', '3个月', '6个月', '12个月']:
            assert_true(col in df_roll.columns, f"{fname} 包含 {col} 列")

    # 最大回撤应 ≤ 0
    df_mdd = pd.read_csv(os.path.join(output_path, 'rolling_max_drawdown.csv'))
    for col in ['1个月', '3个月', '6个月', '12个月']:
        valid = df_mdd[col].dropna()
        if len(valid) > 0:
            assert_true((valid <= 0).all(), f"滚动最大回撤 {col} 所有值 ≤ 0",
                        f"最大值={valid.max():.6f}")

    # ---- 2.6 每日持仓 JSON ----
    subsection("2.6 每日持仓 JSON 准确性")
    with open(os.path.join(output_path, 'daily_positions.json'), encoding='utf-8') as f:
        pos_json = json.load(f)

    assert_true('metadata' in pos_json, "持仓JSON包含 metadata")
    assert_true('summary' in pos_json, "持仓JSON包含 summary")
    assert_true('daily_positions' in pos_json, "持仓JSON包含 daily_positions")
    assert_true(len(pos_json['daily_positions']) > 0, "daily_positions 非空")

    # 检查每日数据结构
    day0 = pos_json['daily_positions'][0]
    for key in ['date', 'total_assets', 'cash', 'market_value',
                'daily_pnl', 'daily_pnl_pct', 'positions', 'position_count']:
        assert_true(key in day0, f"每日持仓包含字段: {key}")

    # 检查持仓详情字段（找第一个有持仓的日期）
    pos_day = next((d for d in pos_json['daily_positions'] if d['position_count'] > 0), None)
    if pos_day:
        pos0 = pos_day['positions'][0]
        for key in ['stock_code', 'stock_name', 'number', 'available',
                    'close_price', 'market_value', 'daily_pnl_pct', 'daily_pnl']:
            assert_true(key in pos0, f"持仓详情包含字段: {key}")
        # 标的价值 ≈ 数量 × 收盘价
        expected_mv = pos0['number'] * pos0['close_price']
        assert_true(abs(pos0['market_value'] - expected_mv) < 1.0,
                    "标的价值 ≈ 数量 × 收盘价",
                    f"实际={pos0['market_value']}, 期望={expected_mv}")

    # 总资产 ≈ 现金 + 持仓市值（允许小误差）
    for day in pos_json['daily_positions'][:10]:
        diff = abs(day['total_assets'] - day['cash'] - day['market_value'])
        assert_true(diff < 1.0,
                    f"总资产 ≈ 现金 + 持仓市值 ({day['date']})",
                    f"误差={diff:.4f}")


# ============================================================
# 3. 边界条件测试
# ============================================================
def test_boundary_conditions(env):
    """测试不同参数组合下的函数行为"""
    section("3. 边界条件测试")
    tm    = env['tm']
    query = env['query']
    base_dir = env['output_dir']

    # ---- 3.1 只导出部分模块 ----
    subsection("3.1 只导出绩效曲线和指标（禁用其他模块）")
    out = os.path.join(base_dir, "partial_export")
    result = export_all(
        tm=tm, query=query,
        output_dir=out, backtest_name="partial",
        enable_performance_curves=True,
        enable_returns_data=False,
        enable_daily_positions=False,
        enable_performance_metrics=True,
        enable_rolling_returns=False,
        enable_rolling_metrics=False,
    )
    op = result['output_path']
    assert_true(os.path.isfile(os.path.join(op, 'performance_curves_sh000300.csv')),
                "部分导出: 绩效曲线文件存在")
    assert_true(os.path.isfile(os.path.join(op, 'performance_metrics.json')),
                "部分导出: 绩效指标文件存在")
    assert_true(not os.path.isfile(os.path.join(op, 'strategy_returns_sh000300.json')),
                "部分导出: 收益率文件不存在（已禁用）")
    assert_true(not os.path.isfile(os.path.join(op, 'daily_positions.json')),
                "部分导出: 持仓文件不存在（已禁用）")

    # ---- 3.2 不同基准指数 ----
    subsection("3.2 使用不同基准指数 (sh000001)")
    out2 = os.path.join(base_dir, "diff_benchmark")
    result2 = export_all(
        tm=tm, query=query,
        output_dir=out2, backtest_name="diff_bm",
        benchmark_code="sh000001",
        enable_performance_curves=True,
        enable_returns_data=True,
        enable_daily_positions=False,
        enable_performance_metrics=True,
        enable_rolling_returns=False,
        enable_rolling_metrics=False,
    )
    op2 = result2['output_path']
    assert_true(os.path.isfile(os.path.join(op2, 'performance_curves_sh000001.csv')),
                "不同基准: 绩效曲线文件名含基准代码")
    assert_true(os.path.isfile(os.path.join(op2, 'strategy_returns_sh000001.json')),
                "不同基准: 策略收益率文件名含基准代码")

    # ---- 3.3 不同无风险利率 ----
    subsection("3.3 不同无风险利率 (rf=0.0)")
    out3 = os.path.join(base_dir, "zero_rf")
    result3 = export_all(
        tm=tm, query=query,
        output_dir=out3, backtest_name="zero_rf",
        risk_free_rate=0.0,
        enable_performance_curves=False,
        enable_returns_data=False,
        enable_daily_positions=False,
        enable_performance_metrics=True,
        enable_rolling_returns=False,
        enable_rolling_metrics=False,
    )
    op3 = result3['output_path']
    with open(os.path.join(op3, 'performance_metrics.json'), encoding='utf-8') as f:
        m3 = json.load(f)
    assert_equal(m3['metadata']['risk_free_rate'], 0.0, "无风险利率=0.0 写入JSON正确")

    # ---- 3.4 只导出滚动指标（自定义周期） ----
    subsection("3.4 自定义滚动周期 [1, 6]")
    out4 = os.path.join(base_dir, "custom_periods")
    result4 = export_all(
        tm=tm, query=query,
        output_dir=out4, backtest_name="custom_periods",
        rolling_periods=[1, 6],
        enable_performance_curves=False,
        enable_returns_data=False,
        enable_daily_positions=False,
        enable_performance_metrics=False,
        enable_rolling_returns=True,
        enable_rolling_metrics=False,
    )
    op4 = result4['output_path']
    df_roll4 = pd.read_csv(os.path.join(op4, 'strategy_rolling_returns.csv'))
    assert_true('1个月' in df_roll4.columns, "自定义周期: 1个月列存在")
    assert_true('6个月' in df_roll4.columns, "自定义周期: 6个月列存在")
    assert_true('3个月' not in df_roll4.columns, "自定义周期: 3个月列不存在")
    assert_true('12个月' not in df_roll4.columns, "自定义周期: 12个月列不存在")

    # ---- 3.5 stock_list=None（自动提取） ----
    subsection("3.5 stock_list=None 自动从交易记录提取")
    out5 = os.path.join(base_dir, "auto_stocks")
    result5 = export_all(
        tm=tm, query=query,
        output_dir=out5, backtest_name="auto_stocks",
        stock_list=None,
        enable_performance_curves=False,
        enable_returns_data=False,
        enable_daily_positions=True,
        enable_performance_metrics=False,
        enable_rolling_returns=False,
        enable_rolling_metrics=False,
    )
    op5 = result5['output_path']
    assert_true(os.path.isfile(os.path.join(op5, 'daily_positions.json')),
                "stock_list=None: 持仓文件正常生成")

    # ---- 3.6 重复调用同一天（目录已存在） ----
    subsection("3.6 重复调用（输出目录已存在）")
    out6 = os.path.join(base_dir, "repeat_call")
    for _ in range(2):
        result6 = export_all(
            tm=tm, query=query,
            output_dir=out6, backtest_name="repeat",
            enable_performance_curves=True,
            enable_returns_data=False,
            enable_daily_positions=False,
            enable_performance_metrics=False,
            enable_rolling_returns=False,
            enable_rolling_metrics=False,
        )
    assert_true(os.path.isdir(result6['output_path']),
                "重复调用: 目录正常存在（不报错）")


# ============================================================
# 4. 异常处理测试
# ============================================================
def test_error_handling(env):
    """验证函数在异常输入下的容错能力"""
    section("4. 异常处理测试")
    tm    = env['tm']
    query = env['query']
    base_dir = env['output_dir']

    # ---- 4.1 无效基准代码 ----
    subsection("4.1 无效基准代码（函数应降级处理或抛出可捕获异常）")
    out = os.path.join(base_dir, "invalid_benchmark")
    try:
        result = export_all(
            tm=tm, query=query,
            output_dir=out, backtest_name="invalid_bm",
            benchmark_code="xx999999",
            enable_performance_curves=True,
            enable_returns_data=False,
            enable_daily_positions=False,
            enable_performance_metrics=False,
            enable_rolling_returns=False,
            enable_rolling_metrics=False,
        )
        # 函数内部捕获了异常，output_path 仍应存在
        assert_true(result['output_path'] is not None,
                    "无效基准: 函数未崩溃，返回了 output_path")
    except Exception as e:
        assert_true(False, f"无效基准: 函数抛出了未捕获异常: {e}")

    # ---- 4.2 空股票列表 ----
    subsection("4.2 空股票列表 stock_list=[]")
    out2 = os.path.join(base_dir, "empty_stocks")
    try:
        result2 = export_all(
            tm=tm, query=query,
            output_dir=out2, backtest_name="empty_stocks",
            stock_list=[],
            enable_performance_curves=False,
            enable_returns_data=False,
            enable_daily_positions=True,
            enable_performance_metrics=False,
            enable_rolling_returns=False,
            enable_rolling_metrics=False,
        )
        assert_true(result2['output_path'] is not None,
                    "空股票列表: 函数未崩溃")
        pos_file = os.path.join(result2['output_path'], 'daily_positions.json')
        if os.path.isfile(pos_file):
            with open(pos_file, encoding='utf-8') as f:
                pos_data = json.load(f)
            # 每日持仓中 position_count 应全为 0
            all_zero = all(d['position_count'] == 0
                           for d in pos_data['daily_positions'])
            assert_true(all_zero, "空股票列表: 每日持仓数量全为 0")
    except Exception as e:
        assert_true(False, f"空股票列表: 函数抛出了未捕获异常: {e}")

    # ---- 4.3 全部模块禁用 ----
    subsection("4.3 全部模块禁用")
    out3 = os.path.join(base_dir, "all_disabled")
    result3 = export_all(
        tm=tm, query=query,
        output_dir=out3, backtest_name="all_disabled",
        enable_performance_curves=False,
        enable_returns_data=False,
        enable_daily_positions=False,
        enable_performance_metrics=False,
        enable_rolling_returns=False,
        enable_rolling_metrics=False,
    )
    op3 = result3['output_path']
    # 只有 export_summary.json 应存在
    files = [f for f in os.listdir(op3) if os.path.isfile(os.path.join(op3, f))]
    assert_equal(len(files), 1, "全部禁用: 只生成 export_summary.json")
    assert_true(files[0] == 'export_summary.json',
                "全部禁用: 唯一文件为 export_summary.json")


# ============================================================
# 5. 数值精度与格式测试
# ============================================================
def test_format_and_precision(output_path):
    """验证日期格式、数值精度和缺失值处理"""
    section("5. 数值精度与格式测试")

    # ---- 5.1 日期格式 ----
    subsection("5.1 日期格式验证")
    df_curves = pd.read_csv(os.path.join(output_path, 'performance_curves_sh000300.csv'))
    # 日期格式应为 YYYY-MM-DD HH:MM:SS 或 YYYY-MM-DD
    sample_date = str(df_curves['date'].iloc[0])
    assert_true(len(sample_date) >= 10 and sample_date[4] == '-' and sample_date[7] == '-',
                f"绩效曲线日期格式正确: {sample_date}")

    with open(os.path.join(output_path, 'strategy_returns_sh000300.json'), encoding='utf-8') as f:
        strat_json = json.load(f)
    daily_date_sample = strat_json['daily_returns']['dates'][0]
    assert_true(len(daily_date_sample) == 10 and daily_date_sample[4] == '-',
                f"日收益率日期格式为 YYYY-MM-DD: {daily_date_sample}")

    # ---- 5.2 数值精度 ----
    subsection("5.2 数值精度验证")
    # JSON 中的收益率应保留 4 位小数
    sample_ret = strat_json['daily_returns']['returns'][5]
    if sample_ret is not None:
        # 检查小数位数不超过 4 位
        s = f"{sample_ret}"
        if '.' in s:
            decimals = len(s.split('.')[1])
            assert_true(decimals <= 4, f"日收益率精度 ≤ 4 位小数 (实际={decimals})")

    # ---- 5.3 缺失值处理 ----
    subsection("5.3 缺失值处理验证")
    df_roll = pd.read_csv(os.path.join(output_path, 'strategy_rolling_returns.csv'))
    # 12个月滚动收益率前期应有 NaN
    nan_count = df_roll['12个月'].isna().sum()
    assert_true(nan_count > 0, f"12个月滚动收益率前期有 NaN（共 {nan_count} 个）")

    # JSON 中的 None 值（对应 NaN）
    monthly_rets = strat_json['monthly_returns']['returns']
    none_count = sum(1 for r in monthly_rets if r is None)
    # 月收益率不应有 None（每月都有数据）
    assert_true(none_count == 0, f"月收益率无 None 值（实际 None 数={none_count}）")

    # ---- 5.4 数值范围合理性 ----
    subsection("5.4 数值范围合理性")
    with open(os.path.join(output_path, 'performance_metrics.json'), encoding='utf-8') as f:
        metrics = json.load(f)

    # 年化收益率通常在 [-100%, 1000%] 之间
    ann_ret = metrics['return_metrics']['annualized_return']
    assert_in_range(ann_ret, -100, 1000, f"年化收益率在合理范围: {ann_ret:.2f}%")

    # 波动率应为正数
    vol = metrics['risk_metrics']['strategy_volatility']
    assert_true(vol > 0, f"策略波动率 > 0: {vol:.4f}")

    # 最大回撤应在 [-100%, 0%]
    mdd = metrics['risk_metrics']['max_drawdown']
    assert_in_range(mdd, -100, 0, f"最大回撤在 [-100%, 0%]: {mdd:.2f}%")


# ============================================================
# 主测试入口
# ============================================================
def run_all_tests():
    """运行所有测试"""
    print("\n" + "=" * 70)
    print("  export_all 函数完整单元测试")
    print(f"  测试时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 70)

    # 初始化回测环境
    env = setup_backtest_env()

    # 运行主测试（完整导出）
    section("准备主测试数据（完整导出）")
    main_result = export_all(
        tm=env['tm'],
        query=env['query'],
        output_dir=env['output_dir'],
        backtest_name="full_test",
        benchmark_code="sh000300",
        risk_free_rate=0.03,
        stock_list=env['stocks'],
        rolling_periods=[1, 3, 6, 12],
        enable_performance_curves=True,
        enable_returns_data=True,
        enable_daily_positions=True,
        enable_performance_metrics=True,
        enable_rolling_returns=True,
        enable_rolling_metrics=True,
    )
    main_output_path = main_result['output_path']
    print(f"  主测试输出目录: {main_output_path}")

    # 执行各类测试
    try:
        test_file_completeness(main_result, main_output_path)
    except Exception as e:
        print(f"  [ERROR] 功能完整性测试异常: {e}")
        traceback.print_exc()

    try:
        test_data_accuracy(env, main_output_path)
    except Exception as e:
        print(f"  [ERROR] 数据准确性测试异常: {e}")
        traceback.print_exc()

    try:
        test_boundary_conditions(env)
    except Exception as e:
        print(f"  [ERROR] 边界条件测试异常: {e}")
        traceback.print_exc()

    try:
        test_error_handling(env)
    except Exception as e:
        print(f"  [ERROR] 异常处理测试异常: {e}")
        traceback.print_exc()

    try:
        test_format_and_precision(main_output_path)
    except Exception as e:
        print(f"  [ERROR] 格式精度测试异常: {e}")
        traceback.print_exc()

    # 汇总结果
    total = _pass_count + _fail_count
    print("\n" + "=" * 70)
    print("  测试结果汇总")
    print("=" * 70)
    print(f"  总计: {total} 项")
    print(f"  通过: {_pass_count} 项  ✓")
    print(f"  失败: {_fail_count} 项  ✗")
    print(f"  通过率: {_pass_count/total*100:.1f}%" if total > 0 else "  无测试项")

    if _fail_count > 0:
        print("\n  失败项列表:")
        for item in _test_results:
            if item[0] == "FAIL":
                print(f"    ✗ {item[1]}")
                if len(item) > 2 and item[2]:
                    print(f"      {item[2]}")

    print("=" * 70)
    return _fail_count == 0


if __name__ == "__main__":
    success = run_all_tests()
    exit(0 if success else 1)
