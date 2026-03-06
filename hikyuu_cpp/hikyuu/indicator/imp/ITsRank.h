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
 * 时间序列排名指标
 * 计算当前值在过去N个周期内的排名
 * 参数： n: N日时间窗口
 *        percent: 是否返回百分比排名（默认true）
 *                 true - 返回百分比排名，值域 (0, 1]
 *                 false - 返回绝对排名（小于等于当前值的个数），值域 [1, N]
 */
class ITsRank : public IndicatorImp {
    INDICATOR_IMP(ITsRank)
    INDICATOR_IMP_SUPPORT_DYNAMIC_CYCLE
    INDICATOR_IMP_NO_PRIVATE_MEMBER_SERIALIZATION

public:
    ITsRank();
    virtual ~ITsRank();
    virtual void _checkParam(const string& name) const override;
};

} /* namespace hku */
