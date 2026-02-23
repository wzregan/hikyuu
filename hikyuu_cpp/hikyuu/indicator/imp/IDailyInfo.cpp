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
#include "hikyuu/utilities/db_connect/sqlite/SQLiteConnect.h"
#include "hikyuu/utilities/ConnectPool.h"

#include <unordered_map>
#include <shared_mutex>
#include <filesystem>

#if HKU_SUPPORT_SERIALIZATION
BOOST_CLASS_EXPORT(hku::IDailyInfo)
#endif

namespace hku {

// ==================== 字符串字段判断 ====================

static const std::unordered_set<std::string> g_str_fields = {
    "area", "industry", "name", "list_date"
};

static inline bool isStrField(const std::string& field_name) {
    return g_str_fields.count(field_name) > 0;
}

// ==================== hash -> string 全局查找表 ====================

static std::unordered_map<price_t, std::string> g_hash_str_map;
static std::shared_mutex g_hash_str_mutex;

// ==================== SQLite 连接池 ====================

typedef ConnectPool<SQLiteConnect> SQLiteConnPool;
typedef std::shared_ptr<SQLiteConnPool> SQLiteConnPoolPtr;

static std::unordered_map<std::string, SQLiteConnPoolPtr> g_sqlite_pool_map;
static std::mutex g_sqlite_pool_mutex;

static SQLiteConnPool::ConnectPtr getSQLiteConnect(const std::string& db_path) {
    SQLiteConnPoolPtr pool;
    {
        std::lock_guard<std::mutex> lock(g_sqlite_pool_mutex);
        auto it = g_sqlite_pool_map.find(db_path);
        if (it != g_sqlite_pool_map.end()) {
            pool = it->second;
        } else {
            Parameter param;
            param.set<std::string>("db", db_path);
            param.set<int>("flags", SQLITE_OPEN_READONLY | SQLITE_OPEN_NOMUTEX);
            pool = std::make_shared<SQLiteConnPool>(
                param, 0, std::thread::hardware_concurrency());
            g_sqlite_pool_map[db_path] = pool;
        }
    }
    return pool->getConnect();
}

// ==================== 字段级全量数据缓存 ====================
//
// 缓存结构：(db_path + "|" + field_name) -> { ts_code -> vector<pair<Datetime, price_t>> }
// 首次访问某个字段时，一次性从数据库加载该字段的全量数据（所有股票），
// 后续 3000 只股票的查询全部从内存 map 命中，避免重复 SQL 查询。
//

// 每只股票对应的 (日期, 数值) 序列，已按日期升序排列
typedef std::vector<std::pair<Datetime, price_t>> StockFieldData;
// ts_code -> StockFieldData
typedef std::shared_ptr<std::unordered_map<std::string, StockFieldData>> FieldCachePtr;

static std::unordered_map<std::string, FieldCachePtr> g_field_cache_map;
static std::shared_mutex g_field_cache_mutex;

// 生成缓存 key
static inline std::string makeFieldCacheKey(const std::string& db_path,
                                            const std::string& field_name) {
    return db_path + "|" + field_name;
}

// 加载某个数值型字段的全量数据
static FieldCachePtr loadNumericFieldCache(const std::string& db_path,
                                           const std::string& field_name) {
    auto cache = std::make_shared<std::unordered_map<std::string, StockFieldData>>();
    auto conn = getSQLiteConnect(db_path);

    std::string sql = fmt::format(
        "SELECT ts_code, trade_date, {} FROM bak_basic ORDER BY ts_code, trade_date",
        field_name);

    SQLStatementPtr st = conn->getStatement(sql);
    st->exec();

    while (st->moveNext()) {
        std::string ts_code;
        std::string trade_date_str;
        double val = 0.0;
        st->getColumn(0, ts_code);
        st->getColumn(1, trade_date_str);
        st->getColumn(2, val);

        (*cache)[ts_code].emplace_back(Datetime(trade_date_str), static_cast<price_t>(val));
    }

    return cache;
}

// 加载某个字符串型字段的全量数据（存储 hash 值，同时维护 hash->string 查找表）
static FieldCachePtr loadStringFieldCache(const std::string& db_path,
                                          const std::string& field_name) {
    auto cache = std::make_shared<std::unordered_map<std::string, StockFieldData>>();
    auto conn = getSQLiteConnect(db_path);

    std::string sql = fmt::format(
        "SELECT ts_code, trade_date, {} FROM bak_basic ORDER BY ts_code, trade_date",
        field_name);

    SQLStatementPtr st = conn->getStatement(sql);
    st->exec();

    // 临时收集 hash -> string 映射，最后批量写入，减少锁竞争
    std::unordered_map<price_t, std::string> local_hash_map;

    while (st->moveNext()) {
        std::string ts_code;
        std::string trade_date_str;
        std::string str_val;
        st->getColumn(0, ts_code);
        st->getColumn(1, trade_date_str);
        st->getColumn(2, str_val);

        price_t hash_val = static_cast<price_t>(std::hash<std::string>{}(str_val));
        (*cache)[ts_code].emplace_back(Datetime(trade_date_str), hash_val);

        // 收集到本地 map，避免在循环中反复加锁
        if (local_hash_map.find(hash_val) == local_hash_map.end()) {
            local_hash_map[hash_val] = std::move(str_val);
        }
    }

    // 批量写入全局 hash -> string 查找表
    {
        std::unique_lock<std::shared_mutex> wlock(g_hash_str_mutex);
        for (auto& [h, s] : local_hash_map) {
            if (g_hash_str_map.find(h) == g_hash_str_map.end()) {
                g_hash_str_map[h] = std::move(s);
            }
        }
    }

    return cache;
}

// 获取字段缓存（如果不存在则加载）
static FieldCachePtr getFieldCache(const std::string& db_path, const std::string& field_name) {
    std::string cache_key = makeFieldCacheKey(db_path, field_name);

    // 快速路径：读锁检查缓存是否已存在
    {
        std::shared_lock<std::shared_mutex> rlock(g_field_cache_mutex);
        auto it = g_field_cache_map.find(cache_key);
        if (it != g_field_cache_map.end()) {
            return it->second;
        }
    }

    // 慢路径：加载数据并写入缓存
    HKU_INFO("Loading field cache from DB: db_path={}, field={}", db_path, field_name);
    FieldCachePtr cache;
    if (isStrField(field_name)) {
        cache = loadStringFieldCache(db_path, field_name);
    } else {
        cache = loadNumericFieldCache(db_path, field_name);
    }
    HKU_INFO("Field cache loaded: {} stocks", cache->size());

    {
        std::unique_lock<std::shared_mutex> wlock(g_field_cache_mutex);
        // double-check：避免其他线程已经加载
        auto it = g_field_cache_map.find(cache_key);
        if (it != g_field_cache_map.end()) {
            return it->second;
        }
        g_field_cache_map[cache_key] = cache;
    }

    return cache;
}

// ==================== IDailyInfo 实现 ====================

IDailyInfo::IDailyInfo() : IndicatorImp("DAILY_INFO", 1) {
    m_need_context = true;
    setParam<string>("field_name", "");
    setParam<string>("db_path", "");
}

void IDailyInfo::_calculate(const Indicator& data) {
    HKU_WARN_IF(!isLeaf() && !data.empty(),
                "The input is ignored because {} depends on the context!", m_name);

    const KData& kdata = getContext();
    size_t total = kdata.size();
    HKU_IF_RETURN(total == 0, void());

    _readyBuffer(total, 1);

    string field_name = getParam<string>("field_name");
    string db_path = getParam<string>("db_path");

    HKU_CHECK(!field_name.empty(), "field_name cannot be empty!");

    if (db_path.empty()) {
        db_path = StockManager::instance().datadir() + "/daily_info.db";
    }

    HKU_CHECK(std::filesystem::exists(db_path), "daily_info.db not found: {}", db_path);

    const Stock& stock = kdata.getStock();
    const string& market_code = stock.market_code();

    auto* dst = this->data();

    try {
        // 获取字段级缓存（首次访问会一次性加载全表该字段数据）
        FieldCachePtr field_cache = getFieldCache(db_path, field_name);

        auto it = field_cache->find(market_code);
        if (it == field_cache->end() || it->second.empty()) {
            HKU_TRACE("No daily info data found for {}/{}", field_name, market_code);
            m_discard = total;
            return;
        }

        const StockFieldData& stock_data = it->second;

        // 从缓存中提取 dates 和 values
        DatetimeList dates;
        PriceList values;
        dates.reserve(stock_data.size());
        values.reserve(stock_data.size());
        for (const auto& [dt, val] : stock_data) {
            dates.push_back(dt);
            values.push_back(val);
        }

        // 使用 PRICELIST + ALIGN 进行日期对齐（fill_null=false 表示用前值填充缺失日期）
        Indicator src = PRICELIST(values, dates);
        Indicator aligned = ALIGN(src, kdata, false);

        const auto* src_data = aligned.data();
        for (size_t i = 0; i < total; i++) {
            dst[i] = src_data[i];
        }
        m_discard = aligned.discard();

    } catch (const std::exception& e) {
        HKU_ERROR("Failed to load daily info from SQLite: {}", e.what());
        m_discard = total;
    }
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

// ==================== 缓存清理 ====================

void clearDailyInfoSQLiteCache() {
    {
        std::unique_lock<std::shared_mutex> lock(g_hash_str_mutex);
        g_hash_str_map.clear();
    }
    {
        std::unique_lock<std::shared_mutex> lock(g_field_cache_mutex);
        g_field_cache_map.clear();
    }
    {
        std::lock_guard<std::mutex> lock(g_sqlite_pool_mutex);
        for (auto& [path, pool] : g_sqlite_pool_map) {
            pool->releaseIdleConnect();
        }
        g_sqlite_pool_map.clear();
    }
}

// ==================== 工厂函数 ====================

Indicator HKU_API DAILY_INFO(const string& field_name) {
    auto p = make_shared<IDailyInfo>();
    p->setParam<string>("field_name", field_name);
    return Indicator(p);
}

Indicator HKU_API DAILY_INFO(const string& field_name, const string& db_path) {
    auto p = make_shared<IDailyInfo>();
    p->setParam<string>("field_name", field_name);
    p->setParam<string>("db_path", db_path);
    return Indicator(p);
}

Indicator HKU_API DAILY_INFO(const KData& k, const string& field_name) {
    auto p = make_shared<IDailyInfo>();
    p->setParam<string>("field_name", field_name);
    p->setContext(k);
    return Indicator(p);
}

Indicator HKU_API DAILY_INFO(const KData& k, const string& field_name, const string& db_path) {
    auto p = make_shared<IDailyInfo>();
    p->setParam<string>("field_name", field_name);
    p->setParam<string>("db_path", db_path);
    p->setContext(k);
    return Indicator(p);
}

}  // namespace hku
