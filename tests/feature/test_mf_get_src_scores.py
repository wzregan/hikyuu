"""
test_mf_get_src_scores.py
=========================
测试 MultiFactorBase.get_src_scores 接口：
    根据原始因子名称获取指定日期的单因子截面数据（ScoreRecordList）

运行方式：
    python test_mf_get_src_scores.py
"""

import sys
import unittest
import math
import numpy as np
sys.path.insert(0, '/Users/regan/quant/hikyuu')
from hikyuu import (
    sm, Query, Datetime, hikyuu_init,
    MA, AMA, EMA, CLOSE, ROCR,
    MF_EqualWeight, MF_ICWeight, MF_ICIRWeight,
)

# 初始化 hikyuu（只初始化一次）
hikyuu_init('/Users/regan/.hikyuu/hikyuu.ini', ignore_preload=True)


def _is_nan(v):
    """兼容 None 和 float('nan') 的 nan 判断"""
    try:
        return math.isnan(v)
    except (TypeError, ValueError):
        return True


class TestMFGetSrcScoresBasic(unittest.TestCase):
    """基础功能测试"""

    def setUp(self):
        """准备公共测试数据：2只股票，1个原始因子，30根K线"""
        self.stks = [sm['sz000002'], sm['sh600004']]
        self.ref_stk = sm['sh000001']
        self.query = Query(-30)
        ref_k = self.ref_stk.get_kdata(self.query)
        self.ref_dates = ref_k.get_datetime_list()
        self.ind = MA(CLOSE())
        self.ind_name = self.ind.name  # "MA"
        self.mf = MF_EqualWeight([self.ind], self.stks, self.query, self.ref_stk)

    def test_valid_date_returns_nonempty(self):
        """查询存在的日期，应返回非空截面数据"""
        test_date = self.ref_dates[-1]
        cross = self.mf.get_src_scores(test_date, self.ind_name)
        self.assertGreater(len(cross), 0)
        self.assertEqual(len(cross), len(self.stks))

    def test_result_sorted_descending(self):
        """截面数据应按 value 降序排列（NaN 排在末尾）"""
        test_date = self.ref_dates[-1]
        cross = self.mf.get_src_scores(test_date, self.ind_name)
        valid_values = [sc.value for sc in cross if not _is_nan(sc.value)]
        for i in range(len(valid_values) - 1):
            self.assertGreaterEqual(
                valid_values[i], valid_values[i + 1],
                msg=f"截面数据未按降序排列: [{i}]={valid_values[i]}, [{i+1}]={valid_values[i+1]}"
            )

    def test_stocks_in_input_list(self):
        """截面数据中的股票应全部来自输入的 stks"""
        test_date = self.ref_dates[-1]
        cross = self.mf.get_src_scores(test_date, self.ind_name)
        stk_codes = {stk.market_code for stk in self.stks}
        for sc in cross:
            self.assertIn(sc.stock.market_code, stk_codes)

    def test_nonexistent_date_returns_empty(self):
        """查询不存在的日期，应返回空列表"""
        cross = self.mf.get_src_scores(Datetime(19900101), self.ind_name)
        self.assertEqual(len(cross), 0)

    def test_nonexistent_ind_name_returns_empty(self):
        """查询不存在的因子名称，应返回空列表"""
        test_date = self.ref_dates[-1]
        cross = self.mf.get_src_scores(test_date, "NOT_EXIST_FACTOR_XYZ")
        self.assertEqual(len(cross), 0)


