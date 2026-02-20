/**
 * API 请求工具
 * 封装 fetch 请求、后端连接检测
 */

window.ApiUtils = (() => {
    // 默认 API 基础 URL
    let BASE_URL = '';

    // 后端是否可用
    let _serverAvailable = null;

    /**
     * 设置 API 基础 URL
     */
    function setBaseUrl(url) {
        BASE_URL = url.replace(/\/$/, '');
    }

    /**
     * 检测后端服务是否可用
     */
    async function checkServer(url) {
        const testUrl = url || BASE_URL || `${window.location.protocol}//${window.location.hostname}:8888`;
        try {
            const controller = new AbortController();
            const timeoutId = setTimeout(() => controller.abort(), 3000);
            const resp = await fetch(`${testUrl}/api/backtests`, {
                signal: controller.signal,
            });
            clearTimeout(timeoutId);
            _serverAvailable = resp.ok;
            if (_serverAvailable) {
                BASE_URL = testUrl;
            }
            return _serverAvailable;
        } catch (e) {
            _serverAvailable = false;
            return false;
        }
    }

    /**
     * 获取后端可用状态
     */
    function isServerAvailable() {
        return _serverAvailable;
    }

    /**
     * 通用 GET 请求
     */
    async function get(path) {
        const url = `${BASE_URL}${path}`;
        const resp = await fetch(url);
        if (!resp.ok) {
            const errData = await resp.json().catch(() => ({}));
            throw new Error(errData.detail || `请求失败: ${resp.status}`);
        }
        return resp.json();
    }

    /**
     * 获取回测列表
     */
    async function fetchBacktestList() {
        const data = await get('/api/backtests');
        return data.backtests || [];
    }

    /**
     * 重新扫描数据目录并获取最新回测列表
     */
    async function refreshBacktestList() {
        const url = `${BASE_URL}/api/backtests/rescan`;
        const resp = await fetch(url, { method: 'POST' });
        if (!resp.ok) {
            const errData = await resp.json().catch(() => ({}));
            throw new Error(errData.detail || `刷新失败: ${resp.status}`);
        }
        const data = await resp.json();
        return data.backtests || [];
    }

    /**
     * 获取回测完整详情
     */
    async function fetchBacktestDetail(name) {
        return get(`/api/backtests/${encodeURIComponent(name)}`);
    }

    /**
     * 获取绩效曲线
     */
    async function fetchPerformanceCurves(name) {
        const data = await get(`/api/backtests/${encodeURIComponent(name)}/performance_curves`);
        return data.performance_curves;
    }

    /**
     * 获取收益率数据
     */
    async function fetchReturns(name) {
        return get(`/api/backtests/${encodeURIComponent(name)}/returns`);
    }

    /**
     * 获取持仓数据
     */
    async function fetchPositions(name) {
        const data = await get(`/api/backtests/${encodeURIComponent(name)}/positions`);
        return data.daily_positions;
    }

    /**
     * 获取滚动指标
     */
    async function fetchRolling(name) {
        const data = await get(`/api/backtests/${encodeURIComponent(name)}/rolling`);
        return data.rolling;
    }

    /**
     * 获取交易记录
     */
    async function fetchTrades(name) {
        const data = await get(`/api/backtests/${encodeURIComponent(name)}/trades`);
        return data.trades;
    }

    /**
     * 获取个股 K 线
     */
    async function fetchKline(name, stockCode) {
        const data = await get(`/api/backtests/${encodeURIComponent(name)}/kline/${encodeURIComponent(stockCode)}`);
        return data.kline;
    }

    return {
        setBaseUrl,
        checkServer,
        isServerAvailable,
        get,
        fetchBacktestList,
        refreshBacktestList,
        fetchBacktestDetail,
        fetchPerformanceCurves,
        fetchReturns,
        fetchPositions,
        fetchRolling,
        fetchTrades,
        fetchKline,
    };
})();
