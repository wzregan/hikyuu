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
 * 缩放指标（SCALE）
 * 对 x 进行缩放，使得 sum(abs(x)) = a
 * 即 result = x * a / sum(abs(x))
 * @param a 目标缩放值，默认 1.0
 * @ingroup Indicator
 */
Indicator HKU_API SCALE(double a = 1.0);

/**
 * 缩放指标（SCALE）
 * @param ind 待计算的数据
 * @param a 目标缩放值，默认 1.0
 * @ingroup Indicator
 */
inline Indicator SCALE(const Indicator& ind, double a = 1.0) {
    return SCALE(a)(ind);
}

}  // namespace hku
