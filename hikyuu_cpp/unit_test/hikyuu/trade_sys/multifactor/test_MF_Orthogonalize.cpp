/*
 *  Copyright (c) 2024 hikyuu.org
 *
 *  Created on: 2024-03-12
 *      Author: fasiondog
 *
 * 针对 MultiFactorBase::_orthogonalize 及相关接口的单元测试：
 *   - setOrthogonalize / getOrthogonalize
 *   - setOrthogonalizeGroups / getOrthogonalizeGroups / clearOrthogonalizeGroups
 *   - getAllSrcFactors 中正交化逻辑（全量正交化 & 分组正交化）
 *   - NaN 传播规则
 *   - 正交化结果的数学性质验证（内积接近 0）
 */

#include "../../test_config.h"
#include <cmath>
#include <hikyuu/StockManager.h>
#include <hikyuu/indicator/crt/MA.h>
#include <hikyuu/indicator/crt/EMA.h>
#include <hikyuu/indicator/crt/KDATA.h>
#include <hikyuu/indicator/crt/ROCR.h>
#include <hikyuu/trade_sys/multifactor/crt/MF_EqualWeight.h>

using namespace hku;

/**
 * @defgroup test_MF_Orthogonalize test_MF_Orthogonalize
 * @ingroup test_hikyuu_trade_sys_suite
 * @{
 */

// ============================================================
// 辅助函数
// ============================================================

/**
 * 计算两个等长向量在有效位置（均非 NaN）上的内积。
 * 用于验证正交化后两因子列的内积是否接近 0。
 */
static double dot_valid(const Indicator& a, const Indicator& b) {
    HKU_ASSERT(a.size() == b.size());
    double sum = 0.0;
    for (size_t i = 0; i < a.size(); i++) {
        if (!std::isnan(a[i]) && !std::isnan(b[i])) {
            sum += a[i] * b[i];
        }
    }
    return sum;
}

/**
 * 统计向量中有效（非 NaN）元素的数量。
 */
static size_t count_valid(const Indicator& ind) {
    size_t cnt = 0;
    for (size_t i = 0; i < ind.size(); i++) {
        if (!std::isnan(ind[i])) {
            cnt++;
        }
    }
    return cnt;
}

// ============================================================
// 接口参数测试
// ============================================================

/** @par 检测点：setOrthogonalize / getOrthogonalize 基本读写 */
TEST_CASE("test_orthogonalize_param_rw") {
    StockManager& sm = StockManager::instance();
    StockList stks{sm["sh600004"], sm["sh600005"], sm["sz000001"], sm["sz000002"]};
    Stock ref_stk = sm["sh000001"];
    KQuery query = KQuery(-30);
    IndicatorList inds{MA(CLOSE()), EMA(CLOSE())};

    auto mf = MF_EqualWeight(inds, stks, query, ref_stk);

    /** @arg 默认正交化为关闭状态 */
    CHECK_UNARY(!mf->getOrthogonalize());

    /** @arg setOrthogonalize(true) 后 getOrthogonalize() 返回 true */
    mf->setOrthogonalize(true);
    CHECK_UNARY(mf->getOrthogonalize());

    /** @arg setOrthogonalize(false) 后 getOrthogonalize() 返回 false */
    mf->setOrthogonalize(false);
    CHECK_UNARY(!mf->getOrthogonalize());
}

