"""
test_mf_orthogonalize.py
========================
测试 MultiFactorBase 正交化相关接口：
    - set_orthogonalize / get_orthogonalize
    - set_orthogonalize_groups / get_orthogonalize_groups / clear_orthogonalize_groups
    - 全量 Gram-Schmidt 正交化的数学性质
    - 分组正交化的独立性
    - NaN 处理行为

运行方式：
    python test_mf_orthogonalize.py
"""

import sys
import math
import unittest
import numpy as np

sys.path.insert(0, '/Users/regan/quant/hikyuu')
from hikyuu import (
    sm, Query, Datetime, hikyuu_init,
    MA, EMA, AMA, CLOSE, ROCR,
    MF_EqualWeight,
)

hikyuu_init('/Users/regan/.hikyuu/hikyuu.ini', ignore_preload=True)


def _is_nan(v):
    try:
        return math.isnan(v)
    except (TypeError, ValueError):
        return True


def _inner_product(a, b):
    """计算两个列表在两者均有效位置上的内积"""
    total = 0.0
    for x, y in zip(a, b):
        if not _is_nan(x) and not _is_nan(y):
            total += x * y
    return total


def _get_cross_values(mf, date, ind_name):
    """获取指定日期、指定因子的截面值列表（按股票代码排序，保持稳定顺序）"""
    cross = mf.get_src_scores(date, ind_name)
    # 按 market_code 排序，保证不同 mf 实例间顺序一致
    cross_sorted = sorted(cross, key=lambda sc: sc.stock.market_code)
    return [sc.value for sc in cross_sorted]


# ============================================================
# 1. 接口读写测试
# ============================================================
class TestOrthogonalizeParamReadWrite(unittest.TestCase):
    """测试正交化参数的读写接口"""

    def setUp(self):
        self.stks = [sm['sz000002'], sm['sh600004'], sm['sz000001'], sm['sz000004']]
        self.ref_stk = sm['sh000001']
        self.query = Query(-30)
        self.inds = [MA(CLOSE()), EMA(CLOSE()), AMA(CLOSE())]
        self.mf = MF_EqualWeight(self.inds, self.stks, self.query, self.ref_stk)

    def test_default_orthogonalize_is_false(self):
        """默认情况下正交化应为关闭状态"""
        self.assertFalse(self.mf.get_orthogonalize())

    def test_set_orthogonalize_true(self):
        """set_orthogonalize(True) 后 get_orthogonalize() 应返回 True"""
        self.mf.set_orthogonalize(True)
        self.assertTrue(self.mf.get_orthogonalize())

    def test_set_orthogonalize_false(self):
        """set_orthogonalize(False) 后 get_orthogonalize() 应返回 False"""
        self.mf.set_orthogonalize(True)
        self.mf.set_orthogonalize(False)
        self.assertFalse(self.mf.get_orthogonalize())

    def test_default_groups_is_empty(self):
        """默认情况下正交化分组应为空列表"""
        groups = self.mf.get_orthogonalize_groups()
        self.assertEqual(len(groups), 0)

    def test_set_orthogonalize_groups_enables_orthogonalize(self):
        """set_orthogonalize_groups 后应自动启用正交化"""
        ind_names = [ind.name for ind in self.inds]
        self.mf.set_orthogonalize_groups([[ind_names[0], ind_names[1]]])
        self.assertTrue(self.mf.get_orthogonalize())

    def test_set_and_get_groups(self):
        """set_orthogonalize_groups 后 get_orthogonalize_groups 应返回相同分组"""
        ind_names = [ind.name for ind in self.inds]
        groups = [[ind_names[0], ind_names[1]], [ind_names[2]]]
        self.mf.set_orthogonalize_groups(groups)
        got = self.mf.get_orthogonalize_groups()
        self.assertEqual(len(got), 2)
        self.assertEqual(list(got[0]), [ind_names[0], ind_names[1]])
        self.assertEqual(list(got[1]), [ind_names[2]])

    def test_clear_orthogonalize_groups(self):
        """clear_orthogonalize_groups 后分组应为空"""
        ind_names = [ind.name for ind in self.inds]
        self.mf.set_orthogonalize_groups([[ind_names[0], ind_names[1]]])
        self.mf.clear_orthogonalize_groups()
        groups = self.mf.get_orthogonalize_groups()
        self.assertEqual(len(groups), 0)

    def test_set_param_orthogonalize(self):
        """通过 set_param 也可以控制正交化开关"""
        self.mf.set_param('orthogonalize', True)
        self.assertTrue(self.mf.get_orthogonalize())
        self.mf.set_param('orthogonalize', False)
        self.assertFalse(self.mf.get_orthogonalize())


