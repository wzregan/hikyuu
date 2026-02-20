/**
 * KlineChart — K 线图组件
 * ECharts 蜡烛图 + 成交量 + BS 买卖点标注
 */

window.KlineChartComponent = function KlineChart({ data, stockCode, stockName, darkMode, onClose }) {
    const { useMemo, useState, useEffect, useCallback, useRef } = React;
    const { Button, Spin, Empty, message, Space, Tag } = antd;
    const fmt = FormatUtils;

    const [klineData, setKlineData] = useState(null);
    const [loading, setLoading] = useState(false);

    // 加载 K 线数据
    useEffect(() => {
        if (!stockCode) return;

        const loadKline = async () => {
            setLoading(true);
            try {
                if (data._zip) {
                    // ZIP 离线模式
                    const prefix = data._rootPrefix || '';
                    const tryPaths = [
                        `${prefix}stock_bs_points/${stockCode}.csv`,
                        `${prefix}stock_bs_points/${stockCode.toUpperCase()}.csv`,
                        `${prefix}stock_bs_points/${stockCode.toLowerCase()}.csv`,
                    ];
                    for (const p of tryPaths) {
                        const f = data._zip.file(p);
                        if (f) {
                            const text = await f.async('text');
                            const result = Papa.parse(text, { header: true, dynamicTyping: true, skipEmptyLines: true });
                            setKlineData(result.data);
                            return;
                        }
                    }
                    message.warning('未找到该股票的 K 线数据');
                    setKlineData([]);
                } else {
                    // API 模式
                    const kline = await ApiUtils.fetchKline(data.name, stockCode);
                    setKlineData(kline);
                }
            } catch (e) {
                message.error('加载 K 线失败: ' + e.message);
                setKlineData([]);
            } finally {
                setLoading(false);
            }
        };

        loadKline();
    }, [stockCode, data]);

    // K 线图表配置
    const option = useMemo(() => {
        if (!klineData || klineData.length === 0) return null;

        const dates = klineData.map(d => fmt.formatDate(d.date));
        const ohlc = klineData.map(d => [d.open, d.close, d.low, d.high]);
        const volumes = klineData.map(d => d.volume || 0);

        // 提取 BS 点（使用醒目颜色，与 K 线红绿色区分）
        const buyColor = '#FF6600';   // 亮橙色 — 买入点
        const sellColor = '#1890FF';  // 亮蓝色 — 卖出点
        const buyPoints = [];
        const sellPoints = [];
        klineData.forEach((d, i) => {
            const bs = (d.bs_point || '').trim().toUpperCase();
            if (bs === 'B') {
                buyPoints.push({
                    name: 'B',
                    coord: [dates[i], d.low],
                    value: 'B',
                    symbol: 'arrow',
                    symbolSize: 14,
                    symbolRotate: 0,
                    itemStyle: { color: buyColor, borderColor: '#fff', borderWidth: 1 },
                    label: {
                        show: true, formatter: 'B', color: buyColor,
                        fontSize: 12, fontWeight: 'bold', position: 'bottom', distance: 5,
                    },
                });
            } else if (bs === 'S') {
                sellPoints.push({
                    name: 'S',
                    coord: [dates[i], d.high],
                    value: 'S',
                    symbol: 'arrow',
                    symbolSize: 14,
                    symbolRotate: 180,
                    itemStyle: { color: sellColor, borderColor: '#fff', borderWidth: 1 },
                    label: {
                        show: true, formatter: 'S', color: sellColor,
                        fontSize: 12, fontWeight: 'bold', position: 'top', distance: 5,
                    },
                });
            }
        });

        const upColor = '#cf1322';
        const downColor = '#3f8600';

        return {
            backgroundColor: 'transparent',
            tooltip: {
                trigger: 'axis',
                axisPointer: { type: 'cross' },
                backgroundColor: darkMode ? '#1f1f1f' : '#fff',
                borderColor: darkMode ? '#303030' : '#e8e8e8',
                textStyle: { color: darkMode ? '#ffffffd9' : '#141414' },
                formatter: (params) => {
                    const p = params[0];
                    if (!p || !p.data) return '';
                    const idx = dates.indexOf(p.axisValue);
                    if (idx < 0) return '';
                    const d = klineData[idx];
                    const change = d.close - d.open;
                    const changePct = d.open ? ((change / d.open) * 100).toFixed(2) : '0.00';
                    let html = `<div style="font-weight:600">${p.axisValue}</div>`;
                    html += `<div>开: ${d.open?.toFixed(2)} 高: ${d.high?.toFixed(2)}</div>`;
                    html += `<div>低: ${d.low?.toFixed(2)} 收: <b style="color:${change >= 0 ? upColor : downColor}">${d.close?.toFixed(2)}</b></div>`;
                    html += `<div>涨跌: <span style="color:${change >= 0 ? upColor : downColor}">${change >= 0 ? '+' : ''}${changePct}%</span></div>`;
                    html += `<div>成交量: ${fmt.formatInt(d.volume)}</div>`;
                    if (d.bs_point) {
                        const bs = d.bs_point.trim().toUpperCase();
                        html += `<div style="font-weight:600;color:${bs === 'B' ? buyColor : sellColor}">${bs === 'B' ? '🔺 买入点' : '🔻 卖出点'}</div>`;
                    }
                    return html;
                },
            },
            grid: [
                { left: 60, right: 20, top: 20, height: '55%' },
                { left: 60, right: 20, top: '75%', height: '15%' },
            ],
            xAxis: [
                {
                    type: 'category', data: dates, gridIndex: 0,
                    axisLine: { lineStyle: { color: darkMode ? '#303030' : '#d9d9d9' } },
                    axisLabel: { show: false },
                },
                {
                    type: 'category', data: dates, gridIndex: 1,
                    axisLine: { lineStyle: { color: darkMode ? '#303030' : '#d9d9d9' } },
                    axisLabel: { color: darkMode ? '#ffffff73' : '#8c8c8c', fontSize: 10 },
                },
            ],
            yAxis: [
                {
                    type: 'value', gridIndex: 0, scale: true,
                    axisLabel: { color: darkMode ? '#ffffff73' : '#8c8c8c' },
                    splitLine: { lineStyle: { color: darkMode ? '#303030' : '#f0f0f0' } },
                },
                {
                    type: 'value', gridIndex: 1, scale: true,
                    axisLabel: { color: darkMode ? '#ffffff73' : '#8c8c8c', fontSize: 10 },
                    splitLine: { show: false },
                },
            ],
            dataZoom: [
                { type: 'inside', xAxisIndex: [0, 1], start: 0, end: 100 },
                { type: 'slider', xAxisIndex: [0, 1], start: 0, end: 100, bottom: 5, height: 18,
                  textStyle: { color: darkMode ? '#ffffff73' : '#8c8c8c' } },
            ],
            series: [
                {
                    name: 'K线', type: 'candlestick', data: ohlc,
                    xAxisIndex: 0, yAxisIndex: 0,
                    itemStyle: { color: upColor, color0: downColor, borderColor: upColor, borderColor0: downColor },
                    markPoint: {
                        data: [...buyPoints, ...sellPoints],
                    },
                },
                {
                    name: '成交量', type: 'bar', data: volumes.map((v, i) => ({
                        value: v,
                        itemStyle: { color: ohlc[i][1] >= ohlc[i][0] ? upColor + '80' : downColor + '80' },
                    })),
                    xAxisIndex: 1, yAxisIndex: 1,
                },
            ],
        };
    }, [klineData, darkMode]);

    const { chartRef, getInstance } = useECharts(option, { theme: darkMode ? 'dark' : null });

    // 鼠标是否悬停在图表区域
    const isHovering = useRef(false);
    // 记录鼠标十字星在数据轴上的百分比位置（0~100）
    const mouseDataPct = useRef(50);

    // 监听 ECharts 鼠标移动，记录十字星对应的数据索引百分比
    useEffect(() => {
        const chart = getInstance();
        if (!chart) return;

        const onMouseMove = (params) => {
            if (params.dataIndex != null && klineData && klineData.length > 1) {
                // 将数据索引转换为整体数据轴上的百分比（0~100）
                mouseDataPct.current = (params.dataIndex / (klineData.length - 1)) * 100;
            }
        };
        chart.on('mousemove', onMouseMove);
        return () => { chart.off('mousemove', onMouseMove); };
    }, [getInstance, klineData]);

    // W/S 快捷键缩放（缩放后将鼠标十字星位置移到视窗正中心）
    useEffect(() => {
        const ZOOM_STEP = 5; // 每次缩放步长 5%

        const handleKeyDown = (e) => {
            if (!isHovering.current) return;
            const key = e.key.toLowerCase();
            if (key !== 'w' && key !== 's') return;

            // 防止在输入框中触发
            const tag = e.target.tagName;
            if (tag === 'INPUT' || tag === 'TEXTAREA' || e.target.isContentEditable) return;

            const chart = getInstance();
            if (!chart) return;

            const opts = chart.getOption();
            if (!opts || !opts.dataZoom || !opts.dataZoom.length) return;

            const dz = opts.dataZoom[0];
            let { start, end } = dz;
            const range = end - start;

            // 鼠标十字星在整体数据轴上的百分比位置（0~100）
            const center = mouseDataPct.current;

            let newRange;
            if (key === 'w') {
                // 放大：缩小可视范围
                newRange = Math.max(range - ZOOM_STEP * 2, 1); // 至少保留 1% 范围
            } else {
                // 缩小：扩大可视范围
                newRange = Math.min(range + ZOOM_STEP * 2, 100);
            }

            // 以鼠标位置为正中心，计算新的 start/end
            let newStart = center - newRange / 2;
            let newEnd = center + newRange / 2;

            // 边界修正：如果超出 0~100 范围则平移
            if (newStart < 0) {
                newEnd += -newStart;
                newStart = 0;
            }
            if (newEnd > 100) {
                newStart -= (newEnd - 100);
                newEnd = 100;
            }
            // 最终 clamp
            newStart = Math.max(0, newStart);
            newEnd = Math.min(100, newEnd);

            chart.dispatchAction({
                type: 'dataZoom',
                start: newStart,
                end: newEnd,
                dataZoomIndex: [0, 1],
            });

            e.preventDefault();
        };

        document.addEventListener('keydown', handleKeyDown);
        return () => document.removeEventListener('keydown', handleKeyDown);
    }, [getInstance]);

    if (!stockCode) return null;

    return (
        <div className="chart-container">
            <div className="chart-title" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <Space>
                    <span>K 线图</span>
                    <Tag color="blue">{fmt.displayStockCode(stockCode)}</Tag>
                    {stockName && <span style={{ color: 'var(--text-secondary)' }}>{stockName}</span>}
                </Space>
                <Space size="small">
                    <Tag style={{ fontSize: 11, opacity: 0.7, margin: 0 }}>W 放大 / S 缩小</Tag>
                    {onClose && (
                        <Button size="small" onClick={onClose}>关闭</Button>
                    )}
                </Space>
            </div>

            {loading && (
                <div style={{ textAlign: 'center', padding: 80 }}><Spin size="large" /></div>
            )}
            {!loading && klineData && klineData.length === 0 && (
                <Empty description="无 K 线数据" />
            )}
            {!loading && klineData && klineData.length > 0 && (
                <div
                    ref={chartRef}
                    style={{ width: '100%', height: 500 }}
                    onMouseEnter={() => { isHovering.current = true; }}
                    onMouseLeave={() => { isHovering.current = false; }}
                />
            )}
        </div>
    );
};
