/*
 *  Copyright (c) 2025 hikyuu.org
 *
 *  Created on: 2025-02-17
 *      Author: fasiondog
 */

#include "../test_config.h"
#include <fstream>
#include <cmath>
#include <hikyuu/StockManager.h>
#include <hikyuu/indicator/crt/EXP_WGT_RET.h>
#include <hikyuu/indicator/crt/KDATA.h>
#include <hikyuu/indicator/crt/HSL.h>

using namespace hku;

/**
 * @defgroup test_indicator_EXP_WGT_RET test_indicator_EXP_WGT_RET
 * @ingroup test_hikyuu_indicator_suite
 * @{
 */

/** @par 检测点 - 空 KData */
TEST_CASE("test_EXP_WGT_RET_empty") {
    KData k;

    /** @arg k 为空，直接传入 KData */
    auto result = EXP_WGT_RET(k, 60);
    CHECK_EQ(result.size(), 0);
    CHECK_EQ(result.discard(), 0);
    CHECK_EQ(result.name(), "EXP_WGT_RET");

    /** @arg k 为空，通过 operator() 传入 */
    auto ind = EXP_WGT_RET(60);
    result = ind(k);
    CHECK_EQ(result.size(), 0);
    CHECK_EQ(result.discard(), 0);
    CHECK_EQ(result.name(), "EXP_WGT_RET");
}

/** @par 检测点 - 参数校验 */
TEST_CASE("test_EXP_WGT_RET_param") {
    /** @arg n < 2 应抛出异常 */
    CHECK_THROWS(EXP_WGT_RET(1));
    CHECK_THROWS(EXP_WGT_RET(0));
    CHECK_THROWS(EXP_WGT_RET(-1));

    /** @arg n = 2 不应抛出异常 */
    CHECK_NOTHROW(EXP_WGT_RET(2));
}

/** @par 检测点 - 正常计算 */
TEST_CASE("test_EXP_WGT_RET") {
    /** @arg 使用 sz000001 数据，n=10 */
    auto k = getKData("sz000001", KQueryByIndex(-50));
    REQUIRE(k.size() > 0);

    auto result = EXP_WGT_RET(k, 10);
    CHECK_EQ(result.name(), "EXP_WGT_RET");
    CHECK_EQ(result.size(), k.size());

    // discard 至少为 n，且不小于 HSL 的 discard
    CHECK_GE(result.discard(), 10);

    // discard 范围内应为 NaN
    for (size_t i = 0; i < result.discard(); ++i) {
        CHECK_UNARY(std::isnan(result[i]));
    }

    // discard 后的值不应为 NaN（正常数据下）
    bool has_valid = false;
    for (size_t i = result.discard(); i < result.size(); ++i) {
        CHECK_UNARY(!std::isnan(result[i]));
        has_valid = true;
    }
    CHECK_UNARY(has_valid);

    /** @arg 使用 sh000001 数据，n=60（默认值） */
    auto k2 = getKData("sh000001", KQueryByIndex(-100));
    REQUIRE(k2.size() > 0);

    auto result2 = EXP_WGT_RET(k2, 60);
    CHECK_EQ(result2.name(), "EXP_WGT_RET");
    CHECK_EQ(result2.size(), k2.size());
    CHECK_GE(result2.discard(), 60);
}