/** @par 检测点：setOrthogonalizeGroups / getOrthogonalizeGroups / clearOrthogonalizeGroups */
TEST_CASE("test_orthogonalize_groups_rw") {
    StockManager& sm = StockManager::instance();
    StockList stks{sm["sh600004"], sm["sh600005"], sm["sz000001"], sm["sz000002"]};
    Stock ref_stk = sm["sh000001"];
    KQuery query = KQuery(-30);
    IndicatorList inds{MA(CLOSE()), EMA(CLOSE()), MA(CLOSE())};

    auto mf = MF_EqualWeight(inds, stks, query, ref_stk);

    /** @arg 初始分组为空 */
    CHECK_UNARY(mf->getOrthogonalizeGroups().empty());

    /** @arg setOrthogonalizeGroups 后分组正确存储，且自动启用正交化 */
    vector<vector<string>> groups{{"MA", "EMA"}, {"MA", "EMA"}};
    mf->setOrthogonalizeGroups(groups);
    CHECK_EQ(mf->getOrthogonalizeGroups().size(), 2);
    CHECK_EQ(mf->getOrthogonalizeGroups()[0][0], "MA");
    CHECK_EQ(mf->getOrthogonalizeGroups()[0][1], "EMA");
    CHECK_UNARY(mf->getOrthogonalize());  // 自动启用

    /** @arg clearOrthogonalizeGroups 后分组清空，正交化开关保持不变 */
    mf->clearOrthogonalizeGroups();
    CHECK_UNARY(mf->getOrthogonalizeGroups().empty());
    // 正交化开关仍为 true（clearOrthogonalizeGroups 不修改开关）
    CHECK_UNARY(mf->getOrthogonalize());
}

// ============================================================
// 全量正交化（不设分组）数学性质验证
// ============================================================

/** @par 检测点：全量正交化后，任意两因子在每个截面上的内积接近 0 */
TEST_CASE("test_orthogonalize_all_factors_orthogonal") {
    StockManager& sm = StockManager::instance();
    // 使用足够多的股票和数据，保证截面有效数据充足
    StockList stks{sm["sh600004"], sm["sh600005"], sm["sz000001"], sm["sz000002"]};
    Stock ref_stk = sm["sh000001"];
    KQuery query = KQuery(-50);
    int ndays = 3;
    IndicatorList inds{MA(ROCR(CLOSE(), ndays)), EMA(ROCR(CLOSE(), ndays))};

    auto mf = MF_EqualWeight(inds, stks, query, ref_stk);
    mf->setOrthogonalize(true);

    /** @arg 正交化后 getAllSrcFactors 返回的两因子内积（跨股票截面）接近 0 */
    auto all_src = mf->getAllSrcFactors();
    // all_src[stk_idx][ind_idx]，取第 0 和第 1 个因子在所有股票上的时间序列
    // 对每个时间点 di，计算两因子在所有股票上的截面内积
    size_t stk_count = stks.size();
    size_t days_total = mf->getDatetimeList().size();

    for (size_t di = 0; di < days_total; di++) {
        double dot = 0.0;
        bool has_valid = false;
        for (size_t si = 0; si < stk_count; si++) {
            double v0 = all_src[si][0][di];
            double v1 = all_src[si][1][di];
            if (!std::isnan(v0) && !std::isnan(v1)) {
                dot += v0 * v1;
                has_valid = true;
            }
        }
        if (has_valid) {
            // 正交化后截面内积应接近 0（允许浮点误差）
            CHECK_EQ(dot, doctest::Approx(0.0).epsilon(1e-8));
        }
    }
}

/** @par 检测点：全量正交化后，第一个因子保持不变 */
TEST_CASE("test_orthogonalize_first_factor_unchanged") {
    StockManager& sm = StockManager::instance();
    StockList stks{sm["sh600004"], sm["sh600005"], sm["sz000001"], sm["sz000002"]};
    Stock ref_stk = sm["sh000001"];
    KQuery query = KQuery(-50);
    int ndays = 3;
    IndicatorList inds{MA(ROCR(CLOSE(), ndays)), EMA(ROCR(CLOSE(), ndays))};

    // 不开启正交化，获取原始因子
    auto mf_raw = MF_EqualWeight(inds, stks, query, ref_stk);
    auto raw_src = mf_raw->getAllSrcFactors();

    // 开启正交化，获取正交化后因子
    auto mf_orth = MF_EqualWeight(inds, stks, query, ref_stk);
    mf_orth->setOrthogonalize(true);
    auto orth_src = mf_orth->getAllSrcFactors();

    size_t stk_count = stks.size();
    size_t days_total = mf_raw->getDatetimeList().size();

    /** @arg 正交化后第一个因子（ind_idx=0）的值与未正交化时完全相同 */
    for (size_t si = 0; si < stk_count; si++) {
        for (size_t di = 0; di < days_total; di++) {
            double raw_v = raw_src[si][0][di];
            double orth_v = orth_src[si][0][di];
            if (std::isnan(raw_v)) {
                CHECK_UNARY(std::isnan(orth_v));
            } else {
                CHECK_EQ(orth_v, doctest::Approx(raw_v).epsilon(1e-10));
            }
        }
    }
}

