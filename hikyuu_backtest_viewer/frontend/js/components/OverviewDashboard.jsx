/**
 * OverviewDashboard — 概览仪表盘
 * 展示策略信息头部、核心指标卡片、资金概况
 */

window.OverviewDashboardComponent = function OverviewDashboard({ data }) {
    const { Row, Col, Divider, Space, Tag } = antd;
    const fmt = FormatUtils;

    if (!data) return null;

    const metrics = data.performance_metrics || {};
    const meta = metrics.metadata || {};
    const rm = metrics.return_metrics || {};
    const risk = metrics.risk_metrics || {};
    const ra = metrics.risk_adjusted_metrics || {};
    const trading = metrics.trading_metrics || {};
    const summary = metrics.summary || {};

    // 核心指标定义
    const metricItems = [
        { label: '策略总收益率', value: rm.strategy_return, format: 'percent', tooltip: '回测期间策略的累计收益率' },
        { label: '年化收益率', value: rm.annualized_return, format: 'percent', tooltip: '策略收益率折算为年化值' },
        { label: '基准总收益率', value: rm.benchmark_return, format: 'percent', tooltip: '回测期间基准指数的累计收益率' },
        { label: '超额收益率', value: rm.excess_return, format: 'percent', tooltip: '策略收益率与基准收益率之差' },
        { label: '最大回撤', value: risk.max_drawdown, format: 'percent', tooltip: '策略净值从峰值到谷值的最大跌幅' },
        { label: '夏普比率', value: ra.sharpe_ratio, format: 'ratio', tooltip: '每承受一单位风险获得的超额收益，越高越好' },
        { label: '索提诺比率', value: ra.sortino_ratio, format: 'ratio', tooltip: '仅考虑下行风险的收益风险比' },
        { label: '信息比率', value: ra.information_ratio, format: 'ratio', tooltip: '超额收益与超额收益波动率之比' },
        { label: 'Alpha', value: ra.alpha, format: 'ratio', tooltip: '詹森阿尔法，衡量策略相对于市场的超额收益能力' },
        { label: 'Beta', value: ra.beta, format: 'ratio', tooltip: '策略相对于市场的系统性风险敏感度' },
        { label: '胜率', value: trading.total_win_rate, format: 'percent', tooltip: '盈利交易次数占总交易次数的比例' },
        { label: '盈亏比', value: trading.profit_loss_ratio, format: 'ratio', tooltip: '平均盈利金额与平均亏损金额之比' },
    ];

    return (
        <div>
            {/* 策略信息头部 */}
            <div className="strategy-header">
                <h1>{data.backtest_name || data.name}</h1>
                <div className="meta-info">
                    <div className="meta-item">
                        <span>📅</span>
                        <span>
                            {fmt.formatDate(meta.start_date)} ~ {fmt.formatDate(meta.end_date)}
                        </span>
                    </div>
                    <div className="meta-item">
                        <span>📊</span>
                        <span>交易 {meta.total_days || '--'} 天</span>
                    </div>
                    <div className="meta-item">
                        <span>🎯</span>
                        <span>基准: {data.benchmark_code?.toUpperCase() || '--'}</span>
                    </div>
                    <div className="meta-item">
                        <span>💵</span>
                        <span>初始资金: {fmt.formatMoney(meta.init_cash, 0)}</span>
                    </div>
                    {meta.years && (
                        <div className="meta-item">
                            <span>⏱</span>
                            <span>历时 {Number(meta.years).toFixed(1)} 年</span>
                        </div>
                    )}
                </div>
            </div>

            {/* 资金概况 */}
            <Row gutter={16} style={{ marginBottom: 24 }}>
                <Col xs={24} sm={8}>
                    <div className="fund-card">
                        <div className="fund-label">初始资金</div>
                        <div className="fund-value">{fmt.formatMoney(summary.init_cash, 0)}</div>
                    </div>
                </Col>
                <Col xs={24} sm={8}>
                    <div className="fund-card">
                        <div className="fund-label">最终资产</div>
                        <div className="fund-value" style={{ color: fmt.getColor(summary.total_profit) }}>
                            {fmt.formatMoney(summary.final_assets, 0)}
                        </div>
                    </div>
                </Col>
                <Col xs={24} sm={8}>
                    <div className="fund-card">
                        <div className="fund-label">总盈亏</div>
                        <div className="fund-value" style={{ color: fmt.getColor(summary.total_profit) }}>
                            {summary.total_profit >= 0 ? '+' : ''}{fmt.formatMoney(summary.total_profit, 0)}
                        </div>
                    </div>
                </Col>
            </Row>

            {/* 核心指标卡片网格 */}
            <div style={{
                display: 'grid',
                gridTemplateColumns: 'repeat(auto-fill, minmax(200px, 1fr))',
                gap: 16,
                marginBottom: 24,
            }}>
                {metricItems.map((item, i) => (
                    <MetricCardComponent
                        key={item.label}
                        label={item.label}
                        value={item.value}
                        format={item.format}
                        tooltip={item.tooltip}
                        index={i}
                    />
                ))}
            </div>

            {/* 交易统计 */}
            <div className="chart-container">
                <div className="chart-title">交易统计</div>
                <Row gutter={[24, 16]}>
                    <Col xs={12} sm={6}>
                        <div style={{ textAlign: 'center' }}>
                            <div style={{ color: 'var(--text-tertiary)', fontSize: 13, marginBottom: 4 }}>总交易次数</div>
                            <div style={{ fontSize: 20, fontWeight: 600, color: 'var(--text-primary)' }}>
                                {trading.total_trades ?? '--'}
                            </div>
                        </div>
                    </Col>
                    <Col xs={12} sm={6}>
                        <div style={{ textAlign: 'center' }}>
                            <div style={{ color: 'var(--text-tertiary)', fontSize: 13, marginBottom: 4 }}>盈利次数</div>
                            <div style={{ fontSize: 20, fontWeight: 600, color: 'var(--color-rise)' }}>
                                {trading.profit_count ?? '--'}
                            </div>
                        </div>
                    </Col>
                    <Col xs={12} sm={6}>
                        <div style={{ textAlign: 'center' }}>
                            <div style={{ color: 'var(--text-tertiary)', fontSize: 13, marginBottom: 4 }}>亏损次数</div>
                            <div style={{ fontSize: 20, fontWeight: 600, color: 'var(--color-fall)' }}>
                                {trading.loss_count ?? '--'}
                            </div>
                        </div>
                    </Col>
                    <Col xs={12} sm={6}>
                        <div style={{ textAlign: 'center' }}>
                            <div style={{ color: 'var(--text-tertiary)', fontSize: 13, marginBottom: 4 }}>日胜率</div>
                            <div style={{ fontSize: 20, fontWeight: 600, color: fmt.getColor(trading.daily_win_rate - 50) }}>
                                {fmt.formatPercent(trading.daily_win_rate)}
                            </div>
                        </div>
                    </Col>
                </Row>
            </div>
        </div>
    );
};
