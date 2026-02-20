/**
 * KlinePage — K 线图独立页面
 * 提供股票选择器 + K 线图展示，支持从交易记录跳转
 */

window.KlinePageComponent = function KlinePage({ data, darkMode, selectedStock, onSelectStock }) {
    const { useState, useMemo, useEffect } = React;
    const { Card, Tag, Space, Empty } = antd;
    const fmt = FormatUtils;

    // 当前选中的股票
    const [currentStock, setCurrentStock] = useState(selectedStock || null);

    // 如果外部传入了 selectedStock，同步
    useEffect(() => {
        if (selectedStock && selectedStock.code) {
            setCurrentStock(selectedStock);
        }
    }, [selectedStock]);

    // 获取可用的股票列表
    const stockList = useMemo(() => {
        const trades = data?.trades || {};
        const summary = trades.summary || [];
        const stockFiles = trades.stock_files || [];

        // 优先从汇总中获取（有名称信息）
        const stockMap = new Map();
        summary.forEach(s => {
            if (s.stock_code) {
                stockMap.set(s.stock_code.toUpperCase(), {
                    code: s.stock_code,
                    name: s.stock_name || '',
                    buyCount: s.buy_count || 0,
                    sellCount: s.sell_count || 0,
                });
            }
        });

        // 补充 stock_files 中有但 summary 中没有的
        stockFiles.forEach(code => {
            const upper = code.toUpperCase();
            if (!stockMap.has(upper)) {
                stockMap.set(upper, {
                    code: code,
                    name: '',
                    buyCount: 0,
                    sellCount: 0,
                });
            }
        });

        return Array.from(stockMap.values());
    }, [data]);

    // 选择股票
    const handleStockChange = (value) => {
        const stock = stockList.find(s => s.code.toUpperCase() === value.toUpperCase());
        const newStock = {
            code: value,
            name: stock?.name || '',
        };
        setCurrentStock(newStock);
        if (onSelectStock) {
            onSelectStock(value);
        }
    };

    // 如果没有选中股票且有可用股票，默认选第一个
    useEffect(() => {
        if (!currentStock && stockList.length > 0) {
            const first = stockList[0];
            setCurrentStock({
                code: first.code,
                name: first.name,
            });
        }
    }, [stockList, currentStock]);

    return (
        <div>
            {/* K 线图 */}
            {currentStock && currentStock.code ? (
                <KlineChartComponent
                    key={currentStock.code}
                    data={data}
                    stockCode={currentStock.code}
                    stockName={currentStock.name}
                    darkMode={darkMode}
                />
            ) : (
                <div className="chart-container">
                    <Empty description="请选择股票查看 K 线图" />
                </div>
            )}

            {/* 股票选择器 */}
            <div className="chart-container" style={{ marginTop: 16 }}>
                <div className="chart-title">选择股票</div>
                <Space wrap>
                    {stockList.map(s => (
                        <Tag
                            key={s.code}
                            color={currentStock?.code?.toUpperCase() === s.code.toUpperCase() ? 'blue' : 'default'}
                            style={{ cursor: 'pointer', padding: '4px 12px', fontSize: 13 }}
                            onClick={() => handleStockChange(s.code)}
                        >
                            {fmt.displayStockCode(s.code)}
                            {s.name ? ` ${s.name}` : ''}
                            <span style={{ color: '#FF6600', marginLeft: 4, fontSize: 11 }}>B:{s.buyCount}</span>
                            <span style={{ color: '#1890FF', marginLeft: 2, fontSize: 11 }}>S:{s.sellCount}</span>
                        </Tag>
                    ))}
                </Space>
            </div>
        </div>
    );
};
