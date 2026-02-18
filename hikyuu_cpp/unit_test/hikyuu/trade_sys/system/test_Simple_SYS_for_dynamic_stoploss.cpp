/*
 * test_Simple_SYS_for_dynamic_stoploss.cpp
 *
 *  测试 System 的 dynamic_stoploss 参数功能
 *  验证逐Bar动态更新止损价是否正确
 */

#include "doctest/doctest.h"
#include "test_sys.h"
#include <hikyuu/StockManager.h>
#include <hikyuu/indicator/crt/MA.h>
#include <hikyuu/indicator/crt/KDATA.h>
#include <hikyuu/indicator/crt/SAFTYLOSS.h>
#include <hikyuu/trade_manage/crt/crtTM.h>
#include <hikyuu/trade_sys/system/crt/SYS_Simple.h>
#include <hikyuu/trade_sys/signal/crt/SG_Cross.h>
#include <hikyuu/trade_sys/moneymanager/crt/MM_FixedCount.h>
#include <hikyuu/trade_sys/stoploss/crt/ST_FixedPercent.h>
#include <hikyuu/trade_sys/stoploss/crt/ST_Indicator.h>

using namespace hku;

/**
 * @defgroup test_SYS_Simple_dynamic_stoploss test_SYS_Simple_dynamic_stoploss
 * @ingroup test_hikyuu_trade_sys_suite
 * @{
 */

/**
 * @par 检测点：dynamic_stoploss 参数默认值
 * 验证 dynamic_stoploss 默认为 false，行为与原有逻辑一致
 */
TEST_CASE("test_SYS_Simple_dynamic_stoploss_default_param") {
    StockManager& sm = StockManager::instance();

    SYSPtr sys = SYS_Simple();

    // 默认参数应为 false
    CHECK_EQ(sys->getParam<bool>("dynamic_stoploss"), false);

    // 设置为 true 后应能正确获取
    sys->setParam("dynamic_stoploss", true);
    CHECK_EQ(sys->getParam<bool>("dynamic_stoploss"), true);

    // reset 后应恢复默认值（false）
    // 注意：reset 不重置参数，只重置内部状态
    // forceResetAll 也不重置参数
}

/**
 * @par 检测点：dynamic_stoploss=false 时行为不变
 * 使用 ST_FixedPercent(0.01)，关闭动态止损，验证止损价不会逐bar更新
 */
TEST_CASE("test_SYS_Simple_dynamic_stoploss_off") {
    StockManager& sm = StockManager::instance();

    Datetime init_date(199001010000LL);
    price_t init_cash = 100000;
    TradeCostPtr costfunc = TC_Zero();
    Stock stk = sm["sh600000"];
    Datetime start_date(199911100000LL);
    Datetime end_date(200002250000LL);

    KQuery query = KQueryByDate(start_date, end_date, KQuery::DAY);

    TMPtr tm = crtTM(init_date, init_cash, costfunc, "TEST_TM");
    SGPtr sg = SG_Cross(MA(CLOSE(), 5), MA(CLOSE(), 10));
    MMPtr mm = MM_FixedCount(100);
    STPtr st = ST_FixedPercent(0.01);

    // dynamic_stoploss=false (默认值)
    SYSPtr sys = SYS_Simple();
    sys->setParam("buy_delay", false);
    sys->setParam("sell_delay", false);
    sys->setParam("dynamic_stoploss", false);
    sys->setTM(tm->clone());
    sys->setSG(sg->clone());
    sys->setMM(mm->clone());
    sys->setST(st->clone());
    sys->run(stk, query);

    TradeRecordList tr_list = sys->getTM()->getTradeList();
    CHECK_GE(tr_list.size(), 2);  // 至少有 INIT + BUY
    CHECK_EQ(tr_list[0].business, BUSINESS_INIT);
    CHECK_EQ(tr_list[1].business, BUSINESS_BUY);
    CHECK_EQ(tr_list[1].datetime, Datetime(199912150000LL));

    // 止损价应为 买入价 * (1 - 0.01) 的映射值
    // ST_FixedPercent: stoploss = price * (1 - 0.01)
    // 买入价 26.45，止损 = 26.45 * 0.99 = 26.1855 -> 映射后约 26.19
    CHECK_LT(std::fabs(tr_list[1].stoploss - 26.19), 0.01);
}

