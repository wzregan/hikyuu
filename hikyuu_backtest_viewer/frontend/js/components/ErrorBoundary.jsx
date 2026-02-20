/**
 * ErrorBoundary — 错误边界组件，显示友好错误提示并提供重试
 */

window.ErrorBoundaryComponent = (function () {
    const { Result, Button } = antd;

    // Class 组件实现错误边界
    class ErrorBoundary extends React.Component {
        constructor(props) {
            super(props);
            this.state = { hasError: false, error: null };
        }

        static getDerivedStateFromError(error) {
            return { hasError: true, error };
        }

        componentDidCatch(error, errorInfo) {
            console.error('ErrorBoundary caught:', error, errorInfo);
        }

        render() {
            if (this.state.hasError) {
                return (
                    <Result
                        status="error"
                        title="页面出错了"
                        subTitle={this.state.error?.message || '未知错误'}
                        extra={[
                            <Button
                                type="primary"
                                key="retry"
                                onClick={() => {
                                    this.setState({ hasError: false, error: null });
                                    if (this.props.onRetry) this.props.onRetry();
                                }}
                            >
                                重试
                            </Button>,
                        ]}
                    />
                );
            }
            return this.props.children;
        }
    }

    return ErrorBoundary;
})();

/**
 * ErrorMessage — 错误提示组件（函数式，用于数据加载错误展示）
 */
window.ErrorMessage = function ErrorMessage({ error, onRetry }) {
    const { Result, Button } = antd;

    return (
        <Result
            status="warning"
            title="数据加载失败"
            subTitle={error || '请检查网络连接或数据文件'}
            extra={
                onRetry && (
                    <Button type="primary" onClick={onRetry}>
                        重试
                    </Button>
                )
            }
        />
    );
};
