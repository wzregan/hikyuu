/**
 * RollingIndicators — 滚动风险指标页面
 * 6 个滚动指标时序图 + 周期切换
 */

window.RollingIndicatorsComponent = function RollingIndicators({ data, darkMode }) {
    const { useState, useMemo } = React;
    const { Segmented, Row, Col, Empty } = antd;
    const fmt = FormatUtils;

    const [period, setPeriod] = useState('3m');
    const periodOptions = [
        { label: '1个月', value: '1m' },
        { label: '3个月', value: '3m' },
        { label: '6个月', value: '6m' },
        { label: '12个月', value: '12m' },
    ];

    const rolling = data?.rolling;

    // 需要以 % 为单位的指标
    const percentKeys = new Set(['strategy_rolling_returns', 'benchmark_rolling_returns', 'rolling_max_drawdown']);

    // 生成单个滚动指标图表配置
    const makeChartOption = (title, dataKey, opts = {}) => {
        const items = rolling?.[dataKey];
        if (!items || items.length === 0) return null;

        const dates = items.map(d => d.date);
        const values = items.map(d => d[period]);

        // 如果有对比数据（策略 vs 基准滚动收益率）
        const { compareKey, compareName } = opts;
        let compareValues = null;
        if (compareKey && rolling?.[compareKey]) {
            compareValues = rolling[compareKey].map(d => d[period]);
        }

        const series = [{
            name: title, type: 'line', data: values,
            lineStyle: { width: 2 }, symbol: 'none', color: '#cf1322',
            connectNulls: false,
        }];

        if (compareValues) {
            series.push({
                name: compareName || '基准', type: 'line', data: compareValues,
                lineStyle: { width: 2 }, symbol: 'none', color: '#1677ff',
                connectNulls: false,
            });
        }

        return {
            backgroundColor: 'transparent',
            title: {
                text: title,
                textStyle: { fontSize: 14, fontWeight: 600, color: darkMode ? '#ffffffd9' : '#141414' },
                left: 0,
            },
            tooltip: {
                trigger: 'axis',
                backgroundColor: darkMode ? '#1f1f1f' : '#fff',
                borderColor: darkMode ? '#303030' : '#e8e8e8',
                textStyle: { color: darkMode ? '#ffffffd9' : '#141414', fontSize: 12 },
                formatter: (params) => {
                    const isPercent = percentKeys.has(dataKey);
                    let html = `<div style="font-weight:600;margin-bottom:2px">${params[0].axisValue}</div>`;
                    params.forEach(p => {
                        const val = p.value !== null && p.value !== undefined
? (isPercent ? `${Number(p.value).toFixed(4)}%` : Number(p.value).toFixed(4))
                            : '--';
                        html += `<div>${p.marker} ${p.seriesName}: <b>${val}</b></div>`;
                    });
                    return html;
                },
            },
            legend: compareValues ? {
                data: [title, compareName || '基准'],
                top: 0, right: 0,
                textStyle: { color: darkMode ? '#ffffffa6' : '#595959', fontSize: 11 },
            } : undefined,
            grid: { left: 60, right: 10, top: compareValues ? 40 : 35, bottom: 25 },
            xAxis: {
                type: 'category', data: dates,
                axisLabel: { color: darkMode ? '#ffffff73' : '#8c8c8c', fontSize: 10, interval: 'auto' },
                axisLine: { lineStyle: { color: darkMode ? '#303030' : '#d9d9d9' } },
            },
            yAxis: {
                type: 'value',
                axisLabel: { color: darkMode ? '#ffffff73' : '#8c8c8c', fontSize: 10 },
                splitLine: { lineStyle: { color: darkMode ? '#303030' : '#f0f0f0' } },
            },
            series,
        };
    };

    // 6 个图表配置
    const charts = [
        { title: '滚动收益率', dataKey: 'strategy_rolling_returns', opts: { compareKey: 'benchmark_rolling_returns', compareName: '基准滚动收益率' } },
        { title: '滚动 Alpha', dataKey: 'rolling_alpha' },
        { title: '滚动 Beta', dataKey: 'rolling_beta' },
        { title: '滚动夏普比率', dataKey: 'rolling_sharpe' },
        { title: '滚动信息比率', dataKey: 'rolling_ir' },
        { title: '滚动最大回撤', dataKey: 'rolling_max_drawdown' },
    ];

    const chartOptions = charts.map(c => ({
        ...c,
        option: makeChartOption(c.title, c.dataKey, c.opts || {}),
    }));

    return (
        <div>
            {/* 周期切换 */}
            <div style={{ marginBottom: 20, display: 'flex', justifyContent: 'flex-end' }}>
                <Segmented
                    options={periodOptions}
                    value={period}
                    onChange={setPeriod}
                />
            </div>

            {!rolling ? (
                <Empty description="暂无滚动指标数据" />
            ) : (
                <Row gutter={[16, 16]}>
                    {chartOptions.map((chart, idx) => (
                        <Col xs={24} key={chart.dataKey}>
                            <RollingChartItem option={chart.option} darkMode={darkMode} />
                        </Col>
                    ))}
                </Row>
            )}
        </div>
    );
};

/**
 * 单个滚动指标图表
 */
function RollingChartItem({ option, darkMode }) {
    const { chartRef } = useECharts(option, { theme: darkMode ? 'dark' : null });

    if (!option) {
        return (
            <div className="chart-container">
                <p style={{ color: 'var(--text-tertiary)', textAlign: 'center', padding: 40 }}>暂无数据</p>
            </div>
        );
    }

    return (
        <div className="chart-container">
            <div ref={chartRef} style={{ width: '100%', height: 280 }} />
        </div>
    );
}
