/*
 *  Copyright (c) 2024 hikyuu.org
 *
 *  Created on: 2024-03-07
 *      Author: fasiondog
 */

#pragma once

#include "LLV.h"

namespace hku {

/**
 * 时间序列最小值（TS_MIN），等价于 LLV
 * 计算过去N个周期窗口中的最小值
 * @param n N日时间窗口，默认20。n=0时使用所有数据
 * @ingroup Indicator
 */
inline Indicator TS_MIN(int n = 20) {
    return LLV(n);
}

inline Indicator TS_MIN(const IndParam& n) {
    return LLV(n);
}

/**
 * 时间序列最小值（TS_MIN），等价于 LLV
 * @param ind 待计算的数据
 * @param n N日时间窗口
 * @ingroup Indicator
 */
inline Indicator TS_MIN(const Indicator& ind, int n = 20) {
    return LLV(ind, n);
}

inline Indicator TS_MIN(const Indicator& ind, const IndParam& n) {
    return LLV(ind, n);
}

inline Indicator TS_MIN(const Indicator& ind, const Indicator& n) {
    return LLV(ind, n);
}

}  // namespace hku
