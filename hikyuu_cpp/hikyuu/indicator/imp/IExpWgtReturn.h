/*
 *  Copyright (c) 2025 hikyuu.org
 *
 *  Created on: 2025-02-17
 *      Author: fasiondog
 */

#pragma once
#ifndef INDICATOR_IMP_IEXPWGTRETURN_H_
#define INDICATOR_IMP_IEXPWGTRETURN_H_

#include "../Indicator.h"

namespace hku {

/**
 * 指数加权收益率指标
 *
 * 使用换手率作为基础权重，计算过去 N 日收益率的指数加权平均值。
 * 权重公式：w_i = turnover_i × exp(-x_i / (N/4))
 * 自动过滤停牌日（volume=0 或 turnover=0）。
 */
class IExpWgtReturn : public IndicatorImp {
    INDICATOR_IMP(IExpWgtReturn)
    INDICATOR_IMP_NO_PRIVATE_MEMBER_SERIALIZATION

public:
    IExpWgtReturn();
    virtual ~IExpWgtReturn();
    virtual void _checkParam(const string& name) const override;
};

} /* namespace hku */

#endif /* INDICATOR_IMP_IEXPWGTRETURN_H_ */
