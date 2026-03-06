/*
 *  Copyright (c) 2024 hikyuu.org
 *
 *  Created on: 2024-03-10
 *      Author: fasiondog
 */

#pragma once

#include "hikyuu/Block.h"
#include "../Indicator.h"

namespace hku {

/**
 * @brief 截面排名指标
 *
 * 在每个交易日的截面上，计算当前股票的因子值在指定证券列表中的排名。
 * 可用于构建截面因子（如市值排名因子、动量排名因子等）。
 *
 * @param stks 证券组合
 * @param mode 排序模式:
 *             0 - 降序排名（值最大排名为1）
 *             1 - 升序排名（值最小排名为1）
 *             2 - 降序排名百分比（排名/有效数量，0~1之间）
 *             3 - 升序排名百分比（排名/有效数量，0~1之间）
 * @param fill_null 对齐时缺失数据是否用 nan 填充，默认 true
 * @return Indicator
 * @ingroup Indicator
 */
Indicator HKU_API RANK(const StockList& stks, int mode = 0, bool fill_null = true);

/**
 * @brief 截面排名指标（便捷版本）
 * @param ind 输入因子指标
 * @param stks 证券组合
 * @param mode 排序模式
 * @param fill_null 对齐时缺失数据是否用 nan 填充
 */
/**
 * @brief 截面排名指标（Block版本）
 * @param blk 板块
 * @param mode 排序模式
 * @param fill_null 对齐时缺失数据是否用 nan 填充
 */
Indicator HKU_API RANK(const Block& blk, int mode = 0, bool fill_null = true);

/**
 * @brief 截面排名指标（便捷版本）
 * @param ind 输入因子指标
 * @param stks 证券组合
 * @param mode 排序模式
 * @param fill_null 对齐时缺失数据是否用 nan 填充
 */
inline Indicator RANK(const Indicator& ind, const StockList& stks, int mode = 0,
                      bool fill_null = true) {
    return RANK(stks, mode, fill_null)(ind);
}

/**
 * @brief 截面排名指标（Block便捷版本）
 */
inline Indicator RANK(const Block& blk, const Indicator& ref_ind, int mode = 0,
                      bool fill_null = true) {
    return RANK(blk, mode, fill_null)(ref_ind);
}

inline Indicator RANK(const Indicator& ind, const Block& blk, int mode = 0,
                      bool fill_null = true) {
    return RANK(blk, mode, fill_null)(ind);
}

}  // namespace hku
