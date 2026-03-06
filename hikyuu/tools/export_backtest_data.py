from hikyuu import *

def export_performance_curves(
    tm,
    query: Query,
    benchmark_code: str = "sh000300",
    output_path: str = None,
    save_csv: bool = True
) -> dict:
    """
    导出多种关键绩效曲线数据。

    该函数在回测结束后调用，用于导出策略的各项绩效曲线，
    包括收益曲线、超额收益、基准收益、持仓净值、现金余额和总资产曲线。

    Args:
        tm: TradeManager 实例（账户管理器）
        query: Query 实例，指定回测的时间范围和K线类型
        benchmark_code: 基准指数代码，默认为沪深300（sh000300）
        output_path: CSV 文件保存路径，默认为 None（使用 sm.tmpdir()）
        save_csv: 是否保存为 CSV 文件，默认为 True

    Returns:
        dict: 包含所有曲线数据的字典，键名如下：
            - 'dates': 日期列表
            - 'strategy_return': 策略累计收益率曲线
            - 'benchmark_return': 基准累计收益率曲线
            - 'excess_return': 超额收益率曲线
            - 'market_value': 持仓净值曲线
            - 'cash': 持有现金曲线
            - 'total_assets': 总资产曲线
            - 'df': pandas DataFrame（如果 pandas 可用）

    Example:
        >>> # 回测结束后调用
        >>> pf.run(query)
        >>> curves = export_performance_curves(tm, query, benchmark_code="sh000300")
        >>> print(curves['df'].head())
        >>>
        >>> # 保存到指定路径
        >>> curves = export_performance_curves(
        ...     tm, query,
        ...     benchmark_code="sh000300",
        ...     output_path="/path/to/output",
        ...     save_csv=True
        ... )
    """
    import os

    # 获取基准指数
    benchmark = sm[benchmark_code]
    if benchmark is None:
        hku_warn(f"无法找到基准指数: {benchmark_code}，使用沪深300作为默认基准")
        benchmark = sm["sh000300"]

    # 获取基准K线数据
    ref_k = benchmark.get_kdata(query)
    if len(ref_k) == 0:
        hku_error("基准K线数据为空，无法导出绩效曲线")
        return {}

    # 获取交易日列表（使用基准K线的日期）
    dates = ref_k.get_datetime_list()
    ktype = query.ktype

    # 获取策略资产记录列表
    funds_list = tm.get_funds_list(dates, ktype)

    if len(funds_list) == 0:
        hku_error("资金记录列表为空，无法导出绩效曲线")
        return {}

    # 获取初始资金
    init_cash = tm.init_cash

    # 准备数据容器
    n = len(dates)
    strategy_return = []      # 策略累计收益率
    benchmark_return = []     # 基准累计收益率
    excess_return = []        # 超额收益率
    market_value = []         # 持仓净值
    cash = []                 # 持有现金
    total_assets = []         # 总资产

    # 基准初始价格
    benchmark_init_price = ref_k[0].close

    # 遍历每个交易日计算各项曲线
    for i in range(n):
        funds = funds_list[i]
        date = dates[i]

        # 当前基准价格
        benchmark_price = ref_k[i].close

        # 1. 策略累计收益率 = 总资产 / 初始资金 - 1
        total_asset = funds.total_assets
        strat_ret = (total_asset / init_cash - 1) * 100 if init_cash > 0 else 0.0
        strategy_return.append(strat_ret)

        # 2. 基准累计收益率 = 当前价格 / 初始价格 - 1
        bench_ret = (benchmark_price / benchmark_init_price - 1) * 100 if benchmark_init_price > 0 else 0.0
        benchmark_return.append(bench_ret)

        # 3. 超额收益率 = 策略收益率 - 基准收益率
        excess_ret = strat_ret - bench_ret
        excess_return.append(excess_ret)

        # 4. 持仓净值
        market_value.append(funds.market_value)

        # 5. 持有现金
        cash.append(funds.cash)

        # 6. 总资产
        total_assets.append(total_asset)

    # 构建结果字典
    result = {
        'dates': dates,
        'strategy_return': strategy_return,
        'benchmark_return': benchmark_return,
        'excess_return': excess_return,
        'market_value': market_value,
        'cash': cash,
        'total_assets': total_assets,
    }

    # 尝试转换为 pandas DataFrame
    try:
        import pandas as pd

        df = pd.DataFrame({
            'date': [str(d) for d in dates],
            'strategy_return': strategy_return,
            'benchmark_return': benchmark_return,
            'excess_return': excess_return,
            'market_value': market_value,
            'cash': cash,
            'total_assets': total_assets,
        })
        result['df'] = df

        # 保存 CSV
        if save_csv:
            if output_path is None:
                output_path = sm.tmpdir()

            # 确保目录存在
            os.makedirs(output_path, exist_ok=True)

            csv_file = os.path.join(output_path, f"performance_curves_{benchmark_code}.csv")
            df.to_csv(csv_file, index=False, encoding='utf-8-sig')
            hku_info(f"绩效曲线数据已保存至: {csv_file}")

    except ImportError:
        hku_info("pandas 未安装，跳过 DataFrame 转换和 CSV 保存")
        result['df'] = None

        # 如果没有 pandas 但需要保存，手动保存
        if save_csv:
            if output_path is None:
                output_path = sm.tmpdir()

            os.makedirs(output_path, exist_ok=True)
            csv_file = os.path.join(output_path, f"performance_curves_{benchmark_code}.csv")

            with open(csv_file, 'w', encoding='utf-8-sig') as f:
                # 写入表头
                f.write('date,strategy_return,benchmark_return,excess_return,market_value,cash,total_assets\n')
                # 写入数据
                for i in range(n):
                    f.write(f'{dates[i]},{strategy_return[i]:.4f},{benchmark_return[i]:.4f},'
                            f'{excess_return[i]:.4f},{market_value[i]:.2f},'
                            f'{cash[i]:.2f},{total_assets[i]:.2f}\n')
            hku_info(f"绩效曲线数据已保存至: {csv_file}")

    # 打印摘要信息
    hku_info("=" * 60)
    hku_info("绩效曲线数据摘要")
    hku_info("=" * 60)
    hku_info(f"时间范围: {dates[0]} ~ {dates[-1]}")
    hku_info(f"交易天数: {n}")
    hku_info(f"基准指数: {benchmark_code}")
    hku_info(f"初始资金: {init_cash:.2f}")
    hku_info(f"最终总资产: {total_assets[-1]:.2f}")
    hku_info(f"策略累计收益率: {strategy_return[-1]:.2f}%")
    hku_info(f"基准累计收益率: {benchmark_return[-1]:.2f}%")
    hku_info(f"超额收益率: {excess_return[-1]:.2f}%")
    hku_info(f"最终持仓净值: {market_value[-1]:.2f}")
    hku_info(f"最终持有现金: {cash[-1]:.2f}")
    hku_info("=" * 60)

    return result

