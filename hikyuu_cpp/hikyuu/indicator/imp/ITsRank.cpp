/*
 *  Copyright (c) 2024 hikyuu.org
 *
 *  Created on: 2024-03-07
 *      Author: fasiondog
 */

#include "ITsRank.h"

#if HKU_SUPPORT_SERIALIZATION
BOOST_CLASS_EXPORT(hku::ITsRank)
#endif

namespace hku {

ITsRank::ITsRank() : IndicatorImp("TS_RANK", 1) {
    setParam<int>("n", 20);
    setParam<bool>("percent", true);
}

ITsRank::~ITsRank() {}

void ITsRank::_checkParam(const string& name) const {
    if ("n" == name) {
        HKU_ASSERT(getParam<int>("n") >= 0);
    }
    // percent 为 bool 类型，无需额外校验
}

void ITsRank::_calculate(const Indicator& ind) {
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
    bool percent = getParam<bool>("percent");
    if (1 == total) {
        if (0 == m_discard) {
            // 只有一个值时，百分比排名为 1.0，绝对排名为 1
            _set(1.0, 0);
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
    for (size_t i = startPos; i < first_end; i++) {
        if (std::isnan(src[i])) {
            continue;
        }
        // 在 [startPos, i] 范围内计算排名
        size_t count = 0;  // 有效值数量
        size_t rank = 0;   // 小于等于当前值的数量
        for (size_t j = startPos; j <= i; j++) {
            if (!std::isnan(src[j])) {
                count++;
                if (src[j] <= src[i]) {
                    rank++;
                }
            }
        }
        dst[i] = count > 0 ? (percent ? static_cast<price_t>(rank) / count
                                         : static_cast<price_t>(rank))
                            : 1.0;
    }

    // 第二阶段：窗口已填满（从 startPos + n 到 total - 1）
    for (size_t i = first_end; i < total; i++) {
        if (std::isnan(src[i])) {
            continue;
        }
        size_t win_start = i + 1 - n;
        size_t count = 0;
        size_t rank = 0;
        for (size_t j = win_start; j <= i; j++) {
            if (!std::isnan(src[j])) {
                count++;
                if (src[j] <= src[i]) {
                    rank++;
                }
            }
        }
        dst[i] = count > 0 ? (percent ? static_cast<price_t>(rank) / count
                                         : static_cast<price_t>(rank))
                            : 1.0;
    }
}

void ITsRank::_dyn_run_one_step(const Indicator& ind, size_t curPos, size_t step) {
    size_t start = _get_step_start(curPos, step, ind.discard());
    if (std::isnan(ind[curPos])) {
        return;
    }
    size_t count = 0;
    size_t rank = 0;
    for (size_t i = start; i <= curPos; i++) {
        if (!std::isnan(ind[i])) {
            count++;
            if (ind[i] <= ind[curPos]) {
                rank++;
            }
        }
    }
    bool percent = getParam<bool>("percent");
    _set(count > 0 ? (percent ? static_cast<price_t>(rank) / count
                              : static_cast<price_t>(rank))
                   : 1.0,
         curPos);
}

Indicator HKU_API TS_RANK(int n, bool percent) {
    IndicatorImpPtr p = make_shared<ITsRank>();
    p->setParam<int>("n", n);
    p->setParam<bool>("percent", percent);
    return Indicator(p);
}

Indicator HKU_API TS_RANK(const IndParam& n, bool percent) {
    IndicatorImpPtr p = make_shared<ITsRank>();
    p->setIndParam("n", n);
    p->setParam<bool>("percent", percent);
    return Indicator(p);
}

} /* namespace hku */