/** @par 检测点 - 手动验证计算正确性 */
TEST_CASE("test_EXP_WGT_RET_manual_verify") {
    /** @arg 使用 sz000001 最近20条数据，n=5，手动计算并逐一比对 */
    auto k = getKData("sz000001", KQueryByIndex(-20));
    size_t total = k.size();
    REQUIRE(total == 20);

    int n = 5;
    auto result = EXP_WGT_RET(k, n);
    CHECK_EQ(result.size(), total);

    // 获取换手率
    auto hsl = HSL(k);
    size_t expected_discard = std::max((size_t)n, (size_t)hsl.discard());

    CHECK_EQ(result.discard(), expected_discard);

    // 手动计算日收益率
    std::vector<double> day_return(total, 0.0);
    for (size_t i = 1; i < total; i++) {
        double prev_close = k[i - 1].closePrice;
        if (prev_close > 1e-10) {
            day_return[i] = (k[i].closePrice - prev_close) / prev_close;
        }
    }

    // 手动计算换手率权重（NaN 视为 0）
    std::vector<double> hsl_weights(total, 0.0);
    for (size_t i = 0; i < total; i++) {
        hsl_weights[i] = std::isnan(hsl[i]) ? 0.0 : hsl[i];
    }

    // 衰减系数
    double tau = static_cast<double>(n) / 4.0;

    // 预计算指数衰减权重
    std::vector<double> exp_weights(n);
    for (int j = 0; j < n; j++) {
        exp_weights[j] = std::exp(-(n - 1 - j) / tau);
    }

    // 逐一验证 discard 之后的每个值
    for (size_t i = expected_discard; i < total; i++) {
        size_t start = i - n + 1;
        double w_sum = 0.0;
        double weighted_ret = 0.0;
        for (int j = 0; j < n; j++) {
            double w = hsl_weights[start + j] * exp_weights[j];
            w_sum += w;
            weighted_ret += w * day_return[start + j];
        }
        double expected_val = (w_sum > 1e-15) ? weighted_ret / w_sum : 0.0;
        CHECK_EQ(result[i], doctest::Approx(expected_val).epsilon(0.00001));
    }

    /** @arg 使用 sz000001 最近50条数据，n=10，手动计算并逐一比对 */
    auto k2 = getKData("sz000001", KQueryByIndex(-50));
    size_t total2 = k2.size();
    REQUIRE(total2 == 50);

    int n2 = 10;
    auto result2 = EXP_WGT_RET(k2, n2);
    CHECK_EQ(result2.size(), total2);

    auto hsl2 = HSL(k2);
    size_t expected_discard2 = std::max((size_t)n2, (size_t)hsl2.discard());
    CHECK_EQ(result2.discard(), expected_discard2);

    // 手动计算日收益率
    std::vector<double> day_return2(total2, 0.0);
    for (size_t i = 1; i < total2; i++) {
        double prev_close = k2[i - 1].closePrice;
        if (prev_close > 1e-10) {
            day_return2[i] = (k2[i].closePrice - prev_close) / prev_close;
        }
    }

    std::vector<double> hsl_weights2(total2, 0.0);
    for (size_t i = 0; i < total2; i++) {
        hsl_weights2[i] = std::isnan(hsl2[i]) ? 0.0 : hsl2[i];
    }

    double tau2 = static_cast<double>(n2) / 4.0;
    std::vector<double> exp_weights2(n2);
    for (int j = 0; j < n2; j++) {
        exp_weights2[j] = std::exp(-(n2 - 1 - j) / tau2);
    }

    // 验证最后5个值（确保有足够的有效数据点）
    size_t verify_start = std::max(expected_discard2, total2 - 5);
    for (size_t i = verify_start; i < total2; i++) {
        size_t start = i - n2 + 1;
        double w_sum = 0.0;
        double weighted_ret = 0.0;
        for (int j = 0; j < n2; j++) {
            double w = hsl_weights2[start + j] * exp_weights2[j];
            w_sum += w;
            weighted_ret += w * day_return2[start + j];
        }
        double expected_val = (w_sum > 1e-15) ? weighted_ret / w_sum : 0.0;
        printf("expected_val: %f\n", expected_val);
        CHECK_EQ(result2[i], doctest::Approx(expected_val).epsilon(0.00001));
    }
}

