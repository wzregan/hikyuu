/*
 *  Copyright (c) 2024 hikyuu.org
 *
 *  Created on: 2024-03-07
 *      Author: fasiondog
 */

#pragma once

#include <functional>
#include <unordered_map>
#include <vector>
#include "../Indicator.h"

namespace hku {

/**
 * @brief 行业中性化指标实现
 *
 * 支持两种中性化方法：
 * - method=0: 去均值法（demean）—— result = x - mean(x within group g)
 * - method=1: 回归残差法（regression）—— 使用 Eigen 构建 OLS 回归模型
 *   设计矩阵 X = [截距 | 行业dummy | 额外连续变量...]
 *   y = Xβ + ε，result = ε
 *   当额外变量为空时，OLS残差与demean等价；
 *   支持传入额外连续变量（如 ln(市值)）进行多因子中性化。
 *
 * 支持二级行业和申万一级行业两种分组级别。
 * 行业信息从 DAILY_INFO 的 industry 字段获取（即 daily_info.db 中的 bak_basic 表）。
 */
class IIndNeutralize : public IndicatorImp {
public:
    IIndNeutralize();
    IIndNeutralize(const StockList& stks, int level, int method, bool fill_null,
                   const string& db_path, const std::vector<Indicator>& extra_vars = {});
    virtual ~IIndNeutralize();

    virtual void _checkParam(const string& name) const override;
    virtual void _calculate(const Indicator& data) override;
    virtual IndicatorImpPtr _clone() override;

    virtual bool selfAlike(const IndicatorImp& other) const noexcept override;

    /** 将二级行业名称映射为申万一级行业名称 */
    static std::string mapToSW1(const std::string& sub_industry);

private:
    /** 去均值法（demean）实现 */
    void _calculate_demean(price_t* dst, size_t days_total, size_t total_stk_count,
                           int current_idx, const std::vector<Indicator>& all_values,
                           const std::vector<Indicator>& all_industries,
                           const std::unordered_map<uint64_t, int>& hash_to_group,
                           const std::function<uint64_t(price_t)>& double_to_bits);

    /** 回归残差法（regression）实现 —— 使用 Eigen 做 OLS 回归 */
    void _calculate_regression(
      price_t* dst, size_t days_total, size_t total_stk_count, int current_idx,
      const std::vector<Indicator>& all_values,
      const std::vector<Indicator>& all_industries,
      const std::unordered_map<uint64_t, int>& hash_to_group,
      const std::function<uint64_t(price_t)>& double_to_bits,
      int num_groups,
      const std::vector<std::vector<Indicator>>& all_extra_vars);

private:
    StockList m_stks;
    std::string m_db_path;
    std::vector<Indicator> m_extra_vars;  // 额外回归变量（如 ln(市值)）

//============================================
// 序列化支持
//============================================
#if HKU_SUPPORT_SERIALIZATION
private:
    friend class boost::serialization::access;
    template <class Archive>
    void serialize(Archive& ar, const unsigned int version) {
        ar& BOOST_SERIALIZATION_BASE_OBJECT_NVP(IndicatorImp);
        ar& BOOST_SERIALIZATION_NVP(m_stks);
        ar& BOOST_SERIALIZATION_NVP(m_db_path);
    }
#endif
};

}  // namespace hku
