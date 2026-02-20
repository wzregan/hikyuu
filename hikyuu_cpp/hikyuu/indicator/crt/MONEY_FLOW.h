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
 * 获取股票资金流向指标（从 HDF5 文件读取）
 *
 * 支持的字段 (18个，全部为 Float32):
 *   小单: buy_sm_vol, buy_sm_amount, sell_sm_vol, sell_sm_amount
 *   中单: buy_md_vol, buy_md_amount, sell_md_vol, sell_md_amount
 *   大单: buy_lg_vol, buy_lg_amount, sell_lg_vol, sell_lg_amount
 *   特大单: buy_elg_vol, buy_elg_amount, sell_elg_vol, sell_elg_amount
 *   净流入: net_mf_vol, net_mf_amount
 *
 * 其中 vol 为量（手），amount 为金额（万元）
 *
 * HDF5 数据结构: /field_name 大表，每行 (trade_date: Int32, market_code: S10, value: Float32)
 *
 * @param field_name 字段名
 * @param h5_path HDF5 文件路径（可选，默认使用 data_dir/moneyflow.h5）
 * @return Indicator 指标对象
 */
Indicator HKU_API MONEY_FLOW(const string& field_name);

Indicator HKU_API MONEY_FLOW(const string& field_name, const string& h5_path);

Indicator HKU_API MONEY_FLOW(const KData& k, const string& field_name);

Indicator HKU_API MONEY_FLOW(const KData& k, const string& field_name, const string& h5_path);

}  // namespace hku