class TestMFGetSrcScoresMultiInds(unittest.TestCase):
    """多因子场景测试"""

    def setUp(self):
        """准备公共测试数据：4只股票，3个原始因子，50根K线"""
        self.stks = [sm['sh600004'], sm['sz000002'], sm['sz000001'], sm['sz000004']]
        self.ref_stk = sm['sh000001']
        self.query = Query(-50)
        ref_k = self.ref_stk.get_kdata(self.query)
        self.ref_dates = ref_k.get_datetime_list()
        self.ndays = 3
        self.ind_ma  = MA(ROCR(CLOSE(), self.ndays))
        self.ind_ama = AMA(ROCR(CLOSE(), self.ndays))
        self.ind_ema = EMA(ROCR(CLOSE(), self.ndays))
        self.mf = MF_EqualWeight(
            [self.ind_ma, self.ind_ama, self.ind_ema],
            self.stks, self.query, self.ref_stk, self.ndays
        )

    def test_each_ind_queryable_independently(self):
        """三个因子均可独立查询，截面大小等于股票数量"""
        test_date = self.ref_dates[-1]
        for ind in [self.ind_ma, self.ind_ama, self.ind_ema]:
            cross = self.mf.get_src_scores(test_date, ind.name)
            self.assertEqual(
                len(cross), len(self.stks),
                msg=f"因子 {ind.name} 截面大小不等于股票数量"
            )

    def test_different_inds_have_different_values(self):
        """MA 和 AMA 算法不同，截面值不应完全相同"""
        test_date = self.ref_dates[-1]
        cross_ma  = self.mf.get_src_scores(test_date, self.ind_ma.name)
        cross_ama = self.mf.get_src_scores(test_date, self.ind_ama.name)

        # 至少有一只股票的值不同
        all_same = all(
            abs(cross_ma[i].value - cross_ama[i].value) < 1e-9
            for i in range(len(cross_ma))
            if not _is_nan(cross_ma[i].value) and not _is_nan(cross_ama[i].value)
        )
        self.assertFalse(all_same, "MA 和 AMA 的截面值不应完全相同")

    def test_each_ind_sorted_descending(self):
        """每个因子截面均按降序排列"""
        test_date = self.ref_dates[-1]
        for ind in [self.ind_ma, self.ind_ama, self.ind_ema]:
            cross = self.mf.get_src_scores(test_date, ind.name)
            valid_values = [sc.value for sc in cross if not _is_nan(sc.value)]
            for i in range(len(valid_values) - 1):
                self.assertGreaterEqual(
                    valid_values[i], valid_values[i + 1],
                    msg=f"因子 {ind.name} 截面数据未按降序排列"
                )

    def test_all_dates_return_correct_size(self):
        """对每个日期查询，截面大小均等于股票数量"""
        for dt in self.ref_dates:
            cross = self.mf.get_src_scores(dt, self.ind_ma.name)
            self.assertEqual(len(cross), len(self.stks))


class TestMFGetSrcScoresValueConsistency(unittest.TestCase):
    """数值一致性验证：与手动计算结果对比"""

    def setUp(self):
        self.stks = [sm['sz000002'], sm['sh600004']]
        self.ref_stk = sm['sh000001']
        self.query = Query(-30)
        ref_k = self.ref_stk.get_kdata(self.query)
        self.ref_dates = ref_k.get_datetime_list()
        self.ind = MA(CLOSE())
        self.mf = MF_EqualWeight([self.ind], self.stks, self.query, self.ref_stk)

    def test_values_match_manual_calculation(self):
        """getSrcScores 的值应与手动计算 MA(CLOSE()) 一致"""
        test_date = self.ref_dates[-1]
        cross = self.mf.get_src_scores(test_date, self.ind.name)

        for sc in cross:
            # 手动计算该股票在该日期的 MA(CLOSE()) 值
            k = sc.stock.get_kdata(self.query)
            ma_ind = MA(CLOSE(k))
            # 找到 test_date 在 ref_dates 中的位置
            expected_val = None
            for i, dt in enumerate(self.ref_dates):
                if dt == test_date:
                    expected_val = ma_ind[i]
                    break

            if expected_val is not None and not _is_nan(expected_val) and not _is_nan(sc.value):
                self.assertAlmostEqual(
                    sc.value, expected_val, places=6,
                    msg=f"股票 {sc.stock.market_code} 在 {test_date} 的 MA 值不一致"
                )

    def test_single_factor_src_equals_merged(self):
        """单因子时，get_src_scores 与 get_scores 的结果应完全一致"""
        test_date = self.ref_dates[-1]
        src_cross    = self.mf.get_src_scores(test_date, self.ind.name)
        merged_cross = self.mf.get_scores(test_date)

        self.assertEqual(len(src_cross), len(merged_cross))
        for i in range(len(src_cross)):
            self.assertEqual(
                src_cross[i].stock.market_code,
                merged_cross[i].stock.market_code,
                msg=f"第 {i} 位股票不一致"
            )
            if not _is_nan(src_cross[i].value) and not _is_nan(merged_cross[i].value):
                self.assertAlmostEqual(
                    src_cross[i].value, merged_cross[i].value, places=6,
                    msg=f"第 {i} 位股票值不一致"
                )


