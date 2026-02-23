/*
 * test_MF_GetSrcScores.cpp
 *
 * 测试 MultiFactorBase::getSrcScores 接口：
 *   根据原始因子名称获取指定日期的单因子截面数据
 */

#include "../../test_config.h"
#include <fstream>
#include <hikyuu/StockManager.h>
#include <hikyuu/indicator/crt/MA.h>
#include <hikyuu/indicator/crt/AMA.h>
#include <hikyuu/indicator/crt/EMA.h>
#include <hikyuu/indicator/crt/ROCR.h>
#include <hikyuu/indicator/crt/KDATA.h>
#include <hikyuu/trade_sys/multifactor/crt/MF_EqualWeight.h>
#include <hikyuu/trade_sys/multifactor/crt/MF_ICWeight.h>

using namespace hku;

/**
 * @defgroup test_MF_GetSrcScores test_MF_GetSrcScores
 * @ingroup test_hikyuu_trade_sys_suite
 * @{
 */

/** @par 检测点：getSrcScores 基本功能 */
TEST_CASE("test_MF_GetSrcScores_basic") {
    StockManager& sm = StockManager::instance();

    // 准备测试数据：2只股票，1个原始因子，30根K线
    StockList stks{sm["sh600005"], sm["sh600004"]};
    Stock ref_stk = sm["sh000001"];
    KQuery query = KQuery(-30);
    KData ref_k = ref_stk.getKData(query);
    DatetimeList ref_dates = ref_k.getDatetimeList();

    IndicatorList src_inds{MA(CLOSE())};
    auto mf = MF_EqualWeight(src_inds, stks, query, ref_stk);

    // 获取因子名称（MA(CLOSE()) 的 name）
    string ind_name = MA(CLOSE()).name();  // "MA"

    /** @arg 查询存在的日期，应返回非空截面数据 */
    Datetime test_date = ref_dates[ref_dates.size() - 1];  // 最后一个日期
    auto cross = mf->getSrcScores(test_date, ind_name);
    CHECK_EQ(cross.size(), 2);

    /** @arg 截面数据应按降序排列（value 从大到小） */
    for (size_t i = 0; i + 1 < cross.size(); i++) {
        if (!std::isnan(cross[i].value) && !std::isnan(cross[i + 1].value)) {
            CHECK_GE(cross[i].value, cross[i + 1].value);
        }
    }

    /** @arg 截面数据中的股票应在输入的 stks 中 */
    for (const auto& sc : cross) {
        bool found = false;
        for (const auto& stk : stks) {
            if (sc.stock == stk) {
                found = true;
                break;
            }
        }
        CHECK_UNARY(found);
    }

    /** @arg 查询不存在的日期，应返回空列表 */
    auto empty_cross = mf->getSrcScores(Datetime(19900101), ind_name);
    CHECK_UNARY(empty_cross.empty());

    /** @arg 查询不存在的因子名称，应返回空列表 */
    auto empty_cross2 = mf->getSrcScores(test_date, "NOT_EXIST_FACTOR");
    CHECK_UNARY(empty_cross2.empty());
}

/** @par 检测点：getSrcScores 多因子场景 */
TEST_CASE("test_MF_GetSrcScores_multi_inds") {
    StockManager& sm = StockManager::instance();

    StockList stks{sm["sh600004"], sm["sh600005"], sm["sz000001"], sm["sz000002"]};
    Stock ref_stk = sm["sh000001"];
    KQuery query = KQuery(-50);
    KData ref_k = ref_stk.getKData(query);
    DatetimeList ref_dates = ref_k.getDatetimeList();

    int ndays = 3;
    // 3个原始因子
    IndicatorList src_inds{
        MA(ROCR(CLOSE(), ndays)),
        AMA(ROCR(CLOSE(), ndays)),
        EMA(ROCR(CLOSE(), ndays))
    };
    auto mf = MF_EqualWeight(src_inds, stks, query, ref_stk, ndays);

    string ma_name  = MA(ROCR(CLOSE(), ndays)).name();   // "MA"
    string ama_name = AMA(ROCR(CLOSE(), ndays)).name();  // "AMA"
    string ema_name = EMA(ROCR(CLOSE(), ndays)).name();  // "EMA"

    Datetime test_date = ref_dates[ref_dates.size() - 1];

    /** @arg 三个因子均可独立查询，且截面大小等于股票数量 */
    auto cross_ma  = mf->getSrcScores(test_date, ma_name);
    auto cross_ama = mf->getSrcScores(test_date, ama_name);
    auto cross_ema = mf->getSrcScores(test_date, ema_name);

    CHECK_EQ(cross_ma.size(),  stks.size());
    CHECK_EQ(cross_ama.size(), stks.size());
    CHECK_EQ(cross_ema.size(), stks.size());

    /** @arg 三个因子的截面数据各自独立，值不完全相同（MA/AMA/EMA 算法不同） */
    bool all_same_ma_ama = true;
    for (size_t i = 0; i < cross_ma.size(); i++) {
        if (cross_ma[i].stock == cross_ama[i].stock &&
            std::abs(cross_ma[i].value - cross_ama[i].value) > 1e-9) {
            all_same_ma_ama = false;
            break;
        }
    }
    // MA 和 AMA 算法不同，截面值不应完全相同
    CHECK_UNARY(!all_same_ma_ama);

    /** @arg 每个因子截面均按降序排列 */
    for (size_t i = 0; i + 1 < cross_ma.size(); i++) {
        if (!std::isnan(cross_ma[i].value) && !std::isnan(cross_ma[i + 1].value)) {
            CHECK_GE(cross_ma[i].value, cross_ma[i + 1].value);
        }
    }
    for (size_t i = 0; i + 1 < cross_ema.size(); i++) {
        if (!std::isnan(cross_ema[i].value) && !std::isnan(cross_ema[i + 1].value)) {
            CHECK_GE(cross_ema[i].value, cross_ema[i + 1].value);
        }
    }
}

