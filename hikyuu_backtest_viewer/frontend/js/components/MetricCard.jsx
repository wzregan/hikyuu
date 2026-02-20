/**
 * MetricCard — 可复用的指标卡片组件
 * 展示指标值、标签、涨跌色、tooltip
 */

window.MetricCardComponent = function MetricCard({ label, value, format, tooltip, index = 0 }) {
    const { Tooltip } = antd;
    const fmt = FormatUtils;

    let displayValue = '--';
    let colorClass = 'neutral';

    if (value !== null && value !== undefined && !isNaN(value)) {
        switch (format) {
            case 'percent':
                displayValue = fmt.formatPercent(value);
                colorClass = fmt.getColorClass(value);
                break;
            case 'money':
                displayValue = fmt.formatMoney(value);
                colorClass = fmt.getColorClass(value);
                break;
            case 'ratio':
                displayValue = fmt.formatRatio(value);
                colorClass = fmt.getColorClass(value);
                break;
            case 'number':
                displayValue = fmt.formatNumber(value);
                colorClass = fmt.getColorClass(value);
                break;
            case 'int':
                displayValue = fmt.formatInt(value);
                break;
            default:
                displayValue = String(value);
        }
    }

    const card = (
        <div
            className="metric-card animate-fade-in-up"
            style={{ opacity: 0, animationDelay: `${index * 0.05}s` }}
        >
            <div className="metric-label">
                {label}
                {tooltip && (
                    <span style={{ color: 'var(--text-tertiary)', fontSize: 12 }}>ⓘ</span>
                )}
            </div>
            <div className={`metric-value ${colorClass}`}>
                {displayValue}
            </div>
        </div>
    );

    if (tooltip) {
        return (
            <Tooltip title={tooltip} placement="top">
                {card}
            </Tooltip>
        );
    }

    return card;
};