# ============================================================
# 2. 全量正交化数学性质验证
# ============================================================
class TestOrthogonalizeAllFactorsMath(unittest.TestCase):
    """验证全量正交化后的数学性质"""

    def setUp(self):
        self.stks = [sm['sh600004'], sm['sz000002'], sm['sz000001'], sm['sz000004']]
        self.ref_stk = sm['sh000001']
        self.query = Query(-60)
        ref_k = self.ref_stk.get_kdata(self.query)
        self.ref_dates = ref_k.get_datetime_list()
        self.ndays = 5
        self.ind_ma  = MA(ROCR(CLOSE(), self.ndays))
        self.ind_ema = EMA(ROCR(CLOSE(), self.ndays))
        self.ind_ama = AMA(ROCR(CLOSE(), self.ndays))
        self.inds = [self.ind_ma, self.ind_ema, self.ind_ama]

    def _make_mf(self, orthogonalize=False):
        mf = MF_EqualWeight(self.inds, self.stks, self.query, self.ref_stk, self.ndays)
        mf.set_orthogonalize(orthogonalize)
        return mf

    def test_first_factor_unchanged_after_orthogonalize(self):
        """正交化后第一个因子（基准）应保持不变"""
        mf_no  = self._make_mf(orthogonalize=False)
        mf_yes = self._make_mf(orthogonalize=True)

        ind_name = self.ind_ma.name
        test_date = self.ref_dates[-1]

        vals_no  = _get_cross_values(mf_no,  test_date, ind_name)
        vals_yes = _get_cross_values(mf_yes, test_date, ind_name)

        self.assertEqual(len(vals_no), len(vals_yes))
        for i, (v_no, v_yes) in enumerate(zip(vals_no, vals_yes)):
            if not _is_nan(v_no) and not _is_nan(v_yes):
                self.assertAlmostEqual(
                    v_no, v_yes, places=8,
                    msg=f"第一个因子在正交化后第{i}位值发生了变化"
                )

    def test_orthogonalized_factors_are_orthogonal(self):
        """正交化后，任意两个因子在有效截面上的内积应接近 0"""
        mf = self._make_mf(orthogonalize=True)

        # 取多个日期验证
        for test_date in self.ref_dates[-5:]:
            vals_ma  = _get_cross_values(mf, test_date, self.ind_ma.name)
            vals_ema = _get_cross_values(mf, test_date, self.ind_ema.name)
            vals_ama = _get_cross_values(mf, test_date, self.ind_ama.name)

            ip_ma_ema = _inner_product(vals_ma, vals_ema)
            ip_ma_ama = _inner_product(vals_ma, vals_ama)
            ip_ema_ama = _inner_product(vals_ema, vals_ama)

            self.assertAlmostEqual(
                ip_ma_ema, 0.0, places=8,
                msg=f"{test_date}: MA 与 EMA 正交化后内积不为 0: {ip_ma_ema}"
            )
            self.assertAlmostEqual(
                ip_ma_ama, 0.0, places=8,
                msg=f"{test_date}: MA 与 AMA 正交化后内积不为 0: {ip_ma_ama}"
            )
            self.assertAlmostEqual(
                ip_ema_ama, 0.0, places=8,
                msg=f"{test_date}: EMA 与 AMA 正交化后内积不为 0: {ip_ema_ama}"
            )

    def test_without_orthogonalize_factors_are_not_orthogonal(self):
        """未正交化时，因子之间通常不正交（内积不为 0）"""
        mf = self._make_mf(orthogonalize=False)
        test_date = self.ref_dates[-1]

        vals_ma  = _get_cross_values(mf, test_date, self.ind_ma.name)
        vals_ema = _get_cross_values(mf, test_date, self.ind_ema.name)

        ip = _inner_product(vals_ma, vals_ema)
        # MA 和 EMA 高度相关，内积通常不为 0
        self.assertNotAlmostEqual(
            ip, 0.0, places=3,
            msg="未正交化时 MA 与 EMA 内积意外为 0，测试前提不成立"
        )

    def test_orthogonalize_changes_non_first_factors(self):
        """正交化后，非第一个因子的值应发生变化"""
        mf_no  = self._make_mf(orthogonalize=False)
        mf_yes = self._make_mf(orthogonalize=True)

        test_date = self.ref_dates[-1]
        ind_name = self.ind_ema.name  # 第二个因子

        vals_no  = _get_cross_values(mf_no,  test_date, ind_name)
        vals_yes = _get_cross_values(mf_yes, test_date, ind_name)

        # 至少有一个有效值发生了变化
        changed = any(
            abs(v_no - v_yes) > 1e-10
            for v_no, v_yes in zip(vals_no, vals_yes)
            if not _is_nan(v_no) and not _is_nan(v_yes)
        )
        self.assertTrue(changed, "正交化后第二个因子的值未发生变化")


