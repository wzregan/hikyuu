/**
 * DataLoader — 数据加载组件
 * 在线模式：从后端 API 加载；离线模式：上传 ZIP 文件
 */

window.DataLoaderComponent = function DataLoader({ onDataLoaded, serverAvailable, backtestList }) {
    const { useState, useCallback, useRef } = React;
    const { Upload, Button, Select, Card, Space, Typography, message, Divider, Spin, Row, Col } = antd;
    const { Title, Text, Paragraph } = Typography;

    const [uploading, setUploading] = useState(false);
    const [selectedBacktest, setSelectedBacktest] = useState(null);
    const [apiLoading, setApiLoading] = useState(false);
    const fileInputRef = useRef(null);

    // 从 API 加载
    const handleApiLoad = useCallback(async (name) => {
        if (!name) return;
        setApiLoading(true);
        try {
            const detail = await ApiUtils.fetchBacktestDetail(name);
            onDataLoaded(detail);
            message.success(`已加载回测: ${detail.backtest_name || name}`);
        } catch (e) {
            message.error(`加载失败: ${e.message}`);
        } finally {
            setApiLoading(false);
        }
    }, [onDataLoaded]);

    // 处理 ZIP 上传
    const handleZipUpload = useCallback(async (file) => {
        setUploading(true);
        try {
            const zip = await JSZip.loadAsync(file);

            // 查找根目录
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

            // 滚动指标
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

            // 交易数据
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

            onDataLoaded(result);
            message.success(`已加载回测: ${result.backtest_name}`);
        } catch (e) {
            message.error('解析 ZIP 失败: ' + (e.message || '未知错误'));
        } finally {
            setUploading(false);
        }
        return false; // 阻止默认上传行为
    }, [onDataLoaded]);

    return (
        <div className="welcome-page">
            <div style={{ marginBottom: 32 }}>
                <div style={{ fontSize: 64, marginBottom: 16 }}>📐</div>
                <h2 style={{ color: 'var(--text-primary)' }}>Hikyuu 回测数据可视化平台</h2>
                <p style={{ color: 'var(--text-secondary)' }}>
                    加载回测数据，开始分析策略表现
                </p>
            </div>

            <Row gutter={24} style={{ maxWidth: 800, width: '100%', alignItems: 'stretch' }}>
                {/* 在线模式 */}
                <Col span={12} style={{ display: 'flex' }}>
                    <Card
                        title="🌐 在线加载"
                        style={{ background: 'var(--bg-card)', borderColor: 'var(--border-color)', width: '100%', display: 'flex', flexDirection: 'column' }}
                        headStyle={{ borderColor: 'var(--border-color)' }}
                        bodyStyle={{ flex: 1 }}
                    >
                        {serverAvailable ? (
                            <Space direction="vertical" style={{ width: '100%' }} size="middle">
                                <Text style={{ color: 'var(--text-secondary)' }}>
                                    从后端服务加载回测数据
                                </Text>
                                <Select
                                    placeholder="选择回测数据..."
                                    style={{ width: '100%' }}
                                    onChange={(v) => setSelectedBacktest(v)}
                                    options={(backtestList || []).map(bt => ({
                                        value: bt.name,
                                        label: (
                                            <span>
                                                {bt.backtest_name}
                                                <span style={{ color: '#8c8c8c', marginLeft: 8, fontSize: 12 }}>
                                                    {bt.date}
                                                </span>
                                            </span>
                                        ),
                                    }))}
                                />
                                <Button
                                    type="primary"
                                    block
                                    loading={apiLoading}
                                    disabled={!selectedBacktest}
                                    onClick={() => handleApiLoad(selectedBacktest)}
                                >
                                    加载数据
                                </Button>
                            </Space>
                        ) : (
                            <div style={{ textAlign: 'center', padding: '20px 0' }}>
                                <Text type="secondary">
                                    ⚠️ 后端服务未连接
                                </Text>
                                <br />
                                <Text type="secondary" style={{ fontSize: 12 }}>
                                    请启动后端服务或使用离线模式
                                </Text>
                            </div>
                        )}
                    </Card>
                </Col>

                {/* 离线模式 */}
                <Col span={12} style={{ display: 'flex' }}>
                    <Card
                        title="📁 离线上传"
                        style={{ background: 'var(--bg-card)', borderColor: 'var(--border-color)', width: '100%', display: 'flex', flexDirection: 'column' }}
                        headStyle={{ borderColor: 'var(--border-color)' }}
                        bodyStyle={{ flex: 1 }}
                    >
                        <Space direction="vertical" style={{ width: '100%' }} size="middle">
                            <Text style={{ color: 'var(--text-secondary)' }}>
                                上传 export_all 导出的 ZIP 文件
                            </Text>
                            <Upload.Dragger
                                accept=".zip"
                                showUploadList={false}
                                customRequest={() => {}}
                                beforeUpload={handleZipUpload}
                                disabled={uploading}
                                style={{ borderColor: 'var(--border-color)' }}
                            >
                                {uploading ? (
                                    <Spin tip="解析中..." />
                                ) : (
                                    <div style={{ padding: '16px 0' }}>
                                        <p style={{ fontSize: 32, marginBottom: 8 }}>📦</p>
                                        <p style={{ color: 'var(--text-secondary)' }}>
                                            拖拽 ZIP 文件到此处，或点击选择
                                        </p>
                                    </div>
                                )}
                            </Upload.Dragger>
                        </Space>
                    </Card>
                </Col>
            </Row>
        </div>
    );
};
