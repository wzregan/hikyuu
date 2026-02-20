/**
 * TradeRecords — 交易记录页面
 * 完整交易记录表格 + 点击跳转 K 线
 */

window.TradeRecordsComponent = function TradeRecords({ data, darkMode, onSelectStock }) {
    const { useState, useMemo } = React;
    const { Table, Tag, Input, Space, Empty } = antd;
    const fmt = FormatUtils;

    const [stockFilter, setStockFilter] = useState(null);
    const [typeFilter, setTypeFilter] = useState(null);

    const trades = data?.trades || {};
    const tradeRecords = trades.trade_records || [];

    // 交易记录表格列
    const tradeColumns = [
        {
            title: '股票代码', dataIndex: 'stock_code', key: 'stock_code', width: 100,
            render: (v) => (
                <a onClick={() => onSelectStock && onSelectStock(v)}
                   style={{ fontFamily: 'monospace', color: '#1677ff', cursor: 'pointer' }}>
                    {fmt.displayStockCode(v)}
                </a>
            ),
        },
        { title: '股票名称', dataIndex: 'stock_name', key: 'stock_name', width: 90 },
        {
            title: '方向', dataIndex: 'type', key: 'type', width: 70, align: 'center',
            render: v => (
                <Tag color={v === 'BUY' ? 'red' : 'green'}>
                    {v === 'BUY' ? '买入' : '卖出'}
                </Tag>
            ),
            filters: [{ text: '买入', value: 'BUY' }, { text: '卖出', value: 'SELL' }],
            onFilter: (value, record) => record.type === value,
        },
        {
            title: '时间', dataIndex: 'datetime', key: 'datetime', width: 110,
            render: v => fmt.formatDate(v),
            sorter: (a, b) => (a.datetime || '').localeCompare(b.datetime || ''),
        },
        {
            title: '价格', dataIndex: 'price', key: 'price', width: 90, align: 'right',
            render: v => fmt.formatNumber(v),
            sorter: (a, b) => (a.price || 0) - (b.price || 0),
        },
        {
            title: '数量', dataIndex: 'number', key: 'number', width: 90, align: 'right',
            render: v => fmt.formatInt(v),
        },
        {
            title: '成本', dataIndex: 'cost', key: 'cost', width: 90, align: 'right',
            render: v => fmt.formatNumber(v),
        },
    ];

    // 过滤交易记录
    const filteredRecords = useMemo(() => {
        let filtered = tradeRecords;
        if (stockFilter) {
            filtered = filtered.filter(r => r.stock_code?.toUpperCase().includes(stockFilter.toUpperCase()));
        }
        if (typeFilter) {
            filtered = filtered.filter(r => r.type === typeFilter);
        }
        return filtered.map((r, i) => ({ ...r, key: i }));
    }, [tradeRecords, stockFilter, typeFilter]);

    if (tradeRecords.length === 0) {
        return <Empty description="暂无交易记录" />;
    }

    return (
        <div>
            {/* 交易记录 */}
            <div className="chart-container">
                <div className="chart-title" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <span>交易记录 ({filteredRecords.length} 条)</span>
                    <Space size="small">
                        <Input
                            placeholder="搜索股票代码"
                            size="small"
                            style={{ width: 140 }}
                            allowClear
                            onChange={e => setStockFilter(e.target.value || null)}
                        />
                    </Space>
                </div>
                <Table
                    dataSource={filteredRecords}
                    columns={tradeColumns}
                    size="small"
                    pagination={{ pageSize: 20, size: 'small' }}
                    scroll={{ x: 640 }}
                />
            </div>
        </div>
    );
};
