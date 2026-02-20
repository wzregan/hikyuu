"""JSON 解析器：解析各类 JSON 数据文件"""

import json
from pathlib import Path
from typing import Optional


def _read_json(filepath: Path) -> Optional[dict]:
    """安全读取 JSON 文件"""
    if not filepath.exists():
        return None
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return None


def parse_export_summary(backtest_path: Path) -> Optional[dict]:
    """解析 export_summary.json"""
    return _read_json(backtest_path / 'export_summary.json')


def parse_performance_metrics(backtest_path: Path) -> Optional[dict]:
    """解析 performance_metrics.json"""
    return _read_json(backtest_path / 'performance_metrics.json')


def parse_daily_positions(backtest_path: Path) -> Optional[dict]:
    """解析 daily_positions.json"""
    return _read_json(backtest_path / 'daily_positions.json')


def parse_strategy_returns(backtest_path: Path, benchmark_code: str = None) -> Optional[dict]:
    """解析 strategy_returns_{benchmark_code}.json"""
    if benchmark_code:
        filepath = backtest_path / f'strategy_returns_{benchmark_code}.json'
    else:
        files = list(backtest_path.glob('strategy_returns_*.json'))
        if not files:
            return None
        filepath = files[0]
    return _read_json(filepath)


def parse_benchmark_returns(backtest_path: Path, benchmark_code: str = None) -> Optional[dict]:
    """解析 benchmark_returns_{benchmark_code}.json"""
    if benchmark_code:
        filepath = backtest_path / f'benchmark_returns_{benchmark_code}.json'
    else:
        files = list(backtest_path.glob('benchmark_returns_*.json'))
        if not files:
            return None
        filepath = files[0]
    return _read_json(filepath)
