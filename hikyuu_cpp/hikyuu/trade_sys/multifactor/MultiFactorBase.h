/*
 *  Copyright (c) 2024 hikyuu.org
 *
 *  Created on: 2024-03-12
 *      Author: fasiondog
 */

#pragma once

#include "hikyuu/KData.h"
#include "ScoresFilterBase.h"
#include "buildin_norm.h"

namespace hku {

/**
 * 合成多因子，当只有一个因子时相当于简易的评分板
 * @ingroup MultiFactor
 */
class HKU_API MultiFactorBase : public enable_shared_from_this<MultiFactorBase> {
    PARAMETER_SUPPORT_WITH_CHECK

public:
    typedef Indicator::value_t value_t;
    friend HKU_API std::ostream& operator<<(std::ostream&, const MultiFactorBase&);

public:
    MultiFactorBase();
    explicit MultiFactorBase(const string& name);
    MultiFactorBase(const IndicatorList& inds, const StockList& stks, const KQuery& query,
                    const Stock& ref_stk, const string& name, int ic_n, bool spearman, int mode,
                    bool save_all_factors);
    MultiFactorBase(const MultiFactorBase&);
    virtual ~MultiFactorBase() = default;

    /** 获取名称 */
    const string& name() const {
        return m_name;
    }

    /** 设置名称 */
    void name(const string& name) {
        m_name = name;
    }

    /** 获取参考日期列表 */
    const DatetimeList& getDatetimeList();

    /** 获取查询范围 */
    const KQuery& getQuery() const {
        return m_query;
    }

    /** 设置查询范围 */
    void setQuery(const KQuery& query);

    /** 获取参考证券 */
    const Stock& getRefStock() const {
        return m_ref_stk;
    }

    /** 设置参考证券 */
    void setRefStock(const Stock& stk);

    /** 获取证券列表 */
    const StockList& getStockList() const {
        return m_stks;
    }

    /** 设置计算范围证券列表 */
    void setStockList(const StockList& stks);

    /** 获取证券列表当前证券数量 */
    size_t getStockListNumber() const {
        return m_stks.size();
    }

    /** 获取原始因子公式列表 */
    const IndicatorList& getRefIndicators() const {
        return m_inds;
    }

    /** 设置因子列表 */
    void setRefIndicators(const IndicatorList& inds);

    /** 获取指定证券合成因子 */
    const Indicator& getFactor(const Stock&);

    /**
     * 获取所有证券合成后的新因子，顺序与传入的证券组合相同
     */
    const IndicatorList& getAllFactors();

    /** 获取指定日期截面的所有因子值，已经降序排列 */
    ScoreRecordList getScores(const Datetime&);

    ScoreRecordList getScores(const Datetime& date, size_t start, size_t end = Null<size_t>());

    /**
     * 获取指定日期截面 [start, end] 范围内的因子值（评分）, 并通过filer进行过滤
     * @param date 指定日期
     * @param start 排序起始点
     * @param end 排序起始点(不含该点)
     * @param filter 过滤函数
     */
    ScoreRecordList getScores(const Datetime& date, size_t start, size_t end,
                              std::function<bool(const ScoreRecord&)>&& filter);

    ScoreRecordList getScores(const Datetime& date, size_t start, size_t end,
                              std::function<bool(const Datetime&, const ScoreRecord&)>&& filter);

    ScoreRecordList getScores(const Datetime& date, size_t start, size_t end,
                              const ScoresFilterPtr& filter);

    /** 获取所有截面数据，已按降序排列 */
    const vector<ScoreRecordList>& getAllScores();

    /**
     * 根据原始因子名称获取指定日期的单因子截面数据，已按降序排列
     * @param date 指定日期
     * @param ind_name 原始因子的 name（即 Indicator::name()）
     * @return ScoreRecordList，若名称不存在或日期不存在则返回空列表
     */
    ScoreRecordList getSrcScores(const Datetime& date, const string& ind_name);

    /**
     * 获取合成因子的IC, 长度与参考日期同 (非严格IC模式)
     * @note ndays 对于使用 IC/ICIR 加权的新因子，最好保持好 ic_n 一致，
     *       但对于等权计算的新因子，不一定非要使用 ic_n 计算。
     *       所以，ndays 增加了一个特殊值 0, 表示直接使用 ic_n 参数计算 IC
     * @param ndays 计算相对 ndays 日收益率的IC值
     */
    Indicator getIC(int ndays = 0);

    /**
     * 获取合成因子的 ICIR
     * @param ir_n 计算 IR 的 n 窗口
     * @param ic_n 计算 IC 的 n 窗口
     */
    Indicator getICIR(int ir_n, int ic_n = 0);

    /**
     * 获取所有处理过的原始因子值（归一化、标准化）。每次都会计算。
     * @note 考虑到内存占用，该数据没有缓存，一般用与测试或者想查看处理过的原始因子值
     * @return vector<IndicatorList>  stks x inds
     */
    vector<IndicatorList> getAllSrcFactors();

    /**
     * 设置因子标准化/归一化操作
     * @param norm 标准化操作
     */
    void setNormalize(NormPtr norm);

