/*
 *  Copyright (c) 2024 hikyuu.org
 *
 *  Created on: 2024-03-07
 *      Author: fasiondog
 */

#include "IScale.h"

#if HKU_SUPPORT_SERIALIZATION
BOOST_CLASS_EXPORT(hku::IScale)
#endif

namespace hku {

IScale::IScale() : IndicatorImp("SCALE", 1) {
    setParam<double>("a", 1.0);
}

IScale::~IScale() {}

void IScale::_checkParam(const string& name) const {
    if ("a" == name) {
        // a 可以是任意正数
        HKU_CHECK(getParam<double>("a") > 0, "SCALE a must > 0!");
    }
}

void IScale::_calculate(const Indicator& ind) {
    size_t total = ind.size();
    if (0 == total) {
        m_discard = 0;
        return;
    }

    if (ind.discard() >= total) {
        m_discard = total;
        return;
    }

    m_discard = ind.discard();
    double a = getParam<double>("a");

    auto const* src = ind.data();
    auto* dst = this->data();

    // 计算 sum(abs(x))
    double abs_sum = 0.0;
    for (size_t i = m_discard; i < total; i++) {
        if (!std::isnan(src[i])) {
            abs_sum += std::abs(src[i]);
        }
    }

    if (abs_sum == 0.0) {
        // sum(abs(x)) == 0 说明所有值都是0，结果也都是0
        for (size_t i = m_discard; i < total; i++) {
            dst[i] = 0.0;
        }
        return;
    }

    // result = x * a / sum(abs(x))
    double scale_factor = a / abs_sum;
    for (size_t i = m_discard; i < total; i++) {
        if (std::isnan(src[i])) {
            continue;
        }
        dst[i] = src[i] * scale_factor;
    }
}

Indicator HKU_API SCALE(double a) {
    IndicatorImpPtr p = make_shared<IScale>();
    p->setParam<double>("a", a);
    return Indicator(p);
}

} /* namespace hku */
