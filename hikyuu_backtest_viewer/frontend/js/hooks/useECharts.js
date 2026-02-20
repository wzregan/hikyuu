/**
 * useECharts — ECharts 实例管理 Hook
 * 负责初始化、resize 自适应、主题切换、销毁
 */

window.useECharts = (function () {
    const { useRef, useEffect, useCallback, useState } = React;

    return function useECharts(option, opts = {}) {
        const chartRef = useRef(null);
        const instanceRef = useRef(null);
        const observerRef = useRef(null);
        const { theme = null, height = 400 } = opts;
        // 用于追踪 option 最新值，解决 ref 延迟挂载问题
        const latestOptionRef = useRef(option);
        latestOptionRef.current = option;

        // 初始化/重建图表的函数
        const initChart = useCallback(() => {
            if (!chartRef.current) return;

            // 如果已有实例，销毁重建
            if (instanceRef.current) {
                instanceRef.current.dispose();
                instanceRef.current = null;
            }
            if (observerRef.current) {
                observerRef.current.disconnect();
                observerRef.current = null;
            }

            const chart = echarts.init(chartRef.current, theme, {
                renderer: 'canvas',
            });
            instanceRef.current = chart;

            // resize 监听
            const resizeObserver = new ResizeObserver(() => {
                chart.resize();
            });
            resizeObserver.observe(chartRef.current);
            observerRef.current = resizeObserver;

            // 如果已有 option，立即设置
            if (latestOptionRef.current) {
                chart.setOption(latestOptionRef.current, { notMerge: true });
            }
        }, [theme]);

        // 主题变化时重建图表
        useEffect(() => {
            initChart();

            return () => {
                if (observerRef.current) {
                    observerRef.current.disconnect();
                    observerRef.current = null;
                }
                if (instanceRef.current) {
                    instanceRef.current.dispose();
                    instanceRef.current = null;
                }
            };
        }, [theme, initChart]);

        // 更新 option
        useEffect(() => {
            if (!option) return;
            if (instanceRef.current) {
                instanceRef.current.setOption(option, { notMerge: true });
            } else if (chartRef.current) {
                // 实例尚未创建（例如 DOM 延迟挂载），此时初始化
                initChart();
            }
        }, [option, initChart]);

        // 获取实例（用于外部交互）
        const getInstance = useCallback(() => instanceRef.current, []);

        return { chartRef, getInstance };
    };
})();
