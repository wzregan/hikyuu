/*
 * test_DAILY_INFO.cpp
 *
 *  Copyright (c) 2024 hikyuu.org
 *
 *  Created on: 2024-02-20
 *      Author: fasiondog
 */

#include "../test_config.h"
#include <fstream>
#include <hikyuu/StockManager.h>
#include <hikyuu/indicator/crt/DAILY_INFO.h>
#include <hikyuu/indicator/crt/KDATA.h>

using namespace hku;

/**
 * @defgroup test_indicator_DAILY_INFO test_indicator_DAILY_INFO
 * @ingroup test_hikyuu_indicator_suite
 * @{
 */

/** @par 检测点: DAILY_INFO 数值字段基本功能测试 */
TEST_CASE("test_DAILY_INFO_basic") {
    StockManager& sm = StockManager::instance();

    // 获取平安银行 (sz000001) 的日K线
    Stock stock = sm.getStock("sz000001");
    CHECK_UNARY(!stock.isNull());

    KQuery query = KQueryByDate(Datetime(2024, 1, 2), Datetime(2024, 1, 31));
    KData kdata = stock.getKData(query);

    // 如果没有数据就跳过
    if (kdata.size() == 0) {
        WARN_MESSAGE(true, "No KData available for sz000001, skipping test");
        return;
    }

    // 测试 pe（市盈率）
    Indicator result = DAILY_INFO(kdata, "pe");
    CHECK_EQ(result.size(), kdata.size());

    // 验证指标名
    CHECK_EQ(result.name(), "DAILY_INFO");

    // 打印前几个值用于验证
    HKU_INFO("DAILY_INFO(pe) for sz000001:");
    for (size_t i = 0; i < std::min(result.size(), (size_t)5); ++i) {
        if (!std::isnan(result[i])) {
            HKU_INFO("  [{}] {} -> {:.4f}", i, kdata[i].datetime, result[i]);
        } else {
            HKU_INFO("  [{}] {} -> NaN", i, kdata[i].datetime);
        }
    }

    // 测试 total_share（总股本）
    Indicator result2 = DAILY_INFO(kdata, "total_share");
    CHECK_EQ(result2.size(), kdata.size());

    HKU_INFO("DAILY_INFO(total_share) for sz000001:");
    for (size_t i = 0; i < std::min(result2.size(), (size_t)5); ++i) {
        if (!std::isnan(result2[i])) {
            HKU_INFO("  [{}] {} -> {:.4f}", i, kdata[i].datetime, result2[i]);
        } else {
            HKU_INFO("  [{}] {} -> NaN", i, kdata[i].datetime);
        }
    }
}

/** @par 检测点: DAILY_INFO 多数值字段测试 */
TEST_CASE("test_DAILY_INFO_numeric_fields") {
    StockManager& sm = StockManager::instance();
    Stock stock = sm.getStock("sz000001");
    CHECK_UNARY(!stock.isNull());

    KQuery query = KQueryByDate(Datetime(2024, 1, 2), Datetime(2024, 1, 10));
    KData kdata = stock.getKData(query);

    if (kdata.size() == 0) {
        WARN_MESSAGE(true, "No KData available, skipping test");
        return;
    }

    // 测试所有数值型字段都能正常返回
    std::vector<std::string> fields = {
        "pe", "float_share", "total_share", "total_assets", "liquid_assets",
        "fixed_assets", "reserved", "reserved_pershare", "eps", "bvps",
        "pb", "undp", "per_undp", "rev_yoy", "profit_yoy",
        "gpr", "npr", "holder_num"
    };

    for (const auto& field : fields) {
        Indicator result = DAILY_INFO(kdata, field);
        CHECK_EQ(result.size(), kdata.size());
        HKU_INFO("DAILY_INFO({}) size={}, discard={}", field, result.size(), result.discard());
    }
}

/** @par 检测点: DAILY_INFO 字符串字段测试（hash 映射） */
TEST_CASE("test_DAILY_INFO_string_fields") {
    StockManager& sm = StockManager::instance();
    Stock stock = sm.getStock("sz000001");
    CHECK_UNARY(!stock.isNull());

    KQuery query = KQueryByDate(Datetime(2024, 1, 2), Datetime(2024, 1, 10));
    KData kdata = stock.getKData(query);

    if (kdata.size() == 0) {
        WARN_MESSAGE(true, "No KData available, skipping test");
        return;
    }

    // 测试字符串字段: area, industry, name, list_date
    std::vector<std::string> str_fields = {"area", "industry", "name", "list_date"};

    for (const auto& field : str_fields) {
        Indicator result = DAILY_INFO(kdata, field);
        CHECK_EQ(result.size(), kdata.size());
        HKU_INFO("DAILY_INFO({}) size={}, discard={}", field, result.size(), result.discard());

        // 如果有有效数据，尝试反查字符串
        for (size_t i = result.discard(); i < std::min(result.size(), result.discard() + (size_t)3); ++i) {
            if (!std::isnan(result[i])) {
                std::string str_val = DAILY_INFO_STR(result[i]);
                HKU_INFO("  [{}] {} -> hash={}, str='{}'", i, kdata[i].datetime, result[i], str_val);
                // 字符串反查不应为空（如果有数据的话）
                CHECK_UNARY(!str_val.empty());
            }
        }
    }
}

