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
 * 线性衰减加权移动平均
 * decay_linear(x, d): 过去d天的加权移动平均，权重为 d, d-1, ..., 1（归一化后）
 * 即最近的数据权重最小，最早的数据权重最大（与 WMA 相反）
 * 参数： n: 时间窗口
 */
class IDecayLinear : public IndicatorImp {
    INDICATOR_IMP(IDecayLinear)
    INDICATOR_IMP_SUPPORT_DYNAMIC_CYCLE
    INDICATOR_IMP_NO_PRIVATE_MEMBER_SERIALIZATION

public:
    IDecayLinear();
    virtual ~IDecayLinear();
    virtual void _checkParam(const string& name) const override;
};

} /* namespace hku */