/** @par 检测点：全量正交化后，第二个因子的有效值数量不多于原始因子 */
TEST_CASE("test_orthogonalize_valid_count_not_increase") {
    StockManager& sm = StockManager::instance();
    StockList stks{sm["sh600004"], sm["sh600005"], sm["sz000001"], sm["sz000002"]};
    Stock ref_stk = sm["sh000001"];
    KQuery query = KQuery(-50);
    int ndays = 3;
    IndicatorList inds{MA(ROCR(CLOSE(), ndays)), EMA(ROCR(CLOSE(), ndays))};

    auto mf_raw = MF_EqualWeight(inds, stks, query, ref_stk);
    auto raw_src = mf_raw->getAllSrcFactors();

    auto mf_orth = MF_EqualWeight(inds, stks, query, ref_stk);
    mf_orth->setOrthogonalize(true);
    auto orth_src = mf_orth->getAllSrcFactors();

    size_t stk_count = stks.size();

    /** @arg 正交化不会凭空产生新的有效值（有效数量只减不增） */
    for (size_t si = 0; si < stk_count; si++) {
        size_t raw_valid = count_valid(raw_src[si][1]);
        size_t orth_valid = count_valid(orth_src[si][1]);
        CHECK_LE(orth_valid, raw_valid);
    }
}

// ============================================================
// 分组正交化测试
// ============================================================

/** @par 检测点：分组正交化 - 组内因子正交，组间因子不受影响 */
TEST_CASE("test_orthogonalize_groups_intra_orthogonal") {
    StockManager& sm = StockManager::instance();
    StockList stks{sm["sh600004"], sm["sh600005"], sm["sz000001"], sm["sz000002"]};
    Stock ref_stk = sm["sh000001"];
    KQuery query = KQuery(-50);
    int ndays = 3;

    // 3 个因子：MA、EMA、MA（同名因子会被映射到同一下标，这里用不同因子）
    // 分组：{MA, EMA} 一组，第三个因子 ROCR 不参与正交化
    IndicatorList inds{MA(ROCR(CLOSE(), ndays)), EMA(ROCR(CLOSE(), ndays)),
                       MA(ROCR(CLOSE(), ndays + 1))};
    // 注意：第三个因子名称也是 MA，为了区分，给它改名
    inds[2].name("MA2");

    auto mf = MF_EqualWeight(inds, stks, query, ref_stk);
    // 只对 MA 和 EMA 做正交化，MA2 不参与
    mf->setOrthogonalizeGroups({{"MA", "EMA"}});

    auto all_src = mf->getAllSrcFactors();
    size_t stk_count = stks.size();
    size_t days_total = mf->getDatetimeList().size();

    /** @arg 组内（MA 与 EMA）每个截面内积接近 0 */
    for (size_t di = 0; di < days_total; di++) {
        double dot = 0.0;
        bool has_valid = false;
        for (size_t si = 0; si < stk_count; si++) {
            double v0 = all_src[si][0][di];  // MA
            double v1 = all_src[si][1][di];  // EMA（已正交化）
            if (!std::isnan(v0) && !std::isnan(v1)) {
                dot += v0 * v1;
                has_valid = true;
            }
        }
        if (has_valid) {
            CHECK_EQ(dot, doctest::Approx(0.0).epsilon(1e-8));
        }
    }

    /** @arg 不在分组中的因子（MA2，ind_idx=2）与原始值相同 */
    auto mf_raw = MF_EqualWeight(inds, stks, query, ref_stk);
    auto raw_src = mf_raw->getAllSrcFactors();

    for (size_t si = 0; si < stk_count; si++) {
        for (size_t di = 0; di < days_total; di++) {
            double raw_v = raw_src[si][2][di];
            double orth_v = all_src[si][2][di];
            if (std::isnan(raw_v)) {
                CHECK_UNARY(std::isnan(orth_v));
            } else {
                CHECK_EQ(orth_v, doctest::Approx(raw_v).epsilon(1e-10));
            }
        }
    }
}

