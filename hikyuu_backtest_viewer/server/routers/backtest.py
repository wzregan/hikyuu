"""回测数据 API 路由"""

from fastapi import APIRouter, HTTPException, Request
from typing import Optional

from services.csv_parser import parse_performance_curves, parse_all_rolling
from services.json_parser import (
    parse_export_summary,
    parse_performance_metrics,
    parse_daily_positions,
    parse_strategy_returns,
    parse_benchmark_returns,
)
from services.bs_points_parser import get_trades_data, parse_stock_kline

router = APIRouter(prefix="/api/backtests", tags=["backtests"])


def _get_loader(request: Request):
    """从 app state 获取数据加载器"""
    return request.app.state.data_loader


def _get_backtest_or_404(request: Request, name: str):
    """获取回测信息，不存在时抛出 404"""
    loader = _get_loader(request)
    bt = loader.get_backtest(name)
    if bt is None:
        raise HTTPException(status_code=404, detail=f"回测 '{name}' 不存在")
    return bt


@router.get("")
async def list_backtests(request: Request):
    """获取所有回测列表"""
    loader = _get_loader(request)
    return {"backtests": loader.list_backtests()}


@router.post("/rescan")
async def rescan_backtests(request: Request):
    """重新扫描数据目录，发现新导出的回测数据"""
    loader = _get_loader(request)
    loader.scan()
    return {"backtests": loader.list_backtests()}


@router.get("/{name}")
async def get_backtest_detail(request: Request, name: str):
    """获取回测完整详情"""
    bt = _get_backtest_or_404(request, name)
    benchmark = bt.benchmark_code

    return {
        "name": bt.dir_name,
        "backtest_name": bt.name,
        "date": bt.date,
        "benchmark_code": benchmark,
        "export_summary": parse_export_summary(bt.path),
        "performance_metrics": parse_performance_metrics(bt.path),
        "performance_curves": parse_performance_curves(bt.path, benchmark),
        "strategy_returns": parse_strategy_returns(bt.path, benchmark),
        "benchmark_returns": parse_benchmark_returns(bt.path, benchmark),
        "daily_positions": parse_daily_positions(bt.path),
        "rolling": parse_all_rolling(bt.path),
        "trades": get_trades_data(bt.path),
    }


@router.get("/{name}/performance_curves")
async def get_performance_curves(request: Request, name: str):
    """获取绩效曲线数据"""
    bt = _get_backtest_or_404(request, name)
    data = parse_performance_curves(bt.path, bt.benchmark_code)
    return {"performance_curves": data}


@router.get("/{name}/returns")
async def get_returns(request: Request, name: str):
    """获取策略/基准收益率数据"""
    bt = _get_backtest_or_404(request, name)
    benchmark = bt.benchmark_code
    return {
        "strategy_returns": parse_strategy_returns(bt.path, benchmark),
        "benchmark_returns": parse_benchmark_returns(bt.path, benchmark),
    }


@router.get("/{name}/positions")
async def get_positions(request: Request, name: str):
    """获取每日持仓数据"""
    bt = _get_backtest_or_404(request, name)
    data = parse_daily_positions(bt.path)
    return {"daily_positions": data}


@router.get("/{name}/rolling")
async def get_rolling(request: Request, name: str):
    """获取所有滚动指标数据"""
    bt = _get_backtest_or_404(request, name)
    data = parse_all_rolling(bt.path)
    return {"rolling": data}


@router.get("/{name}/trades")
async def get_trades(request: Request, name: str):
    """获取交易记录与买卖汇总"""
    bt = _get_backtest_or_404(request, name)
    data = get_trades_data(bt.path)
    return {"trades": data}


@router.get("/{name}/kline/{stock_code}")
async def get_kline(request: Request, name: str, stock_code: str):
    """获取个股 K 线 + BS 标记数据"""
    bt = _get_backtest_or_404(request, name)
    data = parse_stock_kline(bt.path, stock_code)
    if data is None:
        raise HTTPException(
            status_code=404,
            detail=f"股票 '{stock_code}' 的 K 线数据不存在"
        )
    return {"stock_code": stock_code, "kline": data}


@router.get("/{name}/metrics")
async def get_metrics(request: Request, name: str):
    """获取绩效指标"""
    bt = _get_backtest_or_404(request, name)
    data = parse_performance_metrics(bt.path)
    return {"performance_metrics": data}
