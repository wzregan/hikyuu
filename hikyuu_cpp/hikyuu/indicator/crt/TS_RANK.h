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
 * 时间序列排名（TS_RANK），计算当前值在过去N个周期窗口中的排名
 * @param n N日时间窗口，默认20。n=0时使用所有数据
 * @param percent 是否返回百分比排名，默认true
 *                true - 返回百分比排名，值域 (0, 1]
 *                false - 返回绝对排名（小于等于当前值的个数），值域 [1, N]
 * @ingroup Indicator
 */
Indicator HKU_API TS_RANK(int n = 20, bool percent = true);
Indicator HKU_API TS_RANK(const IndParam& n, bool percent = true);

/**
 * 时间序列排名（TS_RANK），计算当前值在过去N个周期窗口中的排名
 * @param ind 待计算的数据
 * @param n N日时间窗口
 * @param percent 是否返回百分比排名，默认true
 * @ingroup Indicator
 */
inline Indicator TS_RANK(const Indicator& ind, int n = 20, bool percent = true) {
    return TS_RANK(n, percent)(ind);
}

inline Indicator TS_RANK(const Indicator& ind, const IndParam& n, bool percent = true) {
    return TS_RANK(n, percent)(ind);
}

inline Indicator TS_RANK(const Indicator& ind, const Indicator& n, bool percent = true) {
    return TS_RANK(IndParam(n), percent)(ind);
}

}  // namespace hku