/** @par 检测点: DAILY_INFO 延迟绑定测试 */
TEST_CASE("test_DAILY_INFO_lazy_binding") {
    StockManager& sm = StockManager::instance();
    Stock stock = sm.getStock("sz000001");
    CHECK_UNARY(!stock.isNull());

    KQuery query = KQueryByDate(Datetime(2024, 1, 2), Datetime(2024, 1, 31));
    KData kdata = stock.getKData(query);

    if (kdata.size() == 0) {
        WARN_MESSAGE(true, "No KData available, skipping test");
        return;
    }

    // 延迟绑定方式：先创建指标，再通过 setContext 绑定 KData
    Indicator ind = DAILY_INFO("pe");
    Indicator result = ind(kdata);

    // 直接绑定方式
    Indicator direct = DAILY_INFO(kdata, "pe");

    // 两种方式结果应该一致
    CHECK_EQ(result.size(), direct.size());
    CHECK_EQ(result.discard(), direct.discard());

    for (size_t i = result.discard(); i < result.size(); ++i) {
        if (std::isnan(direct[i])) {
            CHECK_UNARY(std::isnan(result[i]));
        } else {
            CHECK_EQ(result[i], doctest::Approx(direct[i]).epsilon(0.00001));
        }
    }
}

/** @par 检测点: DAILY_INFO 延迟绑定（带 db_path）测试 */
TEST_CASE("test_DAILY_INFO_lazy_binding_with_db_path") {
    StockManager& sm = StockManager::instance();
    Stock stock = sm.getStock("sz000001");
    CHECK_UNARY(!stock.isNull());

    KQuery query = KQueryByDate(Datetime(2024, 1, 2), Datetime(2024, 1, 31));
    KData kdata = stock.getKData(query);

    if (kdata.size() == 0) {
        WARN_MESSAGE(true, "No KData available, skipping test");
        return;
    }

    // 使用默认路径
    string default_db_path = sm.datadir() + "/daily_info.db";

    // 延迟绑定方式（带 db_path）
    Indicator ind = DAILY_INFO("total_share", default_db_path);
    Indicator result = ind(kdata);

    // 直接绑定方式（带 db_path）
    Indicator direct = DAILY_INFO(kdata, "total_share", default_db_path);

    CHECK_EQ(result.size(), direct.size());
    CHECK_EQ(result.discard(), direct.discard());

    for (size_t i = result.discard(); i < result.size(); ++i) {
        if (std::isnan(direct[i])) {
            CHECK_UNARY(std::isnan(result[i]));
        } else {
            CHECK_EQ(result[i], doctest::Approx(direct[i]).epsilon(0.00001));
        }
    }
}

/** @par 检测点: DAILY_INFO 空数据测试 */
TEST_CASE("test_DAILY_INFO_empty") {
    // 无效股票
    KData kdata;
    Indicator result = DAILY_INFO(kdata, "pe");
    CHECK_EQ(result.size(), 0);
}

/** @par 检测点: DAILY_INFO 无效字段测试 */
TEST_CASE("test_DAILY_INFO_invalid_field") {
    StockManager& sm = StockManager::instance();
    Stock stock = sm.getStock("sz000001");
    CHECK_UNARY(!stock.isNull());

    KQuery query = KQueryByDate(Datetime(2024, 1, 2), Datetime(2024, 1, 10));
    KData kdata = stock.getKData(query);

    if (kdata.size() == 0) {
        WARN_MESSAGE(true, "No KData available, skipping test");
        return;
    }

    // 无效字段名应返回全 NaN（discard == total）
    Indicator result = DAILY_INFO(kdata, "nonexistent_field");
    CHECK_EQ(result.size(), kdata.size());
    // discard 应该等于 total（所有值为 NaN）
    CHECK_EQ(result.discard(), kdata.size());
}

/** @par 检测点: DAILY_INFO 自定义 db_path 测试 */
TEST_CASE("test_DAILY_INFO_custom_db_path") {
    StockManager& sm = StockManager::instance();
    Stock stock = sm.getStock("sz000001");
    CHECK_UNARY(!stock.isNull());

    KQuery query = KQueryByDate(Datetime(2024, 1, 2), Datetime(2024, 1, 10));
    KData kdata = stock.getKData(query);

    if (kdata.size() == 0) {
        WARN_MESSAGE(true, "No KData available, skipping test");
        return;
    }

    // 使用不存在的 db 路径，应该抛出异常或全部为 NaN
    Indicator result = DAILY_INFO(kdata, "pe", "/nonexistent/path.db");
    CHECK_EQ(result.size(), kdata.size());
    // 应该全部为 NaN（SQLite 打开失败会被 catch 处理）
    CHECK_EQ(result.discard(), kdata.size());
}

