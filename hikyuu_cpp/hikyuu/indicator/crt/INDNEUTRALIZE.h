/*
 *  Copyright (c) 2024 hikyuu.org
 *
 *  Created on: 2024-03-07
 *      Author: fasiondog
 */

#pragma once

#include "hikyuu/Block.h"
#include "../Indicator.h"

namespace hku {

/**
 * @brief 行业中性化指标
 *
 * 支持两种中性化方法：
 * - method=0: 去均值法（demean）—— result = x - mean(x within group g)
 * - method=1: 回归残差法（regression）—— 使用 Eigen 做 OLS 回归取残差
 *   设计矩阵 X = [截距 | 行业dummy | 额外连续变量...]
 *   当 extra_vars 为空时退化为纯行业dummy回归（等价于demean）；
 *   传入额外变量（如 ln(市值)）可实现多因子中性化。
 *
 * @param stks 证券组合（股票列表）
 * @param level 行业级别:
 *              0 - 二级行业（直接使用 DAILY_INFO 中的 industry 字段）
 *              1 - 申万一级行业（将二级行业映射为申万一级行业，31个分组）
 * @param method 中性化方法:
 *              0 - 去均值法（demean），默认
 *              1 - 回归残差法（regression）
 * @param fill_null 对齐时缺失数据是否用 nan 填充，默认 true
 * @param db_path daily_info.db 路径，默认使用 data_dir/daily_info.db
 * @param extra_vars 额外连续回归变量（如 CLOSE*DAILY_INFO("total_share") 的对数等）
 * @return Indicator
 * @ingroup Indicator
 */
Indicator HKU_API INDNEUTRALIZE(const StockList& stks, int level = 1, int method = 0,
                                bool fill_null = true, const string& db_path = "",
                                const IndicatorList& extra_vars = {});

/**
 * @brief 行业中性化指标（Block版本）
 * @param blk 板块
 * @param level 行业级别
 * @param method 中性化方法: 0-去均值法, 1-回归残差法
 * @param fill_null 对齐时缺失数据是否用 nan 填充
 * @param db_path daily_info.db 路径
 * @param extra_vars 额外连续回归变量
 */
Indicator HKU_API INDNEUTRALIZE(const Block& blk, int level = 1, int method = 0,
                                bool fill_null = true, const string& db_path = "",
                                const IndicatorList& extra_vars = {});

/**
 * @brief 行业中性化指标（便捷版本）
 * @param ind 输入因子指标
 * @param stks 证券组合
 * @param level 行业级别
 * @param method 中性化方法: 0-去均值法, 1-回归残差法
 * @param fill_null 对齐时缺失数据是否用 nan 填充
 * @param db_path daily_info.db 路径
 * @param extra_vars 额外连续回归变量
 */
inline Indicator INDNEUTRALIZE(const Indicator& ind, const StockList& stks,
                               int level = 1, int method = 0, bool fill_null = true,
                               const string& db_path = "",
                               const IndicatorList& extra_vars = {}) {
    return INDNEUTRALIZE(stks, level, method, fill_null, db_path, extra_vars)(ind);
}

/**
 * @brief 行业中性化指标（Block便捷版本）
 */
inline Indicator INDNEUTRALIZE(const Indicator& ind, const Block& blk,
                               int level = 1, int method = 0, bool fill_null = true,
                               const string& db_path = "",
                               const IndicatorList& extra_vars = {}) {
    return INDNEUTRALIZE(blk, level, method, fill_null, db_path, extra_vars)(ind);
}

}  // namespace hku
