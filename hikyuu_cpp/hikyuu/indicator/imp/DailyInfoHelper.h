/*
 *  Copyright (c) 2024 hikyuu.org
 *
 *  Created on: 2024-02-19
 *      Author: fasiondog
 */

#pragma once

#include "../Indicator.h"
#include <vector>
#include <string>

namespace hku {

/**
 * 从 HDF5 大表中读取指定股票的指定字段数值数据
 *
 * HDF5 文件结构:
 *   - 数值型字段: /field_name 大表, 每行 (trade_date: Int32, market_code: S10, value: Float32)
 *     包含: pe, float_share, total_share, total_assets, liquid_assets, fixed_assets,
 *           reserved, reserved_pershare, eps, bvps, pb, undp, per_undp,
 *           rev_yoy, profit_yoy, gpr, npr, holder_num
 *   - 字符串型字段: /field_name 大表, 每行 (trade_date: Int32, market_code: S10, str_value: S8/S20)
 *     包含: area, industry, name, list_date
 *
 * @param h5_path HDF5 文件路径
 * @param market_code 股票代码 (小写格式, 如 sz000001)
 * @param field_name 字段名
 * @return 日期-数值对的向量的常量引用，按日期升序。字符串型字段通过 hash 转换为 price_t。
 *         如果未找到数据，返回一个静态空向量的引用。
 */
const std::vector<std::pair<Datetime, price_t>>& loadDailyInfoFromH5(
    const std::string& h5_path,
    const std::string& market_code,
    const std::string& field_name);

/**
 * 从 HDF5 大表中读取指定股票的指定字符串字段数据（原始字符串，非 hash）
 *
 * 仅支持字符串型字段: area, industry, name, list_date
 * 如果指定了数值型字段，将返回空结果
 *
 * @param h5_path HDF5 文件路径
 * @param market_code 股票代码 (小写格式, 如 sz000001)
 * @param field_name 字段名 (area, industry, name, list_date)
 * @return 日期-字符串对的向量的常量引用，按日期升序。
 *         如果未找到数据，返回一个静态空向量的引用。
 */
const std::vector<std::pair<Datetime, std::string>>& loadDailyInfoStrFromH5(
    const std::string& h5_path,
    const std::string& market_code,
    const std::string& field_name);

/**
 * 清除每日基本信息缓存（HDF5 数据缓存和文件句柄缓存）
 * 当数据文件更新后调用
 */
void HKU_API clearDailyInfoCache();

}  // namespace hku
