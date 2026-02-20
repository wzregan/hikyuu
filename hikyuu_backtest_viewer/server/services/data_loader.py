"""数据加载器：扫描数据目录，发现所有有效回测文件夹"""

import os
import re
import json
from pathlib import Path
from typing import Optional

from .json_parser import parse_export_summary, parse_performance_metrics
from .csv_parser import parse_performance_curves, parse_rolling_csv
from .bs_points_parser import parse_bs_summary


# 匹配回测目录名称模式：{name}_{YYYYMMDD}
BACKTEST_DIR_PATTERN = re.compile(r'^(.+)_(\d{8})$')


class BacktestInfo:
    """单个回测的信息"""

    def __init__(self, path: Path):
        self.path = path
        self.dir_name = path.name
        match = BACKTEST_DIR_PATTERN.match(self.dir_name)
        if match:
            self.name = match.group(1)
            self.date = match.group(2)
        else:
            self.name = self.dir_name
            self.date = ""

        # 懒加载的摘要信息
        self._summary: Optional[dict] = None
        self._metrics: Optional[dict] = None

    @property
    def summary(self) -> Optional[dict]:
        """获取导出摘要"""
        if self._summary is None:
            self._summary = parse_export_summary(self.path)
        return self._summary

    @property
    def benchmark_code(self) -> str:
        """获取基准代码"""
        summary = self.summary
        if summary and 'benchmark_code' in summary:
            return summary['benchmark_code']
        # 尝试从文件名推断
        for f in self.path.iterdir():
            if f.name.startswith('performance_curves_') and f.suffix == '.csv':
                return f.stem.replace('performance_curves_', '')
        return 'sh000300'

    def get_preview(self) -> dict:
        """获取回测预览信息（用于列表展示）"""
        preview = {
            'name': self.dir_name,
            'backtest_name': self.name,
            'date': self.date,
            'benchmark_code': self.benchmark_code,
            'path': str(self.path),
        }

        # 读取摘要信息
        summary = self.summary
        if summary:
            preview['export_time'] = summary.get('export_time', '')

        # 读取核心指标预览
        metrics = parse_performance_metrics(self.path)
        if metrics:
            rm = metrics.get('return_metrics', {})
            risk = metrics.get('risk_metrics', {})
            ra = metrics.get('risk_adjusted_metrics', {})
            trading = metrics.get('trading_metrics', {})
            sm = metrics.get('summary', {})
            meta = metrics.get('metadata', {})

            preview['metrics_preview'] = {
                'strategy_return': rm.get('strategy_return'),
                'annualized_return': rm.get('annualized_return'),
                'benchmark_return': rm.get('benchmark_return'),
                'excess_return': rm.get('excess_return'),
                'max_drawdown': risk.get('max_drawdown'),
                'sharpe_ratio': ra.get('sharpe_ratio'),
                'init_cash': sm.get('init_cash'),
                'final_assets': sm.get('final_assets'),
                'total_profit': sm.get('total_profit'),
                'start_date': meta.get('start_date', ''),
                'end_date': meta.get('end_date', ''),
                'total_days': meta.get('total_days'),
            }
        else:
            preview['metrics_preview'] = None

        return preview


class DataLoader:
    """数据加载器：管理所有回测数据目录"""

    def __init__(self, data_dir: str):
        self.data_dir = Path(data_dir)
        self._backtests: dict[str, BacktestInfo] = {}
        self.scan()

    def scan(self):
        """扫描数据目录，发现所有有效回测文件夹"""
        self._backtests.clear()
        if not self.data_dir.exists():
            return

        for item in sorted(self.data_dir.iterdir()):
            if not item.is_dir():
                continue
            # 检查是否是有效的回测目录（包含至少一个关键文件）
            has_key_file = any([
                (item / 'export_summary.json').exists(),
                (item / 'performance_metrics.json').exists(),
                any(item.glob('performance_curves_*.csv')),
            ])
            if has_key_file:
                self._backtests[item.name] = BacktestInfo(item)

    def list_backtests(self) -> list[dict]:
        """返回所有回测的摘要列表"""
        return [bt.get_preview() for bt in self._backtests.values()]

    def get_backtest(self, name: str) -> Optional[BacktestInfo]:
        """根据目录名获取回测信息"""
        return self._backtests.get(name)

    def has_backtest(self, name: str) -> bool:
        """检查回测是否存在"""
        return name in self._backtests
