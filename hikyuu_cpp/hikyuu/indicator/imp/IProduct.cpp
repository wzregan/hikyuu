/*
 *  Copyright (c) 2024 hikyuu.org
 *
 *  Created on: 2024-03-07
 *      Author: fasiondog
 */

#include "IProduct.h"

#if HKU_SUPPORT_SERIALIZATION
BOOST_CLASS_EXPORT(hku::IProduct)
#endif

namespace hku {

IProduct::IProduct() : IndicatorImp("PRODUCT", 1) {
    setParam<int>("n", 20);
}

IProduct::~IProduct() {}

void IProduct::_checkParam(const string& name) const {
    if ("n" == name) {
        HKU_ASSERT(getParam<int>("n") >= 0);
    }
}

void IProduct::_calculate(const Indicator& ind) {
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
    if (1 == total) {
        if (0 == m_discard) {
            _set(ind[0], 0);
        }
        return;
    }

    int n = getParam<int>("n");
    if (n <= 0) {
        n = total - m_discard;
    } else if (n > total) {
        n = total;
    }

    size_t startPos = m_discard;
    auto const* src = ind.data();
    auto* dst = this->data();

    // 第一阶段：窗口尚未填满（从 startPos 到 startPos + n - 1）
    size_t first_end = startPos + n >= total ? total : startPos + n;
    price_t product = 1.0;
    for (size_t i = startPos; i < first_end; i++) {
        if (std::isnan(src[i])) {
            dst[i] = Null<price_t>();
            continue;
        }
        product *= src[i];
        dst[i] = product;
    }

    // 第二阶段：窗口已填满，使用滑动窗口
    for (size_t i = first_end; i < total; i++) {
        if (std::isnan(src[i])) {
            dst[i] = Null<price_t>();
            continue;
        }
        // 重新计算整个窗口的乘积（避免浮点精度累积误差）
        size_t win_start = i + 1 - n;
        price_t prod = 1.0;
        bool has_nan = false;
        for (size_t j = win_start; j <= i; j++) {
            if (std::isnan(src[j])) {
                has_nan = true;
                break;
            }
            prod *= src[j];
        }
        dst[i] = has_nan ? Null<price_t>() : prod;
    }
}

void IProduct::_dyn_run_one_step(const Indicator& ind, size_t curPos, size_t step) {
    size_t start = _get_step_start(curPos, step, ind.discard());
    price_t product = 1.0;
    for (size_t i = start; i <= curPos; i++) {
        if (std::isnan(ind[i])) {
            _set(Null<price_t>(), curPos);
            return;
        }
        product *= ind[i];
    }
    _set(product, curPos);
}

Indicator HKU_API PRODUCT(int n) {
    IndicatorImpPtr p = make_shared<IProduct>();
    p->setParam<int>("n", n);
    return Indicator(p);
}

Indicator HKU_API PRODUCT(const IndParam& n) {
    IndicatorImpPtr p = make_shared<IProduct>();
    p->setIndParam("n", n);
    return Indicator(p);
}

} /* namespace hku */
