/**
 * ReturnsAnalysis — 收益率分析页面
 * 日收益率直方图、月度热力图、年度对比柱状图、数据表格
 */

window.ReturnsAnalysisComponent = function ReturnsAnalysis({ data, darkMode }) {
    const { useMemo, useState } = React;
    const { Table, Row, Col, Segmented } = antd;
    const fmt = FormatUtils;

    const [viewMode, setViewMode] = useState('chart');

    // 日收益率直方图配置
    const dailyHistOption = useMemo(() => {
        const sr = data?.strategy_returns;
        if (!sr?.daily_returns?.returns) return null;

        const returns = sr.daily_returns.returns.filter(v => v !== null && !isNaN(v));
        if (returns.length === 0) return null;

        // 计算直方图分箱
        const min = Math.min(...returns);
        const max = Math.max(...returns);
        const mean = returns.reduce((a, b) => a + b, 0) / returns.length;
        const std = Math.sqrt(returns.reduce((a, b) => a + (b - mean) ** 2, 0) / returns.length);
        const binCount = 50;
        const binWidth = (max - min) / binCount;
        const bins = Array(binCount).fill(0);
        const binLabels = [];

        for (let i = 0; i < binCount; i++) {
            binLabels.push((min + i * binWidth).toFixed(2));
        }
        returns.forEach(v => {
            const idx = Math.min(Math.floor((v - min) / binWidth), binCount - 1);
            bins[idx]++;
        });

        return {
            backgroundColor: 'transparent',
            title: {
                text: '日收益率分布',
                textStyle: { fontSize: 16, fontWeight: 600, color: darkMode ? '#ffffffd9' : '#141414' },
                left: 0,
            },
            tooltip: {
                trigger: 'axis',
                backgroundColor: darkMode ? '#1f1f1f' : '#fff',
                borderColor: darkMode ? '#303030' : '#e8e8e8',
                textStyle: { color: darkMode ? '#ffffffd9' : '#141414' },
            },
            grid: { left: 60, right: 20, top: 60, bottom: 40 },
            xAxis: {
                type: 'category', data: binLabels,
                axisLabel: { color: darkMode ? '#ffffff73' : '#8c8c8c', interval: Math.floor(binCount / 10), formatter: v => v + '%' },
                axisLine: { lineStyle: { color: darkMode ? '#303030' : '#d9d9d9' } },
            },
            yAxis: {
                type: 'value',
                axisLabel: { color: darkMode ? '#ffffff73' : '#8c8c8c' },
                splitLine: { lineStyle: { color: darkMode ? '#303030' : '#f0f0f0' } },
            },
            series: [{
                type: 'bar', data: bins.map((v, i) => ({
                    value: v,
                    itemStyle: { color: parseFloat(binLabels[i]) >= 0 ? '#cf1322' : '#3f8600' },
                })),
                barWidth: '90%',
                markLine: {
                    silent: true,
                    data: [
                        { name: '均值', xAxis: binLabels[Math.min(Math.floor((mean - min) / binWidth), binCount - 1)], lineStyle: { color: '#faad14', type: 'dashed' }, label: { formatter: `均值: ${mean.toFixed(4)}%`, color: darkMode ? '#ffffffa6' : '#595959' } },
                    ],
                },
            }],
        };
    }, [data, darkMode]);

    // 月度热力图配置
    const monthlyHeatmapOption = useMemo(() => {
        const sr = data?.strategy_returns;
        if (!sr?.monthly_returns?.dates || !sr?.monthly_returns?.returns) return null;

        const { dates, returns } = sr.monthly_returns;
        const monthlyData = dates.map((d, i) => ({ date: d, value: returns[i] })).filter(d => d.value !== null);
        if (monthlyData.length === 0) return null;

        // 提取年份和月份
        const years = [...new Set(monthlyData.map(d => d.date.split('-')[0]))].sort();
        const months = ['01', '02', '03', '04', '05', '06', '07', '08', '09', '10', '11', '12'];

        const heatData = [];
        monthlyData.forEach(d => {
            const [y, m] = d.date.split('-');
            const yi = years.indexOf(y);
            const mi = months.indexOf(m);
            if (yi >= 0 && mi >= 0) {
                heatData.push([mi, yi, d.value]);
            }
        });

        const values = heatData.map(d => d[2]);
        const maxAbs = Math.max(Math.abs(Math.min(...values)), Math.abs(Math.max(...values)), 1);

        return {
            backgroundColor: 'transparent',
            title: {
                text: '月度收益率热力图',
                textStyle: { fontSize: 16, fontWeight: 600, color: darkMode ? '#ffffffd9' : '#141414' },
                left: 0,
            },
            tooltip: {
                formatter: (p) => {
                    if (!p.data) return '';
                    const m = months[p.data[0]];
                    const y = years[p.data[1]];
                    const v = p.data[2];
                    return `${y}-${m}<br/>收益率: <b style="color:${v >= 0 ? '#cf1322' : '#3f8600'}">${fmt.formatPercent(v)}</b>`;
                },
            },
            grid: { left: 80, right: 40, top: 50, bottom: 30 },
            xAxis: {
                type: 'category',
                data: months.map(m => m + '月'),
                axisLabel: { color: darkMode ? '#ffffffd9' : '#595959' },
                splitArea: { show: true },
            },
            yAxis: {
                type: 'category',
                data: years,
                axisLabel: { color: darkMode ? '#ffffff73' : '#8c8c8c' },
            },
            visualMap: {
                min: -maxAbs, max: maxAbs, calculable: true,
                orient: 'vertical', right: 0, top: 50, bottom: 30,
                inRange: { color: ['#3f8600', '#ffffff', '#cf1322'] },
                textStyle: { color: darkMode ? '#ffffff73' : '#8c8c8c' },
                formatter: (v) => v.toFixed(1) + '%',
            },
            series: [{
                type: 'heatmap', data: heatData,
                label: {
                    show: true,
                    formatter: (p) => p.data[2] !== null ? p.data[2].toFixed(1) + '%' : '',
                    fontSize: 11,
                    color: darkMode ? '#ffffffd9' : '#141414',
                },
                itemStyle: { borderWidth: 2, borderColor: darkMode ? '#1f1f1f' : '#fff' },
            }],
        };
    }, [data, darkMode]);

    // 年度对比柱状图配置
    const yearlyBarOption = useMemo(() => {
        const sr = data?.strategy_returns;
        const br = data?.benchmark_returns;
        if (!sr?.yearly_returns?.years) return null;

        const years = sr.yearly_returns.years.map(String);
        const strategyYearly = sr.yearly_returns.returns || [];
        const benchmarkYearly = br?.yearly_returns?.returns || [];

        return {
            backgroundColor: 'transparent',
            title: {
                text: '年度收益率对比',
                textStyle: { fontSize: 16, fontWeight: 600, color: darkMode ? '#ffffffd9' : '#141414' },
                left: 0,
            },
            tooltip: {
                trigger: 'axis',
                backgroundColor: darkMode ? '#1f1f1f' : '#fff',
                borderColor: darkMode ? '#303030' : '#e8e8e8',
                textStyle: { color: darkMode ? '#ffffffd9' : '#141414' },
                formatter: (params) => {
                    let html = `<div style="font-weight:600;margin-bottom:4px">${params[0].axisValue}年</div>`;
                    params.forEach(p => {
                        html += `<div>${p.marker} ${p.seriesName}: <b>${fmt.formatPercent(p.value)}</b></div>`;
                    });
                    return html;
                },
            },
            legend: {
                data: ['策略', '基准'],
                top: 0, right: 0,
                textStyle: { color: darkMode ? '#ffffffa6' : '#595959' },
            },
            grid: { left: 60, right: 20, top: 50, bottom: 40 },
            xAxis: {
                type: 'category', data: years,
                axisLabel: { color: darkMode ? '#ffffff73' : '#8c8c8c' },
                axisLine: { lineStyle: { color: darkMode ? '#303030' : '#d9d9d9' } },
            },
            yAxis: {
                type: 'value',
                axisLabel: { color: darkMode ? '#ffffff73' : '#8c8c8c', formatter: '{value}%' },
                splitLine: { lineStyle: { color: darkMode ? '#303030' : '#f0f0f0' } },
            },
            series: [
                {
                    name: '策略', type: 'bar', data: strategyYearly.map(v => v),
                    itemStyle: { color: '#cf1322' }, barGap: '20%',
                },
                {
                    name: '基准', type: 'bar', data: benchmarkYearly.map(v => v),
                    itemStyle: { color: '#1677ff' },
                },
            ],
        };
    }, [data, darkMode]);

    const { chartRef: dailyRef } = useECharts(dailyHistOption, { theme: darkMode ? 'dark' : null });
    const { chartRef: monthlyRef } = useECharts(monthlyHeatmapOption, { theme: darkMode ? 'dark' : null });
    const { chartRef: yearlyRef } = useECharts(yearlyBarOption, { theme: darkMode ? 'dark' : null });

    // 月度收益表格数据
    const monthlyTableData = useMemo(() => {
        const sr = data?.strategy_returns;
        if (!sr?.monthly_returns?.dates) return [];
        return sr.monthly_returns.dates.map((d, i) => ({
            key: d,
            date: d,
            return: sr.monthly_returns.returns[i],
        })).filter(d => d.return !== null);
    }, [data]);

    // 年度收益表格数据
    const yearlyTableData = useMemo(() => {
        const sr = data?.strategy_returns;
        const br = data?.benchmark_returns;
        if (!sr?.yearly_returns?.years) return [];
        return sr.yearly_returns.years.map((y, i) => ({
            key: y,
            year: y,
            strategy: sr.yearly_returns.returns[i],
            benchmark: br?.yearly_returns?.returns?.[i],
        }));
    }, [data]);

    return (
        <div>
            {/* 日收益率直方图 */}
            {dailyHistOption && (
                <div className="chart-container">
                    <div ref={dailyRef} style={{ width: '100%', height: 350 }} />
                </div>
            )}

            <Row gutter={[20, 20]}>
                {/* 月度热力图 */}
                <Col xs={24}>
                    {monthlyHeatmapOption && (
                        <div className="chart-container">
                            <div ref={monthlyRef} style={{ width: '100%', height: 300 }} />
                        </div>
                    )}
                </Col>

                {/* 年度对比 */}
                <Col xs={24}>
                    {yearlyBarOption && (
                        <div className="chart-container">
                            <div ref={yearlyRef} style={{ width: '100%', height: 300 }} />
                        </div>
                    )}
                </Col>
            </Row>

            {/* 数据表格 */}
            <Row gutter={[20, 20]}>
                <Col xs={24}>
                    <div className="chart-container">
                        <div className="chart-title">月度收益率</div>
                        <Table
                            dataSource={monthlyTableData}
                            columns={[
                                { title: '月份', dataIndex: 'date', key: 'date', align: 'center', sorter: (a, b) => a.date.localeCompare(b.date) },
                                {
                                    title: '收益率', dataIndex: 'return', key: 'return', align: 'center',
                                    sorter: (a, b) => (a.return || 0) - (b.return || 0),
                                    render: v => <span style={{ color: fmt.getColor(v) }}>{fmt.formatPercent(v)}</span>,
                                },
                            ]}
                            size="small"
                            pagination={{ pageSize: 12, size: 'small' }}
                        />
                    </div>
                </Col>
                <Col xs={24}>
                    <div className="chart-container">
                        <div className="chart-title">年度收益率</div>
                        <Table
                            dataSource={yearlyTableData}
                            columns={[
                                { title: '年份', dataIndex: 'year', key: 'year', align: 'center' },
                                {
                                    title: '策略收益率', dataIndex: 'strategy', key: 'strategy', align: 'center',
                                    sorter: (a, b) => (a.strategy || 0) - (b.strategy || 0),
                                    render: v => <span style={{ color: fmt.getColor(v) }}>{fmt.formatPercent(v)}</span>,
                                },
                                {
                                    title: '基准收益率', dataIndex: 'benchmark', key: 'benchmark', align: 'center',
                                    sorter: (a, b) => (a.benchmark || 0) - (b.benchmark || 0),
                                    render: v => <span style={{ color: fmt.getColor(v) }}>{fmt.formatPercent(v)}</span>,
                                },
                            ]}
                            size="small"
                            pagination={false}
                        />
                    </div>
                </Col>
            </Row>
        </div>
    );
};
