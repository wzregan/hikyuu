/*
 * test_MONEY_FLOW.cpp
 *
 *  Copyright (c) 2024 hikyuu.org
 *
 *  Created on: 2024-02-20
 *      Author: fasiondog
 */

#include "../test_config.h"
#include <fstream>
#include <hikyuu/StockManager.h>
#include <hikyuu/indicator/crt/MONEY_FLOW.h>
#include <hikyuu/indicator/crt/KDATA.h>

using namespace hku;

/**
 * @defgroup test_indicator_MONEY_FLOW test_indicator_MONEY_FLOW
 * @ingroup test_hikyuu_indicator_suite
 * @{
 */

/** @par 检测点: MONEY_FLOW 基本功能测试 */
TEST_CASE("test_MONEY_FLOW_basic") {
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

    // 测试 net_mf_amount（净流入额）
    Indicator result = MONEY_FLOW(kdata, "net_mf_amount");
    CHECK_EQ(result.size(), kdata.size());

    // 验证指标名
    CHECK_EQ(result.name(), "MONEYFLOW");

    // 打印前几个值用于验证
    HKU_INFO("MONEY_FLOW(net_mf_amount) for sz000001:");
    for (size_t i = 0; i < std::min(result.size(), (size_t)5); ++i) {
        if (!std::isnan(result[i])) {
            HKU_INFO("  [{}] {} -> {:.4f}", i, kdata[i].datetime, result[i]);
        } else {
            HKU_INFO("  [{}] {} -> NaN", i, kdata[i].datetime);
        }
    }
}

/** @par 检测点: MONEY_FLOW 不同字段测试 */
TEST_CASE("test_MONEY_FLOW_fields") {
    StockManager& sm = StockManager::instance();
    Stock stock = sm.getStock("sz000001");
    CHECK_UNARY(!stock.isNull());

    KQuery query = KQueryByDate(Datetime(2024, 1, 2), Datetime(2024, 1, 10));
    KData kdata = stock.getKData(query);

    if (kdata.size() == 0) {
        WARN_MESSAGE(true, "No KData available, skipping test");
        return;
    }

    // 测试多个字段都能正常返回
    std::vector<std::string> fields = {
        "buy_sm_vol", "buy_sm_amount",
        "sell_sm_vol", "sell_sm_amount",
        "buy_md_vol", "buy_md_amount",
        "sell_md_vol", "sell_md_amount",
        "buy_lg_vol", "buy_lg_amount",
        "sell_lg_vol", "sell_lg_amount",
        "buy_elg_vol", "buy_elg_amount",
        "sell_elg_vol", "sell_elg_amount",
        "net_mf_vol", "net_mf_amount"
    };

    for (const auto& field : fields) {
        Indicator result = MONEY_FLOW(kdata, field);
        CHECK_EQ(result.size(), kdata.size());
        HKU_INFO("MONEY_FLOW({}) size={}, discard={}", field, result.size(), result.discard());
    }
}

/** @par 检测点: MONEY_FLOW 延迟绑定测试 */
TEST_CASE("test_MONEY_FLOW_lazy_binding") {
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
    Indicator ind = MONEY_FLOW("net_mf_amount");
    Indicator result = ind(kdata);

    // 直接绑定方式
    Indicator direct = MONEY_FLOW(kdata, "net_mf_amount");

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

/** @par 检测点: MONEY_FLOW 空数据测试 */
TEST_CASE("test_MONEY_FLOW_empty") {
    // 无效股票
    KData kdata;
    Indicator result = MONEY_FLOW(kdata, "net_mf_amount");
    CHECK_EQ(result.size(), 0);
}

/** @par 检测点: MONEY_FLOW 无效字段测试 */
TEST_CASE("test_MONEY_FLOW_invalid_field") {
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
    Indicator result = MONEY_FLOW(kdata, "nonexistent_field");
    CHECK_EQ(result.size(), kdata.size());
    // discard 应该等于 total（所有值为 NaN）
    CHECK_EQ(result.discard(), kdata.size());
}

/** @par 检测点: MONEY_FLOW 自定义 h5_path 测试 */
TEST_CASE("test_MONEY_FLOW_custom_h5_path") {
    StockManager& sm = StockManager::instance();
    Stock stock = sm.getStock("sz000001");
    CHECK_UNARY(!stock.isNull());

    KQuery query = KQueryByDate(Datetime(2024, 1, 2), Datetime(2024, 1, 10));
    KData kdata = stock.getKData(query);

    if (kdata.size() == 0) {
        WARN_MESSAGE(true, "No KData available, skipping test");
        return;
    }

    // 使用不存在的 h5 路径
    Indicator result = MONEY_FLOW(kdata, "net_mf_amount", "/nonexistent/path.h5");
    CHECK_EQ(result.size(), kdata.size());
    // 应该全部为 NaN
    CHECK_EQ(result.discard(), kdata.size());
}

/** @par 检测点: MONEY_FLOW 数据对齐一致性测试 */
TEST_CASE("test_MONEY_FLOW_date_alignment") {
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

    Indicator result = MONEY_FLOW(kdata, "net_mf_amount");
    CHECK_EQ(result.size(), kdata.size());

    // 资金流向是日级数据，与日K线一一对应
    // 验证 discard < total（至少应有部分数据）
    if (result.discard() < result.size()) {
        HKU_INFO("MONEY_FLOW date alignment: total={}, discard={}, valid={}",
                 result.size(), result.discard(), result.size() - result.discard());

        // 验证有效数据不是 NaN
        for (size_t i = result.discard(); i < result.size(); ++i) {
            CHECK_UNARY(!std::isnan(result[i]));
        }
    }
}

#if HKU_SUPPORT_SERIALIZATION

/** @par 检测点: MONEY_FLOW 序列化测试 */
TEST_CASE("test_MONEY_FLOW_export") {
    StockManager& sm = StockManager::instance();
    string filename(sm.tmpdir());
    filename += "/MONEY_FLOW.xml";

    Stock stock = sm.getStock("sz000001");
    KData kdata = stock.getKData(KQuery(-20));
    Indicator x1 = MONEY_FLOW(kdata, "net_mf_amount");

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
