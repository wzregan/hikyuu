/*
 *  Copyright (c) 2025 hikyuu.org
 *
 *  Created on: 2025-02-17
 *      Author: fasiondog
 */

#include <cmath>
#include <Eigen/Dense>
#include "IExpWgtReturn.h"
#include "../crt/HSL.h"

#if HKU_SUPPORT_SERIALIZATION
BOOST_CLASS_EXPORT(hku::IExpWgtReturn)
#endif

namespace hku {

IExpWgtReturn::IExpWgtReturn() : IndicatorImp("EXP_WGT_RET", 1) {
    // 需要 KData 上下文来获取收盘价、成交量和换手率
    m_need_context = true;
    setParam<int>("n", 60);
}

IExpWgtReturn::~IExpWgtReturn() {}

void IExpWgtReturn::_checkParam(const string& name) const {
    if ("n" == name) {
        HKU_ASSERT(getParam<int>("n") >= 2);
    }
}

void IExpWgtReturn::_calculate(const Indicator& data) {
    HKU_WARN_IF(!isLeaf() && !data.empty(),
                "The input is ignored because {} depends on the context!", m_name);

    const KData& kdata = getContext();
    size_t total = kdata.size();
    HKU_IF_RETURN(total == 0, void());

    _readyBuffer(total, 1);

    int n = getParam<int>("n");
    m_discard = std::max(n, 1);
    HKU_IF_RETURN(m_discard >= (int)total, void());

    auto* ks = kdata.data();
    auto* dst = this->data();

    // 计算换手率
    Indicator hsl = HSL(kdata);
    m_discard = std::max(m_discard, static_cast<size_t>(hsl.discard()));
    HKU_IF_RETURN(m_discard >= (int)total, void());

    auto const* hsl_data = hsl.data();

    // 衰减系数 tau = n/4
    double tau = static_cast<double>(n) / 4.0;

    // 预计算指数衰减权重向量（反向：从窗口起点到终点对应 exp(-(n-1)/tau) 到 exp(0)）
    Eigen::VectorXd exp_weights(n);
    for (int k = 0; k < n; k++) {
        exp_weights(k) = std::exp(-(n - 1 - k) / tau);
    }

    // 预计算日收益率向量
    Eigen::VectorXd day_return = Eigen::VectorXd::Zero(total);
    for (size_t i = 1; i < total; i++) {
        double prev_close = ks[i - 1].closePrice;
        if (prev_close > 1e-10) {
            day_return(i) = (ks[i].closePrice - prev_close) / prev_close;
        }
    }

    // 预计算权重向量（换手率）
    Eigen::VectorXd weights_hsl(total);
    for (size_t i = 0; i < total; i++) {
        weights_hsl(i) = std::isnan(hsl_data[i]) ? 0.0 : hsl_data[i];
    }

    // 滑动窗口计算
    for (size_t i = m_discard; i < total; i++) {
        size_t start = i - n + 1;

        // 窗口切片：权重 = 换手率 × 指数衰减
        Eigen::VectorXd w = weights_hsl.segment(start, n).cwiseProduct(exp_weights);
        double w_sum = w.sum();

        dst[i] = (w_sum > 1e-15) ? w.dot(day_return.segment(start, n)) / w_sum : 0.0;
    }
}

Indicator HKU_API EXP_WGT_RET(int n) {
    IndicatorImpPtr p = make_shared<IExpWgtReturn>();
    p->setParam<int>("n", n);
    return Indicator(p);
}

Indicator HKU_API EXP_WGT_RET(const KData& k, int n) {
    auto p = make_shared<IExpWgtReturn>();
    p->setParam<int>("n", n);
    p->setContext(k);
    return Indicator(p);
}

} /* namespace hku */
