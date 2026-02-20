"""Hikyuu 回测数据可视化平台 — 后端 API 服务"""

import argparse
import os
import sys
from pathlib import Path

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from services.data_loader import DataLoader
from routers.backtest import router as backtest_router


def create_app(data_dir: str = ".") -> FastAPI:
    """创建 FastAPI 应用实例"""
    app = FastAPI(
        title="Hikyuu 回测数据可视化平台",
        description="提供回测数据的 RESTful API 服务",
        version="1.0.0",
    )

    # 配置 CORS（允许所有来源）
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # 初始化数据加载器
    app.state.data_loader = DataLoader(data_dir)

    # 注册 API 路由
    app.include_router(backtest_router)

    # 挂载前端静态文件
    frontend_dir = Path(__file__).parent.parent / "frontend"
    if frontend_dir.exists():
        app.mount("/", StaticFiles(directory=str(frontend_dir), html=True), name="frontend")

    return app


def main():
    parser = argparse.ArgumentParser(description="Hikyuu 回测数据可视化平台后端服务")
    parser.add_argument(
        "--data-dir",
        type=str,
        default=os.environ.get("HIKYUU_DATA_DIR", "."),
        help="回测数据目录路径（默认：当前目录，或环境变量 HIKYUU_DATA_DIR）",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=int(os.environ.get("HIKYUU_PORT", "8888")),
        help="服务端口（默认：8888）",
    )
    parser.add_argument(
        "--host",
        type=str,
        default=os.environ.get("HIKYUU_HOST", "0.0.0.0"),
        help="监听地址（默认：0.0.0.0）",
    )
    args = parser.parse_args()

    # 检查数据目录
    data_dir = os.path.abspath(args.data_dir)
    if not os.path.isdir(data_dir):
        print(f"⚠ 数据目录不存在: {data_dir}")
        print("  将创建空目录并启动服务，请确保后续放入回测数据。")
        os.makedirs(data_dir, exist_ok=True)

    print(f"🚀 Hikyuu 回测数据可视化平台")
    print(f"   数据目录: {data_dir}")
    print(f"   服务地址: http://{args.host}:{args.port}")
    print(f"   API 文档: http://localhost:{args.port}/docs")
    print()

    app = create_app(data_dir)
    uvicorn.run(app, host=args.host, port=args.port)


if __name__ == "__main__":
    main()