class TestMFGetSrcScoresAfterReset(unittest.TestCase):
    """reset 后重新计算的一致性测试"""

    def setUp(self):
        self.stks = [sm['sz000002'], sm['sh600004']]
        self.ref_stk = sm['sh000001']
        self.query = Query(-30)
        ref_k = self.ref_stk.get_kdata(self.query)
        self.ref_dates = ref_k.get_datetime_list()
        self.ind = MA(CLOSE())
        self.mf = MF_EqualWeight([self.ind, EMA(CLOSE())], self.stks, self.query, self.ref_stk)

    def test_results_consistent_after_reset(self):
        """clone 后重新查询，结果应与第一次一致（clone 等效于 reset 后重新计算）"""
        test_date = self.ref_dates[-1]
        ind_name = self.ind.name

        cross1 = self.mf.get_src_scores(test_date, ind_name)
        mf2 = self.mf.clone()  # clone 会强制重新计算，等效于 reset
        cross2 = mf2.get_src_scores(test_date, ind_name)

        self.assertEqual(len(cross1), len(cross2))
        for i in range(len(cross1)):
            self.assertEqual(cross1[i].stock.market_code, cross2[i].stock.market_code)
            if not _is_nan(cross1[i].value) and not _is_nan(cross2[i].value):
                self.assertAlmostEqual(cross1[i].value, cross2[i].value, places=9)

    def test_cache_cleared_after_clone(self):
        """clone 后缓存应被清空，重新触发计算"""
        test_date = self.ref_dates[-1]
        ind_name = self.ind.name

        # 第一次触发计算
        _ = self.mf.get_src_scores(test_date, ind_name)
        # clone 创建新对象，强制重新计算
        mf2 = self.mf.clone()
        # 再次查询，应重新计算并返回正确结果
        cross = mf2.get_src_scores(test_date, ind_name)
        self.assertEqual(len(cross), len(self.stks))


class TestMFGetSrcScoresWithDifferentMF(unittest.TestCase):
    """不同合成算法下的 get_src_scores 测试"""

    def setUp(self):
        self.stks = [sm['sh600004'], sm['sz000002'], sm['sz000001'], sm['sz000004']]
        self.ref_stk = sm['sh000001']
        self.query = Query(-50)
        ref_k = self.ref_stk.get_kdata(self.query)
        self.ref_dates = ref_k.get_datetime_list()
        self.ndays = 3
        self.inds = [MA(ROCR(CLOSE(), self.ndays)), EMA(ROCR(CLOSE(), self.ndays))]

    def test_icweight_get_src_scores(self):
        """MF_ICWeight 下 get_src_scores 正常工作"""
        mf = MF_ICWeight(self.inds, self.stks, self.query, self.ref_stk, self.ndays)
        test_date = self.ref_dates[-1]
        for ind in self.inds:
            cross = mf.get_src_scores(test_date, ind.name)
            self.assertEqual(len(cross), len(self.stks))
            # 降序排列
            valid = [sc.value for sc in cross if not _is_nan(sc.value)]
            for i in range(len(valid) - 1):
                self.assertGreaterEqual(valid[i], valid[i + 1])

    def test_iciirweight_get_src_scores(self):
        """MF_ICIRWeight 下 get_src_scores 正常工作"""
        mf = MF_ICIRWeight(self.inds, self.stks, self.query, self.ref_stk, self.ndays)
        test_date = self.ref_dates[-1]
        for ind in self.inds:
            cross = mf.get_src_scores(test_date, ind.name)
            self.assertEqual(len(cross), len(self.stks))

    def test_src_scores_independent_of_merge_algorithm(self):
        """不同合成算法下，同一原始因子的截面数据应相同"""
        mf_eq = MF_EqualWeight(self.inds, self.stks, self.query, self.ref_stk, self.ndays)
        mf_ic = MF_ICWeight(self.inds, self.stks, self.query, self.ref_stk, self.ndays)

        test_date = self.ref_dates[-1]
        ind_name = self.inds[0].name

        cross_eq = mf_eq.get_src_scores(test_date, ind_name)
        cross_ic = mf_ic.get_src_scores(test_date, ind_name)

        self.assertEqual(len(cross_eq), len(cross_ic))
        # 原始因子截面数据与合成算法无关，值应相同
        for i in range(len(cross_eq)):
            self.assertEqual(cross_eq[i].stock.market_code, cross_ic[i].stock.market_code)
            if not _is_nan(cross_eq[i].value) and not _is_nan(cross_ic[i].value):
                self.assertAlmostEqual(
                    cross_eq[i].value, cross_ic[i].value, places=6,
                    msg=f"EqualWeight 和 ICWeight 的原始因子截面值不一致（第 {i} 位）"
                )


