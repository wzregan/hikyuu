/**
 * useMultiStrategy — 管理多策略列表，支持加载、切换、删除
 */

window.useMultiStrategy = (function () {
    const { useState, useCallback } = React;

    return function useMultiStrategy() {
        // 策略列表：[{name, data}, ...]
        const [strategies, setStrategies] = useState([]);
        // 当前选中的策略索引
        const [activeIndex, setActiveIndex] = useState(-1);

        /**
         * 添加策略
         */
        const addStrategy = useCallback((strategyData) => {
            setStrategies(prev => {
                // 检查是否已存在同名策略
                const idx = prev.findIndex(s => s.name === strategyData.name);
                if (idx >= 0) {
                    // 更新已有策略
                    const updated = [...prev];
                    updated[idx] = strategyData;
                    return updated;
                }
                return [...prev, strategyData];
            });
            setStrategies(prev => {
                setActiveIndex(prev.length - 1);
                return prev;
            });
        }, []);

        /**
         * 移除策略
         */
        const removeStrategy = useCallback((index) => {
            setStrategies(prev => {
                const updated = prev.filter((_, i) => i !== index);
                return updated;
            });
            setActiveIndex(prev => {
                if (prev >= index && prev > 0) return prev - 1;
                return prev;
            });
        }, []);

        /**
         * 切换活跃策略
         */
        const switchStrategy = useCallback((index) => {
            setActiveIndex(index);
        }, []);

        /**
         * 获取当前活跃策略
         */
        const activeStrategy = strategies[activeIndex] || null;

        return {
            strategies,
            activeIndex,
            activeStrategy,
            addStrategy,
            removeStrategy,
            switchStrategy,
            strategyCount: strategies.length,
        };
    };
})();
