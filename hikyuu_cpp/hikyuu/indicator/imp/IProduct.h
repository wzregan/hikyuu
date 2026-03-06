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
 * 时间序列连乘指标
 * 计算过去N个周期内数据的连乘积
 * 参数： n: N日时间窗口
 */
class IProduct : public IndicatorImp {
    INDICATOR_IMP(IProduct)
    INDICATOR_IMP_SUPPORT_DYNAMIC_CYCLE
    INDICATOR_IMP_NO_PRIVATE_MEMBER_SERIALIZATION

public:
    IProduct();
    virtual ~IProduct();
    virtual void _checkParam(const string& name) const override;
};

} /* namespace hku */
