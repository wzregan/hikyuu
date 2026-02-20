/**
 * 格式化工具函数
 * 提供数字格式化、涨跌色值映射等全局工具
 */

// 将函数挂载到全局 window 对象上，供所有组件使用
window.FormatUtils = {
    /**
     * 格式化百分比：保留 2 位小数 + % 符号
     */
    formatPercent(value, decimals = 2) {
        if (value === null || value === undefined || isNaN(value)) return '--';
        return `${Number(value).toFixed(decimals)}%`;
    },

    /**
     * 格式化金额：千位分隔符
     */
    formatMoney(value, decimals = 2) {
        if (value === null || value === undefined || isNaN(value)) return '--';
        const num = Number(value);
        const parts = num.toFixed(decimals).split('.');
        parts[0] = parts[0].replace(/\B(?=(\d{3})+(?!\d))/g, ',');
        return `¥${parts.join('.')}`;
    },

    /**
     * 格式化数字：千位分隔符（不带货币符号）
     */
    formatNumber(value, decimals = 2) {
        if (value === null || value === undefined || isNaN(value)) return '--';
        const num = Number(value);
        const parts = num.toFixed(decimals).split('.');
        parts[0] = parts[0].replace(/\B(?=(\d{3})+(?!\d))/g, ',');
        return parts.join('.');
    },

    /**
     * 格式化整数：千位分隔符
     */
    formatInt(value) {
        if (value === null || value === undefined || isNaN(value)) return '--';
        return Math.round(Number(value)).toString().replace(/\B(?=(\d{3})+(?!\d))/g, ',');
    },

    /**
     * 获取涨跌色 CSS 类名
     * A 股规范：红涨绿跌
     */
    getColorClass(value) {
        if (value === null || value === undefined || isNaN(value)) return '';
        const num = Number(value);
        if (num > 0) return 'positive';
        if (num < 0) return 'negative';
        return 'neutral';
    },

    /**
     * 获取涨跌颜色值
     */
    getColor(value) {
        if (value === null || value === undefined || isNaN(value)) return '#8c8c8c';
        const num = Number(value);
        if (num > 0) return '#cf1322';
        if (num < 0) return '#3f8600';
        return '#8c8c8c';
    },

    /**
     * 格式化日期：YYYY-MM-DD HH:MM:SS → YYYY-MM-DD
     */
    formatDate(dateStr) {
        if (!dateStr) return '--';
        return dateStr.split(' ')[0];
    },

    /**
     * 格式化比率值（如夏普比率、Alpha 等）
     */
    formatRatio(value, decimals = 4) {
        if (value === null || value === undefined || isNaN(value)) return '--';
        return Number(value).toFixed(decimals);
    },

    /**
     * 股票代码标准化：统一为小写前缀格式 sz000001 / sh600036
     */
    normalizeStockCode(code) {
        if (!code) return '';
        return code.toLowerCase();
    },

    /**
     * 股票代码展示格式：大写前缀 SZ000001 / SH600036
     */
    displayStockCode(code) {
        if (!code) return '';
        return code.toUpperCase();
    },
};