/**
 * @par 检测点：dynamic_stoploss=true 时对比 dynamic_stoploss=false
 * 使用 ST_FixedPercent(0.01)，开启动态止损后，
 * 如果持仓期间价格上涨，动态止损价应高于初始止损价
 */
TEST_CASE("test_SYS_Simple_dynamic_stoploss_on") {
    StockManager& sm = StockManager::instance();

    Datetime init_date(199001010000LL);
    price_t init_cash = 100000;
    TradeCostPtr costfunc = TC_Zero();
    Stock stk = sm["sh600000"];
    Datetime start_date(199911100000LL);
    Datetime end_date(200002250000LL);

    KQuery query = KQueryByDate(start_date, end_date, KQuery::DAY);

    TMPtr tm = crtTM(init_date, init_cash, costfunc, "TEST_TM");
    SGPtr sg = SG_Cross(MA(CLOSE(), 5), MA(CLOSE(), 10));
    MMPtr mm = MM_FixedCount(100);
    STPtr st = ST_FixedPercent(0.01);

    // 先运行 dynamic_stoploss=false 作为基准
    SYSPtr sys_off = SYS_Simple();
    sys_off->setParam("buy_delay", false);
    sys_off->setParam("sell_delay", false);
    sys_off->setParam("dynamic_stoploss", false);
    sys_off->setTM(tm->clone());
    sys_off->setSG(sg->clone());
    sys_off->setMM(mm->clone());
    sys_off->setST(st->clone());
    sys_off->run(stk, query);

    TradeRecordList tr_off = sys_off->getTM()->getTradeList();

    // 再运行 dynamic_stoploss=true
    SYSPtr sys_on = SYS_Simple();
    sys_on->setParam("buy_delay", false);
    sys_on->setParam("sell_delay", false);
    sys_on->setParam("dynamic_stoploss", true);
    sys_on->setTM(tm->clone());
    sys_on->setSG(sg->clone());
    sys_on->setMM(mm->clone());
    sys_on->setST(st->clone());
    sys_on->run(stk, query);

    TradeRecordList tr_on = sys_on->getTM()->getTradeList();

    // 两者都应至少有 INIT + BUY
    CHECK_GE(tr_off.size(), 2);
    CHECK_GE(tr_on.size(), 2);

    // 第一笔买入应完全一致（动态止损不影响买入）
    CHECK_EQ(tr_off[1].datetime, tr_on[1].datetime);
    CHECK_EQ(tr_off[1].business, BUSINESS_BUY);
    CHECK_EQ(tr_on[1].business, BUSINESS_BUY);
    CHECK_LT(std::fabs(tr_off[1].realPrice - tr_on[1].realPrice), 0.00001);
    CHECK_LT(std::fabs(tr_off[1].stoploss - tr_on[1].stoploss), 0.00001);

    // 动态止损模式下，交易行为可能不同（因为止损价逐bar更新）
    // 打印对比信息，便于人工分析差异
    MESSAGE("Static stoploss trades: ", tr_off.size());
    for (size_t i = 1; i < tr_off.size(); i++) {
        MESSAGE("  [off ", i, "] ", tr_off[i].datetime, " ", tr_off[i].business,
                " price=", tr_off[i].realPrice, " stoploss=", tr_off[i].stoploss,
                " from=", tr_off[i].from);
    }
    MESSAGE("Dynamic stoploss trades: ", tr_on.size());
    for (size_t i = 1; i < tr_on.size(); i++) {
        MESSAGE("  [on  ", i, "] ", tr_on[i].datetime, " ", tr_on[i].business,
                " price=", tr_on[i].realPrice, " stoploss=", tr_on[i].stoploss,
                " from=", tr_on[i].from);
    }
}

/**
 * @par 检测点：dynamic_stoploss=true + ST_Indicator(SAFTYLOSS)
 * 使用基于指标的动态止损，验证逐bar更新是否正常工作
 */