/** @par 检测点：getSrcScores 与手动计算结果一致性验证 */
TEST_CASE("test_MF_GetSrcScores_value_consistency") {
    StockManager& sm = StockManager::instance();

    StockList stks{sm["sh600005"], sm["sh600004"]};
    Stock ref_stk = sm["sh000001"];
    KQuery query = KQuery(-30);
    KData ref_k = ref_stk.getKData(query);
    DatetimeList ref_dates = ref_k.getDatetimeList();

    IndicatorList src_inds{MA(CLOSE())};
    auto mf = MF_EqualWeight(src_inds, stks, query, ref_stk);

    string ind_name = MA(CLOSE()).name();

    // 取第一个有效日期（MA 有 discard，取最后一个日期确保有值）
    Datetime test_date = ref_dates[ref_dates.size() - 1];
    auto cross = mf->getSrcScores(test_date, ind_name);

    // 手动计算：对每只股票计算 MA(CLOSE()) 在 test_date 对应位置的值
    // 找到 test_date 在 ref_dates 中的索引
    size_t date_idx = ref_dates.size() - 1;

    for (const auto& sc : cross) {
        // 手动计算该股票在该日期的 MA(CLOSE()) 值
        auto k = sc.stock.getKData(query);
        auto ma_ind = MA(CLOSE(k));
        // 找到对应日期在 ref_dates 中的位置
        price_t expected_val = Null<price_t>();
        for (size_t i = 0; i < ref_dates.size(); i++) {
            if (ref_dates[i] == test_date) {
                expected_val = ma_ind[i];
                break;
            }
        }
        if (!std::isnan(expected_val) && !std::isnan(sc.value)) {
            CHECK_EQ(sc.value, doctest::Approx(expected_val).epsilon(1e-6));
        }
    }
}

/** @par 检测点：getSrcScores 遍历所有日期 */
TEST_CASE("test_MF_GetSrcScores_all_dates") {
    StockManager& sm = StockManager::instance();

    StockList stks{sm["sh600004"], sm["sh600005"], sm["sz000001"], sm["sz000002"]};
    Stock ref_stk = sm["sh000001"];
    KQuery query = KQuery(-30);
    KData ref_k = ref_stk.getKData(query);
    DatetimeList ref_dates = ref_k.getDatetimeList();

    IndicatorList src_inds{MA(CLOSE()), EMA(CLOSE())};
    auto mf = MF_EqualWeight(src_inds, stks, query, ref_stk);

    string ma_name  = MA(CLOSE()).name();
    string ema_name = EMA(CLOSE()).name();

    /** @arg 对每个日期查询，截面大小均等于股票数量 */
    for (const auto& dt : ref_dates) {
        auto cross_ma  = mf->getSrcScores(dt, ma_name);
        auto cross_ema = mf->getSrcScores(dt, ema_name);
        CHECK_EQ(cross_ma.size(),  stks.size());
        CHECK_EQ(cross_ema.size(), stks.size());
    }
}

