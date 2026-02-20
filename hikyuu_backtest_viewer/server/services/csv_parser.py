"""CSV 解析器：解析绩效曲线、滚动指标、K 线等 CSV 文件"""

import csv
import math
from pathlib import Path
from typing import Optional


def _safe_float(value: str) -> Optional[float]:
    """安全转换浮点数，处理 NaN 和空值"""
    if not value or value.strip() == '' or value.strip().lower() == 'nan':
        return None
    try:
        v = float(value)
        if math.isnan(v) or math.isinf(v):
            return None
        return v
    except (ValueError, TypeError):
        return None


def _read_csv(filepath: Path) -> Optional[list[dict]]:
    """读取 CSV 文件并返回字典列表"""
    if not filepath.exists():
        return None
    try:
        with open(filepath, 'r', encoding='utf-8-sig') as f:
            reader = csv.DictReader(f)
            return list(reader)
    except Exception:
        return None


def parse_performance_curves(backtest_path: Path, benchmark_code: str = None) -> Optional[list[dict]]:
    """
    解析绩效曲线 CSV
    返回格式：[{date, strategy_return, benchmark_return, excess_return, market_value, cash, total_assets}, ...]
    """
    # 查找文件
    if benchmark_code:
        filepath = backtest_path / f'performance_curves_{benchmark_code}.csv'
    else:
        # 自动查找
        files = list(backtest_path.glob('performance_curves_*.csv'))
        if not files:
            return None
        filepath = files[0]

    rows = _read_csv(filepath)
    if rows is None:
        return None

    result = []
    for row in rows:
        result.append({
            'date': row.get('date', ''),
            'strategy_return': _safe_float(row.get('strategy_return', '')),
            'benchmark_return': _safe_float(row.get('benchmark_return', '')),
            'excess_return': _safe_float(row.get('excess_return', '')),
            'market_value': _safe_float(row.get('market_value', '')),
            'cash': _safe_float(row.get('cash', '')),
            'total_assets': _safe_float(row.get('total_assets', '')),
        })
    return result


def parse_rolling_csv(filepath: Path) -> Optional[list[dict]]:
    """
    解析滚动指标 CSV（通用格式：日期,1个月,3个月,6个月,12个月）
    返回格式：[{date, "1m", "3m", "6m", "12m"}, ...]
    """
    if not filepath.exists():
        return None

    try:
        with open(filepath, 'r', encoding='utf-8-sig') as f:
            reader = csv.reader(f)
            header = next(reader)  # 读取表头

            # 映射中文列名到英文键名
            period_map = {
                '1个月': '1m',
                '3个月': '3m',
                '6个月': '6m',
                '12个月': '12m',
            }

            result = []
            for row_data in reader:
                if not row_data or not row_data[0].strip():
                    continue
                item = {'date': row_data[0].strip()}
                for i, col_name in enumerate(header[1:], 1):
                    key = period_map.get(col_name.strip(), col_name.strip())
                    item[key] = _safe_float(row_data[i]) if i < len(row_data) else None
                result.append(item)
            return result
    except Exception:
        return None


def parse_all_rolling(backtest_path: Path) -> dict:
    """解析所有滚动指标 CSV，返回完整的滚动数据字典"""
    rolling_files = {
        'strategy_rolling_returns': 'strategy_rolling_returns.csv',
        'benchmark_rolling_returns': 'benchmark_rolling_returns.csv',
        'rolling_alpha': 'rolling_alpha.csv',
        'rolling_beta': 'rolling_beta.csv',
        'rolling_sharpe': 'rolling_sharpe.csv',
        'rolling_ir': 'rolling_ir.csv',
        'rolling_max_drawdown': 'rolling_max_drawdown.csv',
    }

    result = {}
    for key, filename in rolling_files.items():
        data = parse_rolling_csv(backtest_path / filename)
        result[key] = data  # 可能为 None（文件不存在）
    return result


def parse_kline_csv(filepath: Path) -> Optional[list[dict]]:
    """
    解析个股 K 线 CSV（含 BS 标记）
    返回格式：[{date, open, high, low, close, volume, amount, bs_point}, ...]
    """
    rows = _read_csv(filepath)
    if rows is None:
        return None

    result = []
    for row in rows:
        result.append({
            'date': row.get('date', ''),
            'open': _safe_float(row.get('open', '')),
            'high': _safe_float(row.get('high', '')),
            'low': _safe_float(row.get('low', '')),
            'close': _safe_float(row.get('close', '')),
            'volume': _safe_float(row.get('volume', '')),
            'amount': _safe_float(row.get('amount', '')),
            'bs_point': row.get('bs_point', '').strip(),
        })
    return result