/** @par 检测点 - 两种调用方式一致性 */
TEST_CASE("test_EXP_WGT_RET_two_ways") {
    auto k = getKData("sz000001", KQueryByIndex(-50));
    REQUIRE(k.size() > 0);

    /** @arg 直接传入 KData 与通过 operator() 传入结果应一致 */
    auto result1 = EXP_WGT_RET(k, 10);
    auto ind = EXP_WGT_RET(10);
    auto result2 = ind(k);
    printf("result1.size(): %zu, result2.size(): %zu\n", result1.size(), result2.size());
    CHECK_EQ(result1.size(), result2.size());
    CHECK_EQ(result1.discard(), result2.discard());
    for (size_t i = result1.discard(); i < result1.size(); ++i) {
        CHECK_EQ(result1[i], doctest::Approx(result2[i]).epsilon(0.00001));
    }
}

/** @par 检测点 - 数据量不足时（total < n） */
TEST_CASE("test_EXP_WGT_RET_insufficient_data") {
    /** @arg 数据量小于 n */
    auto k = getKData("sz000001", KQueryByIndex(-5));
    REQUIRE(k.size() > 0);
    REQUIRE(k.size() < 60);

    auto result = EXP_WGT_RET(k, 60);
    CHECK_EQ(result.name(), "EXP_WGT_RET");
    CHECK_EQ(result.size(), k.size());

    // 所有值应为 NaN（discard >= total）
    for (size_t i = 0; i < result.size(); ++i) {
        CHECK_UNARY(std::isnan(result[i]));
    }
}

/** @par 检测点 - 不同 n 值计算结果应不同 */
TEST_CASE("test_EXP_WGT_RET_different_n") {
    auto k = getKData("sz000001", KQueryByIndex(-100));
    REQUIRE(k.size() > 0);

    auto result1 = EXP_WGT_RET(k, 10);
    auto result2 = EXP_WGT_RET(k, 20);

    CHECK_EQ(result1.size(), result2.size());

    // 在两者都有效的范围内，至少有一个值不同
    size_t start = std::max(result1.discard(), result2.discard());
    bool found_diff = false;
    for (size_t i = start; i < result1.size(); ++i) {
        if (std::fabs(result1[i] - result2[i]) > 1e-10) {
            found_diff = true;
            break;
        }
    }
    CHECK_UNARY(found_diff);
}

//-----------------------------------------------------------------------------
// benchmark
//-----------------------------------------------------------------------------
#if ENABLE_BENCHMARK_TEST
TEST_CASE("test_EXP_WGT_RET_benchmark") {
    Stock stock = getStock("sz000001");
    KData kdata = stock.getKData(KQuery(0));
    int cycle = 100;  // 测试循环次数

    {
        BENCHMARK_TIME_MSG(test_EXP_WGT_RET_benchmark, cycle,
                           fmt::format("data len: {}", kdata.size()));
        SPEND_TIME_CONTROL(false);
        for (int i = 0; i < cycle; i++) {
            Indicator ind = EXP_WGT_RET(60);
            Indicator result = ind(kdata);
        }
    }
}
#endif

//-----------------------------------------------------------------------------
// test export
//-----------------------------------------------------------------------------
#if HKU_SUPPORT_SERIALIZATION

/** @par 检测点 - 序列化 */
TEST_CASE("test_EXP_WGT_RET_export") {
    StockManager& sm = StockManager::instance();
    string filename(sm.tmpdir());
    filename += "/EXP_WGT_RET.xml";

    Stock stock = sm.getStock("sz000001");
    KData kdata = stock.getKData(KQuery(-50));
    Indicator x1 = EXP_WGT_RET(kdata, 10);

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

    CHECK_EQ(x1.name(), x2.name());
    CHECK_EQ(x1.size(), x2.size());
    CHECK_EQ(x1.discard(), x2.discard());
    CHECK_EQ(x1.getResultNumber(), x2.getResultNumber());
    for (size_t i = x1.discard(); i < x1.size(); ++i) {
        CHECK_EQ(x1[i], doctest::Approx(x2[i]).epsilon(0.00001));
    }
}
#endif /* #if HKU_SUPPORT_SERIALIZATION */

/** @} */
