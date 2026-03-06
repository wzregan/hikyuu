/*
 *  Copyright (c) 2024 hikyuu.org
 *
 *  Created on: 2024-03-07
 *      Author: fasiondog
 */

#pragma once

#include "../Indicator.h"

namespace hku {

/**
 * 时间序列连乘积（PRODUCT）
 * 计算过去N个周期窗口中数据的连乘积
 * @param n N日时间窗口，默认20。n=0时使用所有数据
 * @ingroup Indicator
 */
Indicator HKU_API PRODUCT(int n = 20);
Indicator HKU_API PRODUCT(const IndParam& n);

/**
 * 时间序列连乘积（PRODUCT）
 * @param ind 待计算的数据
 * @param n N日时间窗口
 * @ingroup Indicator
 */
inline Indicator PRODUCT(const Indicator& ind, int n = 20) {
    return PRODUCT(n)(ind);
}

inline Indicator PRODUCT(const Indicator& ind, const IndParam& n) {
    return PRODUCT(n)(ind);
}

inline Indicator PRODUCT(const Indicator& ind, const Indicator& n) {
    return PRODUCT(IndParam(n))(ind);
}

}  // namespace hku
