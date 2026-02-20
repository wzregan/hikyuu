/**
 * Loading — 加载中组件（骨架屏/Spin）
 */

window.LoadingComponent = function Loading({ tip = '加载中...' }) {
    const { Spin, Skeleton } = antd;

    return (
        <div style={{
            display: 'flex',
            justifyContent: 'center',
            alignItems: 'center',
            minHeight: 300,
            flexDirection: 'column',
            gap: 16,
        }}>
            <Spin size="large" tip={tip}>
                <div style={{ padding: '50px', minWidth: 300 }}>
                    <Skeleton active paragraph={{ rows: 4 }} />
                </div>
            </Spin>
        </div>
    );
};