/** @par 检测点：分组正交化 - 多组独立正交，组间不互相影响 */
TEST_CASE("test_orthogonalize_two_groups_independent") {
    StockManager& sm = StockManager::instance();
    StockList stks{sm["sh600004"], sm["sh600005"], sm["sz000001"], sm["sz000002"]};
    Stock ref_stk = sm["sh000001"];
    KQuery query = KQuery(-50);
    int ndays = 3;

    // 4 个因子，分两组：{MA, EMA} 和 {MA2, MA3}
    IndicatorList inds{MA(ROCR(CLOSE(), ndays)), EMA(ROCR(CLOSE(), ndays)),
                       MA(ROCR(CLOSE(), ndays + 1)), MA(ROCR(CLOSE(), ndays + 2))};
    inds[2].name("MA2");
    inds[3].name("MA3");

    auto mf = MF_EqualWeight(inds, stks, query, ref_stk);
    mf->setOrthogonalizeGroups({{"MA", "EMA"}, {"MA2", "MA3"}});

    auto all_src = mf->getAllSrcFactors();
    size_t stk_count = stks.size();
    size_t days_total = mf->getDatetimeList().size();

    /** @arg 第一组（MA, EMA）组内截面内积接近 0 */
    for (size_t di = 0; di < days_total; di++) {
        double dot = 0.0;
        bool has_valid = false;
        for (size_t si = 0; si < stk_count; si++) {
            double v0 = all_src[si][0][di];
            double v1 = all_src[si][1][di];
            if (!std::isnan(v0) && !std::isnan(v1)) {
                dot += v0 * v1;
                has_valid = true;
            }
        }
        if (has_valid) {
            CHECK_EQ(dot, doctest::Approx(0.0).epsilon(1e-8));
        }
    }

    /** @arg 第二组（MA2, MA3）组内截面内积接近 0 */
    for (size_t di = 0; di < days_total; di++) {
        double dot = 0.0;
        bool has_valid = false;
        for (size_t si = 0; si < stk_count; si++) {
            double v2 = all_src[si][2][di];
            double v3 = all_src[si][3][di];
            if (!std::isnan(v2) && !std::isnan(v3)) {
                dot += v2 * v3;
                has_valid = true;
            }
        }
        if (has_valid) {
            CHECK_EQ(dot, doctest::Approx(0.0).epsilon(1e-8));
        }
    }

    /** @arg 跨组因子（MA 与 MA2）内积不要求为 0（组间不做正交化） */
    // 此处仅验证跨组因子的第一个因子（MA）保持不变
    auto mf_raw = MF_EqualWeight(inds, stks, query, ref_stk);
    auto raw_src = mf_raw->getAllSrcFactors();
    for (size_t si = 0; si < stk_count; si++) {
        for (size_t di = 0; di < days_total; di++) {
            double raw_v = raw_src[si][0][di];
            double orth_v = all_src[si][0][di];
            if (std::isnan(raw_v)) {
                CHECK_UNARY(std::isnan(orth_v));
            } else {
                CHECK_EQ(orth_v, doctest::Approx(raw_v).epsilon(1e-10));
            }
        }
    }
}

