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

#if HKU_ENABLE_HDF5_KDATA
/**
 * 从 HDF5 大表中读取指定股票的指定字段数值数据
 */
const std::vector<std::pair<Datetime, price_t>>& loadDailyInfoFromH5(
    const std::string& h5_path,
    const std::string& market_code,
    const std::string& field_name);

/**
 * 从 HDF5 大表中读取指定股票的指定字符串字段数据
 */
const std::vector<std::pair<Datetime, std::string>>& loadDailyInfoStrFromH5(
    const std::string& h5_path,
    const std::string& market_code,
    const std::string& field_name);
#endif

/**
 * 清除 IDailyInfo 的 SQLite 连接缓存和 hash 查找表缓存
 * 由 clearDailyInfoCache 内部调用
 */
void clearDailyInfoSQLiteCache();

/**
 * 清除每日基本信息缓存（HDF5 数据缓存、SQLite 连接缓存等）
 * 当数据文件更新后调用
 */
void HKU_API clearDailyInfoCache();

}  // namespace hku