# ============================================================
# 3. 分组正交化测试
# ============================================================
class TestOrthogonalizeGroups(unittest.TestCase):
    """测试分组正交化的独立性"""

    def setUp(self):
        self.stks = [sm['sh600004'], sm['sz000002'], sm['sz000001'], sm['sz000004']]
        self.ref_stk = sm['sh000001']
        self.query = Query(-60)
        ref_k = self.ref_stk.get_kdata(self.query)
        self.ref_dates = ref_k.get_datetime_list()
        self.ndays = 5
        self.ind_ma  = MA(ROCR(CLOSE(), self.ndays))
        self.ind_ema = EMA(ROCR(CLOSE(), self.ndays))
        self.ind_ama = AMA(ROCR(CLOSE(), self.ndays))
        self.inds = [self.ind_ma, self.ind_ema, self.ind_ama]

    def test_intra_group_orthogonal(self):
        """同组内的因子正交化后内积应接近 0"""
        mf = MF_EqualWeight(self.inds, self.stks, self.query, self.ref_stk, self.ndays)
        # MA 和 EMA 一组，AMA 单独（不参与正交化）
        mf.set_orthogonalize_groups([
            [self.ind_ma.name, self.ind_ema.name]
        ])

        for test_date in self.ref_dates[-5:]:
            vals_ma  = _get_cross_values(mf, test_date, self.ind_ma.name)
            vals_ema = _get_cross_values(mf, test_date, self.ind_ema.name)
            ip = _inner_product(vals_ma, vals_ema)
            self.assertAlmostEqual(
                ip, 0.0, places=8,
                msg=f"{test_date}: 同组 MA 与 EMA 正交化后内积不为 0: {ip}"
            )

    def test_inter_group_not_forced_orthogonal(self):
        """不同组的因子之间不做正交化处理，内积通常不为 0"""
        mf = MF_EqualWeight(self.inds, self.stks, self.query, self.ref_stk, self.ndays)
        # MA/EMA 一组，AMA 单独一组
        mf.set_orthogonalize_groups([
            [self.ind_ma.name, self.ind_ema.name],
            [self.ind_ama.name]
        ])

        test_date = self.ref_dates[-1]
        vals_ma  = _get_cross_values(mf, test_date, self.ind_ma.name)
        vals_ama = _get_cross_values(mf, test_date, self.ind_ama.name)

        # MA 和 AMA 不在同一组，不做正交化，内积通常不为 0
        ip = _inner_product(vals_ma, vals_ama)
        # 这里只验证 AMA 的值与未正交化时相同（即 AMA 未被修改）
        mf_no = MF_EqualWeight(self.inds, self.stks, self.query, self.ref_stk, self.ndays)
        vals_ama_no = _get_cross_values(mf_no, test_date, self.ind_ama.name)

        for v, v_no in zip(vals_ama, vals_ama_no):
            if not _is_nan(v) and not _is_nan(v_no):
                self.assertAlmostEqual(
                    v, v_no, places=8,
                    msg="单独分组的 AMA 因子值被意外修改"
                )

    def test_ungrouped_factor_unchanged(self):
        """未出现在任何分组中的因子不参与正交化，值应保持不变"""
        mf_group = MF_EqualWeight(self.inds, self.stks, self.query, self.ref_stk, self.ndays)
        # 只对 MA/EMA 正交化，AMA 不在任何分组中
        mf_group.set_orthogonalize_groups([
            [self.ind_ma.name, self.ind_ema.name]
        ])

        mf_no = MF_EqualWeight(self.inds, self.stks, self.query, self.ref_stk, self.ndays)

        test_date = self.ref_dates[-1]
        vals_ama_group = _get_cross_values(mf_group, test_date, self.ind_ama.name)
        vals_ama_no    = _get_cross_values(mf_no,    test_date, self.ind_ama.name)

        for v_g, v_n in zip(vals_ama_group, vals_ama_no):
            if not _is_nan(v_g) and not _is_nan(v_n):
                self.assertAlmostEqual(
                    v_g, v_n, places=8,
                    msg="未分组的 AMA 因子值在分组正交化后被意外修改"
                )

    def test_two_groups_independent(self):
        """两组分别正交化，组内正交，组间独立"""
        mf = MF_EqualWeight(self.inds, self.stks, self.query, self.ref_stk, self.ndays)
        # MA/EMA 一组，AMA 单独（单因子组，不做正交化）
        mf.set_orthogonalize_groups([
            [self.ind_ma.name, self.ind_ema.name],
        ])

        test_date = self.ref_dates[-1]

        # 组内：MA 与 EMA 应正交
        vals_ma  = _get_cross_values(mf, test_date, self.ind_ma.name)
        vals_ema = _get_cross_values(mf, test_date, self.ind_ema.name)
        ip_intra = _inner_product(vals_ma, vals_ema)
        self.assertAlmostEqual(ip_intra, 0.0, places=8,
                               msg=f"组内 MA/EMA 内积不为 0: {ip_intra}")

    def test_invalid_factor_name_in_group_skipped(self):
        """分组中包含不存在的因子名称时，应跳过该因子，不影响其他因子"""
        mf = MF_EqualWeight(self.inds, self.stks, self.query, self.ref_stk, self.ndays)
        mf.set_orthogonalize_groups([
            [self.ind_ma.name, "NOT_EXIST_FACTOR_XYZ", self.ind_ema.name]
        ])

        # 不应抛出异常，且有效因子仍可查询
        test_date = self.ref_dates[-1]
        cross = mf.get_src_scores(test_date, self.ind_ma.name)
        self.assertEqual(len(cross), len(self.stks))