/** @par 检测点：getSrcScores 与 getScores 的合成因子关系 */
TEST_CASE("test_MF_GetSrcScores_vs_getScores") {
    StockManager& sm = StockManager::instance();

    // 单因子时，getSrcScores 与 getScores 结果应一致
    StockList stks{sm["sh600005"], sm["sh600004"]};
    Stock ref_stk = sm["sh000001"];
    KQuery query = KQuery(-30);
    KData ref_k = ref_stk.getKData(query);
    DatetimeList ref_dates = ref_k.getDatetimeList();

    IndicatorList src_inds{MA(CLOSE())};
    auto mf = MF_EqualWeight(src_inds, stks, query, ref_stk);

    string ind_name = MA(CLOSE()).name();
    Datetime test_date = ref_dates[ref_dates.size() - 1];

    auto src_cross     = mf->getSrcScores(test_date, ind_name);
    auto merged_cross  = mf->getScores(test_date);

    /** @arg 单因子时，getSrcScores 与 getScores 的股票顺序和值应完全一致 */
    CHECK_EQ(src_cross.size(), merged_cross.size());
    for (size_t i = 0; i < src_cross.size(); i++) {
        CHECK_EQ(src_cross[i].stock, merged_cross[i].stock);
        if (!std::isnan(src_cross[i].value) && !std::isnan(merged_cross[i].value)) {
            CHECK_EQ(src_cross[i].value, doctest::Approx(merged_cross[i].value).epsilon(1e-6));
        }
    }
}

/** @par 检测点：getSrcScores 使用 MF_ICWeight */
TEST_CASE("test_MF_GetSrcScores_with_ICWeight") {
    StockManager& sm = StockManager::instance();

    StockList stks{sm["sh600004"], sm["sh600005"], sm["sz000001"], sm["sz000002"]};
    Stock ref_stk = sm["sh000001"];
    KQuery query = KQuery(-50);
    KData ref_k = ref_stk.getKData(query);
    DatetimeList ref_dates = ref_k.getDatetimeList();

    int ndays = 3;
    IndicatorList src_inds{MA(ROCR(CLOSE(), ndays)), EMA(ROCR(CLOSE(), ndays))};
    auto mf = MF_ICWeight(src_inds, stks, query, ref_stk, ndays);

    string ma_name  = MA(ROCR(CLOSE(), ndays)).name();
    string ema_name = EMA(ROCR(CLOSE(), ndays)).name();

    Datetime test_date = ref_dates[ref_dates.size() - 1];

    /** @arg ICWeight 合成因子下，getSrcScores 仍能正确返回各原始因子截面 */
    auto cross_ma  = mf->getSrcScores(test_date, ma_name);
    auto cross_ema = mf->getSrcScores(test_date, ema_name);

    CHECK_EQ(cross_ma.size(),  stks.size());
    CHECK_EQ(cross_ema.size(), stks.size());

    // 截面按降序排列
    for (size_t i = 0; i + 1 < cross_ma.size(); i++) {
        if (!std::isnan(cross_ma[i].value) && !std::isnan(cross_ma[i + 1].value)) {
            CHECK_GE(cross_ma[i].value, cross_ma[i + 1].value);
        }
    }
}

/** @par 检测点：getSrcScores 重置后重新计算 */
TEST_CASE("test_MF_GetSrcScores_after_reset") {
    StockManager& sm = StockManager::instance();

    StockList stks{sm["sh600005"], sm["sh600004"]};
    Stock ref_stk = sm["sh000001"];
    KQuery query = KQuery(-30);
    KData ref_k = ref_stk.getKData(query);
    DatetimeList ref_dates = ref_k.getDatetimeList();

    IndicatorList src_inds{MA(CLOSE()), EMA(CLOSE())};
    auto mf = MF_EqualWeight(src_inds, stks, query, ref_stk);

    string ma_name = MA(CLOSE()).name();
    Datetime test_date = ref_dates[ref_dates.size() - 1];

    // 第一次计算
    auto cross1 = mf->getSrcScores(test_date, ma_name);
    CHECK_EQ(cross1.size(), stks.size());

    // reset 后重新查询，结果应与第一次一致
    mf->reset();
    auto cross2 = mf->getSrcScores(test_date, ma_name);
    CHECK_EQ(cross2.size(), stks.size());

    for (size_t i = 0; i < cross1.size(); i++) {
        CHECK_EQ(cross1[i].stock, cross2[i].stock);
        if (!std::isnan(cross1[i].value) && !std::isnan(cross2[i].value)) {
            CHECK_EQ(cross1[i].value, doctest::Approx(cross2[i].value).epsilon(1e-9));
        }
    }
}

/** @} */