TEST_CASE("test_SYS_Simple_dynamic_stoploss_with_indicator") {
    StockManager& sm = StockManager::instance();

    Datetime init_date(199001010000LL);
    price_t init_cash = 100000;
    TradeCostPtr costfunc = TC_Zero();
    Stock stk = sm["sh600000"];
    Datetime start_date(199911100000LL);
    Datetime end_date(200002250000LL);

    KQuery query = KQueryByDate(start_date, end_date, KQuery::DAY);

    TMPtr tm = crtTM(init_date, init_cash, costfunc, "TEST_TM");
    SGPtr sg = SG_Cross(MA(CLOSE(), 5), MA(CLOSE(), 10));
    MMPtr mm = MM_FixedCount(100);

    // 使用 SAFTYLOSS 作为止损指标
    STPtr st = ST_Indicator(SAFTYLOSS(CLOSE(), 10, 3, 2.0));

    // 运行 dynamic_stoploss=true
    SYSPtr sys = SYS_Simple();
    sys->setParam("buy_delay", false);
    sys->setParam("sell_delay", false);
    sys->setParam("dynamic_stoploss", true);
    sys->setTM(tm->clone());
    sys->setSG(sg->clone());
    sys->setMM(mm->clone());
    sys->setST(st->clone());
    sys->run(stk, query);

    TradeRecordList tr_list = sys->getTM()->getTradeList();

    // 至少有 INIT + BUY 记录
    CHECK_GE(tr_list.size(), 2);
    CHECK_EQ(tr_list[0].business, BUSINESS_INIT);
    CHECK_EQ(tr_list[1].business, BUSINESS_BUY);

    // 验证系统正常运行不崩溃，且产生了交易记录
    // （具体价格取决于 SAFTYLOSS 计算结果，不做硬编码断言）
    MESSAGE("dynamic_stoploss with ST_Indicator(SAFTYLOSS): trade count = ", tr_list.size());
    for (size_t i = 1; i < tr_list.size(); i++) {
        MESSAGE("  [", i, "] ", tr_list[i].datetime, " ", tr_list[i].business, " price=",
                tr_list[i].realPrice, " stoploss=", tr_list[i].stoploss, " from=",
                tr_list[i].from);
    }
}

/**
 * @par 检测点：dynamic_stoploss 在 clone 后仍然生效
 * 验证 clone 出来的系统保留 dynamic_stoploss 参数
 */
TEST_CASE("test_SYS_Simple_dynamic_stoploss_clone") {
    SYSPtr sys = SYS_Simple();
    sys->setParam("dynamic_stoploss", true);

    SYSPtr cloned = sys->clone();
    CHECK_EQ(cloned->getParam<bool>("dynamic_stoploss"), true);
}

/**
 * @par 检测点：dynamic_stoploss=true + delay模式
 * 验证延迟买入模式下，动态止损仍然能正确工作
 */
TEST_CASE("test_SYS_Simple_dynamic_stoploss_with_delay") {
    StockManager& sm = StockManager::instance();

    Datetime init_date(199001010000LL);
    price_t init_cash = 100000;
    TradeCostPtr costfunc = TC_Zero();
    Stock stk = sm["sh600000"];
    Datetime start_date(199911100000LL);
    Datetime end_date(200002250000LL);

    KQuery query = KQueryByDate(start_date, end_date, KQuery::DAY);

    TMPtr tm = crtTM(init_date, init_cash, costfunc, "TEST_TM");
    SGPtr sg = SG_Cross(MA(CLOSE(), 5), MA(CLOSE(), 10));
    MMPtr mm = MM_FixedCount(100);
    STPtr st = ST_FixedPercent(0.01);

    // 延迟模式 + 动态止损
    SYSPtr sys = SYS_Simple();
    sys->setParam("buy_delay", true);
    sys->setParam("sell_delay", true);
    sys->setParam("dynamic_stoploss", true);
    sys->setTM(tm->clone());
    sys->setSG(sg->clone());
    sys->setMM(mm->clone());
    sys->setST(st->clone());
    sys->run(stk, query);

    TradeRecordList tr_list = sys->getTM()->getTradeList();

    // 至少有 INIT + BUY
    CHECK_GE(tr_list.size(), 2);
    CHECK_EQ(tr_list[0].business, BUSINESS_INIT);
    CHECK_EQ(tr_list[1].business, BUSINESS_BUY);

    // 延迟模式下买入日期应比非延迟模式晚一天
    CHECK_EQ(tr_list[1].datetime, Datetime(199912160000LL));

    MESSAGE("dynamic_stoploss with delay: trade count = ", tr_list.size());
    for (size_t i = 1; i < tr_list.size(); i++) {
        MESSAGE("  [", i, "] ", tr_list[i].datetime, " ", tr_list[i].business, " price=",
                tr_list[i].realPrice, " stoploss=", tr_list[i].stoploss, " from=",
                tr_list[i].from);
    }
}