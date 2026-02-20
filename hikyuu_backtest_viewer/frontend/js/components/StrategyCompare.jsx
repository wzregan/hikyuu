/**
 * StrategyCompare — 策略对比页面
 * 策略管理 + 核心指标横向对比表格 + 多策略收益率曲线叠加
 */

window.StrategyCompareComponent = function StrategyCompare({
    strategies,
    darkMode,
    onAddStrategy,
    onRemoveStrategy,
    serverAvailable,
    backtestList,
}) {
    const { useMemo, useState, useCallback } = React;
    const { Table, Empty, Row, Col, Tag, Card, Select, Button, Space, Typography, message, Divider, Upload, Spin } = antd;
    const { Text } = Typography;
    const fmt = FormatUtils;

    const [loading, setLoading] = useState(false);
    const [uploading, setUploading] = useState(false);

    // 已加载策略名列表（用于过滤下拉框中已存在的）
    const loadedNames = useMemo(() => new Set(strategies.map(s => s.name)), [strategies]);

    // 从后端加载策略
    const handleAddFromServer = useCallback(async (dirName) => {
        if (!dirName) return;
        if (loadedNames.has(dirName)) {
            message.info('该策略已加载');
            return;
        }
        setLoading(true);
        try {
            const detail = await ApiUtils.fetchBacktestDetail(dirName);
            onAddStrategy(detail);
            message.success(`已添加策略: ${detail.backtest_name || dirName}`);
        } catch (e) {
            message.error(`加载失败: ${e.message}`);
        } finally {
            setLoading(false);
        }
    }, [loadedNames, onAddStrategy]);

    // 处理 ZIP 上传添加策略
    const handleZipUpload = useCallback(async (file) => {
        setUploading(true);
        try {
            const zip = await JSZip.loadAsync(file);
            let rootPrefix = '';
            const entries = Object.keys(zip.files);
            for (const entry of entries) {
                if (entry.endsWith('export_summary.json') || entry.endsWith('performance_metrics.json')) {
                    const parts = entry.split('/');
                    if (parts.length > 1) {
                        rootPrefix = parts.slice(0, -1).join('/') + '/';
                    }
                    break;
                }
            }

            const readJson = async (path) => {
                const f = zip.file(rootPrefix + path);
                if (!f) return null;
                return JSON.parse(await f.async('text'));
            };
            const readCsv = async (path) => {
                const f = zip.file(rootPrefix + path);
                if (!f) return null;
                const text = await f.async('text');
                return new Promise(resolve => {
                    Papa.parse(text, {
                        header: true, dynamicTyping: true, skipEmptyLines: true,
                        complete: r => resolve(r.data),
                    });
                });
            };

            const exportSummary = await readJson('export_summary.json');
            const benchmark = exportSummary?.benchmark_code || 'sh000300';
            const performanceMetrics = await readJson('performance_metrics.json');
            const dailyPositions = await readJson('daily_positions.json');
            const strategyReturns = await readJson(`strategy_returns_${benchmark}.json`);
            const benchmarkReturns = await readJson(`benchmark_returns_${benchmark}.json`);

            let performanceCurves = await readCsv(`performance_curves_${benchmark}.csv`);
            if (performanceCurves) {
                performanceCurves = performanceCurves.map(row => ({
                    date: row.date || '', strategy_return: row.strategy_return,
                    benchmark_return: row.benchmark_return, excess_return: row.excess_return,
                    market_value: row.market_value, cash: row.cash, total_assets: row.total_assets,
                }));
            }

            const rollingFileMap = {
                strategy_rolling_returns: 'strategy_rolling_returns.csv',
                benchmark_rolling_returns: 'benchmark_rolling_returns.csv',
                rolling_alpha: 'rolling_alpha.csv', rolling_beta: 'rolling_beta.csv',
                rolling_sharpe: 'rolling_sharpe.csv', rolling_ir: 'rolling_ir.csv',
                rolling_max_drawdown: 'rolling_max_drawdown.csv',
            };
            const pMap = { '1个月': '1m', '3个月': '3m', '6个月': '6m', '12个月': '12m' };
            const rolling = {};
            for (const [key, fn] of Object.entries(rollingFileMap)) {
                const rows = await readCsv(fn);
                if (rows) {
                    rolling[key] = rows.map(r => {
                        const item = { date: r['日期'] || r.date || '' };
                        for (const [cn, en] of Object.entries(pMap)) {
                            item[en] = r[cn] !== undefined ? r[cn] : (r[en] !== undefined ? r[en] : null);
                            if (item[en] !== null && isNaN(item[en])) item[en] = null;
                        }
                        return item;
                    });
                } else rolling[key] = null;
            }

            const bsSummary = await readCsv('stock_bs_points/_summary.csv');
            const tradeRecords = await readCsv('stock_bs_points/_trade_records.csv');
            const stockFiles = [];
            const bsPrefix = rootPrefix + 'stock_bs_points/';
            for (const p of entries) {
                if (p.startsWith(bsPrefix) && p.endsWith('.csv') && !p.split('/').pop().startsWith('_')) {
                    stockFiles.push(p.split('/').pop().replace('.csv', ''));
                }
            }

            const dirName = rootPrefix ? rootPrefix.replace(/\/$/, '') : file.name.replace('.zip', '');
            const nm = dirName.match(/^(.+)_(\d{8})$/);

            const result = {
                name: dirName, backtest_name: nm ? nm[1] : dirName, date: nm ? nm[2] : '',
                benchmark_code: benchmark, export_summary: exportSummary,
                performance_metrics: performanceMetrics, performance_curves: performanceCurves,
                strategy_returns: strategyReturns, benchmark_returns: benchmarkReturns,
                daily_positions: dailyPositions, rolling, trades: { summary: bsSummary, trade_records: tradeRecords, stock_files: stockFiles },
                _zip: zip, _rootPrefix: rootPrefix,
            };

            onAddStrategy(result);
            message.success(`已添加策略: ${result.backtest_name}`);
        } catch (e) {
            message.error('解析 ZIP 失败: ' + (e.message || '未知错误'));
        } finally {
            setUploading(false);
        }
        return false;
    }, [onAddStrategy]);

    // 指标横向对比表格数据
    const compareTableData = useMemo(() => {
        if (strategies.length < 2) return [];
        const metricDefs = [
            { key: 'strategy_return', label: '策略总收益率', path: 'return_metrics.strategy_return', format: 'percent' },
            { key: 'annualized_return', label: '年化收益率', path: 'return_metrics.annualized_return', format: 'percent' },
            { key: 'benchmark_return', label: '基准收益率', path: 'return_metrics.benchmark_return', format: 'percent' },
            { key: 'excess_return', label: '超额收益率', path: 'return_metrics.excess_return', format: 'percent' },
            { key: 'max_drawdown', label: '最大回撤', path: 'risk_metrics.max_drawdown', format: 'percent' },
            { key: 'sharpe_ratio', label: '夏普比率', path: 'risk_adjusted_metrics.sharpe_ratio', format: 'ratio' },
            { key: 'sortino_ratio', label: '索提诺比率', path: 'risk_adjusted_metrics.sortino_ratio', format: 'ratio' },
            { key: 'information_ratio', label: '信息比率', path: 'risk_adjusted_metrics.information_ratio', format: 'ratio' },
            { key: 'alpha', label: 'Alpha', path: 'risk_adjusted_metrics.alpha', format: 'ratio' },
            { key: 'beta', label: 'Beta', path: 'risk_adjusted_metrics.beta', format: 'ratio' },
            { key: 'total_win_rate', label: '胜率', path: 'trading_metrics.total_win_rate', format: 'percent' },
            { key: 'profit_loss_ratio', label: '盈亏比', path: 'trading_metrics.profit_loss_ratio', format: 'ratio' },
        ];

        return metricDefs.map(def => {
            const row = { key: def.key, metric: def.label };
            strategies.forEach((s, i) => {
                const metrics = s.performance_metrics || {};
                const parts = def.path.split('.');
                let val = metrics;
                for (const p of parts) { val = val?.[p]; }
                row[`s${i}`] = val;
                row[`f${i}`] = def.format;
            });
            return row;
        });
    }, [strategies]);

    // 表格列
    const compareColumns = useMemo(() => {
        if (strategies.length < 2) return [];
        return [
            { title: '指标', dataIndex: 'metric', key: 'metric', width: 120, fixed: 'left', align: 'center' },
            ...strategies.map((s, i) => ({
                title: <Tag color={['blue', 'green', 'orange', 'purple', 'cyan'][i % 5]}>{s.backtest_name || s.name}</Tag>,
                dataIndex: `s${i}`,
                key: `s${i}`,
                width: 140,
                align: 'center',
                render: (val, record) => {
                    const f = record[`f${i}`];
                    if (val === null || val === undefined) return '--';
                    const formatted = f === 'percent' ? fmt.formatPercent(val) : fmt.formatRatio(val);
                    return <span style={{ color: fmt.getColor(val), fontWeight: 600 }}>{formatted}</span>;
                },
            })),
        ];
    }, [strategies]);

    // 多策略收益率曲线
    const curveOption = useMemo(() => {
        if (strategies.length < 2) return null;
        const colors = ['#cf1322', '#1677ff', '#faad14', '#722ed1', '#13c2c2'];
        const seriesList = [];
        let maxLen = 0;
        let allDates = [];

        strategies.forEach((s, i) => {
            const curves = s.performance_curves;
            if (!curves || curves.length === 0) return;
            const dates = curves.map(d => fmt.formatDate(d.date));
            const values = curves.map(d => d.strategy_return);
            if (dates.length > maxLen) {
                maxLen = dates.length;
                allDates = dates;
            }
            seriesList.push({
                name: s.backtest_name || s.name,
                type: 'line',
                data: values,
                lineStyle: { width: 2 },
                symbol: 'none',
                color: colors[i % colors.length],
            });
        });

        if (seriesList.length === 0) return null;

        return {
            backgroundColor: 'transparent',
            title: {
                text: '策略收益率对比',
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
                        const val = p.value !== null && p.value !== undefined ? `${Number(p.value).toFixed(4)}%` : '--';
                        html += `<div style="display:flex;justify-content:space-between;gap:20px">`;
                        html += `<span>${p.marker} ${p.seriesName}</span><span style="font-weight:600">${val}</span></div>`;
                    });
                    return html;
                },
            },
            legend: {
                data: seriesList.map(s => s.name),
                top: 0, right: 0,
                textStyle: { color: darkMode ? '#ffffffa6' : '#595959' },
            },
            grid: { left: 60, right: 20, top: 50, bottom: 60 },
            xAxis: {
                type: 'category', data: allDates,
                axisLabel: { color: darkMode ? '#ffffff73' : '#8c8c8c' },
                axisLine: { lineStyle: { color: darkMode ? '#303030' : '#d9d9d9' } },
            },
            yAxis: {
                type: 'value',
                axisLabel: { color: darkMode ? '#ffffff73' : '#8c8c8c', formatter: '{value}%' },
                splitLine: { lineStyle: { color: darkMode ? '#303030' : '#f0f0f0' } },
            },
            dataZoom: [
                { type: 'inside', start: 0, end: 100 },
                { type: 'slider', start: 0, end: 100, bottom: 10, height: 18, textStyle: { color: darkMode ? '#ffffff73' : '#8c8c8c' } },
            ],
            series: seriesList,
        };
    }, [strategies, darkMode]);

    const { chartRef } = useECharts(curveOption, { theme: darkMode ? 'dark' : null });

    // 月度收益率对比柱状图
    const monthlyBarOption = useMemo(() => {
        if (strategies.length < 2) return null;
        const colors = ['#cf1322', '#1677ff', '#faad14', '#722ed1', '#13c2c2'];

        // 收集所有策略的月度数据
        const allMonths = new Set();
        const strategyMonthly = strategies.map(s => {
            const sr = s.strategy_returns;
            const map = {};
            if (sr?.monthly_returns?.dates && sr?.monthly_returns?.returns) {
                sr.monthly_returns.dates.forEach((d, i) => {
                    if (sr.monthly_returns.returns[i] !== null) {
                        map[d] = sr.monthly_returns.returns[i];
                        allMonths.add(d);
                    }
                });
            }
            return map;
        });

        if (allMonths.size === 0) return null;
        const sortedMonths = [...allMonths].sort();

        const seriesList = strategies.map((s, i) => ({
            name: s.backtest_name || s.name,
            type: 'line',
            data: sortedMonths.map(m => strategyMonthly[i][m] ?? null),
            itemStyle: { color: colors[i % colors.length] },
            lineStyle: { width: 1.5 },
            symbol: 'circle',
            symbolSize: 3,
            smooth: false,
        }));

        return {
            backgroundColor: 'transparent',
            title: {
                text: '月度收益率对比',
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
                        const val = p.value !== null && p.value !== undefined ? `${Number(p.value).toFixed(4)}%` : '--';
                        html += `<div style="display:flex;justify-content:space-between;gap:20px">`;
                        html += `<span>${p.marker} ${p.seriesName}</span><span style="font-weight:600">${val}</span></div>`;
                    });
                    return html;
                },
            },
            legend: {
                data: seriesList.map(s => s.name),
                top: 0, right: 0,
                textStyle: { color: darkMode ? '#ffffffa6' : '#595959' },
            },
            grid: { left: 60, right: 20, top: 50, bottom: 60 },
            xAxis: {
                type: 'category', data: sortedMonths,
                axisLabel: { color: darkMode ? '#ffffffd9' : '#595959', fontSize: 11, rotate: 45 },
                axisLine: { lineStyle: { color: darkMode ? '#303030' : '#d9d9d9' } },
            },
            yAxis: {
                type: 'value',
                axisLabel: { color: darkMode ? '#ffffff73' : '#8c8c8c', formatter: '{value}%' },
                splitLine: { lineStyle: { color: darkMode ? '#303030' : '#f0f0f0' } },
            },
            dataZoom: [
                { type: 'inside', start: 0, end: 100 },
                { type: 'slider', start: 0, end: 100, bottom: 10, height: 18, textStyle: { color: darkMode ? '#ffffff73' : '#8c8c8c' } },
            ],
            series: seriesList,
        };
    }, [strategies, darkMode]);

    const { chartRef: monthlyBarRef } = useECharts(monthlyBarOption, { theme: darkMode ? 'dark' : null });

    // 可供添加的后端策略（过滤掉已加载的）
    const availableBacktests = useMemo(() => {
        if (!backtestList) return [];
        return backtestList.filter(bt => !loadedNames.has(bt.name));
    }, [backtestList, loadedNames]);

    return (
        <div>
            {/* 策略管理区 */}
            <div className="chart-container">
                <div className="chart-title">📦 策略管理</div>
                <Row gutter={16} style={{ marginBottom: 16 }}>
                    {/* 从后端添加 */}
                    {serverAvailable && (
                        <Col flex="1">
                            <Space direction="vertical" style={{ width: '100%' }} size="small">
                                <Text style={{ color: 'var(--text-secondary)', fontSize: 13 }}>从后端加载策略：</Text>
                                <Space.Compact style={{ width: '100%' }}>
                                    <Select
                                        placeholder={availableBacktests.length > 0 ? '选择要添加的策略...' : '没有更多可添加的策略'}
                                        style={{ flex: 1 }}
                                        disabled={availableBacktests.length === 0 || loading}
                                        onChange={handleAddFromServer}
                                        value={null}
                                        loading={loading}
                                        options={availableBacktests.map(bt => ({
                                            value: bt.name,
                                            label: (
                                                React.createElement('span', null,
                                                    bt.backtest_name,
                                                    bt.date ? React.createElement('span', {
                                                        style: { color: '#8c8c8c', marginLeft: 8, fontSize: 11 }
                                                    }, bt.date) : null
                                                )
                                            ),
                                        }))}
                                    />
                                </Space.Compact>
                            </Space>
                        </Col>
                    )}

                    {/* ZIP 上传添加 */}
                    <Col flex="none">
                        <Space direction="vertical" size="small">
                            <Text style={{ color: 'var(--text-secondary)', fontSize: 13 }}>或上传 ZIP 文件：</Text>
                            <Upload
                                accept=".zip"
                                showUploadList={false}
                                customRequest={() => {}}
                                beforeUpload={handleZipUpload}
                                disabled={uploading}
                            >
                                <Button loading={uploading} icon={uploading ? undefined : React.createElement('span', null, '📁')}>
                                    {uploading ? '解析中...' : '上传 ZIP'}
                                </Button>
                            </Upload>
                        </Space>
                    </Col>
                </Row>

                {/* 已加载策略列表 */}
                {strategies.length > 0 && (
                    <>
                        <Divider style={{ margin: '12px 0' }} />
                        <div>
                            <Text style={{ color: 'var(--text-secondary)', fontSize: 13, marginRight: 8 }}>
                                已加载策略（{strategies.length} 个）：
                            </Text>
                            <Space wrap size={[8, 8]}>
                                {strategies.map((s, i) => (
                                    <Tag
                                        key={s.name}
                                        color={['blue', 'green', 'orange', 'purple', 'cyan'][i % 5]}
                                        closable={strategies.length > 1}
                                        onClose={(e) => { e.preventDefault(); onRemoveStrategy(i); }}
                                        style={{ fontSize: 13, padding: '2px 8px' }}
                                    >
                                        {s.backtest_name || s.name}
                                        {s.date ? ` (${s.date})` : ''}
                                    </Tag>
                                ))}
                            </Space>
                        </div>
                    </>
                )}
            </div>

            {/* 对比内容 */}
            {strategies.length < 2 ? (
                <div className="chart-container">
                    <Empty
                        description={
                            <span style={{ color: 'var(--text-secondary)' }}>
                                请在上方添加至少 2 个策略进行对比分析
                                <br />
                                <Text type="secondary" style={{ fontSize: 12 }}>
                                    当前已加载 {strategies.length} 个策略，还需添加 {2 - strategies.length} 个
                                </Text>
                            </span>
                        }
                        style={{ padding: '40px 0' }}
                    />
                </div>
            ) : (
                <>
                    {/* 指标对比表 */}
                    <div className="chart-container">
                        <div className="chart-title">核心指标对比</div>
                        <Table
                            dataSource={compareTableData}
                            columns={compareColumns}
                            size="small"
                            pagination={false}
                            scroll={{ x: 120 + strategies.length * 140 }}
                        />
                    </div>

                    {/* 收益率曲线对比 */}
                    {curveOption && (
                        <div className="chart-container">
                            <div ref={chartRef} style={{ width: '100%', height: 400 }} />
                        </div>
                    )}

                    {/* 月度收益率对比 */}
                    {monthlyBarOption && (
                        <div className="chart-container">
                            <div ref={monthlyBarRef} style={{ width: '100%', height: 400 }} />
                        </div>
                    )}
                </>
            )}
        </div>
    );
};