class TestMFGetSrcScoresEdgeCases(unittest.TestCase):
    """边界条件测试"""

    def setUp(self):
        self.ref_stk = sm['sh000001']

    def test_minimum_stocks_and_dates(self):
        """最小规模：2只股票，2根K线，1个因子"""
        stks = [sm['sz000002'], sm['sh600004']]
        query = Query(-2)
        ref_k = self.ref_stk.get_kdata(query)
        ref_dates = ref_k.get_datetime_list()

        mf = MF_EqualWeight([MA(CLOSE())], stks, query, self.ref_stk)
        ind_name = MA(CLOSE()).name

        for dt in ref_dates:
            cross = mf.get_src_scores(dt, ind_name)
            self.assertEqual(len(cross), len(stks))

    def test_nan_values_sorted_to_end(self):
        """NaN 值应排在截面末尾"""
        stks = [sm['sh600004'], sm['sz000002'], sm['sz000001'], sm['sz000004']]
        query = Query(-30)
        ref_k = self.ref_stk.get_kdata(query)
        ref_dates = ref_k.get_datetime_list()

        mf = MF_EqualWeight([MA(CLOSE())], stks, query, self.ref_stk)
        ind_name = MA(CLOSE()).name

        # 取第一个日期（MA 有 discard，可能有 NaN）
        test_date = ref_dates[0]
        cross = mf.get_src_scores(test_date, ind_name)

        # 验证：有效值在前，NaN 在后
        found_nan = False
        for sc in cross:
            if _is_nan(sc.value):
                found_nan = True
            else:
                self.assertFalse(found_nan, "NaN 值出现在有效值之前，排序有误")

    def test_multiple_queries_same_date_consistent(self):
        """对同一日期多次查询，结果应一致（缓存命中）"""
        stks = [sm['sh600004'], sm['sz000002']]
        query = Query(-30)
        ref_k = self.ref_stk.get_kdata(query)
        ref_dates = ref_k.get_datetime_list()

        mf = MF_EqualWeight([MA(CLOSE()), EMA(CLOSE())], stks, query, self.ref_stk)
        ind_name = MA(CLOSE()).name
        test_date = ref_dates[-1]

        cross1 = mf.get_src_scores(test_date, ind_name)
        cross2 = mf.get_src_scores(test_date, ind_name)  # 第二次命中缓存

        self.assertEqual(len(cross1), len(cross2))
        for i in range(len(cross1)):
            self.assertEqual(cross1[i].stock.market_code, cross2[i].stock.market_code)
            if not _is_nan(cross1[i].value) and not _is_nan(cross2[i].value):
                self.assertAlmostEqual(cross1[i].value, cross2[i].value, places=9)


