/*
 *  Copyright (c) 2023 hikyuu.org
 *
 *  Created on: 2023-12-24
 *      Author: fasiondog
 */

#pragma once

#include "../Indicator.h"
#include "DailyInfoHelper.h"

namespace hku {

class IMoneyflow : public IndicatorImp {
    INDICATOR_IMP(IMoneyflow)
    INDICATOR_IMP_NO_PRIVATE_MEMBER_SERIALIZATION

public:
    IMoneyflow();
    virtual ~IMoneyflow() = default;
};

}  // namespace hku