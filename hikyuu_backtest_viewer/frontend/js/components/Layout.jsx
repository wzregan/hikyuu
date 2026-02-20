/**
 * Layout — 页面整体布局
 * 参考聚宽布局：顶部 Header + Tab 导航 + 内容区
 */

window.LayoutComponent = function Layout({
    children,
    strategies,
    activeIndex,
    onSwitchStrategy,
    darkMode,
    onToggleDark,
    activeTab,
    onTabChange,
    hasData,
    strategyCount,
    serverAvailable,
    backtestList,
    onRefreshList,
    onDataLoaded,
}) {
    const { Layout: AntLayout, Switch, Select, Tag, Tabs, Space, Button, Tooltip, Typography, message } = antd;
    const { Header } = AntLayout;
    const { useState, useCallback } = React;
    const [refreshing, setRefreshing] = useState(false);
    const [switching, setSwitching] = useState(false);

    const tabItems = [
        { key: 'overview', label: '📊 概览' },
        { key: 'performance', label: '📈 绩效曲线' },
        { key: 'returns', label: '💰 收益分析' },
        { key: 'rolling', label: '🔄 滚动指标' },
        { key: 'positions', label: '📋 持仓分析' },
        { key: 'trades', label: '🔀 交易记录' },
        { key: 'kline', label: '🕯️ K线图' },
        { key: 'compare', label: '⚖️ 策略对比' },
    ];

    const activeData = strategies[activeIndex];

    return (
        <div className={`min-h-screen transition-colors duration-300 ${darkMode ? 'dark' : ''}`}
             style={{ background: 'var(--bg-secondary)' }}>
            {/* 顶部导航栏 */}
            <header style={{
                background: darkMode ? '#141414' : '#fff',
                borderBottom: `1px solid ${darkMode ? '#303030' : '#f0f0f0'}`,
                padding: '0 24px',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                height: 56,
                position: 'sticky',
                top: 0,
                zIndex: 100,
                boxShadow: '0 1px 4px rgba(0,0,0,0.05)',
            }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: 16 }}>
                    <span style={{
                        fontSize: 18,
                        fontWeight: 700,
                        color: '#1677ff',
                        letterSpacing: 1,
                    }}>
                        📐 Hikyuu Viewer
                    </span>

                    {/* 策略选择 — 从后端回测列表中选择并切换 */}
                    {serverAvailable && backtestList && backtestList.length > 0 && (
                        <Select
                            value={strategies[activeIndex]?.name || undefined}
                            placeholder="选择回测策略..."
                            onChange={async (dirName) => {
                                // 先检查是否已加载
                                const loadedIdx = strategies.findIndex(s => s.name === dirName);
                                if (loadedIdx >= 0) {
                                    onSwitchStrategy(loadedIdx);
                                    return;
                                }
                                // 未加载则从后端拉取
                                setSwitching(true);
                                try {
                                    const detail = await ApiUtils.fetchBacktestDetail(dirName);
                                    onDataLoaded(detail);
                                } catch (e) {
                                    message.error(`加载失败: ${e.message}`);
                                } finally {
                                    setSwitching(false);
                                }
                            }}
                            loading={switching}
                            style={{ minWidth: 220 }}
                            size="small"
                            options={backtestList.map(bt => ({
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
                    )}

                    {/* 刷新按钮 */}
                    {serverAvailable && (
                        <Tooltip title="重新扫描数据目录，发现新导出的回测数据">
                            <Button
                                size="small"
                                type="text"
                                loading={refreshing}
                                onClick={async () => {
                                    setRefreshing(true);
                                    try {
                                        await onRefreshList();
                                    } finally {
                                        setRefreshing(false);
                                    }
                                }}
                                style={{ fontSize: 16, padding: '0 6px' }}
                            >
                                🔄
                            </Button>
                        </Tooltip>
                    )}
                </div>

                <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
                    <Tooltip title={darkMode ? '切换到亮色模式' : '切换到暗色模式'}>
                        <Switch
                            checked={darkMode}
                            onChange={onToggleDark}
                            checkedChildren="🌙"
                            unCheckedChildren="☀️"
                            size="small"
                        />
                    </Tooltip>
                </div>
            </header>

            {/* 主内容区 */}
            <main style={{ padding: '20px 16px' }}>
                {hasData ? (
                    <>
                        <Tabs
                            activeKey={activeTab}
                            onChange={onTabChange}
                            items={tabItems}
                            size="large"
                            style={{ marginBottom: 0 }}
                        />
                        <div className="tab-content-enter tab-content-enter-active">
                            {children}
                        </div>
                    </>
                ) : (
                    children
                )}
            </main>
        </div>
    );
};