class TestMFGetSrcScoresSortMode(unittest.TestCase):
    """测试 mode 参数对单因子截面排序的影响（与合成因子截面保持一致）"""

    def setUp(self):
        self.stks = [sm['sh600004'], sm['sz000002'], sm['sz000001'], sm['sz000004']]
        self.ref_stk = sm['sh000001']
        self.query = Query(-30)
        ref_k = self.ref_stk.get_kdata(self.query)
        self.ref_dates = ref_k.get_datetime_list()
        self.inds = [MA(CLOSE()), EMA(CLOSE())]
        self.test_date = self.ref_dates[-1]

    def test_mode0_src_scores_descending(self):
        """mode=0（默认）：单因子截面应按降序排列"""
        mf = MF_EqualWeight(self.inds, self.stks, self.query, self.ref_stk)
        mf.set_param('mode', 0)
        ind_name = self.inds[0].name
        cross = mf.get_src_scores(self.test_date, ind_name)
        valid = [sc.value for sc in cross if not _is_nan(sc.value)]
        for i in range(len(valid) - 1):
            self.assertGreaterEqual(
                valid[i], valid[i + 1],
                msg=f"mode=0 单因子截面未按降序排列: [{i}]={valid[i]}, [{i+1}]={valid[i+1]}"
            )

    def test_mode1_src_scores_ascending(self):
        """mode=1：单因子截面应按升序排列"""
        mf = MF_EqualWeight(self.inds, self.stks, self.query, self.ref_stk)
        mf.set_param('mode', 1)
        ind_name = self.inds[0].name
        cross = mf.get_src_scores(self.test_date, ind_name)
        valid = [sc.value for sc in cross if not _is_nan(sc.value)]
        for i in range(len(valid) - 1):
            self.assertLessEqual(
                valid[i], valid[i + 1],
                msg=f"mode=1 单因子截面未按升序排列: [{i}]={valid[i]}, [{i+1}]={valid[i+1]}"
            )

    def test_mode2_src_scores_no_sort(self):
        """mode=2：单因子截面不排序，数据量应等于股票数量"""
        mf = MF_EqualWeight(self.inds, self.stks, self.query, self.ref_stk)
        mf.set_param('mode', 2)
        ind_name = self.inds[0].name
        cross = mf.get_src_scores(self.test_date, ind_name)
        self.assertEqual(len(cross), len(self.stks),
                         msg="mode=2 单因子截面大小不等于股票数量")

    def test_mode0_src_and_merged_same_order(self):
        """mode=0：单因子截面与合成因子截面排序方向一致（均为降序）"""
        mf = MF_EqualWeight(self.inds, self.stks, self.query, self.ref_stk)
        mf.set_param('mode', 0)
        ind_name = self.inds[0].name
        src_cross    = mf.get_src_scores(self.test_date, ind_name)
        merged_cross = mf.get_scores(self.test_date)

        # 两者均应降序
        src_valid    = [sc.value for sc in src_cross    if not _is_nan(sc.value)]
        merged_valid = [sc.value for sc in merged_cross if not _is_nan(sc.value)]
        for i in range(len(src_valid) - 1):
            self.assertGreaterEqual(src_valid[i], src_valid[i + 1],
                                    msg=f"mode=0 单因子截面未降序")
        for i in range(len(merged_valid) - 1):
            self.assertGreaterEqual(merged_valid[i], merged_valid[i + 1],
                                    msg=f"mode=0 合成因子截面未降序")

    def test_mode1_src_and_merged_same_order(self):
        """mode=1：单因子截面与合成因子截面排序方向一致（均为升序）"""
        mf = MF_EqualWeight(self.inds, self.stks, self.query, self.ref_stk)
        mf.set_param('mode', 1)
        ind_name = self.inds[0].name
        src_cross    = mf.get_src_scores(self.test_date, ind_name)
        merged_cross = mf.get_scores(self.test_date)

        src_valid    = [sc.value for sc in src_cross    if not _is_nan(sc.value)]
        merged_valid = [sc.value for sc in merged_cross if not _is_nan(sc.value)]
        for i in range(len(src_valid) - 1):
            self.assertLessEqual(src_valid[i], src_valid[i + 1],
                                 msg=f"mode=1 单因子截面未升序")
        for i in range(len(merged_valid) - 1):
            self.assertLessEqual(merged_valid[i], merged_valid[i + 1],
                                 msg=f"mode=1 合成因子截面未升序")

    def test_mode0_and_mode1_values_reversed(self):
        """mode=0 与 mode=1 的截面值应互为逆序（相同值，顺序相反）"""
        mf0 = MF_EqualWeight(self.inds, self.stks, self.query, self.ref_stk)
        mf0.set_param('mode', 0)
        mf1 = MF_EqualWeight(self.inds, self.stks, self.query, self.ref_stk)
        mf1.set_param('mode', 1)

        ind_name = self.inds[0].name
        cross0 = mf0.get_src_scores(self.test_date, ind_name)
        cross1 = mf1.get_src_scores(self.test_date, ind_name)

        self.assertEqual(len(cross0), len(cross1))
        n = len(cross0)
        # 有效值部分：mode=0 的第 i 位应等于 mode=1 的第 (n-1-i) 位（忽略 NaN 尾部）
        valid0 = [sc.value for sc in cross0 if not _is_nan(sc.value)]
        valid1 = [sc.value for sc in cross1 if not _is_nan(sc.value)]
        self.assertEqual(len(valid0), len(valid1))
        for i in range(len(valid0)):
            self.assertAlmostEqual(
                valid0[i], valid1[len(valid1) - 1 - i], places=6,
                msg=f"mode=0 第{i}位与 mode=1 倒数第{i+1}位值不一致"
            )