/** @par 检测点: DAILY_INFO 数据对齐一致性测试 */
TEST_CASE("test_DAILY_INFO_date_alignment") {
    StockManager& sm = StockManager::instance();
    Stock stock = sm.getStock("sz000001");
    CHECK_UNARY(!stock.isNull());

    // 获取较长时间范围的数据
    KQuery query = KQueryByDate(Datetime(2024, 1, 2), Datetime(2024, 6, 30));
    KData kdata = stock.getKData(query);

    if (kdata.size() == 0) {
        WARN_MESSAGE(true, "No KData available, skipping test");
        return;
    }

    Indicator result = DAILY_INFO(kdata, "pe");
    CHECK_EQ(result.size(), kdata.size());

    // 每日基本信息与日K线一一对应
    // 验证 discard < total（至少应有部分数据）
    if (result.discard() < result.size()) {
        HKU_INFO("DAILY_INFO date alignment: total={}, discard={}, valid={}",
                 result.size(), result.discard(), result.size() - result.discard());

        // 验证有效数据不是 NaN
        for (size_t i = result.discard(); i < result.size(); ++i) {
            CHECK_UNARY(!std::isnan(result[i]));
        }
    }
}

/** @par 检测点: DAILY_INFO 多股票测试 */
TEST_CASE("test_DAILY_INFO_multiple_stocks") {
    StockManager& sm = StockManager::instance();

    std::vector<std::string> stock_codes = {"sz000001", "sh600000", "sz000002"};

    for (const auto& code : stock_codes) {
        Stock stock = sm.getStock(code);
        if (stock.isNull()) {
            HKU_WARN("Stock {} not valid, skipping", code);
            continue;
        }

        KQuery query = KQueryByDate(Datetime(2024, 1, 2), Datetime(2024, 1, 31));
        KData kdata = stock.getKData(query);

        if (kdata.size() == 0) {
            HKU_WARN("No KData available for {}, skipping", code);
            continue;
        }

        Indicator result = DAILY_INFO(kdata, "pe");
        CHECK_EQ(result.size(), kdata.size());
        HKU_INFO("DAILY_INFO(pe) for {}: size={}, discard={}", code, result.size(), result.discard());
    }
}

/** @par 检测点: DAILY_INFO_STR 反查测试 */
TEST_CASE("test_DAILY_INFO_STR_lookup") {
    StockManager& sm = StockManager::instance();
    Stock stock = sm.getStock("sz000001");
    CHECK_UNARY(!stock.isNull());

    KQuery query = KQueryByDate(Datetime(2024, 1, 2), Datetime(2024, 1, 10));
    KData kdata = stock.getKData(query);

    if (kdata.size() == 0) {
        WARN_MESSAGE(true, "No KData available, skipping test");
        return;
    }

    // 先获取 industry 字段（字符串类型，返回 hash 值）
    Indicator result = DAILY_INFO(kdata, "industry");
    if (result.discard() < result.size()) {
        price_t hash_val = result[result.discard()];
        if (!std::isnan(hash_val)) {
            // 用 DAILY_INFO_STR 反查
            std::string str_val = DAILY_INFO_STR(hash_val);
            CHECK_UNARY(!str_val.empty());
            HKU_INFO("DAILY_INFO_STR({}) -> '{}'", hash_val, str_val);

            // 同一字段同一股票，相同日期的 hash 反查结果应一致
            for (size_t i = result.discard(); i < result.size(); ++i) {
                if (!std::isnan(result[i])) {
                    std::string s = DAILY_INFO_STR(result[i]);
                    CHECK_UNARY(!s.empty());
                }
            }
        }
    }

    // 不存在的 hash 值应返回空字符串
    std::string not_found = DAILY_INFO_STR(-99999.0);
    CHECK_EQ(not_found, "");
}

#if HKU_SUPPORT_SERIALIZATION

/** @par 检测点: DAILY_INFO 序列化测试 */
TEST_CASE("test_DAILY_INFO_export") {
    StockManager& sm = StockManager::instance();
    string filename(sm.tmpdir());
    filename += "/DAILY_INFO.xml";

    Stock stock = sm.getStock("sz000001");
    KData kdata = stock.getKData(KQuery(-20));
    Indicator x1 = DAILY_INFO(kdata, "pe");

    {
        std::ofstream ofs(filename);
        boost::archive::xml_oarchive oa(ofs);
        oa << BOOST_SERIALIZATION_NVP(x1);
    }

    Indicator x2;
    {
        std::ifstream ifs(filename);
        boost::archive::xml_iarchive ia(ifs);
        ia >> BOOST_SERIALIZATION_NVP(x2);
    }

    CHECK_EQ(x1.size(), x2.size());
    CHECK_EQ(x1.discard(), x2.discard());
    CHECK_EQ(x1.getResultNumber(), x2.getResultNumber());
    for (size_t i = x1.discard(); i < x1.size(); ++i) {
        if (std::isnan(x1[i])) {
            CHECK_UNARY(std::isnan(x2[i]));
        } else {
            CHECK_EQ(x1[i], doctest::Approx(x2[i]).epsilon(0.00001));
        }
    }
}
#endif /* #if HKU_SUPPORT_SERIALIZATION */

/** @} */
