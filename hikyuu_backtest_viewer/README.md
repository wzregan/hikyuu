# Hikyuu 回测数据可视化平台

基于前后端分离架构的量化回测数据可视化平台，用于展示 Hikyuu 量化框架的回测分析结果。

## 技术栈

| 层 | 技术选型 | 说明 |
|---|---|---|
| 后端 | Python 3.10 + FastAPI + Uvicorn | RESTful API 数据服务 |
| 前端 | React 18 (CDN) + Ant Design 5 + ECharts 5 | 纯静态，无 Node.js |

## 快速开始

### 1. 启动后端服务

```bash
cd hikyuu_backtest_viewer/server
pip install -r requirements.txt
python app.py --data-dir /path/to/export_data --port 8888
```

> **注意**：如果你的环境中 `DYLD_LIBRARY_PATH` 包含了自定义的 OpenSSL 路径（如 hikyuu 的 C++ 库路径），可能导致 Python SSL 模块冲突。此时请在启动时临时覆盖：
> ```bash
> DYLD_LIBRARY_PATH=/opt/homebrew/opt/openssl@3/lib python app.py --data-dir /path/to/export_data
> ```

### 2. 访问前端页面

后端启动后，直接在浏览器中打开：

```
http://localhost:8888
```

前端页面由后端静态文件服务提供，无需额外启动。

### 3. 离线模式

如不启动后端服务，也可直接用浏览器打开 `frontend/index.html`，通过上传 ZIP 压缩包的方式加载回测数据。

## 命令行参数

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `--data-dir` | 回测数据目录路径 | 当前目录 |
| `--port` | 服务端口 | 8888 |
| `--host` | 监听地址 | 0.0.0.0 |

## 数据目录结构

将 `export_all` 函数导出的回测目录放在 `--data-dir` 指定的路径下即可：

```
data-dir/
├── strategy_A_20240101/
│   ├── performance_curves_sh000300.csv
│   ├── performance_metrics.json
│   ├── ...
│   └── stock_bs_points/
├── strategy_B_20240201/
│   └── ...
```

## 项目结构

```
hikyuu_backtest_viewer/
├── server/                  # 后端
│   ├── app.py              # FastAPI 入口
│   ├── routers/            # API 路由模块
│   ├── services/           # 数据解析服务层
│   └── requirements.txt    # Python 依赖
├── frontend/               # 前端
│   ├── index.html          # 入口 HTML
│   ├── css/                # 自定义样式
│   └── js/                 # React JSX 组件
└── README.md
```
