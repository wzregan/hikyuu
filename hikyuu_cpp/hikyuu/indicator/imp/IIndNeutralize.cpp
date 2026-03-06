/*
 *  Copyright (c) 2024 hikyuu.org
 *
 *  Created on: 2024-03-07
 *      Author: fasiondog
 */

#include "IIndNeutralize.h"
#include "IDailyInfo.h"
#include "hikyuu/Block.h"
#include "hikyuu/StockManager.h"
#include "hikyuu/indicator/crt/ALIGN.h"
#include "hikyuu/indicator/crt/KDATA.h"
#include "hikyuu/indicator/crt/DAILY_INFO.h"

#include <Eigen/Dense>
#include <set>
#include <unordered_map>
#include <unordered_set>
#include <cstring>

#if HKU_SUPPORT_SERIALIZATION
BOOST_CLASS_EXPORT(hku::IIndNeutralize)
#endif

namespace hku {

// ==================== 申万一级行业映射表 ====================
// 二级行业 -> 申万一级行业（2021版，31个）
// 参考 industry_mapping.py 中的 INDUSTRY_TO_SW1 映射

static const std::unordered_map<std::string, std::string>& getSW1Map() {
    static const std::unordered_map<std::string, std::string> sw1_map = {
        // 农林牧渔
        {"种植业", "农林牧渔"}, {"渔业", "农林牧渔"}, {"林业", "农林牧渔"},
        {"畜牧业", "农林牧渔"}, {"饲料", "农林牧渔"}, {"农业综合", "农林牧渔"},
        {"农业加工", "农林牧渔"}, {"农药", "农林牧渔"}, {"农药化肥", "农林牧渔"},
        {"农用机械", "农林牧渔"}, {"生态保护", "农林牧渔"},

        // 基础化工
        {"化工原料", "基础化工"}, {"化学试剂", "基础化工"}, {"化肥", "基础化工"},
        {"化纤", "基础化工"}, {"有机化学", "基础化工"}, {"无机盐", "基础化工"},
        {"纯碱", "基础化工"}, {"氯碱", "基础化工"}, {"氟化工", "基础化工"},
        {"磷化工", "基础化工"}, {"染料涂料", "基础化工"}, {"合成树脂", "基础化工"},
        {"橡胶", "基础化工"}, {"塑料", "基础化工"}, {"塑料薄膜", "基础化工"},
        {"塑料零件", "基础化工"}, {"改性塑料", "基础化工"}, {"其他塑料", "基础化工"},
        {"其他化学", "基础化工"}, {"其他原料", "基础化工"}, {"日用化工", "基础化工"},
        {"炭黑", "基础化工"}, {"钛白粉", "基础化工"}, {"粘胶纤维", "基础化工"},
        {"涤纶", "基础化工"}, {"氨纶", "基础化工"}, {"锦纶", "基础化工"},
        {"合成革", "基础化工"}, {"民爆用品", "基础化工"}, {"信息化学", "基础化工"},
        {"电子化学", "基础化工"},

        // 钢铁
        {"普钢", "钢铁"}, {"特种钢", "钢铁"}, {"钢加工", "钢铁"}, {"铁矿", "钢铁"},

        // 有色金属
        {"铜", "有色金属"}, {"铝", "有色金属"}, {"铅锌", "有色金属"},
        {"黄金", "有色金属"}, {"稀有金属", "有色金属"}, {"小金属", "有色金属"},
        {"金属新材", "有色金属"}, {"磁性材料", "有色金属"},

        // 电子
        {"半导体", "电子"}, {"芯片制造", "电子"}, {"芯片封测", "电子"},
        {"芯片材料", "电子"}, {"芯片设备", "电子"}, {"芯片设计", "电子"},
        {"元器件", "电子"}, {"元件材料", "电子"}, {"电子元件", "电子"},
        {"无源器件", "电子"}, {"显示器件", "电子"}, {"LED", "电子"},
        {"PCB", "电子"}, {"光学元件", "电子"}, {"光学仪器", "电子"},

        // 家用电器
        {"白色家电", "家用电器"}, {"家用电器", "家用电器"}, {"厨卫电器", "家用电器"},
        {"家电材料", "家用电器"}, {"照明灯具", "家用电器"}, {"视听器材", "家用电器"},

        // 食品饮料
        {"白酒", "食品饮料"}, {"啤酒", "食品饮料"}, {"葡萄酒", "食品饮料"},
        {"黄酒", "食品饮料"}, {"红黄酒", "食品饮料"}, {"红黄药酒", "食品饮料"},
        {"其他酒类", "食品饮料"}, {"食品", "食品饮料"}, {"食品综合", "食品饮料"},
        {"软饮料", "食品饮料"}, {"乳制品", "食品饮料"}, {"肉制品", "食品饮料"},
        {"调味品", "食品饮料"}, {"保健品", "食品饮料"},

        // 纺织服饰
        {"纺织", "纺织服饰"}, {"纺织机械", "纺织服饰"}, {"服饰", "纺织服饰"},
        {"家纺", "纺织服饰"},

        // 轻工制造
        {"造纸", "轻工制造"}, {"包装印刷", "轻工制造"}, {"家具", "轻工制造"},
        {"家居用品", "轻工制造"}, {"家用品", "轻工制造"}, {"家装", "轻工制造"},
        {"文具用品", "轻工制造"}, {"乐器", "轻工制造"}, {"珠宝首饰", "轻工制造"},
        {"出版业", "轻工制造"}, {"轻工机械", "轻工制造"}, {"自行车", "轻工制造"},
        {"休闲玩具", "轻工制造"}, {"文教休闲", "轻工制造"}, {"陶瓷", "轻工制造"},

        // 医药生物
        {"化学制药", "医药生物"}, {"中成药", "医药生物"}, {"生物制药", "医药生物"},
        {"原料药", "医药生物"}, {"药用辅料", "医药生物"}, {"医疗器械", "医药生物"},
        {"医疗服务", "医药生物"}, {"医疗保健", "医药生物"}, {"医药商业", "医药生物"},
        {"临床研究", "医药生物"},

        // 公用事业
        {"火力发电", "公用事业"}, {"水力发电", "公用事业"}, {"热电", "公用事业"},
        {"新型电力", "公用事业"}, {"供气供热", "公用事业"}, {"燃气", "公用事业"},
        {"水务", "公用事业"}, {"公用事业", "公用事业"},

        // 交通运输
        {"港口", "交通运输"}, {"水运", "交通运输"}, {"空运", "交通运输"},
        {"航空", "交通运输"}, {"机场", "交通运输"}, {"公路", "交通运输"},
        {"铁路", "交通运输"}, {"公共交通", "交通运输"}, {"汽运", "交通运输"},
        {"仓储物流", "交通运输"}, {"路桥", "交通运输"}, {"轨道交通", "交通运输"},

        // 房地产
        {"全国地产", "房地产"}, {"区域地产", "房地产"}, {"园区开发", "房地产"},
        {"房产服务", "房地产"},

        // 商贸零售
        {"百货", "商贸零售"}, {"超市", "商贸零售"}, {"超市连锁", "商贸零售"},
        {"电器连锁", "商贸零售"}, {"其他连锁", "商贸零售"}, {"商品城", "商贸零售"},
        {"商品批发", "商贸零售"}, {"商贸代理", "商贸零售"}, {"批发业", "商贸零售"},
        {"其他商业", "商贸零售"}, {"贸易", "商贸零售"}, {"电子商务", "商贸零售"},
        {"石油贸易", "商贸零售"},

        // 社会服务
        {"酒店餐饮", "社会服务"}, {"旅游景点", "社会服务"}, {"旅游服务", "社会服务"},
        {"教育服务", "社会服务"}, {"体育", "社会服务"}, {"商务服务", "社会服务"},

        // 银行
        {"银行", "银行"},

        // 非银金融
        {"证券", "非银金融"}, {"保险", "非银金融"}, {"多元金融", "非银金融"},
        {"金融设备", "非银金融"},

        // 综合
        {"综合类", "综合"},

        // 建筑材料
        {"水泥", "建筑材料"}, {"玻璃", "建筑材料"}, {"建材", "建筑材料"},
        {"其他建材", "建筑材料"}, {"其它建材", "建筑材料"}, {"管材", "建筑材料"},
        {"耐火材料", "建筑材料"}, {"矿物制品", "建筑材料"},

        // 建筑装饰
        {"建筑工程", "建筑装饰"}, {"建筑施工", "建筑装饰"}, {"建筑安装", "建筑装饰"},
        {"建筑设计", "建筑装饰"}, {"房屋建筑", "建筑装饰"}, {"装修装饰", "建筑装饰"},
        {"园林工程", "建筑装饰"}, {"基础建设", "建筑装饰"},

        // 电力设备
        {"电气设备", "电力设备"}, {"电源设备", "电力设备"}, {"电池", "电力设备"},
        {"电线电缆", "电力设备"}, {"电机制造", "电力设备"}, {"输变电", "电力设备"},
        {"输配电", "电力设备"}, {"发电设备", "电力设备"}, {"电控设备", "电力设备"},
        {"电自动化", "电力设备"}, {"电梯", "电力设备"}, {"激光设备", "电力设备"},

        // 机械设备
        {"工程机械", "机械设备"}, {"机床制造", "机械设备"}, {"机械基件", "机械设备"},
        {"专用机械", "机械设备"}, {"通用机械", "机械设备"}, {"化工机械", "机械设备"},
        {"专用仪器", "机械设备"}, {"通用仪器", "机械设备"}, {"电器仪表", "机械设备"},
        {"运输设备", "机械设备"}, {"摩托车", "机械设备"}, {"安防设备", "机械设备"},

        // 国防军工
        {"航空制造", "国防军工"}, {"船舶", "国防军工"}, {"船舶制造", "国防军工"},

        // 计算机
        {"系统软件", "计算机"}, {"综合软件", "计算机"}, {"行业软件", "计算机"},
        {"软件服务", "计算机"}, {"科技服务", "计算机"}, {"IT设备", "计算机"},
        {"IT外设", "计算机"}, {"电脑设备", "计算机"},

        // 传媒
        {"互联媒体", "传媒"}, {"互联服务", "传媒"}, {"互联网", "传媒"},
        {"广告包装", "传媒"}, {"广告营销", "传媒"}, {"数字营销", "传媒"},
        {"广电传输", "传媒"}, {"影视制作", "传媒"}, {"影视音像", "传媒"},
        {"发行院线", "传媒"}, {"文化创意", "传媒"}, {"文化娱乐", "传媒"},
        {"游戏", "传媒"},

        // 通信
        {"通信设备", "通信"}, {"通信产品", "通信"}, {"通信传输", "通信"},
        {"通信应用", "通信"}, {"通信终端", "通信"}, {"通信配件", "通信"},
        {"电信运营", "通信"},

        // 煤炭
        {"煤炭开采", "煤炭"}, {"焦炭加工", "煤炭"},

        // 石油石化
        {"石油开采", "石油石化"}, {"石油加工", "石油石化"},

        // 环保
        {"环境保护", "环保"}, {"环保工程", "环保"}, {"环保设备", "环保"},
        {"环境监测", "环保"},

        // 美容护理
        {"个护健康", "美容护理"},

        // 汽车
        {"汽车整车", "汽车"}, {"汽车配件", "汽车"}, {"汽车服务", "汽车"},
    };
    return sw1_map;
}

std::string IIndNeutralize::mapToSW1(const std::string& sub_industry) {
    const auto& sw1_map = getSW1Map();
    auto it = sw1_map.find(sub_industry);
    if (it != sw1_map.end()) {
        return it->second;
    }
    return sub_industry;  // 未找到映射时返回原始二级行业名
}

// ==================== IIndNeutralize 实现 ====================

IIndNeutralize::IIndNeutralize() : IndicatorImp("INDNEUTRALIZE", 1) {
    m_need_self_alike_compare = true;
    setParam<int>("level", 1);        // 0-二级行业, 1-申万一级行业
    setParam<int>("method", 0);       // 0-去均值法(demean), 1-回归残差法(regression)
    setParam<bool>("fill_null", true);
    setParam<string>("db_path", "");
}

IIndNeutralize::IIndNeutralize(const StockList& stks, int level, int method,
                               bool fill_null, const string& db_path,
                               const std::vector<Indicator>& extra_vars)
: IndicatorImp("INDNEUTRALIZE", 1), m_stks(stks), m_db_path(db_path),
  m_extra_vars(extra_vars) {
    m_need_self_alike_compare = true;
    setParam<int>("level", level);
    setParam<int>("method", method);
    setParam<bool>("fill_null", fill_null);
    setParam<string>("db_path", db_path);
}

IIndNeutralize::~IIndNeutralize() {}

void IIndNeutralize::_checkParam(const string& name) const {
    if ("level" == name) {
        int level = getParam<int>("level");
        HKU_ASSERT(level >= 0 && level <= 1);
    } else if ("method" == name) {
        int method = getParam<int>("method");
        HKU_ASSERT(method >= 0 && method <= 1);
    }
}

IndicatorImpPtr IIndNeutralize::_clone() {
    auto p = make_shared<IIndNeutralize>();
    p->m_stks = m_stks;
    p->m_db_path = m_db_path;
    p->m_extra_vars = m_extra_vars;
    return p;
}

bool IIndNeutralize::selfAlike(const IndicatorImp& other) const noexcept {
    const auto* other_ind = dynamic_cast<const IIndNeutralize*>(&other);
    HKU_IF_RETURN(other_ind == nullptr, false);
    HKU_IF_RETURN(other_ind->m_stks.size() != m_stks.size(), false);
    HKU_IF_RETURN(other_ind->m_db_path != m_db_path, false);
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

void IIndNeutralize::_calculate(const Indicator& inputInd) {
    // 优先从自身上下文获取，如果为空则从输入指标获取（OP 模式下 setContext 在 _calculate 之后）
    KData ctx = getContext();
    if (ctx.empty() && !inputInd.empty()) {
        ctx = inputInd.getContext();
    }

    auto ref_dates = ctx.getDatetimeList();
    size_t days_total = ref_dates.size();
    _readyBuffer(days_total, 1);

    m_discard = days_total;
    HKU_IF_RETURN(days_total == 0, void());

    size_t stk_count = m_stks.size();
    HKU_ERROR_IF_RETURN(stk_count < 1, void(),
                        "The number of stocks is insufficient! current stock number: {}",
                        stk_count);

    bool fill_null = getParam<bool>("fill_null");
    int level = getParam<int>("level");
    int method = getParam<int>("method");
    string db_path = getParam<string>("db_path");
    if (db_path.empty()) {
        db_path = StockManager::instance().datadir() + "/daily_info.db";
    }

    KQuery query = ctx.getQuery();
    Stock current_stk = ctx.getStock();

    // 检查当前股票是否在列表中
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
        all_stks = m_stks;
        all_stks.push_back(current_stk);
        current_idx = static_cast<int>(stk_count);
        total_stk_count = stk_count + 1;
    } else {
        all_stks = m_stks;
        total_stk_count = stk_count;
    }

    // 预热 DAILY_INFO 缓存（串行调用一次，避免并行时多线程竞争重复加载）
    {
        auto warm_k = all_stks[0].getKData(query);
        DAILY_INFO(warm_k, "industry", db_path);
    }

    // 并行计算每支股票的因子值和行业信息
    vector<Indicator> all_values(total_stk_count);
    vector<Indicator> all_industries(total_stk_count);

    global_parallel_for_index_void(
      0, total_stk_count, [&, fill_null, ind = inputInd.clone(), db_path](size_t i) {
          if (all_stks[i].isNull()) {
              return;
          }
          try {
              auto k = all_stks[i].getKData(query);
              // 计算因子值
              all_values[i] = ALIGN(ind, ref_dates, fill_null)(k).getResult(0)();
              // 获取行业信息（industry 字段存储的是 hash 值），对齐到参考日期
              all_industries[i] = ALIGN(DAILY_INFO(k, "industry", db_path), ref_dates, fill_null);
          } catch (...) {
              // 忽略异常的股票
          }
      });

    // ======= 性能优化：预构建 hash→行业分组ID 映射 =======
    // 将所有出现过的行业 hash 值映射为连续整数 groupID，避免逐日循环中反复调用
    // DAILY_INFO_STR 和 mapToSW1 进行字符串比较
    // 辅助函数：将 double 的位模式精确转为 uint64_t（避免浮点数精度丢失）
    auto double_to_bits = [](price_t v) -> uint64_t {
        uint64_t bits;
        std::memcpy(&bits, &v, sizeof(bits));
        return bits;
    };

    std::unordered_map<uint64_t, int> hash_to_group;  // double bits -> groupID
    {
        // 收集所有出现过的 hash 值（按 double 位模式去重）
        std::unordered_map<uint64_t, price_t> bits_to_val;
        for (size_t i = 0; i < total_stk_count; i++) {
            const auto& ind_i = all_industries[i];
            if (ind_i.empty()) continue;
            for (size_t d = 0; d < ind_i.size(); d++) {
                if (!std::isnan(ind_i[d])) {
                    uint64_t bits = double_to_bits(ind_i[d]);
                    bits_to_val[bits] = ind_i[d];
                }
            }
        }

        // 将 hash → 字符串（→ 一级行业如需要） → groupID
        std::unordered_map<std::string, int> industry_name_to_group;
        int next_group_id = 0;
        for (const auto& [bits, val] : bits_to_val) {
            std::string name = DAILY_INFO_STR(val);
            if (name.empty()) {
                hash_to_group[bits] = -1;  // 无效行业
                continue;
            }
            if (level == 1) {
                name = mapToSW1(name);
            }
            auto it = industry_name_to_group.find(name);
            if (it == industry_name_to_group.end()) {
                industry_name_to_group[name] = next_group_id;
                hash_to_group[bits] = next_group_id;
                next_group_id++;
            } else {
                hash_to_group[bits] = it->second;
            }
        }
    }

    // 统计行业分组数量（用于 regression 方法）
    int num_groups = 0;
    {
        std::unordered_set<int> group_set;
        for (const auto& [bits, grp] : hash_to_group) {
            if (grp >= 0) {
                group_set.insert(grp);
            }
        }
        num_groups = static_cast<int>(group_set.size());
    }

    // 如果 method=1 且有额外变量，并行计算额外变量的对齐数据
    std::vector<std::vector<Indicator>> all_extra_vars;  // [var_idx][stk_idx]
    if (method == 1 && !m_extra_vars.empty()) {
        size_t n_extra = m_extra_vars.size();
        all_extra_vars.resize(n_extra);
        for (size_t v = 0; v < n_extra; v++) {
            all_extra_vars[v].resize(total_stk_count);
        }
        global_parallel_for_index_void(
          0, total_stk_count, [&, fill_null](size_t i) {
              if (all_stks[i].isNull()) return;
              try {
                  auto k = all_stks[i].getKData(query);
                  for (size_t v = 0; v < n_extra; v++) {
                      all_extra_vars[v][i] =
                        ALIGN(m_extra_vars[v].clone(), ref_dates, fill_null)(k).getResult(0)();
                  }
              } catch (...) {
              }
          });
    }

    auto* dst = this->data();

    // 根据 method 选择中性化方法
    if (method == 0) {
        // ========== method=0: 去均值法（demean） ==========
        _calculate_demean(dst, days_total, total_stk_count, current_idx, all_values,
                          all_industries, hash_to_group, double_to_bits);
    } else {
        // ========== method=1: 回归残差法（regression） ==========
        _calculate_regression(dst, days_total, total_stk_count, current_idx, all_values,
                              all_industries, hash_to_group, double_to_bits,
                              num_groups, all_extra_vars);
    }

    updateDiscard();
}

// ==================== 去均值法实现 ====================
void IIndNeutralize::_calculate_demean(
  price_t* dst, size_t days_total, size_t total_stk_count, int current_idx,
  const vector<Indicator>& all_values, const vector<Indicator>& all_industries,
  const std::unordered_map<uint64_t, int>& hash_to_group,
  const std::function<uint64_t(price_t)>& double_to_bits) {
    // 逐日截面行业中性化 —— 使用并行加速
    std::atomic<size_t> min_discard{days_total};

    global_parallel_for_index_void(0, days_total, [&, total_stk_count, dst](size_t d) {
        // 获取当前股票在第 d 天的因子值
        const auto& cur_ind = all_values[current_idx];
        if (cur_ind.empty() || cur_ind.size() != days_total || std::isnan(cur_ind[d])) {
            return;
        }
        price_t cur_val = cur_ind[d];

        // 获取当前股票的行业分组ID
        const auto& cur_industry_ind = all_industries[current_idx];
        if (cur_industry_ind.empty() || d >= cur_industry_ind.size() ||
            std::isnan(cur_industry_ind[d])) {
            return;
        }

        uint64_t cur_bits = double_to_bits(cur_industry_ind[d]);
        auto it = hash_to_group.find(cur_bits);
        if (it == hash_to_group.end() || it->second < 0) {
            return;
        }
        int cur_group = it->second;

        // 在截面上找到同行业的所有股票，计算行业均值
        price_t group_sum = 0.0;
        size_t group_count = 0;

        for (size_t j = 0; j < total_stk_count; j++) {
            if (all_values[j].empty() || all_values[j].size() != days_total) {
                continue;
            }
            price_t v = all_values[j][d];
            if (std::isnan(v)) {
                continue;
            }

            // 检查该股票的行业分组ID
            const auto& ind_j = all_industries[j];
            if (ind_j.empty() || d >= ind_j.size() || std::isnan(ind_j[d])) {
                continue;
            }

            uint64_t j_bits = double_to_bits(ind_j[d]);
            auto jt = hash_to_group.find(j_bits);
            if (jt == hash_to_group.end() || jt->second != cur_group) {
                continue;
            }

            group_sum += v;
            group_count++;
        }

        if (group_count < 1) {
            return;
        }

        price_t group_mean = group_sum / static_cast<price_t>(group_count);
        dst[d] = cur_val - group_mean;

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
}

// ==================== 回归残差法实现（Eigen OLS） ====================
// 使用 Eigen 构建真正的 OLS 回归：
//   设计矩阵 X = [截距 | 行业dummy(K_d-1列) | 额外连续变量...]
//   其中 K_d 为当天截面上实际出现的行业数（每天动态确定）
//   y = Xβ + ε，β = (X'X)⁻¹X'y，残差 ε = y - Xβ
// 当 extra_vars 为空时，退化为纯行业dummy回归（等价于demean）；
// 传入额外变量（如 ln(市值)）即可实现多因子中性化。
void IIndNeutralize::_calculate_regression(
  price_t* dst, size_t days_total, size_t total_stk_count, int current_idx,
  const vector<Indicator>& all_values, const vector<Indicator>& all_industries,
  const std::unordered_map<uint64_t, int>& hash_to_group,
  const std::function<uint64_t(price_t)>& double_to_bits,
  int /*num_groups*/,
  const std::vector<std::vector<Indicator>>& all_extra_vars) {
    // 额外连续变量数量
    size_t n_extra = all_extra_vars.size();

    std::atomic<size_t> min_discard{days_total};

    global_parallel_for_index_void(0, days_total, [&, total_stk_count, dst,
                                                    n_extra](size_t d) {
        // 第一遍：收集截面上所有有效样本的索引和数据
        struct SampleInfo {
            size_t stk_idx;
            price_t y_val;
            int global_group_id;  // 全局 group_id
        };
        std::vector<SampleInfo> samples;
        samples.reserve(total_stk_count);
        int target_sample_idx = -1;

        for (size_t j = 0; j < total_stk_count; j++) {
            if (all_values[j].empty() || all_values[j].size() != days_total) continue;
            price_t v = all_values[j][d];
            if (std::isnan(v)) continue;

            const auto& ind_j = all_industries[j];
            if (ind_j.empty() || d >= ind_j.size() || std::isnan(ind_j[d])) continue;

            uint64_t j_bits = double_to_bits(ind_j[d]);
            auto jt = hash_to_group.find(j_bits);
            if (jt == hash_to_group.end() || jt->second < 0) continue;

            // 检查额外变量是否都有效
            bool extra_valid = true;
            for (size_t ev = 0; ev < n_extra; ev++) {
                const auto& ev_ind = all_extra_vars[ev][j];
                if (ev_ind.empty() || ev_ind.size() != days_total || std::isnan(ev_ind[d])) {
                    extra_valid = false;
                    break;
                }
            }
            if (!extra_valid) continue;

            if (static_cast<int>(j) == current_idx) {
                target_sample_idx = static_cast<int>(samples.size());
            }
            samples.push_back({j, v, jt->second});
        }

        // 目标股票必须在样本中
        if (target_sample_idx < 0) return;

        int n = static_cast<int>(samples.size());

        // 动态重新映射当天出现的行业 group_id → 局部连续编号
        // 使用 sorted 确保编号确定性（与 Python sorted(set(...)) 一致）
        std::set<int> active_groups_set;
        for (const auto& s : samples) {
            active_groups_set.insert(s.global_group_id);
        }
        std::vector<int> active_groups(active_groups_set.begin(), active_groups_set.end());
        // active_groups 已经是有序的（std::set）
        int K_d = static_cast<int>(active_groups.size());  // 当天实际行业数

        // 构建 global_group_id → 局部编号 (0, 1, ..., K_d-1) 的映射
        std::unordered_map<int, int> global_to_local;
        for (int k = 0; k < K_d; k++) {
            global_to_local[active_groups[k]] = k;
        }

        // 设计矩阵列数: 截距(1) + dummy(K_d-1) + 额外变量(n_extra)
        // 局部编号=0 的行业作为参考组被 drop
        int n_cols = 1 + (K_d > 1 ? K_d - 1 : 0) + static_cast<int>(n_extra);

        // 至少需要 n > n_cols 才能做 OLS（否则 X'X 可能奇异）
        if (n <= n_cols) return;

        // 构建 Eigen 矩阵
        Eigen::MatrixXd X = Eigen::MatrixXd::Zero(n, n_cols);
        Eigen::VectorXd y(n);

        for (int i = 0; i < n; i++) {
            const auto& s = samples[i];
            y(i) = s.y_val;

            // 第0列：截距
            X(i, 0) = 1.0;

            // 行业 dummy：局部编号=0 为参考组，不设 dummy
            int local_grp = global_to_local[s.global_group_id];
            if (local_grp > 0 && K_d > 1) {
                X(i, local_grp) = 1.0;  // 列索引 = local_grp（因为从1开始）
            }

            // 额外连续变量列
            for (size_t ev = 0; ev < n_extra; ev++) {
                int col = 1 + (K_d > 1 ? K_d - 1 : 0) + static_cast<int>(ev);
                X(i, col) = all_extra_vars[ev][samples[i].stk_idx][d];
            }
        }

        // OLS: β = (X'X)⁻¹ X'y，使用 ColPivHouseholderQR 分解（数值稳定）
        Eigen::VectorXd beta = X.colPivHouseholderQr().solve(y);
        Eigen::VectorXd y_hat = X * beta;
        double residual = y(target_sample_idx) - y_hat(target_sample_idx);
        dst[d] = residual;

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
}

// ==================== 工厂函数 ====================

Indicator HKU_API INDNEUTRALIZE(const StockList& stks, int level, int method,
                                bool fill_null, const string& db_path,
                                const IndicatorList& extra_vars) {
    return Indicator(
      make_shared<IIndNeutralize>(stks, level, method, fill_null, db_path, extra_vars));
}

Indicator HKU_API INDNEUTRALIZE(const Block& blk, int level, int method,
                                bool fill_null, const string& db_path,
                                const IndicatorList& extra_vars) {
    StockList stks = blk.getStockList();
    return INDNEUTRALIZE(stks, level, method, fill_null, db_path, extra_vars);
}

}  // namespace hku
