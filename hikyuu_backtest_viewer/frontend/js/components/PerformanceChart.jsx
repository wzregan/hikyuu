/**
 * PerformanceChart — 绩效曲线图表
 * 策略累计收益率、基准累计收益率、超额收益率 + 最大回撤标注
 */

window.PerformanceChartComponent = function PerformanceChart({ data, darkMode }) {
    const { useMemo } = React;
    const fmt = FormatUtils;

    const option = useMemo(() => {
        const curves = data?.performance_curves;
        if (!curves || curves.length === 0) return null;

        const metrics = data?.performance_metrics || {};
        const risk = metrics.risk_metrics || {};

        const dates = curves.map(d => fmt.formatDate(d.date));
        const strategyReturns = curves.map(d => d.strategy_return);
        const benchmarkReturns = curves.map(d => d.benchmark_return);
        const excessReturns = curves.map(d => d.excess_return);

        // 最大回撤区间标注
        const markAreaData = [];
        if (risk.max_drawdown_period) {
            const start = fmt.formatDate(risk.max_drawdown_period.start);
            const end = fmt.formatDate(risk.max_drawdown_period.end);
            markAreaData.push([
                { name: '最大回撤', xAxis: start, itemStyle: { color: 'rgba(255,0,0,0.06)' } },
                { xAxis: end },
            ]);
        }

        return {
            backgroundColor: 'transparent',
            title: {
                text: '累计收益率',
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
                        const color = p.color;
                        const val = p.value !== null && p.value !== undefined ? `${Number(p.value).toFixed(2)}%` : '--';
                        html += `<div style="display:flex;justify-content:space-between;gap:20px">`;
                        html += `<span>${p.marker} ${p.seriesName}</span><span style="font-weight:600">${val}</span></div>`;
                    });
                    // 查找对应日期的资产数据
                    const idx = dates.indexOf(params[0].axisValue);
                    if (idx >= 0 && curves[idx]) {
                        const d = curves[idx];
                        html += `<div style="border-top:1px solid ${darkMode ? '#303030' : '#f0f0f0'};margin-top:4px;padding-top:4px">`;
                        html += `<div>总资产: ${fmt.formatMoney(d.total_assets, 0)}</div>`;
                        html += `<div>市值: ${fmt.formatMoney(d.market_value, 0)}</div>`;
                        html += `<div>现金: ${fmt.formatMoney(d.cash, 0)}</div></div>`;
                    }
                    return html;
                },
            },
            legend: {
                data: ['策略收益率', '基准收益率', '超额收益率'],
                top: 0,
                right: 0,
                textStyle: { color: darkMode ? '#ffffffa6' : '#595959' },
            },
            grid: { left: 60, right: 20, top: 50, bottom: 80 },
            xAxis: {
                type: 'category',
                data: dates,
                axisLabel: { color: darkMode ? '#ffffff73' : '#8c8c8c', rotate: 0, interval: 'auto' },
                axisLine: { lineStyle: { color: darkMode ? '#303030' : '#d9d9d9' } },
            },
            yAxis: {
                type: 'value',
                axisLabel: { color: darkMode ? '#ffffff73' : '#8c8c8c', formatter: '{value}%' },
                splitLine: { lineStyle: { color: darkMode ? '#303030' : '#f0f0f0' } },
            },
            dataZoom: [
                { type: 'inside', start: 0, end: 100 },
                { type: 'slider', start: 0, end: 100, bottom: 10, height: 20,
                  textStyle: { color: darkMode ? '#ffffff73' : '#8c8c8c' } },
            ],
            series: [
                {
                    name: '策略收益率', type: 'line', data: strategyReturns,
                    lineStyle: { width: 2 }, symbol: 'none', color: '#cf1322',
                    markArea: markAreaData.length > 0 ? { silent: true, data: markAreaData } : undefined,
                },
                {
                    name: '基准收益率', type: 'line', data: benchmarkReturns,
                    lineStyle: { width: 2 }, symbol: 'none', color: '#1677ff',
                },
                {
                    name: '超额收益率', type: 'line', data: excessReturns,
                    lineStyle: { width: 1.5, type: 'dashed' }, symbol: 'none', color: '#faad14',
                },
            ],
        };
    }, [data, darkMode]);

    const { chartRef } = useECharts(option, { theme: darkMode ? 'dark' : null });

    if (!option) {
        return <div className="chart-container"><div className="chart-title">绩效曲线</div><p style={{color:'var(--text-tertiary)', textAlign:'center'}}>暂无数据</p></div>;
    }

    return (
        <div className="chart-container">
            <div ref={chartRef} style={{ width: '100%', height: 450 }} />
        </div>
    );
};
