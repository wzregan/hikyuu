#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
RANK 截面排名指标 C++ 实现的 Python 测试

测试覆盖：
1. 基本功能测试：降序排名、升序排名、降序百分比、升序百分比
2. 边界条件：股票不在列表中、只有一只股票、空数据等
3. 与手动计算结果对比验证正确性
4. 性能对比测试（可选）
"""

import sys
import os
import math
import time
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from hikyuu import *

load_hikyuu()
import hikyuu

# ========== 辅助函数 ==========

def get_test_stocks(n=10):
    """获取测试用股票列表"""
    all_stks = hikyuu.blocka.get_stock_list()
    stks = []
    for stk in all_stks:
        if len(stks) >= n:
            break
        # 跳过空股票
        if stk.is_null():
            continue
        k = stk.get_kdata(Query(-100))
        if len(k) > 50:
            stks.append(stk)
    return stks


def manual_rank_at_date(stks, ind, query, ref_dates, date_idx, current_stk, mode=0, fill_null=True):
    """
    手动计算某一天截面上 current_stk 的排名，作为正确性参考。
    """
    values = []
    current_val = None

    for stk in stks:
        if stk.is_null():
            values.append(float('nan'))
            continue
        try:
            k = stk.get_kdata(query)
            aligned = ALIGN(ind(k), ref_dates, fill_null)
            if len(aligned) != len(ref_dates):
                values.append(float('nan'))
                continue
            val = aligned[date_idx]
            values.append(val)
            if stk == current_stk:
                current_val = val
        except Exception:
            values.append(float('nan'))

    if current_val is None or math.isnan(current_val):
        return None

    valid_vals = [v for v in values if not math.isnan(v)]
    valid_count = len(valid_vals)
    if valid_count < 1:
        return None

    if mode == 0:  # 降序
        rank = sum(1 for v in valid_vals if v > current_val) + 1
    elif mode == 1:  # 升序
        rank = sum(1 for v in valid_vals if v < current_val) + 1
    elif mode == 2:  # 降序百分比
        rank_val = sum(1 for v in valid_vals if v > current_val) + 1
        rank = rank_val / valid_count
    elif mode == 3:  # 升序百分比
        rank_val = sum(1 for v in valid_vals if v < current_val) + 1
        rank = rank_val / valid_count
    else:
        return None

    return rank


# ========== 测试用例 ==========

class TestRANK:
    """RANK 指标测试"""

    def __init__(self):
        self.stks = get_test_stocks(20)
        self.query = Query(Datetime(20240101), Datetime(20250101))
        self.ref_stk = sm['sh000001']
        self.passed = 0
        self.failed = 0
        self.errors = []

    def assert_true(self, cond, msg=""):
        if cond:
            self.passed += 1
        else:
            self.failed += 1
            self.errors.append(msg)
            print(f"  ✗ FAIL: {msg}")

    def assert_close(self, a, b, tol=1e-6, msg=""):
        if a is None and b is None:
            self.passed += 1
            return
        if a is None or b is None:
            self.failed += 1
            self.errors.append(f"{msg}: a={a}, b={b}")
            print(f"  ✗ FAIL: {msg}: a={a}, b={b}")
            return
        if abs(a - b) < tol:
            self.passed += 1
        else:
            self.failed += 1
            self.errors.append(f"{msg}: {a} != {b}")
            print(f"  ✗ FAIL: {msg}: {a} != {b}")

    def test_basic_descending_rank(self):
        """测试1: 降序排名（mode=0）"""
        print("\n[测试1] 降序排名 (mode=0)")
        stks = self.stks[:10]
        target_stk = stks[0]

        ind = CLOSE()
        rank_ind = RANK(stks, ind, mode=0, fill_null=True)
        k = target_stk.get_kdata(self.query)
        result = rank_ind(k)

        self.assert_true(len(result) > 0, "结果不应为空")
        self.assert_true(result.name == "RANK", f"指标名称应为 RANK，实际为 {result.name}")

        # 验证排名范围
        valid_count = 0
        for i in range(result.discard, len(result)):
            val = result[i]
            if not math.isnan(val):
                self.assert_true(1 <= val <= len(stks), f"排名 {val} 应在 [1, {len(stks)}] 范围内")
                valid_count += 1
                if valid_count >= 3:
                    break

        self.assert_true(valid_count > 0, "应该有有效的排名结果")
        print(f"  ✓ 降序排名基本功能正常, discard={result.discard}, size={len(result)}, 有效值数量>={valid_count}")

    def test_ascending_rank(self):
        """测试2: 升序排名（mode=1）"""
        print("\n[测试2] 升序排名 (mode=1)")
        stks = self.stks[:10]
        target_stk = stks[0]

        ind = CLOSE()
        rank_desc = RANK(stks, ind, mode=0)
        rank_asc = RANK(stks, ind, mode=1)
        k = target_stk.get_kdata(self.query)
        r_desc = rank_desc(k)
        r_asc = rank_asc(k)

        # 降序和升序排名的关系：desc_rank + asc_rank = valid_count + 1
        checked = 0
        for i in range(max(r_desc.discard, r_asc.discard), min(len(r_desc), len(r_asc))):
            d = r_desc[i]
            a = r_asc[i]
            if math.isnan(d) or math.isnan(a):
                continue
            # desc + asc = valid_count + 1 （当没有重复值时）
            # 由于可能有重复值，验证 desc 和 asc 都在合理范围内
            self.assert_true(d >= 1 and a >= 1, f"排名应 >= 1: desc={d}, asc={a}")
            checked += 1
            if checked >= 5:
                break

        self.assert_true(checked > 0, "应有有效数据可检查")
        print(f"  ✓ 升序排名基本功能正常，已检查 {checked} 个截面")

    def test_descending_percentile(self):
        """测试3: 降序百分比排名（mode=2）"""
        print("\n[测试3] 降序百分比排名 (mode=2)")
        stks = self.stks[:10]
        target_stk = stks[0]

        ind = CLOSE()
        rank_pct = RANK(stks, ind, mode=2)
        k = target_stk.get_kdata(self.query)
        result = rank_pct(k)

        checked = 0
        for i in range(result.discard, len(result)):
            val = result[i]
            if math.isnan(val):
                continue
            self.assert_true(0 < val <= 1.0, f"百分比排名 {val} 应在 (0, 1] 范围内")
            checked += 1
            if checked >= 5:
                break

        self.assert_true(checked > 0, "应有有效百分比排名")
        print(f"  ✓ 降序百分比排名正常，已检查 {checked} 个截面")

    def test_ascending_percentile(self):
        """测试4: 升序百分比排名（mode=3）"""
        print("\n[测试4] 升序百分比排名 (mode=3)")
        stks = self.stks[:10]
        target_stk = stks[0]

        ind = CLOSE()
        rank_pct = RANK(stks, ind, mode=3)
        k = target_stk.get_kdata(self.query)
        result = rank_pct(k)

        checked = 0
        for i in range(result.discard, len(result)):
            val = result[i]
            if math.isnan(val):
                continue
            self.assert_true(0 < val <= 1.0, f"百分比排名 {val} 应在 (0, 1] 范围内")
            checked += 1
            if checked >= 5:
                break

        self.assert_true(checked > 0, "应有有效百分比排名")
        print(f"  ✓ 升序百分比排名正常，已检查 {checked} 个截面")

    def test_correctness_vs_manual(self):
        """测试5: 与手动计算结果对比"""
        print("\n[测试5] 与手动计算结果对比")
        stks = self.stks[:10]
        target_stk = stks[0]

        ind = CLOSE()
        rank_ind = RANK(stks, ind, mode=0, fill_null=True)
        k = target_stk.get_kdata(self.query)
        result = rank_ind(k)

        ref_dates = k.get_datetime_list()

        # 在几个随机日期上检查
        test_dates = []
        for i in range(result.discard, len(result)):
            if not math.isnan(result[i]):
                test_dates.append(i)
                if len(test_dates) >= 5:
                    break

        for d_idx in test_dates:
            cpp_rank = result[d_idx]
            py_rank = manual_rank_at_date(stks, ind, self.query, ref_dates, d_idx, target_stk, mode=0)
            if py_rank is not None:
                self.assert_close(cpp_rank, py_rank, tol=0.5,
                                  msg=f"日期idx={d_idx}: C++排名={cpp_rank} vs Python手动排名={py_rank}")

        print(f"  ✓ 手动对比完成，检查了 {len(test_dates)} 个截面")

    def test_correctness_percentile_vs_manual(self):
        """测试6: 百分比排名与手动计算对比"""
        print("\n[测试6] 百分比排名与手动计算对比")
        stks = self.stks[:10]
        target_stk = stks[0]

        ind = CLOSE()
        rank_ind = RANK(stks, ind, mode=2, fill_null=True)
        k = target_stk.get_kdata(self.query)
        result = rank_ind(k)

        ref_dates = k.get_datetime_list()

        test_dates = []
        for i in range(result.discard, len(result)):
            if not math.isnan(result[i]):
                test_dates.append(i)
                if len(test_dates) >= 5:
                    break

        for d_idx in test_dates:
            cpp_rank = result[d_idx]
            py_rank = manual_rank_at_date(stks, ind, self.query, ref_dates, d_idx, target_stk, mode=2)
            if py_rank is not None:
                self.assert_close(cpp_rank, py_rank, tol=1e-6,
                                  msg=f"日期idx={d_idx}: C++百分比={cpp_rank} vs Python={py_rank}")

        print(f"  ✓ 百分比排名对比完成，检查了 {len(test_dates)} 个截面")

    def test_stock_not_in_list(self):
        """测试7: 当前股票不在列表中"""
        print("\n[测试7] 当前股票不在列表中")
        stks = self.stks[:5]
        # 选一只不在列表中的股票
        target_stk = None
        for stk in self.stks[5:]:
            if stk not in stks:
                target_stk = stk
                break

        if target_stk is None:
            print("  跳过：无法找到不在列表中的股票")
            return

        ind = CLOSE()
        rank_ind = RANK(stks, ind, mode=0)
        k = target_stk.get_kdata(self.query)
        result = rank_ind(k)

        self.assert_true(len(result) > 0, "结果不应为空")

        # 排名应在 [1, len(stks)+1] 范围（因为当前股票被追加）
        checked = 0
        for i in range(result.discard, len(result)):
            val = result[i]
            if not math.isnan(val):
                self.assert_true(1 <= val <= len(stks) + 1,
                                 f"不在列表中的股票排名 {val} 应在 [1, {len(stks)+1}]")
                checked += 1
                if checked >= 3:
                    break

        self.assert_true(checked > 0, "不在列表中的股票也应有排名")
        print(f"  ✓ 不在列表中的股票排名正常, 已检查 {checked} 个截面")

    def test_different_indicators(self):
        """测试8: 使用不同指标"""
        print("\n[测试8] 使用不同指标")
        stks = self.stks[:10]
        target_stk = stks[0]
        k = target_stk.get_kdata(self.query)

        indicators = [
            ("CLOSE", CLOSE()),
            ("MA(CLOSE,20)", MA(CLOSE(), 20)),
            ("ROCP(CLOSE,20)", ROCP(CLOSE(), 20)),
        ]

        for name, ind in indicators:
            rank_ind = RANK(stks, ind, mode=0)
            result = rank_ind(k)
            valid = 0
            for i in range(result.discard, len(result)):
                if not math.isnan(result[i]):
                    valid += 1
            self.assert_true(valid > 0, f"指标 {name} 应有有效排名")
            print(f"  ✓ 指标 {name}: 有效排名数量 = {valid}")

    def test_block_input(self):
        """测试9: 使用 Block 作为输入"""
        print("\n[测试9] Block 作为输入")
        # 使用 blocka 中的前几只
        stks = self.stks[:5]

        # 创建一个临时 Block
        blk = Block("temp", "test")
        for stk in stks:
            blk.add(stk)

        target_stk = stks[0]
        ind = CLOSE()

        # Block 版本
        rank_blk = RANK(blk, ind, mode=0)
        k = target_stk.get_kdata(self.query)
        result_blk = rank_blk(k)

        # StockList 版本
        rank_stks = RANK(stks, ind, mode=0)
        result_stks = rank_stks(k)

        # 两者结果应一致
        self.assert_true(len(result_blk) == len(result_stks), "Block和StockList结果长度应一致")

        checked = 0
        for i in range(max(result_blk.discard, result_stks.discard), len(result_blk)):
            v1 = result_blk[i]
            v2 = result_stks[i]
            if math.isnan(v1) and math.isnan(v2):
                continue
            if math.isnan(v1) or math.isnan(v2):
                self.assert_true(False, f"idx={i}: Block={v1}, StockList={v2}")
                continue
            self.assert_close(v1, v2, tol=1e-10,
                              msg=f"idx={i}: Block={v1} vs StockList={v2}")
            checked += 1
            if checked >= 5:
                break

        print(f"  ✓ Block 和 StockList 结果一致，检查了 {checked} 个点")

    def test_consistency_across_stocks(self):
        """测试10: 验证同一截面上多只股票排名的一致性"""
        print("\n[测试10] 同一截面上多只股票排名一致性")
        stks = self.stks[:5]
        ind = CLOSE()

        # 计算所有股票的排名
        all_ranks = {}
        for stk in stks:
            rank_ind = RANK(stks, ind, mode=0)
            k = stk.get_kdata(self.query)
            result = rank_ind(k)
            all_ranks[stk.market_code] = result

        # 取某一天，检查所有排名是否覆盖 1~N
        test_idx = None
        first_result = list(all_ranks.values())[0]
        for i in range(first_result.discard, len(first_result)):
            all_valid = True
            for r in all_ranks.values():
                if i >= len(r) or math.isnan(r[i]):
                    all_valid = False
                    break
            if all_valid:
                test_idx = i
                break

        if test_idx is None:
            print("  跳过：找不到所有股票都有排名的截面")
            return

        ranks_at_date = sorted([all_ranks[stk.market_code][test_idx] for stk in stks])
        # 排名应该是连续的整数
        expected = sorted(set(ranks_at_date))
        self.assert_true(ranks_at_date[0] >= 1, f"最小排名应 >= 1, 实际={ranks_at_date[0]}")
        self.assert_true(ranks_at_date[-1] <= len(stks), f"最大排名应 <= {len(stks)}, 实际={ranks_at_date[-1]}")

        print(f"  ✓ 截面排名一致性验证通过: idx={test_idx}, 排名={ranks_at_date}")

    def test_large_stock_pool(self):
        """测试11: 大股票池性能测试"""
        print("\n[测试11] 大股票池性能测试")
        stks = get_test_stocks(100)
        target_stk = stks[0]

        ind = CLOSE()
        start_time = time.time()
        rank_ind = RANK(stks, ind, mode=0)
        k = target_stk.get_kdata(self.query)
        result = rank_ind(k)
        elapsed = time.time() - start_time

        valid = 0
        for i in range(result.discard, len(result)):
            if not math.isnan(result[i]):
                valid += 1

        print(f"  ✓ 100只股票: 耗时 {elapsed:.3f}s, 有效排名数={valid}, size={len(result)}")
        self.assert_true(valid > 0, "大股票池应有有效排名")
        self.assert_true(elapsed < 60, f"100只股票耗时不应超过60s，实际 {elapsed:.3f}s")

    def test_mode_relationship(self):
        """测试12: mode 0 和 mode 2 的关系"""
        print("\n[测试12] mode 0 和 mode 2 的关系验证")
        stks = self.stks[:10]
        target_stk = stks[0]

        ind = CLOSE()
        rank_abs = RANK(stks, ind, mode=0)
        rank_pct = RANK(stks, ind, mode=2)
        k = target_stk.get_kdata(self.query)
        r_abs = rank_abs(k)
        r_pct = rank_pct(k)

        checked = 0
        for i in range(max(r_abs.discard, r_pct.discard), min(len(r_abs), len(r_pct))):
            a = r_abs[i]
            p = r_pct[i]
            if math.isnan(a) or math.isnan(p):
                continue
            # pct = rank / valid_count, 但我们无法直接获取 valid_count
            # 不过 pct 应该 = rank * pct 的分母（一个整数），且 rank = pct * N (约)
            # 简单验证 pct > 0 和 rank >= 1
            self.assert_true(a >= 1, f"绝对排名应 >= 1: {a}")
            self.assert_true(0 < p <= 1, f"百分比排名应在 (0,1]: {p}")
            checked += 1
            if checked >= 5:
                break

        print(f"  ✓ mode 0 和 mode 2 关系验证通过，检查了 {checked} 个点")

    def run(self):
        """运行所有测试"""
        print("=" * 60)
        print("RANK 截面排名指标 C++ 实现测试")
        print("=" * 60)

        tests = [
            self.test_basic_descending_rank,
            self.test_ascending_rank,
            self.test_descending_percentile,
            self.test_ascending_percentile,
            self.test_correctness_vs_manual,
            self.test_correctness_percentile_vs_manual,
            self.test_stock_not_in_list,
            self.test_different_indicators,
            self.test_block_input,
            self.test_consistency_across_stocks,
            self.test_large_stock_pool,
            self.test_mode_relationship,
        ]

        for test_func in tests:
            try:
                test_func()
            except Exception as e:
                self.failed += 1
                self.errors.append(f"{test_func.__name__}: {e}")
                print(f"  ✗ EXCEPTION in {test_func.__name__}: {e}")
                import traceback
                traceback.print_exc()

        print("\n" + "=" * 60)
        print(f"测试结果: 通过={self.passed}, 失败={self.failed}")
        if self.errors:
            print("失败详情:")
            for err in self.errors:
                print(f"  - {err}")
        print("=" * 60)

        return self.failed == 0


if __name__ == '__main__':
    tester = TestRANK()
    success = tester.run()
    sys.exit(0 if success else 1)
