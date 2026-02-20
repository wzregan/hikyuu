/**
 * PositionDetail — 持仓明细组件
 * 日期选择 + 持仓明细表（红盈绿亏行高亮）
 */

window.PositionDetailComponent = function PositionDetail({ dailyData, selectedDate, onDateChange, darkMode }) {
    const { useMemo, useRef, useEffect, useCallback } = React;
    const { Table, Slider, Space, Tag, Empty, Tooltip } = antd;
    const fmt = FormatUtils;

    // 日期列表
    const dateList = useMemo(() => {
        return dailyData.map(d => fmt.formatDate(d.date));
    }, [dailyData]);

    // 当前选中日的数据
    const currentDayData = useMemo(() => {
        if (!selectedDate || !dailyData.length) return null;
        return dailyData.find(d => fmt.formatDate(d.date) === selectedDate) || null;
    }, [dailyData, selectedDate]);

    // Slider 相关
    const dateIndex = useMemo(() => {
        const idx = dateList.indexOf(selectedDate);
        return idx >= 0 ? idx : dateList.length - 1;
    }, [dateList, selectedDate]);

    const handleSliderChange = (idx) => {
        if (dateList[idx]) {
            onDateChange(dateList[idx]);
        }
    };

    // 持仓标记：计算每天是否有持仓
    const holdingFlags = useMemo(() => {
        return dailyData.map(d => (d.position_count > 0 || (d.positions && d.positions.length > 0)));
    }, [dailyData]);

    // 将连续持仓区间合并，用于渲染色带
    const holdingSegments = useMemo(() => {
        if (!holdingFlags.length) return [];
        const segments = [];
        let i = 0;
        const total = holdingFlags.length;
        while (i < total) {
            if (holdingFlags[i]) {
                const start = i;
                while (i < total && holdingFlags[i]) i++;
                segments.push({ start, end: i - 1 });
            } else {
                i++;
            }
        }
        return segments;
    }, [holdingFlags]);

    // 点击色带上的位置跳转到对应日期
    const handleBarClick = useCallback((e) => {
        const bar = e.currentTarget;
        const rect = bar.getBoundingClientRect();
        const x = e.clientX - rect.left;
        const ratio = x / rect.width;
        const idx = Math.round(ratio * (dateList.length - 1));
        if (dateList[idx]) {
            onDateChange(dateList[idx]);
        }
    }, [dateList, onDateChange]);

    // 表格列定义
    const columns = [
        {
            title: '股票代码', dataIndex: 'stock_code', key: 'stock_code', width: 100,
            render: v => <span style={{ fontFamily: 'monospace' }}>{fmt.displayStockCode(v)}</span>,
        },
        { title: '股票名称', dataIndex: 'stock_name', key: 'stock_name', width: 100 },
        {
            title: '持仓数量', dataIndex: 'number', key: 'number', width: 90, align: 'right',
            render: v => fmt.formatInt(v),
            sorter: (a, b) => (a.number || 0) - (b.number || 0),
        },
        {
            title: '收盘价', dataIndex: 'close_price', key: 'close_price', width: 90, align: 'right',
            render: v => fmt.formatNumber(v),
        },
        {
            title: '市值', dataIndex: 'market_value', key: 'market_value', width: 110, align: 'right',
            render: v => fmt.formatMoney(v, 0),
            sorter: (a, b) => (a.market_value || 0) - (b.market_value || 0),
        },
        {
            title: '日盈亏%', dataIndex: 'daily_pnl_pct', key: 'daily_pnl_pct', width: 90, align: 'right',
            render: v => <span style={{ color: fmt.getColor(v), fontWeight: 600 }}>{fmt.formatPercent(v)}</span>,
            sorter: (a, b) => (a.daily_pnl_pct || 0) - (b.daily_pnl_pct || 0),
        },
        {
            title: '日盈亏', dataIndex: 'daily_pnl', key: 'daily_pnl', width: 100, align: 'right',
            render: v => <span style={{ color: fmt.getColor(v) }}>{fmt.formatMoney(v, 0)}</span>,
            sorter: (a, b) => (a.daily_pnl || 0) - (b.daily_pnl || 0),
        },
        {
            title: '成本价', dataIndex: 'cost_price', key: 'cost_price', width: 90, align: 'right',
            render: v => fmt.formatNumber(v),
        },
        {
            title: '累计盈亏', dataIndex: 'total_profit', key: 'total_profit', width: 110, align: 'right',
            render: v => <span style={{ color: fmt.getColor(v), fontWeight: 600 }}>{fmt.formatMoney(v, 0)}</span>,
            sorter: (a, b) => (a.total_profit || 0) - (b.total_profit || 0),
        },
    ];

    const positions = currentDayData?.positions || [];

    return (
        <div className="chart-container">
            <div className="chart-title">
                持仓明细
                {selectedDate && (
                    <Tag color="blue" style={{ marginLeft: 12 }}>
                        {selectedDate}
                    </Tag>
                )}
                {currentDayData && (
                    <span style={{ fontSize: 13, fontWeight: 'normal', color: 'var(--text-secondary)', marginLeft: 12 }}>
                        总资产: {fmt.formatMoney(currentDayData.total_assets, 0)} |
                        持仓 {currentDayData.position_count || 0} 只 |
                        盈亏: <span style={{ color: fmt.getColor(currentDayData.daily_pnl) }}>
                            {fmt.formatMoney(currentDayData.daily_pnl, 0)} ({fmt.formatPercent(currentDayData.daily_pnl_pct)})
                        </span>
                    </span>
                )}
            </div>

            {/* 日期滑块 + 持仓标记 */}
            {dateList.length > 0 && (
                <div style={{ padding: '0 10px', marginBottom: 16 }}>
                    <Slider
                        min={0}
                        max={dateList.length - 1}
                        value={dateIndex}
                        onChange={handleSliderChange}
                        tooltip={{
                            formatter: (idx) => dateList[idx] || '',
                        }}
                    />
                    {/* 持仓区间色带 */}
                    <div style={{ display: 'flex', alignItems: 'center', marginTop: -6, gap: 6 }}>
                        <span style={{ fontSize: 11, color: 'var(--text-secondary)', flexShrink: 0, whiteSpace: 'nowrap' }}>持仓区间</span>
                        <Tooltip title="蓝色区域表示有持仓，点击可跳转到对应日期">
                            <div
                                onClick={handleBarClick}
                                style={{
                                    position: 'relative',
                                    width: '100%',
                                    height: 8,
                                    borderRadius: 4,
                                    background: darkMode ? '#303030' : '#f0f0f0',
                                    cursor: 'pointer',
                                    overflow: 'hidden',
                                }}
                            >
                                {holdingSegments.map((seg, i) => {
                                    const total = dateList.length - 1 || 1;
                                    const left = (seg.start / total) * 100;
                                    const width = ((seg.end - seg.start + 1) / total) * 100;
                                    return (
                                        <div
                                            key={i}
                                            style={{
                                                position: 'absolute',
                                                left: `${left}%`,
                                                width: `${Math.max(width, 0.5)}%`,
                                                height: '100%',
                                                background: '#1677ff',
                                                borderRadius: 4,
                                                opacity: 0.75,
                                            }}
                                        />
                                    );
                                })}
                                {/* 当前选中位置指示线 */}
                                <div
                                    style={{
                                        position: 'absolute',
                                        left: `${(dateIndex / (dateList.length - 1 || 1)) * 100}%`,
                                        width: 2,
                                        height: '100%',
                                        background: darkMode ? '#fff' : '#000',
                                        opacity: 0.6,
                                        transform: 'translateX(-1px)',
                                        pointerEvents: 'none',
                                    }}
                                />
                            </div>
                        </Tooltip>
                    </div>
                </div>
            )}

            {positions.length > 0 ? (
                <Table
                    dataSource={positions.map((p, i) => ({ ...p, key: i }))}
                    columns={columns}
                    size="small"
                    pagination={false}
                    scroll={{ x: 880 }}
                    rowClassName={(record) => {
                        const pnl = record.daily_pnl || 0;
                        if (pnl > 0) return 'row-profit';
                        if (pnl < 0) return 'row-loss';
                        return '';
                    }}
                />
            ) : (
                <Empty description="当日无持仓" />
            )}
        </div>
    );
};