    /**
     * 对指定名称的指标应用特定的标准化/归一化、行业中性化、风格因子中性化操作。
     * @note 标准化操作、行业中性化、风格因子中性化彼此无关，可同时指定也可分开指定。
     * @param name 指标名称
     * @param norm 标准化操作
     * @param category 指标所属板块类别(需要中性化指定)
     * @param style_inds 指标风格列表
     */
    void addSpecialNormalize(const string& name, NormalizePtr norm, const string& category = "",
                             const IndicatorList& style_inds = IndicatorList());

    /**
     * 设置是否对多因子进行截面正交化处理（Gram-Schmidt 正交化）
     * @note 正交化在标准化/中性化之后执行，要求因子数量 >= 2。
     *       正交化后各因子两两线性无关，可消除因子间的多重共线性。
     *       因子顺序决定正交化优先级：靠前的因子保持不变，后续因子依次对前面所有因子正交。
     *       若已通过 setOrthogonalizeGroups 设置了分组，则按分组正交；否则所有因子作为一组。
     * @param enable 是否启用正交化，默认 false
     */
    void setOrthogonalize(bool enable) {
        setParam<bool>("orthogonalize", enable);
    }

    /** 获取是否启用正交化 */
    bool getOrthogonalize() const {
        return getParam<bool>("orthogonalize");
    }

    /**
     * 设置因子正交化分组。每个子列表为一组需要相互正交的因子名称，
     * 子列表内因子顺序即为正交化优先级（靠前的因子保持不变）。
     * 不同组之间相互独立，不做正交处理。
     * 未出现在任何分组中的因子不参与正交化。
     * @note 调用此接口后会自动启用正交化（等价于 setOrthogonalize(true)）。
     * @param groups 分组列表，例如 {{"A","B"}, {"C","D","E"}} 表示 A/B 一组，C/D/E 一组
     */
    void setOrthogonalizeGroups(const vector<vector<string>>& groups) {
        m_orthogonalize_groups = groups;
        setParam<bool>("orthogonalize", true);
        m_calculated = false;
    }

    /** 获取因子正交化分组配置 */
    const vector<vector<string>>& getOrthogonalizeGroups() const {
        return m_orthogonalize_groups;
    }

    /** 清除分组配置（恢复为全量正交化模式） */
    void clearOrthogonalizeGroups() {
        m_orthogonalize_groups.clear();
        m_calculated = false;
    }

    void reset();

    typedef std::shared_ptr<MultiFactorBase> MultiFactorPtr;
    MultiFactorPtr clone();

    virtual void _reset() {}
    virtual MultiFactorPtr _clone() = 0;
    virtual IndicatorList _calculate(const vector<IndicatorList>&) = 0;

    bool isPythonObject() const noexcept {
        return m_is_python_object;
    }

    /**
     * 执行计算。默认取结果时，会自动计算。但并行使用mf时，应主动调用该接口
     * @note 因获取scores非常频繁，所以为使用锁。
     * 这样的话，在并行时并不完备。在需要并行计算时可主动调用该接口。
     */
    void calculate();

private:
    void initParam();

    // 构造每个指标构造行业哑变量，以便进行行业中性化处理
    unordered_map<string, PriceList> _buildDummyIndex();

    void _buildIndex(const vector<IndicatorList>& all_stk_inds);  // 计算完成后创建截面索引

    /**
     * 对 all_stk_inds 中的多因子在每个时间截面上执行 Gram-Schmidt 正交化。
     * 正交化在标准化/中性化之后、合成因子计算之前执行。
     * @param all_stk_inds [stk_count x ind_count] 的因子矩阵，原地修改
     * @param groups 正交化分组（因子下标列表的列表）。若为空则对所有因子整体正交化。
     */
    void _orthogonalize(vector<IndicatorList>& all_stk_inds,
                        const vector<vector<size_t>>& groups);

    void _checkData();

protected:
    IndicatorList _getAllReturns(int ndays) const;

protected:
    bool m_is_python_object{false};
    string m_name;
    IndicatorList m_inds;  // 输入的原始因子公式列表
    StockList m_stks;      // 证券组合
    Stock m_ref_stk;       // 指定的参考证券, 仅为对齐日期
    KQuery m_query;        // 计算的日期范围条件

    NormPtr m_norm;                                    // 全局标准化/归一化操作
    unordered_map<string, NormPtr> m_special_norms;    // 对特定指标执行特定的标准化操作
    unordered_map<string, string> m_special_category;  // 对特定指标执行行业中性化时指定的板块分类
    unordered_map<string, IndicatorList>
      m_special_style_inds;  // 对特定指标执行风格因子中性化时指定的风格因子
    vector<vector<string>> m_orthogonalize_groups;  // 正交化分组（因子名称），空表示全量正交化