// ============================================================
// NaN 处理测试
// ============================================================

/** @par 检测点：正交化不开启时，NaN 值保持原样 */
TEST_CASE("test_orthogonalize_disabled_nan_preserved") {
    StockManager& sm = StockManager::instance();
    StockList stks{sm["sh600004"], sm["sh600005"], sm["sz000001"], sm["sz000002"]};
    Stock ref_stk = sm["sh000001"];
    KQuery query = KQuery(-50);
    int ndays = 3;
    IndicatorList inds{MA(ROCR(CLOSE(), ndays)), EMA(ROCR(CLOSE(), ndays))};

    auto mf_raw = MF_EqualWeight(inds, stks, query, ref_stk);
    auto raw_src = mf_raw->getAllSrcFactors();

    auto mf_off = MF_EqualWeight(inds, stks, query, ref_stk);
    mf_off->setOrthogonalize(false);
    auto off_src = mf_off->getAllSrcFactors();

    size_t stk_count = stks.size();
    size_t days_total = mf_raw->getDatetimeList().size();

    /** @arg 关闭正交化时，所有因子值与原始值完全一致 */
    for (size_t si = 0; si < stk_count; si++) {
        for (size_t ind_i = 0; ind_i < inds.size(); ind_i++) {
            for (size_t di = 0; di < days_total; di++) {
                double raw_v = raw_src[si][ind_i][di];
                double off_v = off_src[si][ind_i][di];
                if (std::isnan(raw_v)) {
                    CHECK_UNARY(std::isnan(off_v));
                } else {
                    CHECK_EQ(off_v, doctest::Approx(raw_v).epsilon(1e-10));
                }
            }
        }
    }
}

/** @par 检测点：正交化后 NaN 位置仍为 NaN（不会被填充为 0 或其他值） */
TEST_CASE("test_orthogonalize_nan_position_preserved") {
    StockManager& sm = StockManager::instance();
    StockList stks{sm["sh600004"], sm["sh600005"], sm["sz000001"], sm["sz000002"]};
    Stock ref_stk = sm["sh000001"];
    KQuery query = KQuery(-50);
    int ndays = 3;
    IndicatorList inds{MA(ROCR(CLOSE(), ndays)), EMA(ROCR(CLOSE(), ndays))};

    auto mf_raw = MF_EqualWeight(inds, stks, query, ref_stk);
    auto raw_src = mf_raw->getAllSrcFactors();

    auto mf_orth = MF_EqualWeight(inds, stks, query, ref_stk);
    mf_orth->setOrthogonalize(true);
    auto orth_src = mf_orth->getAllSrcFactors();

    size_t stk_count = stks.size();
    size_t days_total = mf_raw->getDatetimeList().size();

    /** @arg 原始第一个因子为 NaN 的位置，正交化后仍为 NaN */
    for (size_t si = 0; si < stk_count; si++) {
        for (size_t di = 0; di < days_total; di++) {
            if (std::isnan(raw_src[si][0][di])) {
                CHECK_UNARY(std::isnan(orth_src[si][0][di]));
            }
        }
    }

    /** @arg 原始第二个因子为 NaN 的位置，正交化后仍为 NaN */
    for (size_t si = 0; si < stk_count; si++) {
        for (size_t di = 0; di < days_total; di++) {
            if (std::isnan(raw_src[si][1][di])) {
                CHECK_UNARY(std::isnan(orth_src[si][1][di]));
            }
        }
    }
}

// ============================================================
// 边界条件测试
// ============================================================

