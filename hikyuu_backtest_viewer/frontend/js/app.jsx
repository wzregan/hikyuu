/**
 * App — 根组件
 * 全局状态管理、Tab 路由、数据加载协调
 */

const App = function App() {
    const { useState, useEffect, useCallback, useMemo, useRef } = React;
    const { ConfigProvider, theme: antTheme, message, App: AntApp, Tour } = antd;

    // 全局状态
    const [darkMode, setDarkMode] = useState(false);
    const [activeTab, setActiveTab] = useState('overview');
    const [serverAvailable, setServerAvailable] = useState(false);
    const [backtestList, setBacktestList] = useState([]);
    const [showTour, setShowTour] = useState(false);


    // 多策略管理
    const { strategies, activeIndex, activeStrategy, addStrategy, removeStrategy, switchStrategy, strategyCount } = useMultiStrategy();

    // K 线弹窗状态
    const [klineStock, setKlineStock] = useState(null);

    // Tour 引用
    const tourRef1 = useRef(null);
    const tourRef2 = useRef(null);

    // 主题配置
    const themeConfig = useMemo(() => ({
        algorithm: darkMode ? antTheme.darkAlgorithm : antTheme.defaultAlgorithm,
        token: {
            colorPrimary: '#1677ff',
            borderRadius: 6,
        },
    }), [darkMode]);

    // 初始化：检测后端服务
    useEffect(() => {
        const init = async () => {
            // 尝试检测后端
            const currentOrigin = window.location.origin;
            let available = await ApiUtils.checkServer(currentOrigin);
            if (!available) {
                // 尝试默认端口
                available = await ApiUtils.checkServer(`${window.location.protocol}//${window.location.hostname}:8888`);
            }
            setServerAvailable(available);

            if (available) {
                try {
                    const list = await ApiUtils.fetchBacktestList();
                    setBacktestList(list);
                } catch (e) {
                    console.warn('获取回测列表失败:', e);
                }
            }
        };
        init();
    }, []);

    // 首次访问检测 Tour
    useEffect(() => {
        if (activeStrategy && !localStorage.getItem('hikyuu_tour_done')) {
            setTimeout(() => setShowTour(true), 800);
        }
    }, [activeStrategy]);

    const tourSteps = [
        {
            title: '📊 概览仪表盘',
            description: '这里展示策略的核心绩效指标和资金概况，一目了然。',
        },
        {
            title: '📈 多维度分析',
            description: '通过顶部 Tab 切换查看绩效曲线、收益分析、滚动指标、持仓分析和交易记录。',
        },
        {
            title: '🌙 暗色模式',
            description: '点击右上角的开关可以切换亮色/暗色主题。',
        },
        {
            title: '📦 多策略对比',
            description: '在"策略对比" Tab 中可以添加多个回测策略，进行横向对比分析。',
        },
    ];

    // 刷新回测列表回调
    const handleRefreshList = useCallback(async () => {
        try {
            const list = await ApiUtils.refreshBacktestList();
            setBacktestList(list);
            message.success(`已刷新，发现 ${list.length} 个回测数据`);
            return list;
        } catch (e) {
            message.error(`刷新失败: ${e.message}`);
            return backtestList;
        }
    }, [backtestList]);

    // 数据加载回调
    const handleDataLoaded = useCallback((data) => {
        addStrategy(data);
        setActiveTab('overview');
    }, [addStrategy]);

    // 选择股票查看 K 线（自动跳转到 K 线 Tab）
    const handleSelectStock = useCallback((stockCode) => {
        // 查找股票名称
        const trades = activeStrategy?.trades;
        const summary = trades?.summary || [];
        const match = summary.find(s => s.stock_code?.toUpperCase() === stockCode?.toUpperCase());
        setKlineStock({
            code: stockCode,
            name: match?.stock_name || '',
        });
        setActiveTab('kline');
    }, [activeStrategy]);

    // 切换暗色模式
    const handleToggleDark = useCallback(() => {
        setDarkMode(prev => {
            const next = !prev;
            document.documentElement.classList.toggle('dark', next);
            return next;
        });
    }, []);

    // 当前 Tab 内容
    const renderContent = () => {
        if (!activeStrategy) {
            return (
                <DataLoaderComponent
                    onDataLoaded={handleDataLoaded}
                    serverAvailable={serverAvailable}
                    backtestList={backtestList}
                />
            );
        }

        switch (activeTab) {
            case 'overview':
                return <OverviewDashboardComponent data={activeStrategy} />;
            case 'performance':
                return (
                    <>
                        <PerformanceChartComponent data={activeStrategy} darkMode={darkMode} />
                        <AssetChartComponent data={activeStrategy} darkMode={darkMode} />
                    </>
                );
            case 'returns':
                return <ReturnsAnalysisComponent data={activeStrategy} darkMode={darkMode} />;
            case 'rolling':
                return <RollingIndicatorsComponent data={activeStrategy} darkMode={darkMode} />;
            case 'positions':
                return <PositionAnalysisComponent data={activeStrategy} darkMode={darkMode} />;
            case 'trades':
                return (
                    <TradeRecordsComponent
                        data={activeStrategy}
                        darkMode={darkMode}
                        onSelectStock={handleSelectStock}
                    />
                );
            case 'kline':
                return (
                    <KlinePageComponent
                        data={activeStrategy}
                        darkMode={darkMode}
                        selectedStock={klineStock}
                        onSelectStock={handleSelectStock}
                    />
                );
            case 'compare':
                return (
                    <StrategyCompareComponent
                        strategies={strategies}
                        darkMode={darkMode}
                        onAddStrategy={addStrategy}
                        onRemoveStrategy={removeStrategy}
                        serverAvailable={serverAvailable}
                        backtestList={backtestList}
                    />
                );
            default:
                return null;
        }
    };

    return (
        <ConfigProvider theme={themeConfig} locale={undefined}>
            <ErrorBoundaryComponent>
                <LayoutComponent
                    strategies={strategies}
                    activeIndex={activeIndex}
                    onSwitchStrategy={switchStrategy}
                    darkMode={darkMode}
                    onToggleDark={handleToggleDark}
                    activeTab={activeTab}
                    onTabChange={setActiveTab}
                    hasData={!!activeStrategy}
                    strategyCount={strategyCount}
                    serverAvailable={serverAvailable}
                    backtestList={backtestList}
                    onRefreshList={handleRefreshList}
                    onDataLoaded={handleDataLoaded}
                >
                    {renderContent()}
                </LayoutComponent>

                {/* Tour 引导 */}
                <Tour
                    open={showTour}
                    onClose={() => {
                        setShowTour(false);
                        localStorage.setItem('hikyuu_tour_done', '1');
                    }}
                    steps={tourSteps}
                />
            </ErrorBoundaryComponent>
        </ConfigProvider>
    );
};

// 挂载 React 应用
const root = ReactDOM.createRoot(document.getElementById('root'));
root.render(React.createElement(App));