# ============================================================
# 4. NaN 处理行为测试
# ============================================================
class TestOrthogonalizeNaNHandling(unittest.TestCase):
    """测试正交化过程中的 NaN 处理行为"""

    def setUp(self):
        self.stks = [sm['sh600004'], sm['sz000002'], sm['sz000001'], sm['sz000004']]
        self.ref_stk = sm['sh000001']
        self.query = Query(-60)
        ref_k = self.ref_stk.get_kdata(self.query)
        self.ref_dates = ref_k.get_datetime_list()
        self.ndays = 5
        self.ind_ma  = MA(ROCR(CLOSE(), self.ndays))
        self.ind_ema = EMA(ROCR(CLOSE(), self.ndays))
        self.inds = [self.ind_ma, self.ind_ema]

    def test_nan_positions_preserved(self):
        """正交化后，原本为 NaN 的位置应仍为 NaN"""
        mf = MF_EqualWeight(self.inds, self.stks, self.query, self.ref_stk, self.ndays)
        mf.set_orthogonalize(True)

        mf_no = MF_EqualWeight(self.inds, self.stks, self.query, self.ref_stk, self.ndays)

        # 取早期日期（MA 有 discard，可能有 NaN）
        for test_date in self.ref_dates[:10]:
            for ind in self.inds:
                vals_no  = _get_cross_values(mf_no, test_date, ind.name)
                vals_yes = _get_cross_values(mf,    test_date, ind.name)

                for i, (v_no, v_yes) in enumerate(zip(vals_no, vals_yes)):
                    if _is_nan(v_no):
                        self.assertTrue(
                            _is_nan(v_yes),
                            msg=f"{test_date} {ind.name} 第{i}位：原本为 NaN，正交化后变为有效值 {v_yes}"
                        )

    def test_valid_positions_remain_valid_after_orthogonalize(self):
        """正交化后，原本有效的位置（两因子均有效）应仍为有效值"""
        mf = MF_EqualWeight(self.inds, self.stks, self.query, self.ref_stk, self.ndays)
        mf.set_orthogonalize(True)

        mf_no = MF_EqualWeight(self.inds, self.stks, self.query, self.ref_stk, self.ndays)

        test_date = self.ref_dates[-1]
        for ind in self.inds:
            vals_no  = _get_cross_values(mf_no, test_date, ind.name)
            vals_yes = _get_cross_values(mf,    test_date, ind.name)

            for i, (v_no, v_yes) in enumerate(zip(vals_no, vals_yes)):
                if not _is_nan(v_no):
                    self.assertFalse(
                        _is_nan(v_yes),
                        msg=f"{test_date} {ind.name} 第{i}位：原本有效，正交化后变为 NaN"
                    )

    def test_orthogonality_holds_on_valid_positions(self):
        """正交化后，在两因子均有效的位置上内积应接近 0"""
        mf = MF_EqualWeight(self.inds, self.stks, self.query, self.ref_stk, self.ndays)
        mf.set_orthogonalize(True)

        for test_date in self.ref_dates[-5:]:
            vals_ma  = _get_cross_values(mf, test_date, self.ind_ma.name)
            vals_ema = _get_cross_values(mf, test_date, self.ind_ema.name)
            ip = _inner_product(vals_ma, vals_ema)
            self.assertAlmostEqual(
                ip, 0.0, places=8,
                msg=f"{test_date}: 正交化后内积不为 0: {ip}"
            )


