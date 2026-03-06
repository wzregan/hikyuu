/*
 *  Copyright (c) 2024 hikyuu.org
 *
 *  Created on: 2024-03-07
 *      Author: fasiondog
 */

#pragma once

#include "HHVBARS.h"

namespace hku {

/**
 * 时间序列最大值位置（TS_ARGMAX），等价于 HHVBARS
 * 返回过去N个周期窗口中最大值距当前的周期数
 * @param n N日时间窗口，默认20。n=0时使用所有数据
 * @ingroup Indicator
 */
inline Indicator TS_ARGMAX(int n = 20) {
    return HHVBARS(n);
}

inline Indicator TS_ARGMAX(const IndParam& n) {
    return HHVBARS(n);
}

/**
 * 时间序列最大值位置（TS_ARGMAX），等价于 HHVBARS
 * @param ind 待计算的数据
 * @param n N日时间窗口
 * @ingroup Indicator
 */
inline Indicator TS_ARGMAX(const Indicator& ind, int n = 20) {
    return HHVBARS(ind, n);
}

inline Indicator TS_ARGMAX(const Indicator& ind, const IndParam& n) {
    return HHVBARS(ind, n);
}

inline Indicator TS_ARGMAX(const Indicator& ind, const Indicator& n) {
    return HHVBARS(ind, n);
}

}  // namespace hku