class TestMFGetSrcScoresICAnalysis(unittest.TestCase):
    """因子 IC 分析场景：利用 get_src_scores 计算单因子 IC"""

    def setUp(self):
        self.stks = [sm['sh600004'], sm['sz000002'], sm['sz000001'], sm['sz000004']]
        self.ref_stk = sm['sh000001']
        self.query = Query(-60)
        ref_k = self.ref_stk.get_kdata(self.query)
        self.ref_dates = ref_k.get_datetime_list()
        self.ndays = 5
        self.ind_ma  = MA(ROCR(CLOSE(), self.ndays))
        self.ind_ema = EMA(ROCR(CLOSE(), self.ndays))
        self.mf = MF_EqualWeight(
            [self.ind_ma, self.ind_ema],
            self.stks, self.query, self.ref_stk, self.ndays
        )

    def test_can_compute_ic_from_src_scores(self):
        """
        利用 get_src_scores 获取单因子截面，手动计算 IC（Spearman 秩相关）
        验证接口可用于因子 IC 分析流程
        """
        from scipy import stats

        ind_name = self.ind_ma.name
        ic_list = []

        for i in range(len(self.ref_dates) - self.ndays):
            factor_date = self.ref_dates[i]
            return_date = self.ref_dates[i + self.ndays]

            factor_cross = self.mf.get_src_scores(factor_date, ind_name)
            return_cross = self.mf.get_scores(return_date)  # 用合成因子截面近似收益排名

            if len(factor_cross) < 2 or len(return_cross) < 2:
                continue

            # 构建对齐的因子值和收益值
            factor_map = {sc.stock.market_code: sc.value for sc in factor_cross}
            return_map = {sc.stock.market_code: sc.value for sc in return_cross}

            common_codes = set(factor_map.keys()) & set(return_map.keys())
            if len(common_codes) < 2:
                continue

            f_vals = [factor_map[c] for c in common_codes if not _is_nan(factor_map[c]) and not _is_nan(return_map[c])]
            r_vals = [return_map[c] for c in common_codes if not _is_nan(factor_map[c]) and not _is_nan(return_map[c])]

            if len(f_vals) < 2:
                continue

            ic, _ = stats.spearmanr(f_vals, r_vals)
            if not _is_nan(ic):
                ic_list.append(ic)

        # 只要能正常运行并得到 IC 序列即可
        self.assertGreater(len(ic_list), 0, "未能计算出任何 IC 值")
        ic_arr = np.array(ic_list)
        # IC 均值应在 [-1, 1] 范围内
        self.assertGreaterEqual(float(np.mean(ic_arr)), -1.0)
        self.assertLessEqual(float(np.mean(ic_arr)), 1.0)


if __name__ == '__main__':
    unittest.main(verbosity=2)