# ============================================================
# 5. 集成测试：正交化后 get_scores / get_ic 仍正常工作
# ============================================================
class TestOrthogonalizeIntegration(unittest.TestCase):
    """正交化后合成因子的集成测试"""

    def setUp(self):
        self.stks = [sm['sh600004'], sm['sz000002'], sm['sz000001'], sm['sz000004']]
        self.ref_stk = sm['sh000001']
        self.query = Query(-60)
        ref_k = self.ref_stk.get_kdata(self.query)
        self.ref_dates = ref_k.get_datetime_list()
        self.ndays = 5
        self.inds = [
            MA(ROCR(CLOSE(), self.ndays)),
            EMA(ROCR(CLOSE(), self.ndays)),
        ]

    def test_get_scores_works_after_orthogonalize(self):
        """正交化后 get_scores 应正常返回截面数据"""
        mf = MF_EqualWeight(self.inds, self.stks, self.query, self.ref_stk, self.ndays)
        mf.set_orthogonalize(True)

        test_date = self.ref_dates[-1]
        scores = mf.get_scores(test_date)
        self.assertEqual(len(scores), len(self.stks))

    def test_get_ic_works_after_orthogonalize(self):
        """正交化后 get_ic 应正常返回 IC 序列"""
        mf = MF_EqualWeight(
            self.inds, self.stks, self.query, self.ref_stk, self.ndays,
            save_all_factors=True
        )
        mf.set_param('ic_n', self.ndays)
        mf.set_orthogonalize(True)

        ic = mf.get_ic(self.ndays)
        self.assertGreater(len(ic), 0)

    def test_scores_sorted_descending_after_orthogonalize(self):
        """正交化后 get_scores 返回的截面数据应按降序排列"""
        mf = MF_EqualWeight(self.inds, self.stks, self.query, self.ref_stk, self.ndays)
        mf.set_orthogonalize(True)

        test_date = self.ref_dates[-1]
        scores = mf.get_scores(test_date)
        valid = [sc.value for sc in scores if not _is_nan(sc.value)]
        for i in range(len(valid) - 1):
            self.assertGreaterEqual(
                valid[i], valid[i + 1],
                msg=f"正交化后截面数据未按降序排列: [{i}]={valid[i]}, [{i+1}]={valid[i+1]}"
            )

    def test_orthogonalize_changes_merged_scores(self):
        """正交化后合成因子的截面评分应与未正交化时不同"""
        mf_no  = MF_EqualWeight(self.inds, self.stks, self.query, self.ref_stk, self.ndays)
        mf_yes = MF_EqualWeight(self.inds, self.stks, self.query, self.ref_stk, self.ndays)
        mf_yes.set_orthogonalize(True)

        test_date = self.ref_dates[-1]
        scores_no  = {sc.stock.market_code: sc.value for sc in mf_no.get_scores(test_date)}
        scores_yes = {sc.stock.market_code: sc.value for sc in mf_yes.get_scores(test_date)}

        changed = any(
            abs(scores_no[code] - scores_yes[code]) > 1e-10
            for code in scores_no
            if code in scores_yes
            and not _is_nan(scores_no[code])
            and not _is_nan(scores_yes[code])
        )
        self.assertTrue(changed, "正交化后合成因子评分未发生变化")

    def test_clone_preserves_orthogonalize_setting(self):
        """clone 后正交化设置应被保留"""
        mf = MF_EqualWeight(self.inds, self.stks, self.query, self.ref_stk, self.ndays)
        mf.set_orthogonalize(True)
        ind_names = [ind.name for ind in self.inds]
        mf.set_orthogonalize_groups([[ind_names[0], ind_names[1]]])

        mf2 = mf.clone()
        self.assertTrue(mf2.get_orthogonalize())
        groups = mf2.get_orthogonalize_groups()
        self.assertEqual(len(groups), 1)
        self.assertEqual(list(groups[0]), [ind_names[0], ind_names[1]])

    def test_all_dates_orthogonality(self):
        """对所有日期验证正交化后内积接近 0"""
        mf = MF_EqualWeight(self.inds, self.stks, self.query, self.ref_stk, self.ndays)
        mf.set_orthogonalize(True)

        ind0_name = self.inds[0].name
        ind1_name = self.inds[1].name

        for test_date in self.ref_dates:
            vals0 = _get_cross_values(mf, test_date, ind0_name)
            vals1 = _get_cross_values(mf, test_date, ind1_name)
            ip = _inner_product(vals0, vals1)
            self.assertAlmostEqual(
                ip, 0.0, places=8,
                msg=f"{test_date}: 正交化后内积不为 0: {ip}"
            )


if __name__ == '__main__':
    unittest.main(verbosity=2)
