/**
 * PositionAnalysis — 持仓分析页面
 * 资金配置面积图、每日盈亏柱状图
 */

window.PositionAnalysisComponent = function PositionAnalysis({ data, darkMode }) {
    const { useState, useMemo, useCallback } = React;
    const { Segmented, Empty } = antd;
    const fmt = FormatUtils;

    const [pnlMode, setPnlMode] = useState('amount'); // 'amount' | 'percent'
    const [selectedDate, setSelectedDate] = useState(null);

    const positions = data?.daily_positions;
    const dailyData = positions?.daily_positions || [];

    // 资金配置面积图
    const fundAllocationOption = useMemo(() => {
        if (dailyData.length === 0) return null;

        const dates = dailyData.map(d => fmt.formatDate(d.date));
        const marketValues = dailyData.map(d => d.market_value || 0);
        const cashValues = dailyData.map(d => d.cash || 0);

        return {
            backgroundColor: 'transparent',
            title: {
                text: '资金配置',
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
                    let total = 0;
                    params.forEach(p => { total += p.value || 0; });
                    params.forEach(p => {
                        const pct = total > 0 ? ((p.value / total) * 100).toFixed(1) : 0;
                        html += `<div>${p.marker} ${p.seriesName}: ${fmt.formatMoney(p.value, 0)} (${pct}%)</div>`;
                    });
                    html += `<div style="border-top:1px solid ${darkMode ? '#303030' : '#f0f0f0'};margin-top:4px;padding-top:4px;font-weight:600">总资产: ${fmt.formatMoney(total, 0)}</div>`;
                    return html;
                },
            },
            legend: {
                data: ['市值', '现金'], top: 0, right: 0,
                textStyle: { color: darkMode ? '#ffffffa6' : '#595959' },
            },
            grid: { left: 80, right: 20, top: 40, bottom: 60 },
            xAxis: {
                type: 'category', data: dates,
                axisLabel: { color: darkMode ? '#ffffff73' : '#8c8c8c' },
                axisLine: { lineStyle: { color: darkMode ? '#303030' : '#d9d9d9' } },
            },
            yAxis: {
                type: 'value',
                axisLabel: { color: darkMode ? '#ffffff73' : '#8c8c8c', formatter: v => v >= 10000 ? (v / 10000).toFixed(0) + '万' : v },
                splitLine: { lineStyle: { color: darkMode ? '#303030' : '#f0f0f0' } },
            },
            dataZoom: [
                { type: 'inside', start: 0, end: 100 },
                { type: 'slider', start: 0, end: 100, bottom: 10, height: 18, textStyle: { color: darkMode ? '#ffffff73' : '#8c8c8c' } },
            ],
            series: [
                { name: '市值', type: 'line', stack: 'total', areaStyle: { opacity: 0.6 }, lineStyle: { width: 1 }, symbol: 'none', color: '#cf1322', data: marketValues },
                { name: '现金', type: 'line', stack: 'total', areaStyle: { opacity: 0.6 }, lineStyle: { width: 1 }, symbol: 'none', color: '#52c41a', data: cashValues },
            ],
        };
    }, [dailyData, darkMode]);

    // 每日盈亏柱状图
    const dailyPnlOption = useMemo(() => {
        if (dailyData.length === 0) return null;

        const dates = dailyData.map(d => fmt.formatDate(d.date));
        const values = dailyData.map(d => pnlMode === 'amount' ? (d.daily_pnl || 0) : (d.daily_pnl_pct || 0));

        return {
            backgroundColor: 'transparent',
            tooltip: {
                trigger: 'axis',
                backgroundColor: darkMode ? '#1f1f1f' : '#fff',
                borderColor: darkMode ? '#303030' : '#e8e8e8',
                textStyle: { color: darkMode ? '#ffffffd9' : '#141414' },
                formatter: (params) => {
                    const p = params[0];
                    const v = pnlMode === 'amount' ? fmt.formatMoney(p.value) : fmt.formatPercent(p.value);
                    return `${p.axisValue}<br/>${p.marker} 盈亏: <b style="color:${p.value >= 0 ? '#cf1322' : '#3f8600'}">${v}</b>`;
                },
            },
            grid: { left: 70, right: 20, top: 20, bottom: 60 },
            xAxis: {
                type: 'category', data: dates,
                axisLabel: { color: darkMode ? '#ffffff73' : '#8c8c8c' },
                axisLine: { lineStyle: { color: darkMode ? '#303030' : '#d9d9d9' } },
            },
            yAxis: {
                type: 'value',
                axisLabel: {
                    color: darkMode ? '#ffffff73' : '#8c8c8c',
                    formatter: pnlMode === 'amount' ? (v => v >= 10000 || v <= -10000 ? (v / 10000).toFixed(0) + '万' : v) : (v => v + '%'),
                },
                splitLine: { lineStyle: { color: darkMode ? '#303030' : '#f0f0f0' } },
            },
            dataZoom: [
                { type: 'inside', start: 0, end: 100 },
                { type: 'slider', start: 0, end: 100, bottom: 10, height: 18, textStyle: { color: darkMode ? '#ffffff73' : '#8c8c8c' } },
            ],
            series: [{
                type: 'bar', data: values.map(v => ({
                    value: v,
                    itemStyle: { color: v >= 0 ? '#cf1322' : '#3f8600' },
                })),
            }],
        };
    }, [dailyData, darkMode, pnlMode]);

    const { chartRef: fundRef } = useECharts(fundAllocationOption, { theme: darkMode ? 'dark' : null });
    const { chartRef: pnlRef } = useECharts(dailyPnlOption, { theme: darkMode ? 'dark' : null });

    // 点击图表选择日期
    const handleDateSelect = useCallback((date) => {
        setSelectedDate(date);
    }, []);

    if (!positions || dailyData.length === 0) {
        return <Empty description="暂无持仓数据" />;
    }

    // 默认选中最后一天
    const displayDate = selectedDate || fmt.formatDate(dailyData[dailyData.length - 1].date);

    return (
        <div>
            <div className="chart-container">
                <div ref={fundRef} style={{ width: '100%', height: 300 }} />
            </div>

            <div className="chart-container">
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 12 }}>
                    <span className="chart-title" style={{ marginBottom: 0, borderBottom: 'none', paddingBottom: 0 }}>每日盈亏</span>
                    <Segmented
                        options={[
                            { label: '金额', value: 'amount' },
                            { label: '百分比', value: 'percent' },
                        ]}
                        value={pnlMode}
                        onChange={setPnlMode}
                        size="small"
                    />
                </div>
                <div ref={pnlRef} style={{ width: '100%', height: 300 }} />
            </div>

            {/* 持仓明细 */}
            <PositionDetailComponent
                dailyData={dailyData}
                selectedDate={displayDate}
                onDateChange={setSelectedDate}
                darkMode={darkMode}
            />
        </div>
    );
};
