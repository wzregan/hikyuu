/*
 *  Copyright (c) 2024 hikyuu.org
 *
 *  Created on: 2024-03-07
 *      Author: fasiondog
 */

#pragma once

#include "../Indicator.h"

namespace hku {

/*
 * 缩放指标
 * scale(x, a): 对 x 进行缩放，使得 sum(abs(x)) = a
 * 即 result = x * a / sum(abs(x))
 * 参数： a: 目标缩放值，默认 1.0
 */
class IScale : public IndicatorImp {
    INDICATOR_IMP(IScale)
    INDICATOR_IMP_NO_PRIVATE_MEMBER_SERIALIZATION

public:
    IScale();
    virtual ~IScale();
    virtual void _checkParam(const string& name) const override;
};

} /* namespace hku */
