/**
 * useBacktestData — 管理单个回测数据的加载状态
 */

window.useBacktestData = (function () {
    const { useState, useCallback } = React;

    return function useBacktestData() {
        const [data, setData] = useState(null);
        const [loading, setLoading] = useState(false);
        const [error, setError] = useState(null);

        /**
         * 从后端 API 加载回测详情
         */
        const loadFromApi = useCallback(async (backtestName) => {
            setLoading(true);
            setError(null);
            try {
                const detail = await ApiUtils.fetchBacktestDetail(backtestName);
                setData(detail);
                return detail;
            } catch (e) {
                setError(e.message || '加载失败');
                throw e;
            } finally {
                setLoading(false);
            }
        }, []);

        /**
         * 从 ZIP 文件加载回测数据（离线模式）
         */
        const loadFromZip = useCallback(async (file) => {
            setLoading(true);
            setError(null);
            try {
                const zip = await JSZip.loadAsync(file);

                // 查找根目录（ZIP 可能有一层目录包裹）
                let rootPrefix = '';
                const entries = Object.keys(zip.files);
                const firstEntry = entries[0];
                if (firstEntry && firstEntry.includes('/')) {
                    rootPrefix = firstEntry.split('/')[0] + '/';
                }

                // 解析辅助函数
                const readJson = async (path) => {
                    const fullPath = rootPrefix + path;
                    const f = zip.file(fullPath);
                    if (!f) return null;
                    const text = await f.async('text');
                    return JSON.parse(text);
                };

                const readCsv = async (path) => {
                    const fullPath = rootPrefix + path;
                    const f = zip.file(fullPath);
                    if (!f) return null;
                    const text = await f.async('text');
                    return new Promise((resolve) => {
                        Papa.parse(text, {
                            header: true,
                            dynamicTyping: true,
                            skipEmptyLines: true,
                            complete: (result) => resolve(result.data),
                        });
                    });
                };

                // 读取 export_summary 获取基准代码
                const exportSummary = await readJson('export_summary.json');
                const benchmark = exportSummary?.benchmark_code || 'sh000300';

                // 读取所有数据
                const performanceMetrics = await readJson('performance_metrics.json');
                const dailyPositions = await readJson('daily_positions.json');
                const strategyReturns = await readJson(`strategy_returns_${benchmark}.json`);
                const benchmarkReturns = await readJson(`benchmark_returns_${benchmark}.json`);

                // 绩效曲线 CSV
                let performanceCurves = await readCsv(`performance_curves_${benchmark}.csv`);
                if (performanceCurves) {
                    performanceCurves = performanceCurves.map(row => ({
                        date: row.date || '',
                        strategy_return: row.strategy_return,
                        benchmark_return: row.benchmark_return,
                        excess_return: row.excess_return,
                        market_value: row.market_value,
                        cash: row.cash,
                        total_assets: row.total_assets,
                    }));
                }

                // 滚动指标 CSV
                const rollingFileMap = {
                    strategy_rolling_returns: 'strategy_rolling_returns.csv',
                    benchmark_rolling_returns: 'benchmark_rolling_returns.csv',
                    rolling_alpha: 'rolling_alpha.csv',
                    rolling_beta: 'rolling_beta.csv',
                    rolling_sharpe: 'rolling_sharpe.csv',
                    rolling_ir: 'rolling_ir.csv',
                    rolling_max_drawdown: 'rolling_max_drawdown.csv',
                };
                const periodMap = { '1个月': '1m', '3个月': '3m', '6个月': '6m', '12个月': '12m' };
                const rolling = {};
                for (const [key, filename] of Object.entries(rollingFileMap)) {
                    const rows = await readCsv(filename);
                    if (rows) {
                        rolling[key] = rows.map(row => {
                            const item = { date: row['日期'] || row.date || '' };
                            for (const [cn, en] of Object.entries(periodMap)) {
                                item[en] = row[cn] !== undefined ? row[cn] : (row[en] !== undefined ? row[en] : null);
                                if (item[en] !== null && isNaN(item[en])) item[en] = null;
                            }
                            return item;
                        });
                    } else {
                        rolling[key] = null;
                    }
                }

                // 交易数据
                const bsSummary = await readCsv('stock_bs_points/_summary.csv');
                const tradeRecords = await readCsv('stock_bs_points/_trade_records.csv');

                // 收集股票 K 线文件
                const stockFiles = [];
                const bsPrefix = rootPrefix + 'stock_bs_points/';
                for (const path of entries) {
                    if (path.startsWith(bsPrefix) && path.endsWith('.csv') && !path.includes('/_')) {
                        const filename = path.split('/').pop();
                        stockFiles.push(filename.replace('.csv', ''));
                    }
                }

                // 解析目录名
                const dirName = rootPrefix ? rootPrefix.replace(/\/$/, '') : file.name.replace('.zip', '');
                const nameMatch = dirName.match(/^(.+)_(\d{8})$/);

                const result = {
                    name: dirName,
                    backtest_name: nameMatch ? nameMatch[1] : dirName,
                    date: nameMatch ? nameMatch[2] : '',
                    benchmark_code: benchmark,
                    export_summary: exportSummary,
                    performance_metrics: performanceMetrics,
                    performance_curves: performanceCurves,
                    strategy_returns: strategyReturns,
                    benchmark_returns: benchmarkReturns,
                    daily_positions: dailyPositions,
                    rolling,
                    trades: {
                        summary: bsSummary,
                        trade_records: tradeRecords,
                        stock_files: stockFiles,
                    },
                    // 保存 ZIP 引用，用于后续读取 K 线
                    _zip: zip,
                    _rootPrefix: rootPrefix,
                };

                setData(result);
                return result;
            } catch (e) {
                const msg = '解析 ZIP 文件失败: ' + (e.message || '未知错误');
                setError(msg);
                throw new Error(msg);
            } finally {
                setLoading(false);
            }
        }, []);

        /**
         * 从 ZIP 中读取个股 K 线数据
         */
        const loadKlineFromZip = useCallback(async (stockCode) => {
            if (!data || !data._zip) return null;
            const zip = data._zip;
            const prefix = data._rootPrefix;
            const tryPaths = [
                `${prefix}stock_bs_points/${stockCode}.csv`,
                `${prefix}stock_bs_points/${stockCode.toUpperCase()}.csv`,
                `${prefix}stock_bs_points/${stockCode.toLowerCase()}.csv`,
            ];
            for (const p of tryPaths) {
                const f = zip.file(p);
                if (f) {
                    const text = await f.async('text');
                    return new Promise((resolve) => {
                        Papa.parse(text, {
                            header: true,
                            dynamicTyping: true,
                            skipEmptyLines: true,
                            complete: (result) => resolve(result.data),
                        });
                    });
                }
            }
            return null;
        }, [data]);

        const reset = useCallback(() => {
            setData(null);
            setError(null);
            setLoading(false);
        }, []);

        return {
            data,
            loading,
            error,
            loadFromApi,
            loadFromZip,
            loadKlineFromZip,
            reset,
        };
    };
})();
