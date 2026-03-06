/*
 *  Copyright (c) 2024 hikyuu.org
 *
 *  Created on: 2024-03-10
 *      Author: fasiondog
 */

#include "hikyuu/Block.h"
#include "hikyuu/indicator/crt/ALIGN.h"
#include "hikyuu/indicator/crt/KDATA.h"
#include "IRank.h"

#if HKU_SUPPORT_SERIALIZATION
BOOST_CLASS_EXPORT(hku::IRank)
#endif

namespace hku {

IRank::IRank() : IndicatorImp("RANK", 1) {
    m_need_self_alike_compare = true;
    setParam<int>("mode", 0);       // 0-降序排名，1-升序排名，2-降序百分比，3-升序百分比
    setParam<bool>("fill_null", true);
}

IRank::IRank(const StockList& stks, int mode, bool fill_null)
: IndicatorImp("RANK", 1), m_stks(stks) {
    m_need_self_alike_compare = true;
    setParam<int>("mode", mode);
    setParam<bool>("fill_null", fill_null);
}

IRank::~IRank() {}

void IRank::_checkParam(const string& name) const {
    if ("mode" == name) {
        int mode = getParam<int>("mode");
        HKU_ASSERT(mode >= 0 && mode <= 3);
    }
}

IndicatorImpPtr IRank::_clone() {
    auto p = make_shared<IRank>();
    p->m_stks = m_stks;
    return p;
}

bool IRank::selfAlike(const IndicatorImp& other) const noexcept {
    const auto* other_ind = dynamic_cast<const IRank*>(&other);
    HKU_IF_RETURN(other_ind == nullptr, false);
    HKU_IF_RETURN(other_ind->m_stks.size() != m_stks.size(), false);
    std::unordered_set<string> names;
    names.reserve(m_stks.size());
    for (const auto& stk : m_stks) {
        names.insert(stk.market_code());
    }
    for (const auto& stk : other_ind->m_stks) {
        if (names.find(stk.market_code()) == names.end()) {
            return false;
        }
    }
    return true;
}

void IRank::_calculate(const Indicator& inputInd) {
    // 获取参考日期序列（来自上下文 KData）
    auto ref_dates = getContext().getDatetimeList();
    size_t days_total = ref_dates.size();
    _readyBuffer(days_total, 1);

    m_discard = days_total;
    HKU_IF_RETURN(days_total == 0, void());

    size_t stk_count = m_stks.size();
    HKU_ERROR_IF_RETURN(stk_count < 1, void(),
                        "The number of stocks is insufficient! current stock number: {}",
                        stk_count);

    bool fill_null = getParam<bool>("fill_null");
    int mode = getParam<int>("mode");

    KQuery query = getContext().getQuery();
    Stock current_stk = getContext().getStock();

    // 检查当前股票是否在列表中，如果不在则添加
    int current_idx = -1;
    for (size_t i = 0; i < stk_count; i++) {
        if (m_stks[i] == current_stk) {
            current_idx = static_cast<int>(i);
            break;
        }
    }

    StockList all_stks;
    size_t total_stk_count;
    if (current_idx < 0) {
        // 当前股票不在列表中，追加
        all_stks = m_stks;
        all_stks.push_back(current_stk);
        current_idx = static_cast<int>(stk_count);
        total_stk_count = stk_count + 1;
    } else {
        all_stks = m_stks;
        total_stk_count = stk_count;
    }

    // 并行计算每支股票对齐后的因子值
    vector<Indicator> all_values(total_stk_count);

    global_parallel_for_index_void(
      0, total_stk_count, [&, fill_null, ind = inputInd.clone()](size_t i) {
          if (all_stks[i].isNull()) {
              return;
          }
          try {
              auto k = all_stks[i].getKData(query);
              all_values[i] = ALIGN(ind, ref_dates, fill_null)(k).getResult(0)();
          } catch (...) {
              // 忽略异常的股票
          }
      });

    auto* dst = this->data();

    // 逐日截面排名计算 —— 使用并行加速
    // 用 atomic 来跟踪最小有效 discard
    std::atomic<size_t> min_discard{days_total};

    global_parallel_for_index_void(0, days_total, [&, total_stk_count, mode, dst](size_t d) {
        // 获取当前股票在第 d 天的因子值
        const auto& cur_ind = all_values[current_idx];
        if (cur_ind.empty() || cur_ind.size() != days_total || std::isnan(cur_ind[d])) {
            return;
        }
        price_t cur_val = cur_ind[d];

        // 统计有效值数量及排名
        size_t valid_count = 0;
        size_t rank_above = 0;   // 值大于当前值的数量
        size_t rank_below = 0;   // 值小于当前值的数量

        for (size_t j = 0; j < total_stk_count; j++) {
            if (all_values[j].empty() || all_values[j].size() != days_total) {
                continue;
            }
            price_t v = all_values[j][d];
            if (std::isnan(v)) {
                continue;
            }
            valid_count++;
            if (v > cur_val) {
                rank_above++;
            } else if (v < cur_val) {
                rank_below++;
            }
        }

        if (valid_count < 1) {
            return;
        }

        price_t result;
        switch (mode) {
            case 0:  // 降序排名：值越大排名越靠前
                result = static_cast<price_t>(rank_above + 1);
                break;
            case 1:  // 升序排名：值越小排名越靠前
                result = static_cast<price_t>(rank_below + 1);
                break;
            case 2:  // 降序排名百分比
                result = static_cast<price_t>(rank_above + 1) / static_cast<price_t>(valid_count);
                break;
            case 3:  // 升序排名百分比
                result = static_cast<price_t>(rank_below + 1) / static_cast<price_t>(valid_count);
                break;
            default:
                return;
        }

        dst[d] = result;

        // 更新最小有效 discard（lock-free）
        size_t expected = min_discard.load(std::memory_order_relaxed);
        while (d < expected) {
            if (min_discard.compare_exchange_weak(expected, d, std::memory_order_relaxed)) {
                break;
            }
        }
    });

    size_t final_discard = min_discard.load();
    m_discard = (final_discard < days_total) ? final_discard : days_total;

    updateDiscard();
}

Indicator HKU_API RANK(const StockList& stks, int mode, bool fill_null) {
    return Indicator(make_shared<IRank>(stks, mode, fill_null));
}

Indicator HKU_API RANK(const Block& blk, int mode, bool fill_null) {
    StockList stks = blk.getStockList();
    return RANK(stks, mode, fill_null);
}

}  // namespace hku