/** @par 检测点：只有一个因子时，开启正交化不报错，因子值不变 */
TEST_CASE("test_orthogonalize_single_factor_no_change") {
    StockManager& sm = StockManager::instance();
    StockList stks{sm["sh600004"], sm["sh600005"], sm["sz000001"], sm["sz000002"]};
    Stock ref_stk = sm["sh000001"];
    KQuery query = KQuery(-30);
    IndicatorList inds{MA(CLOSE())};

    auto mf_raw = MF_EqualWeight(inds, stks, query, ref_stk);
    auto raw_src = mf_raw->getAllSrcFactors();

    auto mf_orth = MF_EqualWeight(inds, stks, query, ref_stk);
    mf_orth->setOrthogonalize(true);

    /** @arg 单因子开启正交化不抛出异常 */
    CHECK_NOTHROW(mf_orth->getAllSrcFactors());

    auto orth_src = mf_orth->getAllSrcFactors();
    size_t stk_count = stks.size();
    size_t days_total = mf_raw->getDatetimeList().size();

    /** @arg 单因子正交化后值与原始值完全相同 */
    for (size_t si = 0; si < stk_count; si++) {
        for (size_t di = 0; di < days_total; di++) {
            double raw_v = raw_src[si][0][di];
            double orth_v = orth_src[si][0][di];
            if (std::isnan(raw_v)) {
                CHECK_UNARY(std::isnan(orth_v));
            } else {
                CHECK_EQ(orth_v, doctest::Approx(raw_v).epsilon(1e-10));
            }
        }
    }
}

/** @par 检测点：分组中包含不存在的因子名称时，仅跳过该因子，不抛出异常 */
TEST_CASE("test_orthogonalize_groups_unknown_factor_skipped") {
    StockManager& sm = StockManager::instance();
    StockList stks{sm["sh600004"], sm["sh600005"], sm["sz000001"], sm["sz000002"]};
    Stock ref_stk = sm["sh000001"];
    KQuery query = KQuery(-30);
    IndicatorList inds{MA(CLOSE()), EMA(CLOSE())};

    auto mf = MF_EqualWeight(inds, stks, query, ref_stk);
    // "NONEXIST" 不存在，应被跳过，只剩 MA 一个有效因子，组大小 < 2，整组跳过
    mf->setOrthogonalizeGroups({{"MA", "NONEXIST"}});

    /** @arg 包含不存在因子名称时不抛出异常 */
    CHECK_NOTHROW(mf->getAllSrcFactors());
}

/** @par 检测点：分组中只有一个有效因子（组大小 < 2）时，该组跳过，因子值不变 */
TEST_CASE("test_orthogonalize_groups_single_valid_factor_no_change") {
    StockManager& sm = StockManager::instance();
    StockList stks{sm["sh600004"], sm["sh600005"], sm["sz000001"], sm["sz000002"]};
    Stock ref_stk = sm["sh000001"];
    KQuery query = KQuery(-30);
    IndicatorList inds{MA(CLOSE()), EMA(CLOSE())};

    auto mf_raw = MF_EqualWeight(inds, stks, query, ref_stk);
    auto raw_src = mf_raw->getAllSrcFactors();

    auto mf = MF_EqualWeight(inds, stks, query, ref_stk);
    // 分组只有 MA 一个有效因子，组大小 < 2，整组跳过
    mf->setOrthogonalizeGroups({{"MA", "NONEXIST"}});
    auto orth_src = mf->getAllSrcFactors();

    size_t stk_count = stks.size();
    size_t days_total = mf_raw->getDatetimeList().size();

    /** @arg 组被跳过后，所有因子值与原始值相同 */
    for (size_t si = 0; si < stk_count; si++) {
        for (size_t ind_i = 0; ind_i < inds.size(); ind_i++) {
            for (size_t di = 0; di < days_total; di++) {
                double raw_v = raw_src[si][ind_i][di];
                double orth_v = orth_src[si][ind_i][di];
                if (std::isnan(raw_v)) {
                    CHECK_UNARY(std::isnan(orth_v));
                } else {
                    CHECK_EQ(orth_v, doctest::Approx(raw_v).epsilon(1e-10));
                }
            }
        }
    }
}