    // 以下变量为计算后生成
    DatetimeList m_ref_dates;  // 依据参考证券和query计算的参考日期，合成因子和该日期对齐
    unordered_map<Stock, size_t> m_stk_map;  // 证券->合成后因子位置索引
    IndicatorList m_all_factors;             // 保存所有证券合成后的新因子
    unordered_map<Datetime, size_t> m_date_index;
    vector<ScoreRecordList> m_stk_factor_by_date;
    // 单因子截面缓存: ind_name -> vector<ScoreRecordList> (按日期索引)
    unordered_map<string, vector<ScoreRecordList>> m_src_factor_by_date;
    Indicator m_ic;

private:
    std::mutex m_mutex;
    bool m_calculated{false};

//============================================
// 序列化支持
//============================================
#if HKU_SUPPORT_SERIALIZATION
private:
    friend class boost::serialization::access;
    template <class Archive>
    void save(Archive& ar, const unsigned int version) const {
        ar& BOOST_SERIALIZATION_NVP(m_is_python_object);
        ar& BOOST_SERIALIZATION_NVP(m_name);
        ar& BOOST_SERIALIZATION_NVP(m_params);
        ar& BOOST_SERIALIZATION_NVP(m_inds);
        ar& BOOST_SERIALIZATION_NVP(m_stks);
        ar& BOOST_SERIALIZATION_NVP(m_ref_stk);
        ar& BOOST_SERIALIZATION_NVP(m_query);
        ar& BOOST_SERIALIZATION_NVP(m_special_norms);
        ar& BOOST_SERIALIZATION_NVP(m_special_category);
        // 以下不需要保存，加载后重新计算
        // ar& BOOST_SERIALIZATION_NVP(m_stk_map);
        // ar& BOOST_SERIALIZATION_NVP(m_all_factors);
        // ar& BOOST_SERIALIZATION_NVP(m_date_index);
        // ar& BOOST_SERIALIZATION_NVP(m_ic);
        // ar& BOOST_SERIALIZATION_NVP(m_calculated);
        // ar& BOOST_SERIALIZATION_NVP(m_stk_factor_by_date);
    }

    template <class Archive>
    void load(Archive& ar, const unsigned int version) {
        ar& BOOST_SERIALIZATION_NVP(m_is_python_object);
        ar& BOOST_SERIALIZATION_NVP(m_name);
        ar& BOOST_SERIALIZATION_NVP(m_params);
        ar& BOOST_SERIALIZATION_NVP(m_inds);
        ar& BOOST_SERIALIZATION_NVP(m_stks);
        ar& BOOST_SERIALIZATION_NVP(m_ref_stk);
        ar& BOOST_SERIALIZATION_NVP(m_query);
        ar& BOOST_SERIALIZATION_NVP(m_special_norms);
        ar& BOOST_SERIALIZATION_NVP(m_special_category);
        // ar& BOOST_SERIALIZATION_NVP(m_stk_map);
        // ar& BOOST_SERIALIZATION_NVP(m_all_factors);
        // ar& BOOST_SERIALIZATION_NVP(m_date_index);
        // ar& BOOST_SERIALIZATION_NVP(m_ic);
        // ar& BOOST_SERIALIZATION_NVP(m_calculated);
        // ar& BOOST_SERIALIZATION_NVP(m_stk_factor_by_date);
    }

    BOOST_SERIALIZATION_SPLIT_MEMBER()
#endif /* HKU_SUPPORT_SERIALIZATION */
};

#if HKU_SUPPORT_SERIALIZATION
BOOST_SERIALIZATION_ASSUME_ABSTRACT(MultiFactorBase)
#endif

#if HKU_SUPPORT_SERIALIZATION
/**
 * 对于没有私有变量的继承子类，可直接使用该宏定义序列化
 * @code
 * class Drived: public MultiFactorBase {
 *     MULTIFACTOR_NO_PRIVATE_MEMBER_SERIALIZATION
 *
 * public:
 *     Drived();
 *     ...
 * };
 * @endcode
 * @ingroup MultiFactor
 */
#define MULTIFACTOR_NO_PRIVATE_MEMBER_SERIALIZATION               \
private:                                                          \
    friend class boost::serialization::access;                    \
    template <class Archive>                                      \
    void serialize(Archive& ar, const unsigned int version) {     \
        ar& BOOST_SERIALIZATION_BASE_OBJECT_NVP(MultiFactorBase); \
    }
#else
#define MULTIFACTOR_NO_PRIVATE_MEMBER_SERIALIZATION
#endif

typedef std::shared_ptr<MultiFactorBase> FactorPtr;
typedef std::shared_ptr<MultiFactorBase> MultiFactorPtr;
typedef std::shared_ptr<MultiFactorBase> MFPtr;

#define MULTIFACTOR_IMP(classname)             \
public:                                        \
    virtual MultiFactorPtr _clone() override { \
        return std::make_shared<classname>();  \
    }                                          \
    virtual IndicatorList _calculate(const vector<IndicatorList>&) override;

HKU_API std::ostream& operator<<(std::ostream&, const MultiFactorBase&);
HKU_API std::ostream& operator<<(std::ostream&, const MultiFactorPtr&);

}  // namespace hku

#if FMT_VERSION >= 90000
template <>
struct fmt::formatter<hku::MultiFactorBase> : ostream_formatter {};

template <>
struct fmt::formatter<hku::MultiFactorPtr> : ostream_formatter {};
#endif