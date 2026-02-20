/*
 *  Copyright (c) 2024 hikyuu.org
 *
 *  Created on: 2024-02-19
 *      Author: fasiondog
 */

#pragma once

#include "../Indicator.h"
#include "../imp/DailyInfoHelper.h"

namespace hku {

/**
 * 获取股票每日基本信息指标
 * 从 HDF5 文件读取股票每日基本信息
 *
 * HDF5 文件结构: /field_name 大表
 *
 * 支持的字段:
 *   数值型 (Float32): pe, float_share, total_share, total_assets, liquid_assets,
 *     fixed_assets, reserved, reserved_pershare, eps, bvps, pb, undp, per_undp,
 *     rev_yoy, profit_yoy, gpr, npr, holder_num
 *   字符串型 (hash 转数值): area, industry, name, list_date
 *
 * @param field_name 字段名
 * @return Indicator 指标对象
 */
Indicator HKU_API DAILY_INFO(const string& field_name);

/**
 * 获取股票每日基本信息指标（指定 HDF5 文件路径）
 *
 * @param field_name 字段名
 * @param h5_path HDF5 文件路径
 * @return Indicator 指标对象
 */
Indicator HKU_API DAILY_INFO(const string& field_name, const string& h5_path);

/**
 * 获取股票每日基本信息指标（指定 K 线数据）
 *
 * @param k K 线数据
 * @param field_name 字段名
 * @return Indicator 指标对象
 */
Indicator HKU_API DAILY_INFO(const KData& k, const string& field_name);

/**
 * 获取股票每日基本信息指标（指定 K 线数据和 HDF5 文件路径）
 *
 * @param k K 线数据
 * @param field_name 字段名
 * @param h5_path HDF5 文件路径
 * @return Indicator 指标对象
 */
Indicator HKU_API DAILY_INFO(const KData& k, const string& field_name, const string& h5_path);

/**
 * 通过 hash 值反查 DAILY_INFO 字符串字段的原始字符串
 *
 * 使用方式:
 *   先用 DAILY_INFO(k, "industry") 获取 hash 值指标
 *   再用 DAILY_INFO_STR(hash_val) 反查原始字符串
 *
 * @param hash_val 由 DAILY_INFO 指标返回的 hash 值
 * @return 对应的原始字符串，未找到时返回空字符串
 */
std::string HKU_API DAILY_INFO_STR(price_t hash_val);

}  // namespace hku
