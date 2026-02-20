"""买卖点数据解析器：解析 stock_bs_points 目录下的数据"""

import csv
from pathlib import Path
from typing import Optional

from .csv_parser import _safe_float, _read_csv, parse_kline_csv


def parse_bs_summary(backtest_path: Path) -> Optional[list[dict]]:
    """
    解析 stock_bs_points/_summary.csv
    返回格式：[{stock_code, stock_name, buy_count, sell_count, file}, ...]
    """
    filepath = backtest_path / 'stock_bs_points' / '_summary.csv'
    rows = _read_csv(filepath)
    if rows is None:
        return None

    result = []
    for row in rows:
        result.append({
            'stock_code': row.get('stock_code', ''),
            'stock_name': row.get('stock_name', ''),
            'buy_count': int(row.get('buy_count', 0)),
            'sell_count': int(row.get('sell_count', 0)),
            'file': row.get('file', ''),
        })
    return result


def parse_trade_records(backtest_path: Path) -> Optional[list[dict]]:
    """
    解析 stock_bs_points/_trade_records.csv
    返回格式：[{stock_code, stock_name, type, datetime, price, number, cost}, ...]
    """
    filepath = backtest_path / 'stock_bs_points' / '_trade_records.csv'
    rows = _read_csv(filepath)
    if rows is None:
        return None

    result = []
    for row in rows:
        result.append({
            'stock_code': row.get('stock_code', ''),
            'stock_name': row.get('stock_name', ''),
            'type': row.get('type', ''),
            'datetime': row.get('datetime', ''),
            'price': _safe_float(row.get('price', '')),
            'number': _safe_float(row.get('number', '')),
            'cost': _safe_float(row.get('cost', '')),
        })
    return result


def parse_stock_kline(backtest_path: Path, stock_code: str) -> Optional[list[dict]]:
    """
    解析指定股票的 K 线 CSV（含 BS 标记）
    stock_code: 如 'SH600036' 或 'sz000001'
    """
    filepath = backtest_path / 'stock_bs_points' / f'{stock_code}.csv'
    if not filepath.exists():
        # 尝试大小写变体
        upper = backtest_path / 'stock_bs_points' / f'{stock_code.upper()}.csv'
        lower = backtest_path / 'stock_bs_points' / f'{stock_code.lower()}.csv'
        if upper.exists():
            filepath = upper
        elif lower.exists():
            filepath = lower
        else:
            return None
    return parse_kline_csv(filepath)


def list_stock_files(backtest_path: Path) -> list[str]:
    """列出 stock_bs_points 目录下所有股票 K 线文件（排除 _summary.csv 和 _trade_records.csv）"""
    bs_dir = backtest_path / 'stock_bs_points'
    if not bs_dir.exists():
        return []
    return [
        f.stem for f in bs_dir.iterdir()
        if f.suffix == '.csv' and not f.name.startswith('_')
    ]


def get_trades_data(backtest_path: Path) -> dict:
    """获取完整的交易数据（汇总 + 交易记录）"""
    return {
        'summary': parse_bs_summary(backtest_path),
        'trade_records': parse_trade_records(backtest_path),
        'stock_files': list_stock_files(backtest_path),
    }
