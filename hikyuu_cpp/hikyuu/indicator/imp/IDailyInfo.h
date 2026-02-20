/*
 *  Copyright (c) 2024 hikyuu.org
 *
 *  Created on: 2024-02-19
 *      Author: fasiondog
 */

#pragma once

#include "../Indicator.h"
#include "DailyInfoHelper.h"

namespace hku {

/**
 * 每日基本信息指标
 * 从 HDF5 文件读取股票每日基本信息（如 pe, pb, eps 等）
 *
 * 支持 daily_info.h5 中的所有字段:
 *   数值型: pe, float_share, total_share, total_assets, liquid_assets, fixed_assets,
 *           reserved, reserved_pershare, eps, bvps, pb, undp, per_undp,
 *           rev_yoy, profit_yoy, gpr, npr, holder_num
 *   字符串型: area, industry, name, list_date (通过 hash 转换为数值)
 *
 * 字符串字段存储 hash 值到 buffer，可通过 DAILY_INFO_STR(hash_val) 反查原始字符串
 */
class IDailyInfo : public IndicatorImp {
    INDICATOR_IMP(IDailyInfo)
    INDICATOR_IMP_NO_PRIVATE_MEMBER_SERIALIZATION

public:
    IDailyInfo();
    virtual ~IDailyInfo() = default;
};

}  // namespace hku
