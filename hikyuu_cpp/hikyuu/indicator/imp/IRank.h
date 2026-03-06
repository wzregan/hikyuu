/*
 *  Copyright (c) 2024 hikyuu.org
 *
 *  Created on: 2024-03-10
 *      Author: fasiondog
 */

#pragma once

#include "../Indicator.h"

namespace hku {

/**
 * @brief 截面排名指标实现
 *
 * 在每个交易日的截面上，计算当前股票的指标值在指定证券列表中的排名。
 */
class IRank : public IndicatorImp {
public:
    IRank();
    IRank(const StockList& stks, int mode, bool fill_null);
    virtual ~IRank();

    virtual void _checkParam(const string& name) const override;
    virtual void _calculate(const Indicator& data) override;
    virtual IndicatorImpPtr _clone() override;

    virtual bool selfAlike(const IndicatorImp& other) const noexcept override;

private:
    StockList m_stks;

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
    }
#endif
};

}  // namespace hku