/** @par 检测点：clearOrthogonalizeGroups 后恢复全量正交化模式 */
TEST_CASE("test_orthogonalize_clear_groups_restore_full") {
    StockManager& sm = StockManager::instance();
    StockList stks{sm["sh600004"], sm["sh600005"], sm["sz000001"], sm["sz000002"]};
    Stock ref_stk = sm["sh000001"];
    KQuery query = KQuery(-50);
    int ndays = 3;
    IndicatorList inds{MA(ROCR(CLOSE(), ndays)), EMA(ROCR(CLOSE(), ndays))};

    // 先设置分组，再清除，应等价于全量正交化
    auto mf_full = MF_EqualWeight(inds, stks, query, ref_stk);
    mf_full->setOrthogonalize(true);
    auto full_src = mf_full->getAllSrcFactors();

    auto mf_clear = MF_EqualWeight(inds, stks, query, ref_stk);
    mf_clear->setOrthogonalizeGroups({{"MA", "EMA"}});
    mf_clear->clearOrthogonalizeGroups();  // 清除分组，恢复全量正交化
    auto clear_src = mf_clear->getAllSrcFactors();

    size_t stk_count = stks.size();
    size_t days_total = mf_full->getDatetimeList().size();

    /** @arg 清除分组后的结果与全量正交化结果完全一致 */
    for (size_t si = 0; si < stk_count; si++) {
        for (size_t ind_i = 0; ind_i < inds.size(); ind_i++) {
            for (size_t di = 0; di < days_total; di++) {
                double full_v = full_src[si][ind_i][di];
                double clear_v = clear_src[si][ind_i][di];
                if (std::isnan(full_v)) {
                    CHECK_UNARY(std::isnan(clear_v));
                } else {
                    CHECK_EQ(clear_v, doctest::Approx(full_v).epsilon(1e-10));
                }
            }
        }
    }
}

// ============================================================
// 与合成因子计算的集成测试
// ============================================================

/** @par 检测点：开启正交化后，合成因子（getScores）仍能正常计算并返回有效截面 */
TEST_CASE("test_orthogonalize_scores_still_valid") {
    StockManager& sm = StockManager::instance();
    StockList stks{sm["sh600004"], sm["sh600005"], sm["sz000001"], sm["sz000002"]};
    Stock ref_stk = sm["sh000001"];
    KQuery query = KQuery(-50);
    int ndays = 3;
    IndicatorList inds{MA(ROCR(CLOSE(), ndays)), EMA(ROCR(CLOSE(), ndays))};

    auto mf = MF_EqualWeight(inds, stks, query, ref_stk);
    mf->setOrthogonalize(true);

    auto dates = mf->getDatetimeList();
    CHECK_UNARY(!dates.empty());

    /** @arg 开启正交化后，getScores 返回非空截面 */
    bool found_valid = false;
    for (const auto& d : dates) {
        auto scores = mf->getScores(d);
        if (!scores.empty()) {
            found_valid = true;
            break;
        }
    }
    CHECK_UNARY(found_valid);
}

/** @par 检测点：开启正交化后，getIC 仍能正常计算 */
TEST_CASE("test_orthogonalize_ic_still_computable") {
    StockManager& sm = StockManager::instance();
    StockList stks{sm["sh600004"], sm["sh600005"], sm["sz000001"], sm["sz000002"]};
    Stock ref_stk = sm["sh000001"];
    KQuery query = KQuery(-50);
    int ndays = 3;
    IndicatorList inds{MA(ROCR(CLOSE(), ndays)), EMA(ROCR(CLOSE(), ndays))};

    // getIC 依赖 m_all_factors，需要开启 save_all_factors
    auto mf = MF_EqualWeight(inds, stks, query, ref_stk, ndays);
    mf->setParam<bool>("save_all_factors", true);
    mf->setOrthogonalize(true);

    /** @arg 开启正交化后，getIC 不抛出异常且返回非空结果 */
    Indicator ic;
    CHECK_NOTHROW(ic = mf->getIC(ndays));
    CHECK_UNARY(!ic.empty());
}

/** @} */
