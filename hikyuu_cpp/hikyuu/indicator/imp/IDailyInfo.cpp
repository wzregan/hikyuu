/*
 *  Copyright (c) 2024 hikyuu.org
 *
 *  Created on: 2024-02-19
 *      Author: fasiondog
 */

#include "IDailyInfo.h"
#include "hikyuu/StockManager.h"
#include "hikyuu/utilities/arithmetic.h"
#include "hikyuu/indicator/crt/PRICELIST.h"
#include "hikyuu/indicator/crt/ALIGN.h"

#include <unordered_map>
#include <shared_mutex>

#if HKU_SUPPORT_SERIALIZATION
BOOST_CLASS_EXPORT(hku::IDailyInfo)
#endif

namespace hku {

// ==================== 字符串字段判断 ====================

// 字符串字段集合
static const std::unordered_set<std::string> g_str_fields = {
    "area", "industry", "name", "list_date"
};

static inline bool isStrField(const std::string& field_name) {
    return g_str_fields.count(field_name) > 0;
}

// ==================== hash -> string 全局查找表 ====================

static std::unordered_map<price_t, std::string> g_hash_str_map;
static std::shared_mutex g_hash_str_mutex;

// ==================== IDailyInfo 实现 ====================

IDailyInfo::IDailyInfo() : IndicatorImp("DAILY_INFO", 1) {
    m_need_context = true;
    setParam<string>("field_name", "");
    setParam<string>("h5_path", "");
}

void IDailyInfo::_calculate(const Indicator& data) {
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
        h5_path = StockManager::instance().datadir() + "/daily_info.h5";
    }

    // 获取当前股票代码 (Stock 返回大写如 SZ000001，h5 中也存大写)
    const Stock& stock = kdata.getStock();
    const string& market_code = stock.market_code();

    auto* dst = this->data();

    if (isStrField(field_name)) {
        // ========== 字符串字段：加载原始字符串，hash 存入 buffer，同时维护查找表 ==========
        const auto& str_data = loadDailyInfoStrFromH5(h5_path, market_code, field_name);
        if (str_data.empty()) {
            HKU_TRACE("No daily info data found for {}/{}", field_name, market_code);
            m_discard = total;
            return;
        }

        // 将字符串 hash 为 price_t，并注册到全局查找表
        size_t data_total = str_data.size();
        PriceList values(data_total);
        DatetimeList dates(data_total);
        for (size_t i = 0; i < data_total; i++) {
            dates[i] = str_data[i].first;
            const std::string& str_val = str_data[i].second;
            price_t hash_val = static_cast<price_t>(std::hash<std::string>{}(str_val));
            values[i] = hash_val;

            // 注册到 hash -> string 查找表
            {
                std::shared_lock<std::shared_mutex> rlock(g_hash_str_mutex);
                if (g_hash_str_map.find(hash_val) == g_hash_str_map.end()) {
                    rlock.unlock();
                    std::unique_lock<std::shared_mutex> wlock(g_hash_str_mutex);
                    g_hash_str_map[hash_val] = str_val;
                }
            }
        }

        // 使用 PRICELIST + ALIGN 进行日期对齐（fill_null=false 表示用前值填充缺失日期）
        Indicator src = PRICELIST(values, dates);
        Indicator aligned = ALIGN(src, kdata, false);

        const auto* src_data = aligned.data();
        for (size_t i = 0; i < total; i++) {
            dst[i] = src_data[i];
        }
        m_discard = aligned.discard();

    } else {
        // ========== 数值字段：直接加载数值 ==========
        const auto& daily_data = loadDailyInfoFromH5(h5_path, market_code, field_name);
        if (daily_data.empty()) {
            HKU_TRACE("No daily info data found for {}/{}", field_name, market_code);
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

        const auto* src_data = aligned.data();
        for (size_t i = 0; i < total; i++) {
            dst[i] = src_data[i];
        }
        m_discard = aligned.discard();
    }
#else
    HKU_ERROR("HDF5 support not enabled, please recompile with --hdf5=y");
    m_discard = total;
#endif
}

// ==================== 字符串反查接口 ====================

std::string HKU_API DAILY_INFO_STR(price_t hash_val) {
    std::shared_lock<std::shared_mutex> lock(g_hash_str_mutex);
    auto it = g_hash_str_map.find(hash_val);
    if (it != g_hash_str_map.end()) {
        return it->second;
    }
    return {};
}

// ==================== 工厂函数 ====================

Indicator HKU_API DAILY_INFO(const string& field_name) {
    auto p = make_shared<IDailyInfo>();
    p->setParam<string>("field_name", field_name);
    return Indicator(p);
}

Indicator HKU_API DAILY_INFO(const string& field_name, const string& h5_path) {
    auto p = make_shared<IDailyInfo>();
    p->setParam<string>("field_name", field_name);
    p->setParam<string>("h5_path", h5_path);
    return Indicator(p);
}

Indicator HKU_API DAILY_INFO(const KData& k, const string& field_name) {
    auto p = make_shared<IDailyInfo>();
    p->setParam<string>("field_name", field_name);
    p->setContext(k);
    return Indicator(p);
}

Indicator HKU_API DAILY_INFO(const KData& k, const string& field_name, const string& h5_path) {
    auto p = make_shared<IDailyInfo>();
    p->setParam<string>("field_name", field_name);
    p->setParam<string>("h5_path", h5_path);
    p->setContext(k);
    return Indicator(p);
}

}  // namespace hku
