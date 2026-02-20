/**
 * AssetChart — 资产变化图表
 * 总资产、市值、现金的面积堆叠图
 */

window.AssetChartComponent = function AssetChart({ data, darkMode }) {
    const { useMemo } = React;
    const fmt = FormatUtils;

    const option = useMemo(() => {
        const curves = data?.performance_curves;
        if (!curves || curves.length === 0) return null;

        const dates = curves.map(d => fmt.formatDate(d.date));
        const totalAssets = curves.map(d => d.total_assets);
        const marketValues = curves.map(d => d.market_value);
        const cashValues = curves.map(d => d.cash);

        return {
            backgroundColor: 'transparent',
            title: {
                text: '资产变化',
                textStyle: { fontSize: 16, fontWeight: 600, color: darkMode ? '#ffffffd9' : '#141414' },
                left: 0,
            },
            tooltip: {
                trigger: 'axis',
                backgroundColor: darkMode ? '#1f1f1f' : '#fff',
                borderColor: darkMode ? '#303030' : '#e8e8e8',
                textStyle: { color: darkMode ? '#ffffffd9' : '#141414' },
                formatter: (params) => {
                    let html = `<div style="font-weight:600;margin-bottom:4px">${params[0].axisValue}</div>`;
                    params.forEach(p => {
                        const val = p.value !== null ? fmt.formatMoney(p.value, 0) : '--';
                        html += `<div style="display:flex;justify-content:space-between;gap:20px">`;
                        html += `<span>${p.marker} ${p.seriesName}</span><span style="font-weight:600">${val}</span></div>`;
                    });
                    return html;
                },
            },
            legend: {
                data: ['总资产', '市值', '现金'],
                top: 0, right: 0,
                textStyle: { color: darkMode ? '#ffffffa6' : '#595959' },
            },
            grid: { left: 80, right: 20, top: 50, bottom: 80 },
            xAxis: {
                type: 'category', data: dates,
                axisLabel: { color: darkMode ? '#ffffff73' : '#8c8c8c' },
                axisLine: { lineStyle: { color: darkMode ? '#303030' : '#d9d9d9' } },
            },
            yAxis: {
                type: 'value',
                axisLabel: {
                    color: darkMode ? '#ffffff73' : '#8c8c8c',
                    formatter: (v) => v >= 10000 ? (v / 10000).toFixed(0) + '万' : v,
                },
                splitLine: { lineStyle: { color: darkMode ? '#303030' : '#f0f0f0' } },
            },
            dataZoom: [
                { type: 'inside', start: 0, end: 100 },
                { type: 'slider', start: 0, end: 100, bottom: 10, height: 20,
                  textStyle: { color: darkMode ? '#ffffff73' : '#8c8c8c' } },
            ],
            series: [
                {
                    name: '总资产', type: 'line', data: totalAssets,
                    lineStyle: { width: 2 }, symbol: 'none', color: '#1677ff',
                },
                {
                    name: '市值', type: 'line', data: marketValues,
                    areaStyle: { opacity: 0.3 }, lineStyle: { width: 1.5 },
                    symbol: 'none', color: '#cf1322',
                },
                {
                    name: '现金', type: 'line', data: cashValues,
                    areaStyle: { opacity: 0.3 }, lineStyle: { width: 1.5 },
                    symbol: 'none', color: '#52c41a',
                },
            ],
        };
    }, [data, darkMode]);

    const { chartRef } = useECharts(option, { theme: darkMode ? 'dark' : null });

    if (!option) return null;

    return (
        <div className="chart-container">
            <div ref={chartRef} style={{ width: '100%', height: 350 }} />
        </div>
    );
};
