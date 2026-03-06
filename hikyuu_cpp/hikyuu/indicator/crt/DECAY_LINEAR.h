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
 * 线性衰减加权移动平均（DECAY_LINEAR）
 * 过去d天的加权移动平均，权重为 d, d-1, ..., 1（归一化后）
 * 即窗口中最早的数据权重最大，最新的数据权重最小
 * @param n 时间窗口，n >= 1
 * @ingroup Indicator
 */
Indicator HKU_API DECAY_LINEAR(int n = 20);
Indicator HKU_API DECAY_LINEAR(const IndParam& n);

/**
 * 线性衰减加权移动平均（DECAY_LINEAR）
 * @param ind 待计算的数据
 * @param n 时间窗口
 * @ingroup Indicator
 */
inline Indicator DECAY_LINEAR(const Indicator& ind, int n = 20) {
    return DECAY_LINEAR(n)(ind);
}

inline Indicator DECAY_LINEAR(const Indicator& ind, const IndParam& n) {
    return DECAY_LINEAR(n)(ind);
}

inline Indicator DECAY_LINEAR(const Indicator& ind, const Indicator& n) {
    return DECAY_LINEAR(IndParam(n))(ind);
}

}  // namespace hku
