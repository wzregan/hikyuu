/*
 *  Copyright (c) 2024 hikyuu.org
 *
 *  Created on: 2024-03-07
 *      Author: fasiondog
 */

#pragma once

#include "HHV.h"

namespace hku {

/**
 * 时间序列最大值（TS_MAX），等价于 HHV
 * 计算过去N个周期窗口中的最大值
 * @param n N日时间窗口，默认20。n=0时使用所有数据
 * @ingroup Indicator
 */
inline Indicator TS_MAX(int n = 20) {
    return HHV(n);
}

inline Indicator TS_MAX(const IndParam& n) {
    return HHV(n);
}

/**
 * 时间序列最大值（TS_MAX），等价于 HHV
 * @param ind 待计算的数据
 * @param n N日时间窗口
 * @ingroup Indicator
 */
inline Indicator TS_MAX(const Indicator& ind, int n = 20) {
    return HHV(ind, n);
}

inline Indicator TS_MAX(const Indicator& ind, const IndParam& n) {
    return HHV(ind, n);
}

inline Indicator TS_MAX(const Indicator& ind, const Indicator& n) {
    return HHV(ind, n);
}

}  // namespace hku