def export_returns_data(
    tm,
    query: Query,
    benchmark_code: str = "sh000300",
    output_path: str = None,
    save_json: bool = True
) -> dict:
    """
    导出策略和基准的收益率数据（日/月/年）。

    该函数计算并导出策略和基准的日收益率、月收益率、年收益率数据，
    并保存为两个 JSON 文件。

    Args:
        tm: TradeManager 实例
        query: Query 实例，指定回测时间范围
        benchmark_code: 基准指数代码，默认 'sh000300'（沪深300）
        output_path: 输出目录路径，默认为 sm.tmpdir()
        save_json: 是否保存 JSON 文件，默认 True

    Returns:
        dict: 包含策略和基准收益率数据的字典
            - 'strategy': 策略收益率数据
                - 'daily': 日收益率 DataFrame
                - 'monthly': 月收益率 DataFrame
                - 'yearly': 年收益率 DataFrame
            - 'benchmark': 基准收益率数据
                - 'daily': 日收益率 DataFrame
                - 'monthly': 月收益率 DataFrame
                - 'yearly': 年收益率 DataFrame
            - 'strategy_json': 策略 JSON 数据（字典格式）
            - 'benchmark_json': 基准 JSON 数据（字典格式）

    Example:
        >>> pf.run(query)
        >>> returns = export_returns_data(tm, query, benchmark_code="sh000300")
        >>> print(returns['strategy']['monthly'])
    """
    import json
    from datetime import datetime

    result = {
        'strategy': {},
        'benchmark': {},
        'strategy_json': None,
        'benchmark_json': None
    }

    # 1. 获取基础绩效曲线数据
    curves = export_performance_curves(tm, query, benchmark_code, save_csv=False)

    if not curves or curves.get('df') is None:
        hku_error("无法获取绩效曲线数据或 pandas 未安装")
        return result

    import pandas as pd
    import numpy as np

    df = curves['df'].copy()
    df['date'] = pd.to_datetime(df['date'])
    df = df.set_index('date')

    # 2. 计算日收益率（从累计收益率推导）
    # 累计收益率 -> 日收益率: daily_return = (1 + cum_return/100).pct_change() * 100
    df['strategy_daily_return'] = (1 + df['strategy_return'] / 100).pct_change() * 100
    df['benchmark_daily_return'] = (1 + df['benchmark_return'] / 100).pct_change() * 100

    # 第一天的日收益率设为 0
    df.loc[df.index[0], 'strategy_daily_return'] = 0
    df.loc[df.index[0], 'benchmark_daily_return'] = 0

    # 3. 构建日收益率数据
    daily_df = df[['strategy_daily_return', 'benchmark_daily_return']].copy()
    daily_df.columns = ['strategy', 'benchmark']
    daily_df = daily_df.reset_index()
    daily_df['date'] = daily_df['date'].dt.strftime('%Y-%m-%d')

    result['strategy']['daily'] = daily_df[['date', 'strategy']].copy()
    result['benchmark']['daily'] = daily_df[['date', 'benchmark']].copy()
    result['benchmark']['daily'].columns = ['date', 'return']

    # 4. 计算月收益率
    df_monthly = df[['strategy_daily_return', 'benchmark_daily_return']].copy()

    # 月收益率 = (1 + 所有日收益率/100).prod() - 1) * 100
    def calc_period_return(daily_returns):
        """计算区间收益率：从日收益率计算区间收益率"""
        return ((1 + daily_returns / 100).prod() - 1) * 100

    # 按月分组计算
    monthly_strategy = df_monthly['strategy_daily_return'].groupby(
        [df_monthly.index.year, df_monthly.index.month]
    ).apply(calc_period_return)
    monthly_benchmark = df_monthly['benchmark_daily_return'].groupby(
        [df_monthly.index.year, df_monthly.index.month]
    ).apply(calc_period_return)

    monthly_df = pd.DataFrame({
        'year': [idx[0] for idx in monthly_strategy.index],
        'month': [idx[1] for idx in monthly_strategy.index],
        'strategy': monthly_strategy.values,
        'benchmark': monthly_benchmark.values
    })
    monthly_df['date'] = monthly_df.apply(
        lambda x: f"{int(x['year'])}-{int(x['month']):02d}", axis=1
    )

    result['strategy']['monthly'] = monthly_df[['date', 'strategy']].copy()
    result['benchmark']['monthly'] = monthly_df[['date', 'benchmark']].copy()
    result['benchmark']['monthly'].columns = ['date', 'return']

    # 5. 计算年收益率
    yearly_strategy = df_monthly['strategy_daily_return'].groupby(
        df_monthly.index.year
    ).apply(calc_period_return)
    yearly_benchmark = df_monthly['benchmark_daily_return'].groupby(
        df_monthly.index.year
    ).apply(calc_period_return)

    yearly_df = pd.DataFrame({
        'year': yearly_strategy.index,
        'strategy': yearly_strategy.values,
        'benchmark': yearly_benchmark.values
    })

    result['strategy']['yearly'] = yearly_df[['year', 'strategy']].copy()
    result['benchmark']['yearly'] = yearly_df[['year', 'benchmark']].copy()
    result['benchmark']['yearly'].columns = ['year', 'return']

    # 6. 构建 JSON 数据结构
    # 策略 JSON
    strategy_json = {
        'metadata': {
            'type': 'strategy',
            'benchmark': benchmark_code,
            'start_date': df.index[0].strftime('%Y-%m-%d'),
            'end_date': df.index[-1].strftime('%Y-%m-%d'),
            'total_days': len(df),
            'total_return': float(df['strategy_return'].iloc[-1]),
            'generated_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        },
        'daily_returns': {
            'dates': daily_df['date'].tolist(),
            'returns': [round(x, 4) if pd.notna(x) else None for x in daily_df['strategy'].tolist()]
        },
        'monthly_returns': {
            'dates': monthly_df['date'].tolist(),
            'returns': [round(x, 4) if pd.notna(x) else None for x in monthly_df['strategy'].tolist()]
        },
        'yearly_returns': {
            'years': yearly_df['year'].astype(int).tolist(),
            'returns': [round(x, 4) if pd.notna(x) else None for x in yearly_df['strategy'].tolist()]
        }
    }

    # 基准 JSON
    benchmark_json = {
        'metadata': {
            'type': 'benchmark',
            'code': benchmark_code,
            'start_date': df.index[0].strftime('%Y-%m-%d'),
            'end_date': df.index[-1].strftime('%Y-%m-%d'),
            'total_days': len(df),
            'total_return': float(df['benchmark_return'].iloc[-1]),
            'generated_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        },
        'daily_returns': {
            'dates': daily_df['date'].tolist(),
            'returns': [round(x, 4) if pd.notna(x) else None for x in daily_df['benchmark'].tolist()]
        },
        'monthly_returns': {
            'dates': monthly_df['date'].tolist(),
            'returns': [round(x, 4) if pd.notna(x) else None for x in monthly_df['benchmark'].tolist()]
        },
        'yearly_returns': {
            'years': yearly_df['year'].astype(int).tolist(),
            'returns': [round(x, 4) if pd.notna(x) else None for x in yearly_df['benchmark'].tolist()]
        }
    }

    result['strategy_json'] = strategy_json
    result['benchmark_json'] = benchmark_json

    # 7. 保存 JSON 文件
    if save_json:
        if output_path is None:
            output_path = sm.tmpdir()

        os.makedirs(output_path, exist_ok=True)

        # 保存策略 JSON
        strategy_file = os.path.join(output_path, f"strategy_returns_{benchmark_code}.json")
        with open(strategy_file, 'w', encoding='utf-8') as f:
            json.dump(strategy_json, f, ensure_ascii=False, indent=2)
        hku_info(f"策略收益率数据已保存至: {strategy_file}")

        # 保存基准 JSON
        benchmark_file = os.path.join(output_path, f"benchmark_returns_{benchmark_code}.json")
        with open(benchmark_file, 'w', encoding='utf-8') as f:
            json.dump(benchmark_json, f, ensure_ascii=False, indent=2)
        hku_info(f"基准收益率数据已保存至: {benchmark_file}")

    # 8. 打印摘要信息
    hku_info("=" * 60)
    hku_info("收益率数据摘要")
    hku_info("=" * 60)
    hku_info(f"时间范围: {df.index[0]} ~ {df.index[-1]}")
    hku_info(f"交易天数: {len(df)}")
    hku_info(f"基准指数: {benchmark_code}")
    hku_info("-" * 40)

    # 策略摘要
    hku_info("策略收益率:")
    hku_info(f"  总收益率: {df['strategy_return'].iloc[-1]:.2f}%")
    hku_info(f"  日均收益率: {df['strategy_daily_return'].mean():.4f}%")
    hku_info(f"  日收益率标准差: {df['strategy_daily_return'].std():.4f}%")

    # 基准摘要
    hku_info("基准收益率:")
    hku_info(f"  总收益率: {df['benchmark_return'].iloc[-1]:.2f}%")
    hku_info(f"  日均收益率: {df['benchmark_daily_return'].mean():.4f}%")
    hku_info(f"  日收益率标准差: {df['benchmark_daily_return'].std():.4f}%")

    # 年度收益
    hku_info("-" * 40)
    hku_info("年度收益率对比:")
    for _, row in yearly_df.iterrows():
        hku_info(f"  {int(row['year'])}: 策略 {row['strategy']:.2f}% | 基准 {row['benchmark']:.2f}%")

    hku_info("=" * 60)

    return result

def export_daily_positions(
    tm,
    query: Query,
    stock_list: list = None,
    output_path: str = None,
    save_json: bool = True
) -> dict:
    """
    导出每日持仓概况数据。

    该函数从交易记录中推导每日持仓状态，精确计算每轮次的成本价和累计盈亏，
    避免使用 get_position() 的 buy_money/sell_money 字段（该字段在历史查询时
    返回的是上一轮已清仓记录的累计值，不能用于计算当前轮次成本）。

    每日持仓详情包括：
    - 持仓数量
    - 收盘价
    - 标的价值
    - 当日盈亏百分比
    - 当日盈亏金额
    - 成本价（当前轮次买入均价）
    - 累计盈亏（浮动盈亏）

    Args:
        tm: TradeManager 实例
        query: Query 实例，指定回测时间范围
        stock_list: 股票列表，用于查询持仓。如果为 None，则使用 tm 中的所有交易过的股票
        output_path: 输出目录路径，默认为 sm.tmpdir()
        save_json: 是否保存 JSON 文件，默认 True

    Returns:
        dict: 包含每日持仓数据的字典
            - 'positions': 每日持仓列表
            - 'json_data': JSON 格式的完整数据

    Example:
        >>> pf.run(query)
        >>> positions = export_daily_positions(tm, query)
        >>> print(positions['json_data']['daily_positions'][0])
    """
    import json
    from datetime import datetime

    result = {
        'positions': [],
        'json_data': None
    }

    # 获取交易日列表
    ref_stk = sm["sh000001"]  # 使用上证指数作为参考获取交易日
    ref_k = ref_stk.get_kdata(query)
    if len(ref_k) == 0:
        hku_error("参考K线数据为空，无法导出持仓概况")
        return result

    dates = ref_k.get_datetime_list()
    ktype = query.ktype

    # 获取所有资金记录
    funds_list = tm.get_funds_list(dates, ktype)
    if len(funds_list) == 0:
        hku_error("资金记录列表为空，无法导出持仓概况")
        return result

    # 获取初始资金
    init_cash = tm.init_cash

    # 获取全部交易记录
    trade_list = tm.get_trade_list()

    # 如果没有提供股票列表，从交易记录中提取
    if stock_list is None:
        stock_map = {}  # market_code -> Stock，用 market_code 去重，避免同一股票多个 Python 对象实例
        for trade in trade_list:
            stk = trade.stock
            if stk.is_null():
                continue  # 跳过空股票（存入金/取出金等系统操作）
            code = stk.market_code
            if code and code not in stock_map:
                stock_map[code] = stk
        stock_list = list(stock_map.values())
        hku_info(f"从交易记录中提取股票列表，共 {len(stock_list)} 只股票")

    # -------------------------------------------------------
    # 从交易记录构建每日持仓快照
    # 对每只股票，按时间顺序模拟持仓状态：
    #   - 买入：累加数量和买入金额（用于计算均价成本）
    #   - 卖出：按比例扣减数量，成本金额同比例扣减
    #   - 完全清仓后重置，下一轮重新计算
    # -------------------------------------------------------
    # stock_daily_state[stock_code][date] = {
    #     'number': 持仓数量,
    #     'cost_money': 当前轮次已买入的成本金额（含手续费）,
    #     'total_cost': 当前轮次累计手续费,
    # }
    stock_daily_state = {}  # stock_code -> sorted list of (datetime, state_dict)

    # 按股票分组交易记录，并按时间排序
    stock_trade_map = {}
    for trade in trade_list:
        code = trade.stock.market_code
        if code not in stock_trade_map:
            stock_trade_map[code] = []
        stock_trade_map[code].append(trade)

    for code in stock_trade_map:
        stock_trade_map[code].sort(key=lambda t: t.datetime)

    # 对每只股票，按交易记录模拟持仓，生成每笔交易后的状态
    # 结构：stock_events[code] = [(datetime, number, cost_money, total_cost), ...]
    stock_events = {}
    for code, trades in stock_trade_map.items():
        events = []
        cur_number = 0.0
        cur_cost_money = 0.0   # 当前轮次买入总金额（含手续费）
        cur_total_cost = 0.0   # 当前轮次累计手续费

        for trade in trades:
            biz = trade.business.name
            trade_cost = trade.cost.total if trade.cost else 0.0

            if biz == 'BUY':
                buy_amount = trade.real_price * trade.number
                cur_number += trade.number
                cur_cost_money += buy_amount + trade_cost
                cur_total_cost += trade_cost

            elif biz == 'SELL':
                if cur_number > 0:
                    # 按卖出比例扣减成本
                    sell_ratio = trade.number / cur_number
                    cur_cost_money -= cur_cost_money * sell_ratio
                    cur_number -= trade.number
                    cur_total_cost += trade_cost
                    cur_cost_money += trade_cost  # 卖出手续费也计入成本

                    # 完全清仓后重置
                    if cur_number <= 0:
                        cur_number = 0.0
                        cur_cost_money = 0.0
                        cur_total_cost = 0.0

            events.append((trade.datetime, cur_number, cur_cost_money, cur_total_cost))

        stock_events[code] = events

    def get_state_at(code, date):
        """获取指定股票在指定日期的持仓状态（取该日期及之前最近一次交易后的状态）"""
        events = stock_events.get(code)
        if not events:
            return 0.0, 0.0, 0.0
        # 二分查找：找最后一个 event.datetime <= date 的事件
        lo, hi = 0, len(events) - 1
        result_idx = -1
        while lo <= hi:
            mid = (lo + hi) // 2
            if events[mid][0] <= date:
                result_idx = mid
                lo = mid + 1
            else:
                hi = mid - 1
        if result_idx == -1:
            return 0.0, 0.0, 0.0
        _, number, cost_money, total_cost = events[result_idx]
        return number, cost_money, total_cost

    # 预加载所有股票的K线数据，避免重复查询
    # 同时通过 DAILY_INFO(kdata, "name") + DAILY_INFO_STR 预计算每日历史股票名称
    stock_kdata_cache = {}
    for stock in stock_list:
        try:
            kdata = stock.get_kdata(query)
            if len(kdata) > 0:
                # 获取每日历史股票名称（字符串字段通过 hash 存储，需用 DAILY_INFO_STR 反查）
                name_ind = DAILY_INFO(kdata, "name")
                date_list = kdata.get_datetime_list()
                date_name_map = {}
                for idx, dt in enumerate(date_list):
                    hash_val = name_ind[idx]
                    if hash_val == hash_val:  # 排除 NaN
                        hist_name = DAILY_INFO_STR(hash_val)
                        date_name_map[dt] = hist_name if hist_name else stock.name
                    else:
                        date_name_map[dt] = stock.name

                stock_kdata_cache[stock.market_code] = {
                    'stock': stock,
                    'date_price_map': {k.datetime: k for k in kdata},
                    'date_name_map': date_name_map,
                }
        except Exception:
            pass

    # 准备每日持仓数据
    daily_positions = []

    for i, date in enumerate(dates):
        funds = funds_list[i]

        # 构建当日持仓详情
        day_data = {
            'date': str(date),
            'total_assets': float(funds.total_assets),
            'cash': float(funds.cash),
            'market_value': float(funds.market_value),
            'positions': []
        }

        # 计算当日总盈亏（与前一日比较）
        if i > 0:
            prev_funds = funds_list[i - 1]
            daily_pnl = funds.total_assets - prev_funds.total_assets
            daily_pnl_pct = (daily_pnl / prev_funds.total_assets * 100) if prev_funds.total_assets > 0 else 0.0
        else:
            daily_pnl = 0.0
            daily_pnl_pct = 0.0

        day_data['daily_pnl'] = float(daily_pnl)
        day_data['daily_pnl_pct'] = float(daily_pnl_pct)

        # 遍历每只股票，从交易记录推导持仓状态
        for stock in stock_list:
            try:
                stock_code = stock.market_code
                number, cost_money, total_cost = get_state_at(stock_code, date)

                if number <= 0:
                    continue

                cache_data = stock_kdata_cache.get(stock_code)

                # 获取当日收盘价
                close_price = 0.0
                if cache_data:
                    k_record = cache_data['date_price_map'].get(date)
                    if k_record:
                        close_price = k_record.close

                if close_price <= 0:
                    continue

                # 计算标的价值 = 数量 × 收盘价
                position_value = number * close_price

                # 计算当日盈亏（持仓数量 × 今昨收盘价差）
                prev_close = None
                if i > 0:
                    prev_date = dates[i - 1]
                    if cache_data:
                        prev_k_record = cache_data['date_price_map'].get(prev_date)
                        if prev_k_record:
                            prev_close = prev_k_record.close

                if prev_close is not None and prev_close > 0:
                    position_daily_pnl = number * (close_price - prev_close)
                    position_daily_pnl_pct = (close_price - prev_close) / prev_close * 100
                else:
                    position_daily_pnl = 0.0
                    position_daily_pnl_pct = 0.0

                # 成本价 = 当前轮次买入总成本 / 持仓数量
                cost_price = cost_money / number if number > 0 else 0.0

                # 累计浮动盈亏 = 当前市值 - 当前轮次买入成本
                total_profit = position_value - cost_money

                # 获取当日历史股票名称
                hist_name = stock.name
                if cache_data:
                    hist_name = cache_data['date_name_map'].get(date, stock.name)

                # 构建持仓详情
                pos_detail = {
                    'stock_code': stock_code,
                    'stock_name': hist_name,
                    'number': int(number),                               # 持仓数量
                    'available': int(number),                            # 可用数量
                    'close_price': float(close_price),                   # 收盘价
                    'market_value': float(position_value),               # 标的价值
                    'daily_pnl_pct': float(position_daily_pnl_pct),     # 当日盈亏百分比
                    'daily_pnl': float(position_daily_pnl),              # 当日盈亏金额
                    'cost_money': float(cost_money),                     # 当前轮次买入总成本
                    'cost_price': float(cost_price),                     # 成本价（均价）
                    'total_profit': float(total_profit),                 # 累计浮动盈亏
                }

                day_data['positions'].append(pos_detail)

            except Exception as e:
                # 跳过获取失败的股票
                pass

        # 按市值排序
        day_data['positions'].sort(key=lambda x: x['market_value'], reverse=True)
        day_data['position_count'] = len(day_data['positions'])

        daily_positions.append(day_data)

    result['positions'] = daily_positions

    # 构建 JSON 数据结构
    json_data = {
        'metadata': {
            'type': 'daily_positions',
            'start_date': str(dates[0]),
            'end_date': str(dates[-1]),
            'total_days': len(dates),
            'init_cash': float(init_cash),
            'generated_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        },
        'summary': {
            'final_total_assets': float(funds_list[-1].total_assets),
            'final_cash': float(funds_list[-1].cash),
            'final_market_value': float(funds_list[-1].market_value),
            'total_return_pct': float((funds_list[-1].total_assets / init_cash - 1) * 100) if init_cash > 0 else 0.0,
        },
        'daily_positions': daily_positions
    }

    result['json_data'] = json_data

    # 保存 JSON 文件
    if save_json:
        if output_path is None:
            output_path = sm.tmpdir()

        os.makedirs(output_path, exist_ok=True)

        json_file = os.path.join(output_path, "daily_positions.json")
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(json_data, f, ensure_ascii=False, indent=2)
        hku_info(f"每日持仓概况已保存至: {json_file}")

    # 打印摘要信息
    hku_info("=" * 60)
    hku_info("每日持仓概况摘要")
    hku_info("=" * 60)
    hku_info(f"时间范围: {dates[0]} ~ {dates[-1]}")
    hku_info(f"交易天数: {len(dates)}")
    hku_info(f"初始资金: {init_cash:.2f}")
    hku_info(f"最终总资产: {funds_list[-1].total_assets:.2f}")
    hku_info(f"最终持仓市值: {funds_list[-1].market_value:.2f}")
    hku_info(f"最终现金: {funds_list[-1].cash:.2f}")
    hku_info(f"总收益率: {(funds_list[-1].total_assets / init_cash - 1) * 100:.2f}%")

    # 统计有持仓的天数
    days_with_positions = sum(1 for d in daily_positions if d['position_count'] > 0)
    hku_info(f"有持仓的天数: {days_with_positions}")

    # 最近一天持仓详情
    last_day = daily_positions[-1]
    if last_day['position_count'] > 0:
        hku_info("-" * 40)
        hku_info(f"最近持仓 ({last_day['date']}):")
        for pos in last_day['positions']:
            hku_info(f"  {pos['stock_code']} {pos['stock_name']}: "
                     f"数量={pos['number']}, 可用={pos['available']}, "
                     f"收盘价={pos['close_price']:.2f}, 市值={pos['market_value']:.2f}, "
                     f"当日盈亏={pos['daily_pnl']:.2f} ({pos['daily_pnl_pct']:.2f}%)")

    hku_info("=" * 60)

    return result

def export_performance_metrics(
    tm,
    query: Query,
    benchmark_code: str = "sh000300",
    risk_free_rate: float = 0.03,
    output_path: str = None,
    save_json: bool = True
) -> dict:
    """
    导出回测绩效指标数据。

    该函数计算并导出完整的回测绩效指标，包括：
    - 收益指标：策略收益、年化收益、超额收益、基准收益
    - 风险指标：最大回撤、波动率、下行风险
    - 风险调整收益：夏普比率、索提诺比率、信息比率
    - 择时指标：阿尔法、贝塔
    - 交易统计：胜率、盈亏比、盈利/亏损次数

    Args:
        tm: TradeManager 实例
        query: Query 实例，指定回测时间范围
        benchmark_code: 基准指数代码，默认 "sh000300"
        risk_free_rate: 无风险利率（年化），默认 0.03 (3%)
        output_path: 输出目录路径，默认为 sm.tmpdir()
        save_json: 是否保存 JSON 文件，默认 True

    Returns:
        dict: 包含绩效指标的字典
            - 'metrics': 指标字典
            - 'json_data': JSON 格式的完整数据

    Example:
        >>> pf.run(query)
        >>> metrics = export_performance_metrics(tm, query, benchmark_code="sh000300")
        >>> print(metrics['metrics']['sharpe_ratio'])
    """
    import json
    from datetime import datetime
    import numpy as np

    result = {
        'metrics': {},
        'json_data': None
    }

    # 1. 获取绩效曲线数据
    curves = export_performance_curves(tm, query, benchmark_code, save_csv=False)

    if not curves or curves.get('df') is None:
        hku_error("无法获取绩效曲线数据或 pandas 未安装")
        return result

    import pandas as pd

    df = curves['df'].copy()
    df['date'] = pd.to_datetime(df['date'])
    df = df.set_index('date')

    # 初始资金
    init_cash = tm.init_cash

    # 2. 计算日收益率
    # 累计收益率 -> 日收益率: daily_return = (1 + cum_return/100).pct_change() * 100
    df['strategy_daily_return'] = (1 + df['strategy_return'] / 100).pct_change() * 100
    df['benchmark_daily_return'] = (1 + df['benchmark_return'] / 100).pct_change() * 100

    # 第一天的日收益率设为 0
    df.loc[df.index[0], 'strategy_daily_return'] = 0
    df.loc[df.index[0], 'benchmark_daily_return'] = 0

    # 超额日收益率
    df['excess_daily_return'] = df['strategy_daily_return'] - df['benchmark_daily_return']

    # 交易日数量
    total_days = len(df)
    years = total_days / 252  # 假设每年252个交易日

    # =====================================================
    # 3. 计算各项指标
    # =====================================================

    # ----- 收益指标 -----
    # 策略总收益
    strategy_return = df['strategy_return'].iloc[-1]

    # 基准总收益
    benchmark_return = df['benchmark_return'].iloc[-1]

    # 超额收益
    excess_return = strategy_return - benchmark_return

    # 策略年化收益
    annualized_return = (1 + strategy_return / 100) ** (1 / years) - 1 if years > 0 else 0
    annualized_return *= 100

    # 基准年化收益
    benchmark_annualized_return = (1 + benchmark_return / 100) ** (1 / years) - 1 if years > 0 else 0
    benchmark_annualized_return *= 100

    # 日均超额收益
    daily_excess_return_mean = df['excess_daily_return'].mean()

    # ----- 风险指标 -----
    # 策略日收益率标准差（波动率）
    strategy_daily_std = df['strategy_daily_return'].std()

    # 策略年化波动率
    strategy_volatility = strategy_daily_std * np.sqrt(252)

    # 基准日收益率标准差
    benchmark_daily_std = df['benchmark_daily_return'].std()

    # 基准年化波动率
    benchmark_volatility = benchmark_daily_std * np.sqrt(252)

    # ----- 最大回撤计算 -----
    def calc_max_drawdown(cumulative_returns):
        """计算最大回撤及回撤区间"""
        # 累计净值
        nav = (1 + cumulative_returns / 100)

        # 滚动最大净值
        running_max = nav.cummax()

        # 回撤
        drawdown = (nav - running_max) / running_max * 100

        # 最大回撤
        max_dd = drawdown.min()

        # 找到最大回撤区间
        # 最大回撤结束点
        end_idx = drawdown.idxmin()

        # 找到开始点（在结束点之前的最高点）
        start_idx = nav[:end_idx].idxmax()

        return max_dd, start_idx, end_idx, drawdown

    # 策略最大回撤
    strategy_max_dd, strategy_dd_start, strategy_dd_end, strategy_drawdown = calc_max_drawdown(
        df['strategy_return']
    )

    # 超额收益最大回撤
    excess_max_dd, excess_dd_start, excess_dd_end, excess_drawdown = calc_max_drawdown(
        df['excess_return']
    )

    # ----- 下行风险（用于索提诺比率） -----
    # 无风险日利率
    daily_rf = risk_free_rate / 252 * 100  # 转换为百分比

    # 下行偏差（只考虑负收益）
    strategy_negative_returns = df['strategy_daily_return'] - daily_rf
    downside_returns = strategy_negative_returns[strategy_negative_returns < 0]
    downside_std = np.sqrt((downside_returns ** 2).mean()) if len(downside_returns) > 0 else 0

    # 年化下行风险
    downside_risk = downside_std * np.sqrt(252)

    # ----- 风险调整收益指标 -----
    # 夏普比率 = (年化收益 - 无风险利率) / 年化波动率
    daily_rf_pct = risk_free_rate / 252 * 100
    excess_returns_vs_rf = df['strategy_daily_return'] - daily_rf_pct
    sharpe_ratio = (excess_returns_vs_rf.mean() * 252) / (df['strategy_daily_return'].std() * np.sqrt(252)) if strategy_daily_std > 0 else 0

    # 索提诺比率 = (年化收益 - 无风险利率) / 下行风险
    sortino_ratio = ((annualized_return / 100 - risk_free_rate) / (downside_risk / 100)) if downside_risk > 0 else 0

    # 信息比率 = 超额收益均值 / 超额收益标准差 * sqrt(252)
    excess_return_std = df['excess_daily_return'].std()
    information_ratio = (df['excess_daily_return'].mean() / excess_return_std * np.sqrt(252)) if excess_return_std > 0 else 0

    # ----- 阿尔法和贝塔 -----
    # 贝塔 = Cov(策略, 基准) / Var(基准)
    covariance = df['strategy_daily_return'].cov(df['benchmark_daily_return'])
    benchmark_variance = df['benchmark_daily_return'].var()
    beta = covariance / benchmark_variance if benchmark_variance > 0 else 0

    # 阿尔法 = 年化超额收益 - 贝塔 * (基准收益 - 无风险收益)
    # 使用詹森阿尔法: α = Rp - [Rf + β(Rm - Rf)]
    alpha = (annualized_return / 100 - risk_free_rate) - beta * (benchmark_annualized_return / 100 - risk_free_rate)
    alpha *= 100  # 转换为百分比

    # ----- 交易统计指标 -----
    # 获取交易记录
    trade_list = tm.get_trade_list()

    # 区分买入和卖出交易
    buy_trades = [t for t in trade_list if t.business.name == 'BUY']
    sell_trades = [t for t in trade_list if t.business.name == 'SELL']

    # 计算每笔交易的盈亏（配对买入卖出）
    trade_profits = []
    for sell in sell_trades:
        # 找到对应的买入交易（简化：按股票分组）
        stock_buys = [b for b in buy_trades if b.stock.market_code == sell.stock.market_code and b.datetime < sell.datetime]
        if stock_buys:
            # 使用最近的买入计算盈亏
            buy = stock_buys[-1]
            profit = (sell.real_price - buy.real_price) * sell.number - sell.cost.total - buy.cost.total
            trade_profits.append(profit)

    # 盈利次数和亏损次数
    profit_trades = [p for p in trade_profits if p > 0]
    loss_trades = [p for p in trade_profits if p < 0]

    profit_count = len(profit_trades)
    loss_count = len(loss_trades)
    total_trades = profit_count + loss_count

    # 总胜率（按交易笔数）
    total_win_rate = profit_count / total_trades * 100 if total_trades > 0 else 0

    # 盈亏比 = 平均盈利 / 平均亏损的绝对值
    avg_profit = np.mean(profit_trades) if profit_trades else 0
    avg_loss = np.mean(loss_trades) if loss_trades else 0
    profit_loss_ratio = abs(avg_profit / avg_loss) if avg_loss != 0 else 0

    # ----- 日胜率（按交易日计算） -----
    # 日胜率 = 盈利天数 / 总交易日
    profit_days = (df['strategy_daily_return'] > 0).sum()
    daily_win_rate = profit_days / total_days * 100 if total_days > 0 else 0

    # 超额收益日胜率
    excess_profit_days = (df['excess_daily_return'] > 0).sum()
    excess_daily_win_rate = excess_profit_days / total_days * 100 if total_days > 0 else 0

    # =====================================================
    # 4. 构建指标字典
    # =====================================================
    metrics = {
        # 收益指标
        'strategy_return': round(strategy_return, 4),
        'annualized_return': round(annualized_return, 4),
        'excess_return': round(excess_return, 4),
        'benchmark_return': round(benchmark_return, 4),
        'benchmark_annualized_return': round(benchmark_annualized_return, 4),
        'daily_excess_return_mean': round(daily_excess_return_mean, 6),

        # 风险指标
        'max_drawdown': round(strategy_max_dd, 4),
        'excess_max_drawdown': round(excess_max_dd, 4),
        'strategy_volatility': round(strategy_volatility, 4),
        'benchmark_volatility': round(benchmark_volatility, 4),

        # 风险调整收益
        'sharpe_ratio': round(sharpe_ratio, 4),
        'sortino_ratio': round(sortino_ratio, 4),
        'information_ratio': round(information_ratio, 4),

        # 择时指标
        'alpha': round(alpha, 4),
        'beta': round(beta, 4),

        # 交易统计
        'total_win_rate': round(total_win_rate, 2),
        'daily_win_rate': round(daily_win_rate, 2),
        'excess_daily_win_rate': round(excess_daily_win_rate, 2),
        'profit_loss_ratio': round(profit_loss_ratio, 4),
        'profit_count': profit_count,
        'loss_count': loss_count,
        'total_trades': total_trades,

        # 回撤区间
        'max_drawdown_start': str(strategy_dd_start),
        'max_drawdown_end': str(strategy_dd_end),
        'excess_max_drawdown_start': str(excess_dd_start),
        'excess_max_drawdown_end': str(excess_dd_end),

        # 其他信息
        'total_days': total_days,
        'years': round(years, 4),
        'init_cash': float(init_cash),
        'final_assets': float(df['total_assets'].iloc[-1]),
        'risk_free_rate': risk_free_rate,
    }

    result['metrics'] = metrics

    # =====================================================
    # 5. 构建 JSON 数据结构
    # =====================================================
    json_data = {
        'metadata': {
            'type': 'performance_metrics',
            'benchmark_code': benchmark_code,
            'start_date': str(df.index[0]),
            'end_date': str(df.index[-1]),
            'total_days': total_days,
            'years': round(years, 4),
            'risk_free_rate': risk_free_rate,
            'init_cash': float(init_cash),
            'generated_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        },
        'return_metrics': {
            'strategy_return': metrics['strategy_return'],
            'annualized_return': metrics['annualized_return'],
            'excess_return': metrics['excess_return'],
            'benchmark_return': metrics['benchmark_return'],
            'benchmark_annualized_return': metrics['benchmark_annualized_return'],
            'daily_excess_return_mean': metrics['daily_excess_return_mean'],
        },
        'risk_metrics': {
            'max_drawdown': metrics['max_drawdown'],
            'excess_max_drawdown': metrics['excess_max_drawdown'],
            'strategy_volatility': metrics['strategy_volatility'],
            'benchmark_volatility': metrics['benchmark_volatility'],
            'max_drawdown_period': {
                'start': metrics['max_drawdown_start'],
                'end': metrics['max_drawdown_end']
            },
            'excess_max_drawdown_period': {
                'start': metrics['excess_max_drawdown_start'],
                'end': metrics['excess_max_drawdown_end']
            }
        },
        'risk_adjusted_metrics': {
            'sharpe_ratio': metrics['sharpe_ratio'],
            'sortino_ratio': metrics['sortino_ratio'],
            'information_ratio': metrics['information_ratio'],
            'alpha': metrics['alpha'],
            'beta': metrics['beta'],
        },
        'trading_metrics': {
            'total_win_rate': metrics['total_win_rate'],
            'daily_win_rate': metrics['daily_win_rate'],
            'excess_daily_win_rate': metrics['excess_daily_win_rate'],
            'profit_loss_ratio': metrics['profit_loss_ratio'],
            'profit_count': metrics['profit_count'],
            'loss_count': metrics['loss_count'],
            'total_trades': metrics['total_trades'],
        },
        'summary': {
            'init_cash': metrics['init_cash'],
            'final_assets': metrics['final_assets'],
            'total_profit': metrics['final_assets'] - metrics['init_cash'],
        }
    }

    result['json_data'] = json_data

    # =====================================================
    # 6. 保存 JSON 文件
    # =====================================================
    if save_json:
        if output_path is None:
            output_path = sm.tmpdir()

        os.makedirs(output_path, exist_ok=True)

        json_file = os.path.join(output_path, "performance_metrics.json")
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(json_data, f, ensure_ascii=False, indent=2)
        hku_info(f"绩效指标已保存至: {json_file}")

    # =====================================================
    # 7. 打印摘要信息
    # =====================================================
    hku_info("=" * 60)
    hku_info("回测绩效指标摘要")
    hku_info("=" * 60)
    hku_info(f"基准指数: {benchmark_code}")
    hku_info(f"回测区间: {df.index[0]} ~ {df.index[-1]}")
    hku_info(f"交易日数: {total_days} ({years:.2f} 年)")

    hku_info("-" * 40)
    hku_info("【收益指标】")
    hku_info(f"  策略总收益: {metrics['strategy_return']:.2f}%")
    hku_info(f"  策略年化收益: {metrics['annualized_return']:.2f}%")
    hku_info(f"  基准总收益: {metrics['benchmark_return']:.2f}%")
    hku_info(f"  基准年化收益: {metrics['benchmark_annualized_return']:.2f}%")
    hku_info(f"  超额收益: {metrics['excess_return']:.2f}%")
    hku_info(f"  日均超额收益: {metrics['daily_excess_return_mean']:.4f}%")

    hku_info("-" * 40)
    hku_info("【风险指标】")
    hku_info(f"  最大回撤: {metrics['max_drawdown']:.2f}%")
    hku_info(f"    回撤区间: {metrics['max_drawdown_start']} ~ {metrics['max_drawdown_end']}")
    hku_info(f"  超额收益最大回撤: {metrics['excess_max_drawdown']:.2f}%")
    hku_info(f"  策略波动率: {metrics['strategy_volatility']:.2f}%")
    hku_info(f"  基准波动率: {metrics['benchmark_volatility']:.2f}%")

    hku_info("-" * 40)
    hku_info("【风险调整收益】")
    hku_info(f"  夏普比率: {metrics['sharpe_ratio']:.4f}")
    hku_info(f"  索提诺比率: {metrics['sortino_ratio']:.4f}")
    hku_info(f"  信息比率: {metrics['information_ratio']:.4f}")
    hku_info(f"  阿尔法: {metrics['alpha']:.4f}%")
    hku_info(f"  贝塔: {metrics['beta']:.4f}")

    hku_info("-" * 40)
    hku_info("【交易统计】")
    hku_info(f"  总胜率: {metrics['total_win_rate']:.2f}%")
    hku_info(f"  日胜率: {metrics['daily_win_rate']:.2f}%")
    hku_info(f"  超额收益日胜率: {metrics['excess_daily_win_rate']:.2f}%")
    hku_info(f"  盈亏比: {metrics['profit_loss_ratio']:.4f}")
    hku_info(f"  盈利次数: {metrics['profit_count']}")
    hku_info(f"  亏损次数: {metrics['loss_count']}")
    hku_info(f"  总交易次数: {metrics['total_trades']}")

    hku_info("-" * 40)
    hku_info("【资金概况】")
    hku_info(f"  初始资金: {init_cash:,.2f}")
    hku_info(f"  最终资产: {metrics['final_assets']:,.2f}")
    hku_info(f"  总盈亏: {metrics['final_assets'] - init_cash:,.2f}")

    hku_info("=" * 60)

    return result

def export_rolling_returns(
    tm,
    query: Query,
    benchmark_code: str = "sh000300",
    periods: list = [1, 3, 6, 12],
    output_path: str = None,
    save_csv: bool = True
) -> dict:
    """
    导出策略和基准的滚动收益率数据。

    该函数计算并导出不同时间窗口的滚动收益率，包括：
    - 1个月滚动收益率（约21个交易日）
    - 3个月滚动收益率（约63个交易日）
    - 6个月滚动收益率（约126个交易日）
    - 12个月滚动收益率（约252个交易日）

    Args:
        tm: TradeManager 实例
        query: Query 实例，指定回测时间范围
        benchmark_code: 基准指数代码，默认 "sh000300"
        periods: 滚动周期列表（单位：月），默认 [1, 3, 6, 12]
        output_path: 输出目录路径，默认为 sm.tmpdir()
        save_csv: 是否保存 CSV 文件，默认 True

    Returns:
        dict: 包含滚动收益率数据的字典
            - 'strategy_df': 策略滚动收益率 DataFrame
            - 'benchmark_df': 基准滚动收益率 DataFrame

    Example:
        >>> pf.run(query)
        >>> rolling = export_rolling_returns(tm, query, benchmark_code="sh000300")
        >>> print(rolling['strategy_df'].head())
    """
    from datetime import datetime
    import numpy as np

    result = {
        'strategy_df': None,
        'benchmark_df': None
    }

    # 1. 获取绩效曲线数据
    curves = export_performance_curves(tm, query, benchmark_code, save_csv=False)

    if not curves or curves.get('df') is None:
        hku_error("无法获取绩效曲线数据或 pandas 未安装")
        return result

    import pandas as pd

    df = curves['df'].copy()
    df['date'] = pd.to_datetime(df['date'])
    df = df.set_index('date')

    # 3. 计算累计净值
    # 累计收益率 -> 累计净值
    df['strategy_nav'] = 1 + df['strategy_return'] / 100
    df['benchmark_nav'] = 1 + df['benchmark_return'] / 100

    # 4. 定义月份到交易日的映射（近似）
    # 假设每月约21个交易日
    month_to_days = {
        1: 21,
        3: 63,
        6: 126,
        12: 252
    }

    # 5. 计算滚动收益率
    def calc_rolling_returns(nav_series, periods, month_to_days):
        """
        计算滚动收益率

        Args:
            nav_series: 净值序列
            periods: 周期列表（月份）
            month_to_days: 月份到交易日的映射

        Returns:
            DataFrame: 包含各周期滚动收益率
        """
        rolling_df = pd.DataFrame(index=nav_series.index)

        for period in periods:
            days = month_to_days.get(period, period * 21)
            col_name = f"{period}个月"

            # 滚动收益率 = (当前净值 / N天前净值) - 1
            # 使用 shift 获取N天前的净值
            rolling_df[col_name] = nav_series / nav_series.shift(days) - 1

        return rolling_df

    # 计算策略滚动收益率
    strategy_rolling = calc_rolling_returns(
        df['strategy_nav'], periods, month_to_days
    )

    # 计算基准滚动收益率
    benchmark_rolling = calc_rolling_returns(
        df['benchmark_nav'], periods, month_to_days
    )

    # 5. 格式化输出
    # 按月聚合，取每月最后一个交易日的滚动收益率
    strategy_monthly = strategy_rolling.resample('ME').last()
    benchmark_monthly = benchmark_rolling.resample('ME').last()

    # 格式化日期为 YYYY-MM
    strategy_monthly.index = strategy_monthly.index.strftime('%Y-%m')
    benchmark_monthly.index = benchmark_monthly.index.strftime('%Y-%m')

    # 重置索引，将日期作为列
    strategy_monthly = strategy_monthly.reset_index()
    strategy_monthly.columns = ['日期'] + [f'{p}个月' for p in periods]

    benchmark_monthly = benchmark_monthly.reset_index()
    benchmark_monthly.columns = ['日期'] + [f'{p}个月' for p in periods]

    result['strategy_df'] = strategy_monthly
    result['benchmark_df'] = benchmark_monthly

    # 6. 保存 CSV 文件
    if save_csv:
        if output_path is None:
            output_path = sm.tmpdir()

        os.makedirs(output_path, exist_ok=True)

        strategy_file = os.path.join(output_path, "strategy_rolling_returns.csv")
        benchmark_file = os.path.join(output_path, "benchmark_rolling_returns.csv")

        strategy_monthly.to_csv(strategy_file, index=False, encoding='utf-8-sig')
        benchmark_monthly.to_csv(benchmark_file, index=False, encoding='utf-8-sig')

        hku_info(f"策略滚动收益率已保存至: {strategy_file}")
        hku_info(f"基准滚动收益率已保存至: {benchmark_file}")

    # 7. 打印摘要信息
    hku_info("=" * 60)
    hku_info("滚动收益率导出摘要")
    hku_info("=" * 60)
    hku_info(f"基准指数: {benchmark_code}")
    hku_info(f"数据区间: {df.index[0]} ~ {df.index[-1]}")
    hku_info(f"滚动周期: {[f'{p}个月' for p in periods]}")
    hku_info(f"数据条数: 策略 {len(strategy_monthly)} 条, 基准 {len(benchmark_monthly)} 条")

    # 显示样例数据
    hku_info("-" * 40)
    hku_info("策略滚动收益率（前5条）:")
    hku_info(strategy_monthly.head().to_string(index=False))

    hku_info("-" * 40)
    hku_info("基准滚动收益率（前5条）:")
    hku_info(benchmark_monthly.head().to_string(index=False))

    hku_info("=" * 60)

    return result

def export_rolling_metrics(
    tm,
    query: Query,
    benchmark_code: str = "sh000300",
    periods: list = [1, 3, 6, 12],
    risk_free_rate: float = 0.03,
    output_path: str = None,
    save_csv: bool = True
) -> dict:
    """
    导出策略的滚动风险指标数据。

    该函数计算并导出不同时间窗口的滚动风险指标，包括：
    - 阿尔法（Alpha）：策略相对于基准的超额收益能力
    - 贝塔（Beta）：策略相对于基准的敏感度
    - 夏普比率（Sharpe Ratio）：风险调整后收益
    - 信息比率（Information Ratio）：超额收益的稳定性
    - 最大回撤（Max Drawdown）：最大损失幅度

    Args:
        tm: TradeManager 实例
        query: Query 实例，指定回测时间范围
        benchmark_code: 基准指数代码，默认 "sh000300"
        periods: 滚动周期列表（单位：月），默认 [1, 3, 6, 12]
        risk_free_rate: 无风险利率（年化），默认 0.03
        output_path: 输出目录路径，默认为 sm.tmpdir()
        save_csv: 是否保存 CSV 文件，默认 True

    Returns:
        dict: 包含滚动指标数据的字典
            - 'alpha_df': 滚动阿尔法 DataFrame
            - 'beta_df': 滚动贝塔 DataFrame
            - 'sharpe_df': 滚动夏普比率 DataFrame
            - 'ir_df': 滚动信息比率 DataFrame
            - 'max_drawdown_df': 滚动最大回撤 DataFrame

    Example:
        >>> pf.run(query)
        >>> metrics = export_rolling_metrics(tm, query, benchmark_code="sh000300")
        >>> print(metrics['alpha_df'].head())
    """
    from datetime import datetime
    import numpy as np

    result = {
        'alpha_df': None,
        'beta_df': None,
        'sharpe_df': None,
        'ir_df': None,
        'max_drawdown_df': None
    }

    # 1. 获取绩效曲线数据
    curves = export_performance_curves(tm, query, benchmark_code, save_csv=False)

    if not curves or curves.get('df') is None:
        hku_error("无法获取绩效曲线数据或 pandas 未安装")
        return result

    import pandas as pd

    df = curves['df'].copy()
    df['date'] = pd.to_datetime(df['date'])
    df = df.set_index('date')

    # 2. 计算累计净值
    df['strategy_nav'] = 1 + df['strategy_return'] / 100
    df['benchmark_nav'] = 1 + df['benchmark_return'] / 100

    # 3. 计算日收益率
    df['strategy_daily'] = df['strategy_nav'].pct_change()
    df['benchmark_daily'] = df['benchmark_nav'].pct_change()

    # 填充第一天的缺失值
    df.loc[df.index[0], 'strategy_daily'] = 0
    df.loc[df.index[0], 'benchmark_daily'] = 0

    # 4. 定义月份到交易日的映射
    month_to_days = {
        1: 21,
        3: 63,
        6: 126,
        12: 252
    }

    # 5. 计算滚动指标的辅助函数
    def calc_rolling_alpha_beta(strategy_returns, benchmark_returns, periods, month_to_days):
        """计算滚动阿尔法和贝塔"""
        alpha_df = pd.DataFrame(index=strategy_returns.index)
        beta_df = pd.DataFrame(index=strategy_returns.index)

        for period in periods:
            days = month_to_days.get(period, period * 21)
            col_name = f"{period}个月"

            # 使用滚动窗口计算
            def calc_alpha_beta(window_strat, window_bench):
                if len(window_strat) < 10:  # 最少需要10个数据点
                    return np.nan, np.nan
                
                # 计算协方差矩阵
                cov_matrix = np.cov(window_strat, window_bench)
                bench_var = np.var(window_bench)
                
                if bench_var == 0:
                    return np.nan, np.nan
                
                # Beta = Cov(Rp, Rb) / Var(Rb)
                beta = cov_matrix[0, 1] / bench_var
                
                # Alpha = Mean(Rp) - Beta * Mean(Rb)
                alpha = np.mean(window_strat) - beta * np.mean(window_bench)
                
                return alpha, beta

            alphas = []
            betas = []
            
            for i in range(len(strategy_returns)):
                if i < days - 1:
                    alphas.append(np.nan)
                    betas.append(np.nan)
                else:
                    window_strat = strategy_returns.iloc[i-days+1:i+1].values
                    window_bench = benchmark_returns.iloc[i-days+1:i+1].values
                    alpha, beta = calc_alpha_beta(window_strat, window_bench)
                    alphas.append(alpha)
                    betas.append(beta)
            
            alpha_df[col_name] = alphas
            beta_df[col_name] = betas

        return alpha_df, beta_df

    def calc_rolling_sharpe(returns, periods, month_to_days, rf_daily):
        """计算滚动夏普比率"""
        sharpe_df = pd.DataFrame(index=returns.index)

        for period in periods:
            days = month_to_days.get(period, period * 21)
            col_name = f"{period}个月"

            def calc_sharpe(window):
                if len(window) < 10:
                    return np.nan
                excess_return = np.mean(window) - rf_daily
                std_return = np.std(window, ddof=1)
                if std_return == 0:
                    return np.nan
                # 年化夏普比率
                return excess_return / std_return * np.sqrt(252)

            sharpe_df[col_name] = returns.rolling(window=days, min_periods=days).apply(calc_sharpe, raw=True)

        return sharpe_df

    def calc_rolling_ir(strategy_returns, benchmark_returns, periods, month_to_days):
        """计算滚动信息比率"""
        ir_df = pd.DataFrame(index=strategy_returns.index)

        for period in periods:
            days = month_to_days.get(period, period * 21)
            col_name = f"{period}个月"

            def calc_ir(window_strat, window_bench):
                if len(window_strat) < 10:
                    return np.nan
                
                # 超额收益
                excess = window_strat - window_bench
                mean_excess = np.mean(excess)
                std_excess = np.std(excess, ddof=1)
                
                if std_excess == 0:
                    return np.nan
                
                # 年化信息比率
                return mean_excess / std_excess * np.sqrt(252)

            ir_values = []
            for i in range(len(strategy_returns)):
                if i < days - 1:
                    ir_values.append(np.nan)
                else:
                    window_strat = strategy_returns.iloc[i-days+1:i+1].values
                    window_bench = benchmark_returns.iloc[i-days+1:i+1].values
                    ir_values.append(calc_ir(window_strat, window_bench))
            
            ir_df[col_name] = ir_values

        return ir_df

    def calc_rolling_max_drawdown(nav_series, periods, month_to_days):
        """计算滚动最大回撤"""
        mdd_df = pd.DataFrame(index=nav_series.index)

        for period in periods:
            days = month_to_days.get(period, period * 21)
            col_name = f"{period}个月"

            def calc_mdd(window):
                if len(window) < 5:
                    return np.nan
                
                # 计算窗口内的最大回撤
                cummax = np.maximum.accumulate(window)
                drawdown = (window - cummax) / cummax
                return np.min(drawdown)

            mdd_df[col_name] = nav_series.rolling(window=days, min_periods=days).apply(calc_mdd, raw=True)

        return mdd_df

    # 6. 计算各项滚动指标
    hku_info("正在计算滚动阿尔法和贝塔...")
    alpha_rolling, beta_rolling = calc_rolling_alpha_beta(
        df['strategy_daily'], df['benchmark_daily'], periods, month_to_days
    )

    hku_info("正在计算滚动夏普比率...")
    rf_daily = risk_free_rate / 252
    sharpe_rolling = calc_rolling_sharpe(
        df['strategy_daily'], periods, month_to_days, rf_daily
    )

    hku_info("正在计算滚动信息比率...")
    ir_rolling = calc_rolling_ir(
        df['strategy_daily'], df['benchmark_daily'], periods, month_to_days
    )

    hku_info("正在计算滚动最大回撤...")
    mdd_rolling = calc_rolling_max_drawdown(
        df['strategy_nav'], periods, month_to_days
    )

    # 7. 格式化输出 - 按月聚合
    def format_monthly(rolling_df, periods):
        """格式化为月度数据"""
        monthly = rolling_df.resample('ME').last()
        monthly.index = monthly.index.strftime('%Y-%m')
        monthly = monthly.reset_index()
        monthly.columns = ['日期'] + [f'{p}个月' for p in periods]
        return monthly

    alpha_monthly = format_monthly(alpha_rolling, periods)
    beta_monthly = format_monthly(beta_rolling, periods)
    sharpe_monthly = format_monthly(sharpe_rolling, periods)
    ir_monthly = format_monthly(ir_rolling, periods)
    mdd_monthly = format_monthly(mdd_rolling, periods)

    result['alpha_df'] = alpha_monthly
    result['beta_df'] = beta_monthly
    result['sharpe_df'] = sharpe_monthly
    result['ir_df'] = ir_monthly
    result['max_drawdown_df'] = mdd_monthly

    # 8. 保存 CSV 文件
    if save_csv:
        if output_path is None:
            output_path = sm.tmpdir()

        os.makedirs(output_path, exist_ok=True)

        files = {
            'rolling_alpha.csv': alpha_monthly,
            'rolling_beta.csv': beta_monthly,
            'rolling_sharpe.csv': sharpe_monthly,
            'rolling_ir.csv': ir_monthly,
            'rolling_max_drawdown.csv': mdd_monthly
        }

        for filename, data in files.items():
            filepath = os.path.join(output_path, filename)
            data.to_csv(filepath, index=False, encoding='utf-8-sig')
            hku_info(f"已保存: {filepath}")

    # 9. 打印摘要信息
    hku_info("=" * 60)
    hku_info("滚动指标导出摘要")
    hku_info("=" * 60)
    hku_info(f"基准指数: {benchmark_code}")
    hku_info(f"数据区间: {df.index[0]} ~ {df.index[-1]}")
    hku_info(f"滚动周期: {[f'{p}个月' for p in periods]}")
    hku_info(f"无风险利率: {risk_free_rate:.2%}")

    # 显示样例数据
    hku_info("-" * 40)
    hku_info("滚动阿尔法（前5条）:")
    hku_info(alpha_monthly.head().to_string(index=False))

    hku_info("-" * 40)
    hku_info("滚动贝塔（前5条）:")
    hku_info(beta_monthly.head().to_string(index=False))

    hku_info("-" * 40)
    hku_info("滚动夏普比率（前5条）:")
    hku_info(sharpe_monthly.head().to_string(index=False))

    hku_info("-" * 40)
    hku_info("滚动信息比率（前5条）:")
    hku_info(ir_monthly.head().to_string(index=False))

    hku_info("-" * 40)
    hku_info("滚动最大回撤（前5条）:")
    hku_info(mdd_monthly.head().to_string(index=False))

    hku_info("=" * 60)

    return result

def export_stock_bs_points(
    tm,
    query: Query,
    output_path: str = None,
    save_csv: bool = True,
    ktype=None,
    include_pre_days: int = 20,
    include_post_days: int = 20
) -> dict:
    """
    导出所有持有过股票的买卖点K线数据。

    该函数从交易记录中提取所有买卖点，并导出每只股票的K线数据，
    同时标记买入点（B）和卖出点（S），便于在图表上绘制BS点。

    Args:
        tm: TradeManager 实例
        query: Query 实例，指定回测时间范围
        output_path: 输出目录路径，默认为 sm.tmpdir()
        save_csv: 是否保存 CSV 文件，默认 True
        ktype: K线类型，默认为日线
        include_pre_days: 买卖点前包含的交易日数量，默认 20
        include_post_days: 买卖点后包含的交易日数量，默认 20

    Returns:
        dict: 包含买卖点K线数据的字典
            - 'stocks': 股票代码列表
            - 'bs_data': 每只股票的买卖点数据字典
            - 'files': 生成的文件列表

    Example:
        >>> pf.run(query)
        >>> bs_data = export_stock_bs_points(tm, query, output_path="/path/to/output")
        >>> print(bs_data['stocks'])
    """
    import os
    import pandas as pd
    from datetime import datetime

    result = {
        'stocks': [],
        'bs_data': {},
        'files': []
    }

    # 1. 获取所有交易记录
    trade_list = tm.get_trade_list()
    if len(trade_list) == 0:
        hku_warn("交易记录为空，无法导出买卖点数据")
        return result

    # 2. 按股票分组交易记录
    stock_trades = {}
    for trade in trade_list:
        stock_code = trade.stock.market_code
        if stock_code not in stock_trades:
            stock_trades[stock_code] = {
                'stock': trade.stock,
                'buys': [],
                'sells': []
            }
        
        if trade.business.name == 'BUY':
            stock_trades[stock_code]['buys'].append({
                'datetime': trade.datetime,
                'price': trade.real_price,
                'number': trade.number,
                'cost': trade.cost.total if trade.cost else 0.0
            })
        elif trade.business.name == 'SELL':
            stock_trades[stock_code]['sells'].append({
                'datetime': trade.datetime,
                'price': trade.real_price,
                'number': trade.number,
                'cost': trade.cost.total if trade.cost else 0.0
            })

    hku_info(f"找到 {len(stock_trades)} 只股票的交易记录")

    # 3. 确定输出路径
    if output_path is None:
        output_path = sm.tmpdir()
    
    os.makedirs(output_path, exist_ok=True)
    
    # 创建子目录存放股票K线
    bs_dir = os.path.join(output_path, "stock_bs_points")
    os.makedirs(bs_dir, exist_ok=True)

    # 4. 获取回测时间范围
    start_date = query.start_datetime
    end_date = query.end_datetime

    # 5. 为每只股票导出K线数据
    for stock_code, trade_info in stock_trades.items():
        stock = trade_info['stock']
        buys = trade_info['buys']
        sells = trade_info['sells']

        if len(buys) == 0 and len(sells) == 0:
            continue

        try:
            # 获取K线数据 - 使用扩展的时间范围
            # 找最早的交易日期和最晚的交易日期
            all_dates = [t['datetime'] for t in buys + sells]
            if len(all_dates) == 0:
                continue
            
            # 找到首个买入点日期
            first_buy_date = None
            if len(buys) > 0:
                first_buy_date = min(b['datetime'] for b in buys)
            
            # 找到最后一个买入或卖出点日期
            last_trade_date = max(all_dates)
            
            # 计算查询起始日期：首个买点前两周
            if first_buy_date is not None:
                # 往前推两周（14个自然日）
                query_start_date = first_buy_date - TimeDelta(days=14)
            else:
                # 没有买入点，使用最早的交易日期
                query_start_date = min(all_dates)
            
            # 计算查询结束日期：最后一个买卖点后两周
            query_end_date = last_trade_date + TimeDelta(days=14)

            # 构建查询 - 使用默认日线类型
            actual_ktype = ktype if ktype is not None else Query.DAY
            bs_query = Query(query_start_date, query_end_date, actual_ktype)
            kdata = stock.get_kdata(bs_query)

            if len(kdata) == 0:
                hku_warn(f"股票 {stock_code} K线数据为空，跳过")
                continue

            # 构建K线数据列表
            kline_data = []
            for i, k in enumerate(kdata):
                k_date = k.datetime
                
                # 判断是否为买入点或卖出点
                bs_point = ''
                
                # 检查买入点
                for buy in buys:
                    buy_date = buy['datetime']
                    # 日线级别比较日期（忽略时分秒）
                    if actual_ktype == Query.DAY or actual_ktype == 'DAY':
                        if k_date.year == buy_date.year and \
                           k_date.month == buy_date.month and \
                           k_date.day == buy_date.day:
                            bs_point = 'B'
                            break
                    else:
                        # 其他周期精确匹配
                        if k_date == buy_date:
                            bs_point = 'B'
                            break
                
                # 检查卖出点（如果没有标记为买入点）
                if bs_point == '':
                    for sell in sells:
                        sell_date = sell['datetime']
                        if actual_ktype == Query.DAY or actual_ktype == 'DAY':
                            if k_date.year == sell_date.year and \
                               k_date.month == sell_date.month and \
                               k_date.day == sell_date.day:
                                bs_point = 'S'
                                break
                        else:
                            if k_date == sell_date:
                                bs_point = 'S'
                                break

                kline_data.append({
                    'date': str(k_date),
                    'open': float(k.open),
                    'high': float(k.high),
                    'low': float(k.low),
                    'close': float(k.close),
                    'volume': float(k.volume) if k.volume else 0.0,
                    'amount': float(k.amount) if k.amount else 0.0,
                    'bs_point': bs_point
                })

            # 转换为DataFrame
            df = pd.DataFrame(kline_data)

            # 保存为CSV
            if save_csv:
                csv_file = os.path.join(bs_dir, f"{stock_code}.csv")
                df.to_csv(csv_file, index=False, encoding='utf-8-sig')
                result['files'].append(csv_file)
                hku_info(f"已保存: {csv_file}")

            # 保存到结果
            result['stocks'].append(stock_code)
            result['bs_data'][stock_code] = {
                'stock_name': stock.name,
                'stock_code': stock_code,
                'buy_count': len(buys),
                'sell_count': len(sells),
                'data': df
            }

        except Exception as e:
            hku_error(f"处理股票 {stock_code} 时出错: {e}")
            continue

    # 6. 生成买卖点汇总文件
    if save_csv and len(result['stocks']) > 0:
        summary_data = []
        for stock_code in result['stocks']:
            bs_info = result['bs_data'][stock_code]
            summary_data.append({
                'stock_code': stock_code,
                'stock_name': bs_info['stock_name'],
                'buy_count': bs_info['buy_count'],
                'sell_count': bs_info['sell_count'],
                'file': f"{stock_code}.csv"
            })
        
        summary_df = pd.DataFrame(summary_data)
        summary_file = os.path.join(bs_dir, "_summary.csv")
        summary_df.to_csv(summary_file, index=False, encoding='utf-8-sig')
        result['files'].append(summary_file)
        
        # 同时保存一份详细的买卖记录
        detail_data = []
        for stock_code, trade_info in stock_trades.items():
            for buy in trade_info['buys']:
                detail_data.append({
                    'stock_code': stock_code,
                    'stock_name': trade_info['stock'].name,
                    'type': 'BUY',
                    'datetime': str(buy['datetime']),
                    'price': buy['price'],
                    'number': buy['number'],
                    'cost': buy['cost']
                })
            for sell in trade_info['sells']:
                detail_data.append({
                    'stock_code': stock_code,
                    'stock_name': trade_info['stock'].name,
                    'type': 'SELL',
                    'datetime': str(sell['datetime']),
                    'price': sell['price'],
                    'number': sell['number'],
                    'cost': sell['cost']
                })
        
        if detail_data:
            detail_df = pd.DataFrame(detail_data)
            detail_file = os.path.join(bs_dir, "_trade_records.csv")
            detail_df.to_csv(detail_file, index=False, encoding='utf-8-sig')
            result['files'].append(detail_file)

    # 7. 打印摘要信息
    hku_info("=" * 60)
    hku_info("买卖点K线数据导出摘要")
    hku_info("=" * 60)
    hku_info(f"输出目录: {bs_dir}")
    hku_info(f"股票数量: {len(result['stocks'])}")
    hku_info(f"生成文件: {len(result['files'])}")
    hku_info("-" * 40)
    
    total_buys = sum(result['bs_data'][s]['buy_count'] for s in result['stocks'])
    total_sells = sum(result['bs_data'][s]['sell_count'] for s in result['stocks'])
    hku_info(f"总买入次数: {total_buys}")
    hku_info(f"总卖出次数: {total_sells}")
    hku_info("=" * 60)

    return result

def export_all(
    tm,
    query: Query,
    output_dir: str,
    backtest_name: str,
    benchmark_code: str = "sh000300",
    risk_free_rate: float = 0.03,
    stock_list: list = None,
    rolling_periods: list = [1, 3, 6, 12],
    enable_performance_curves: bool = True,
    enable_returns_data: bool = True,
    enable_daily_positions: bool = True,
    enable_performance_metrics: bool = True,
    enable_rolling_returns: bool = True,
    enable_rolling_metrics: bool = True,
    enable_stock_bs_points: bool = True,
) -> dict:
    """
    一次性导出所有回测数据到指定目录。

    该函数会创建一个子目录（命名格式：回测名字_日期），并导出所有数据：
    - 绩效曲线数据（CSV）
    - 策略/基准收益率数据（JSON）
    - 每日持仓概况（JSON）
    - 绩效指标（JSON）
    - 滚动收益率（CSV）
    - 滚动风险指标（CSV）
    - 股票买卖点K线数据（CSV）

    Args:
        tm: TradeManager 实例
        query: Query 实例，指定回测时间范围
        output_dir: 输出父目录路径
        backtest_name: 回测名称，用于命名子目录
        benchmark_code: 基准指数代码，默认 "sh000300"
        risk_free_rate: 无风险利率（年化），默认 0.03
        stock_list: 股票列表，用于导出持仓。如果为 None，自动从交易记录提取
        rolling_periods: 滚动周期列表（单位：月），默认 [1, 3, 6, 12]
        enable_performance_curves: 是否导出绩效曲线，默认 True
        enable_returns_data: 是否导出收益率数据，默认 True
        enable_daily_positions: 是否导出每日持仓，默认 True
        enable_performance_metrics: 是否导出绩效指标，默认 True
        enable_rolling_returns: 是否导出滚动收益率，默认 True
        enable_rolling_metrics: 是否导出滚动风险指标，默认 True
        enable_stock_bs_points: 是否导出股票买卖点K线数据，默认 True

    Returns:
        dict: 包含所有导出结果的字典
            - 'output_path': 实际输出目录
            - 'performance_curves': 绩效曲线数据
            - 'returns_data': 收益率数据
            - 'daily_positions': 每日持仓数据
            - 'performance_metrics': 绩效指标
            - 'rolling_returns': 滚动收益率数据
            - 'rolling_metrics': 滚动风险指标数据
            - 'stock_bs_points': 股票买卖点K线数据
            - 'export_summary': 导出摘要信息

    Example:
        >>> pf.run(query)
        >>> result = export_all(
        ...     tm, query,
        ...     output_dir="/path/to/output",
        ...     backtest_name="my_strategy",
        ...     benchmark_code="sh000300"
        ... )
        >>> print(f"数据已导出至: {result['output_path']}")
    """
    from datetime import datetime
    import os

    result = {
        'output_path': None,
        'performance_curves': None,
        'returns_data': None,
        'daily_positions': None,
        'performance_metrics': None,
        'rolling_returns': None,
        'rolling_metrics': None,
        'stock_bs_points': None,
        'export_summary': {}
    }

    # 1. 创建输出子目录
    current_date = datetime.now().strftime('%Y%m%d')
    subdir_name = f"{backtest_name}_{current_date}"
    output_path = os.path.join(output_dir, subdir_name)
    os.makedirs(output_path, exist_ok=True)
    result['output_path'] = output_path

    hku_info("=" * 70)
    hku_info("开始导出所有回测数据")
    hku_info("=" * 70)
    hku_info(f"回测名称: {backtest_name}")
    hku_info(f"输出目录: {output_path}")
    hku_info(f"基准指数: {benchmark_code}")
    hku_info(f"无风险利率: {risk_free_rate:.2%}")

    export_summary = {
        'backtest_name': backtest_name,
        'output_path': output_path,
        'benchmark_code': benchmark_code,
        'export_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'files': []
    }

    # 2. 导出绩效曲线
    if enable_performance_curves:
        hku_info("-" * 50)
        hku_info("[1/7] 导出绩效曲线...")
        try:
            curves = export_performance_curves(
                tm, query,
                benchmark_code=benchmark_code,
                output_path=output_path,
                save_csv=True
            )
            result['performance_curves'] = curves
            export_summary['files'].append('performance_curves_*.csv')
            hku_info("✓ 绩效曲线导出完成")
        except Exception as e:
            hku_error(f"✗ 绩效曲线导出失败: {e}")

    # 3. 导出收益率数据
    if enable_returns_data:
        hku_info("-" * 50)
        hku_info("[2/7] 导出收益率数据...")
        try:
            returns = export_returns_data(
                tm, query,
                benchmark_code=benchmark_code,
                output_path=output_path,
                save_json=True
            )
            result['returns_data'] = returns
            export_summary['files'].extend([
                'strategy_returns_*.json',
                'benchmark_returns_*.json'
            ])
            hku_info("✓ 收益率数据导出完成")
        except Exception as e:
            hku_error(f"✗ 收益率数据导出失败: {e}")

    # 4. 导出每日持仓
    if enable_daily_positions:
        hku_info("-" * 50)
        hku_info("[3/7] 导出每日持仓概况...")
        try:
            positions = export_daily_positions(
                tm, query,
                stock_list=stock_list,
                output_path=output_path,
                save_json=True
            )
            result['daily_positions'] = positions
            export_summary['files'].append('daily_positions.json')
            hku_info("✓ 每日持仓导出完成")
        except Exception as e:
            hku_error(f"✗ 每日持仓导出失败: {e}")

    # 5. 导出绩效指标
    if enable_performance_metrics:
        hku_info("-" * 50)
        hku_info("[4/7] 导出绩效指标...")
        try:
            metrics = export_performance_metrics(
                tm, query,
                benchmark_code=benchmark_code,
                risk_free_rate=risk_free_rate,
                output_path=output_path,
                save_json=True
            )
            result['performance_metrics'] = metrics
            export_summary['files'].append('performance_metrics.json')
            hku_info("✓ 绩效指标导出完成")
        except Exception as e:
            hku_error(f"✗ 绩效指标导出失败: {e}")

    # 6. 导出滚动收益率
    if enable_rolling_returns:
        hku_info("-" * 50)
        hku_info("[5/7] 导出滚动收益率...")
        try:
            rolling_ret = export_rolling_returns(
                tm, query,
                benchmark_code=benchmark_code,
                periods=rolling_periods,
                output_path=output_path,
                save_csv=True
            )
            result['rolling_returns'] = rolling_ret
            export_summary['files'].extend([
                'strategy_rolling_returns.csv',
                'benchmark_rolling_returns.csv'
            ])
            hku_info("✓ 滚动收益率导出完成")
        except Exception as e:
            hku_error(f"✗ 滚动收益率导出失败: {e}")

    # 7. 导出滚动风险指标
    if enable_rolling_metrics:
        hku_info("-" * 50)
        hku_info("[6/7] 导出滚动风险指标...")
        try:
            rolling_metrics = export_rolling_metrics(
                tm, query,
                benchmark_code=benchmark_code,
                periods=rolling_periods,
                risk_free_rate=risk_free_rate,
                output_path=output_path,
                save_csv=True
            )
            result['rolling_metrics'] = rolling_metrics
            export_summary['files'].extend([
                'rolling_alpha.csv',
                'rolling_beta.csv',
                'rolling_sharpe.csv',
                'rolling_ir.csv',
                'rolling_max_drawdown.csv'
            ])
            hku_info("✓ 滚动风险指标导出完成")
        except Exception as e:
            hku_error(f"✗ 滚动风险指标导出失败: {e}")

    # 8. 导出股票买卖点K线数据
    if enable_stock_bs_points:
        hku_info("-" * 50)
        hku_info("[7/7] 导出股票买卖点K线数据...")
        try:
            bs_points = export_stock_bs_points(
                tm, query,
                output_path=output_path,
                save_csv=True
            )
            result['stock_bs_points'] = bs_points
            export_summary['files'].append('stock_bs_points/')
            hku_info("✓ 股票买卖点K线数据导出完成")
        except Exception as e:
            hku_error(f"✗ 股票买卖点K线数据导出失败: {e}")

    # 9. 保存导出摘要
    import json
    summary_file = os.path.join(output_path, "export_summary.json")
    with open(summary_file, 'w', encoding='utf-8') as f:
        json.dump(export_summary, f, ensure_ascii=False, indent=2)

    result['export_summary'] = export_summary

    # 10. 列出所有导出的文件
    hku_info("=" * 70)
    hku_info("导出完成！")
    hku_info("=" * 70)
    hku_info(f"输出目录: {output_path}")
    hku_info("-" * 50)
    hku_info("导出的文件列表:")

    try:
        files = os.listdir(output_path)
        files.sort()
        for f in files:
            filepath = os.path.join(output_path, f)
            if os.path.isfile(filepath):
                size = os.path.getsize(filepath)
                hku_info(f"  - {f} ({size:,} bytes)")
    except Exception:
        pass

    hku_info("=" * 70)

    return result
