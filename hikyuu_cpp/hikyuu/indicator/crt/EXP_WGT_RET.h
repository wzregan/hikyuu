/*
 *  Copyright (c) 2025 hikyuu.org
 *
 *  Created on: 2025-02-17
 *      Author: fasiondog
 */

#pragma once
#ifndef INDICATOR_CRT_EXP_WGT_RET_H_
#define INDICATOR_CRT_EXP_WGT_RET_H_

#include "../Indicator.h"

namespace hku {

/**
 * 指数加权收益率指标
 *
 * 使用换手率作为基础权重，计算过去 N 日收益率的指数加权平均值。
 * 权重公式：w_i = turnover_i × exp(-x_i / (N/4))
 * 自动过滤停牌日（volume=0 或 turnover=0）。
 *
 * @param n 回看周期，默认60
 * @ingroup Indicator
 */
Indicator HKU_API EXP_WGT_RET(int n = 60);

/**
 * 指数加权收益率指标（直接传入 KData）
 *
 * @param k KData 数据
 * @param n 回看周期，默认60
 * @ingroup Indicator
 */
Indicator HKU_API EXP_WGT_RET(const KData& k, int n = 60);

}  // namespace hku

#endif /* INDICATOR_CRT_EXP_WGT_RET_H_ */
