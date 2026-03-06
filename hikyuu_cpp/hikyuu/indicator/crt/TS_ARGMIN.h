/*
 *  Copyright (c) 2024 hikyuu.org
 *
 *  Created on: 2024-03-07
 *      Author: fasiondog
 */

#pragma once

#include "LLVBARS.h"

namespace hku {

/**
 * 时间序列最小值位置（TS_ARGMIN），等价于 LLVBARS
 * 返回过去N个周期窗口中最小值距当前的周期数
 * @param n N日时间窗口，默认20。n=0时使用所有数据
 * @ingroup Indicator
 */
inline Indicator TS_ARGMIN(int n = 20) {
    return LLVBARS(n);
}

inline Indicator TS_ARGMIN(const IndParam& n) {
    return LLVBARS(n);
}

/**
 * 时间序列最小值位置（TS_ARGMIN），等价于 LLVBARS
 * @param ind 待计算的数据
 * @param n N日时间窗口
 * @ingroup Indicator
 */
inline Indicator TS_ARGMIN(const Indicator& ind, int n = 20) {
    return LLVBARS(ind, n);
}

inline Indicator TS_ARGMIN(const Indicator& ind, const IndParam& n) {
    return LLVBARS(ind, n);
}

inline Indicator TS_ARGMIN(const Indicator& ind, const Indicator& n) {
    return LLVBARS(ind, n);
}

}  // namespace hku
