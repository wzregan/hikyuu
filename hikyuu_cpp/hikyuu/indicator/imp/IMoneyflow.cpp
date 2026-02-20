/*
 *  Copyright (c) 2023 hikyuu.org
 *
 *  Created on: 2023-12-24
 *      Author: fasiondog
 */

#include "IMoneyflow.h"
#include "hikyuu/StockManager.h"
#include "hikyuu/utilities/arithmetic.h"
#include "hikyuu/indicator/crt/PRICELIST.h"
#include "hikyuu/indicator/crt/ALIGN.h"

#if HKU_SUPPORT_SERIALIZATION
BOOST_CLASS_EXPORT(hku::IMoneyflow)
#endif

namespace hku {

// ==================== IMoneyflow 实现 ====================
//
// 从 moneyflow.h5 读取资金流向数据（大表结构，与 daily_info.h5 一致）
//
// 支持的字段 (18个，全部为 Float32):
//   buy_sm_vol, buy_sm_amount     - 小单买入量/金额
//   sell_sm_vol, sell_sm_amount   - 小单卖出量/金额
//   buy_md_vol, buy_md_amount     - 中单买入量/金额
//   sell_md_vol, sell_md_amount   - 中单卖出量/金额
//   buy_lg_vol, buy_lg_amount     - 大单买入量/金额
//   sell_lg_vol, sell_lg_amount   - 大单卖出量/金额
//   buy_elg_vol, buy_elg_amount   - 特大单买入量/金额
//   sell_elg_vol, sell_elg_amount - 特大单卖出量/金额
//   net_mf_vol, net_mf_amount     - 净流入量/净流入额
//
// HDF5 结构: /field_name 大表, 每行 (trade_date: Int32, market_code: S10, value: Float32)

IMoneyflow::IMoneyflow() : IndicatorImp("MONEYFLOW", 1) {
    m_need_context = true;
    setParam<string>("field_name", "");
    setParam<string>("h5_path", "");
}

void IMoneyflow::_calculate(const Indicator& data) {
    HKU_WARN_IF(!isLeaf() && !data.empty(),
                "The input is ignored because {} depends on the context!", m_name);

    const KData& kdata = getContext();
    size_t total = kdata.size();
    HKU_IF_RETURN(total == 0, void());

    _readyBuffer(total, 1);

    string field_name = getParam<string>("field_name");
    string h5_path = getParam<string>("h5_path");

    HKU_CHECK(!field_name.empty(), "field_name cannot be empty!");

#if HKU_ENABLE_HDF5_KDATA
    // 如果未指定 h5_path，使用默认配置路径
    if (h5_path.empty()) {
        h5_path = StockManager::instance().datadir() + "/moneyflow.h5";
    }

    // 获取当前股票代码 (Stock 返回大写如 SH600000，h5 中也存大写)
    const Stock& stock = kdata.getStock();
    const string& market_code = stock.market_code();

    // 从 HDF5 加载数据（大表结构，与 daily_info.h5 一致）
    // 返回 const 引用，首次加载后缓存在 DailyInfoHelper 的全局缓存中，
    // 后续同一 h5_path/field_name/market_code 的调用直接命中缓存，零拷贝
    const auto& daily_data = loadDailyInfoFromH5(h5_path, market_code, field_name);
    if (daily_data.empty()) {
        HKU_TRACE("No moneyflow data found for {}/{}", field_name, market_code);
        m_discard = total;
        return;
    }

    // 将 HDF5 原始数据拆分为 PriceList + DatetimeList
    size_t data_total = daily_data.size();
    PriceList values(data_total);
    DatetimeList dates(data_total);
    for (size_t i = 0; i < data_total; i++) {
        dates[i] = daily_data[i].first;
        values[i] = daily_data[i].second;
    }

    // 使用 PRICELIST + ALIGN 进行日期对齐（fill_null=false 表示用前值填充缺失日期）
    Indicator src = PRICELIST(values, dates);
    Indicator aligned = ALIGN(src, kdata, false);

    // 将对齐结果拷贝到输出 buffer
    auto* dst = this->data();
    const auto* src_data = aligned.data();
    for (size_t i = 0; i < total; i++) {
        dst[i] = src_data[i];
    }
    m_discard = aligned.discard();
#else
    HKU_ERROR("HDF5 support not enabled, please recompile with --hdf5=y");
    m_discard = total;
#endif
}

// ==================== 工厂函数 ====================

Indicator HKU_API MONEY_FLOW(const string& field_name) {
    auto p = make_shared<IMoneyflow>();
    p->setParam<string>("field_name", field_name);
    return Indicator(p);
}

Indicator HKU_API MONEY_FLOW(const string& field_name, const string& h5_path) {
    auto p = make_shared<IMoneyflow>();
    p->setParam<string>("field_name", field_name);
    p->setParam<string>("h5_path", h5_path);
    return Indicator(p);
}

Indicator HKU_API MONEY_FLOW(const KData& k, const string& field_name) {
    auto p = make_shared<IMoneyflow>();
    p->setParam<string>("field_name", field_name);
    p->setContext(k);
    return Indicator(p);
}

Indicator HKU_API MONEY_FLOW(const KData& k, const string& field_name, const string& h5_path) {
    auto p = make_shared<IMoneyflow>();
    p->setParam<string>("field_name", field_name);
    p->setParam<string>("h5_path", h5_path);
    p->setContext(k);
    return Indicator(p);
}

}  // namespace hku