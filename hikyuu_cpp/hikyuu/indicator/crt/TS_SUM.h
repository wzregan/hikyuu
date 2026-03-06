/*
 *  Copyright (c) 2024 hikyuu.org
 *
 *  Created on: 2024-03-07
 *      Author: fasiondog
 */

#pragma once

#include "SUM.h"

namespace hku {

/**
 * 时间序列求和（TS_SUM），等价于 SUM
 * 统计N周期中X的总和，N=0则从第一个有效值开始
 * @param n N日时间窗口，默认20。n=0时使用所有数据
 * @ingroup Indicator
 */
inline Indicator TS_SUM(int n = 20) {
    return SUM(n);
}

inline Indicator TS_SUM(const IndParam& n) {
    return SUM(n);
}

/**
 * 时间序列求和（TS_SUM），等价于 SUM
 * @param ind 待计算的数据
 * @param n N日时间窗口
 * @ingroup Indicator
 */
inline Indicator TS_SUM(const Indicator& ind, int n = 20) {
    return SUM(ind, n);
}

inline Indicator TS_SUM(const Indicator& ind, const IndParam& n) {
    return SUM(ind, n);
}

inline Indicator TS_SUM(const Indicator& ind, const Indicator& n) {
    return SUM(ind, n);
}

}  // namespace hku
