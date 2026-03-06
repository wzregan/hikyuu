/*
 *  Copyright (c) 2024 hikyuu.org
 *
 *  Created on: 2024-03-07
 *      Author: fasiondog
 */

#include "IDecayLinear.h"

#if HKU_SUPPORT_SERIALIZATION
BOOST_CLASS_EXPORT(hku::IDecayLinear)
#endif

namespace hku {

IDecayLinear::IDecayLinear() : IndicatorImp("DECAY_LINEAR", 1) {
    setParam<int>("n", 20);
}

IDecayLinear::~IDecayLinear() {}

void IDecayLinear::_checkParam(const string& name) const {
    if ("n" == name) {
        HKU_CHECK(getParam<int>("n") >= 1, "DECAY_LINEAR n must >= 1!");
    }
}

void IDecayLinear::_calculate(const Indicator& ind) {
    size_t total = ind.size();
    HKU_IF_RETURN(total == 0, void());

    int n = getParam<int>("n");
    m_discard = ind.discard() + n - 1;
    if (m_discard >= total) {
        m_discard = total;
        return;
    }

    auto const* src = ind.data();
    auto* dst = this->data();

    // 权重: d, d-1, ..., 1（窗口中最早的值权重最大）
    // 归一化除数: d*(d+1)/2
    value_t divider = n * (n + 1) / 2.0;

    // 计算第一个完整窗口的值
    // S(t) = d*x[t-d+1] + (d-1)*x[t-d+2] + ... + 1*x[t]
    // subsum = x[t-d+1] + x[t-d+2] + ... + x[t]
    value_t sum = 0.0;
    value_t subsum = 0.0;
    {
        size_t win_start = m_discard + 1 - n;
        for (size_t i = win_start, w = n; i <= m_discard; i++, w--) {
            sum += src[i] * w;
            subsum += src[i];
        }
    }
    dst[m_discard] = sum / divider;

    // 滑动更新：
    // S(t)   = d*x[t-d+1] + (d-1)*x[t-d+2] + ... + 1*x[t]
    // S(t+1) = d*x[t-d+2] + (d-1)*x[t-d+3] + ... + 1*x[t+1]
    // S(t+1) = S(t) - subsum(t) + d*x[t+1] - d*x[t-d+1]
    //        但这不对。正确推导：
    // S(t+1) - S(t) = -subsum(t) + x[t+1]
    //                  + (d-1)*x[t-d+2] - (d-1)*x[t-d+2]  ...实际上不容易化简
    //
    // 更清晰的推导：
    // 令 R(t) = x[t-d+1] + x[t-d+2] + ... + x[t]（窗口内简单和）
    // S(t+1) = S(t) - R(t) + d * x[t+1] - (d - 0) * x[t-d+1]
    // 不对，让我重新推导：
    // S(t)   = d*a + (d-1)*b + (d-2)*c + ... + 1*z    其中 a=x[t-d+1], z=x[t]
    // S(t+1) =       d*b     + (d-1)*c + ... + 2*z + 1*x[t+1]
    // S(t+1) = S(t) - d*a + (b + c + ... + z) + x[t+1]
    //        = S(t) - d*a + (R(t) - a) + x[t+1]
    //        = S(t) + R(t) - (d+1)*a + x[t+1]
    //
    // 但这样还是有 a = x[t-d+1]，需要更新 R:
    // R(t+1) = R(t) - a + x[t+1]
    size_t trailingIdx = m_discard + 1 - n;
    for (size_t i = m_discard + 1; i < total; i++) {
        value_t old_val = src[trailingIdx];
        sum = sum + subsum - static_cast<value_t>(n + 1) * old_val + src[i];
        subsum = subsum - old_val + src[i];
        dst[i] = sum / divider;
        trailingIdx++;
    }
}

void IDecayLinear::_dyn_run_one_step(const Indicator& ind, size_t curPos, size_t step) {
    if (step < 1) {
        _set(Null<value_t>(), curPos);
        return;
    }

    if (step == 1) {
        _set(ind[curPos], curPos);
        return;
    }

    size_t start = _get_step_start(curPos, step, ind.discard());
    if (curPos + 1 < step + start) {
        _set(Null<value_t>(), curPos);
        return;
    }

    value_t sum = 0.0;
    value_t divider = step * (step + 1) / 2.0;
    // 权重从 step（最早）到 1（最新）
    size_t w = step;
    for (size_t i = start; i <= curPos; i++, w--) {
        sum += ind[i] * w;
    }
    _set(sum / divider, curPos);
}

Indicator HKU_API DECAY_LINEAR(int n) {
    IndicatorImpPtr p = make_shared<IDecayLinear>();
    p->setParam<int>("n", n);
    return Indicator(p);
}

Indicator HKU_API DECAY_LINEAR(const IndParam& n) {
    IndicatorImpPtr p = make_shared<IDecayLinear>();
    p->setIndParam("n", n);
    return Indicator(p);
}

} /* namespace hku */
