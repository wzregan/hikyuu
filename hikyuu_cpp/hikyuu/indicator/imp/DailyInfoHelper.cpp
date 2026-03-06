/*
 *  Copyright (c) 2024 hikyuu.org
 *
 *  Created on: 2024-02-19
 *      Author: fasiondog
 */

#include "DailyInfoHelper.h"
#include "hikyuu/utilities/os.h"

// 仅在启用 HDF5 时编译
#if HKU_ENABLE_HDF5_KDATA
#include <H5Cpp.h>
#include <unordered_map>
#include <unordered_set>
#include <shared_mutex>
#include "hikyuu/data_driver/kdata/hdf5/H5Record.h"
#endif

namespace hku {

#if HKU_ENABLE_HDF5_KDATA

// ==================== HDF5 大表结构 ====================

// 数值型大表记录: (trade_date: Int32, market_code: S10, value: Float32)
// 用于: pe, eps, pb, bvps, float_share, total_share, total_assets, liquid_assets,
//       fixed_assets, reserved, reserved_pershare, undp, per_undp,
//       rev_yoy, profit_yoy, gpr, npr, holder_num
struct H5FloatRecord {
    int32_t datetime;       // 日期，格式 YYYYMMDD
    char market_code[10];   // 股票代码 (如 sz000001)
    float value;            // 字段值 (Float32)
};

// 字符串型大表记录 (S20): (trade_date: Int32, market_code: S10, str_value: S20)
// 用于: area, industry, name
struct H5Str20Record {
    int32_t datetime;       // 日期，格式 YYYYMMDD
    char market_code[10];   // 股票代码
    char str_value[20];     // 字符串值
};

// 字符串型大表记录 (S8): (trade_date: Int32, market_code: S10, str_value: S8)
// 用于: list_date
struct H5Str8Record {
    int32_t datetime;       // 日期，格式 YYYYMMDD
    char market_code[10];   // 股票代码
    char str_value[8];      // 字符串值
};

// HDF5 文件关闭器 (复用 H5KDataDriver 的模式)
class Hdf5FileCloser {
public:
    void operator()(H5::H5File* h5file) {
        if (h5file) {
            try {
                h5file->close();
            } catch (...) {
            }
            delete h5file;
        }
    }
};

// ==================== 静态缓存 ====================

// 数值缓存: h5_path -> (field_name -> (market_code -> [(datetime, value), ...]))
static std::unordered_map<std::string,
    std::unordered_map<std::string,
        std::unordered_map<std::string, std::vector<std::pair<Datetime, price_t>>>>> g_cache;
static std::shared_mutex g_cache_mutex;

// 字符串缓存: h5_path -> (field_name -> (market_code -> [(datetime, str_value), ...]))
static std::unordered_map<std::string,
    std::unordered_map<std::string,
        std::unordered_map<std::string, std::vector<std::pair<Datetime, std::string>>>>> g_str_cache;
static std::shared_mutex g_str_cache_mutex;

// HDF5 文件句柄缓存
static std::unordered_map<std::string, H5FilePtr> g_h5file_cache;
static std::shared_mutex g_h5file_mutex;

// 已全量加载标记: (h5_path + "\t" + field_name) -> true
// 用于区分"该 field 已全量加载但某个 market_code 确实不存在" vs "尚未加载"
static std::unordered_set<std::string> g_loaded_fields;
static std::shared_mutex g_loaded_fields_mutex;

static std::unordered_set<std::string> g_str_loaded_fields;
static std::shared_mutex g_str_loaded_fields_mutex;

static inline std::string _makeFieldKey(const std::string& h5_path, const std::string& field_name) {
    return h5_path + "\t" + field_name;
}

/**
 * 获取或打开 HDF5 文件
 */
static H5FilePtr getH5File(const std::string& h5_path) {
    {
        std::shared_lock<std::shared_mutex> lock(g_h5file_mutex);
        auto it = g_h5file_cache.find(h5_path);
        if (it != g_h5file_cache.end()) {
            return it->second;
        }
    }

    std::unique_lock<std::shared_mutex> lock(g_h5file_mutex);
    // 双重检查
    auto it = g_h5file_cache.find(h5_path);
    if (it != g_h5file_cache.end()) {
        return it->second;
    }

    if (!existFile(h5_path)) {
        return nullptr;
    }

    try {
        H5FilePtr h5file(new H5::H5File(h5_path, H5F_ACC_RDONLY), Hdf5FileCloser());
        g_h5file_cache[h5_path] = h5file;
        return h5file;
    } catch (...) {
        return nullptr;
    }
}

/**
 * 解析 YYYYMMDD 整数为 Datetime
 */
static inline Datetime parseDateInt(int32_t dt) {
    return Datetime(dt / 10000, (dt / 100) % 100, dt % 100);
}

/**
 * 读取数值型字段 (value: Float32) —— 一次全表扫描，将所有 market_code 的数据全部分发到缓存
 * 采用分块读取 (Hyperslab) 方式，避免大表一次性加载导致 OOM
 *
 * 核心优化：
 *   原实现每只股票都要遍历一遍完整大表 O(N×M)；
 *   新实现只扫描一遍大表，按 market_code 分桶后一次性写入 g_cache，复杂度 O(M)。
 *   后续任何 market_code 的查询都直接命中缓存。
 */
static void loadAllFloatField(
    H5FilePtr& h5file,
    const std::string& h5_path,
    const std::string& field_name
) {
    H5::DataSet dataset = h5file->openDataSet(field_name);
    H5::DataSpace dataspace = dataset.getSpace();
    hsize_t dims[1];
    int ndims = dataspace.getSimpleExtentDims(dims);

    if (ndims < 1 || dims[0] == 0) {
        return;
    }

    hsize_t total = dims[0];

    // 定义复合数据类型，匹配 H5FloatRecord
    H5::CompType comp_type(sizeof(H5FloatRecord));
    comp_type.insertMember("trade_date", HOFFSET(H5FloatRecord, datetime),
                           H5::PredType::NATIVE_INT32);
    comp_type.insertMember("market_code", HOFFSET(H5FloatRecord, market_code),
                           H5::StrType(H5::PredType::C_S1, 10));
    comp_type.insertMember("value", HOFFSET(H5FloatRecord, value),
                           H5::PredType::NATIVE_FLOAT);

    // 临时按 market_code 分桶存储
    std::unordered_map<std::string, std::vector<std::pair<Datetime, price_t>>> all_data;

    // 分块读取，每次最多 50 万条（约 9MB），避免大表 OOM
    static constexpr hsize_t CHUNK_SIZE = 500000;

    for (hsize_t offset = 0; offset < total; offset += CHUNK_SIZE) {
        hsize_t count = std::min(CHUNK_SIZE, total - offset);

        // 选择文件空间中的 hyperslab [offset, offset+count)
        H5::DataSpace file_space = dataset.getSpace();
        file_space.selectHyperslab(H5S_SELECT_SET, &count, &offset);

        // 定义内存空间
        H5::DataSpace mem_space(1, &count);

        std::vector<H5FloatRecord> records(count);
        dataset.read(records.data(), comp_type, mem_space, file_space);

        for (hsize_t i = 0; i < count; ++i) {
            try {
                Datetime date = parseDateInt(records[i].datetime);
                std::string code(records[i].market_code,
                                 strnlen(records[i].market_code, 10));
                all_data[code].emplace_back(date, static_cast<price_t>(records[i].value));
            } catch (...) {
                // 跳过无效日期
            }
        }
    }

    // 一次性将所有 market_code 的数据写入全局缓存
    {
        std::unique_lock<std::shared_mutex> lock(g_cache_mutex);
        auto& field_cache = g_cache[h5_path][field_name];
        for (auto& [code, data] : all_data) {
            field_cache[code] = std::move(data);
        }
    }
}

/**
 * 读取字符串型字段 (str_value: S20)，通过 hash 转为 price_t
 * 一次全表扫描，将所有 market_code 的数据全部分发到缓存
 */
static void loadAllStr20Field(
    H5FilePtr& h5file,
    const std::string& h5_path,
    const std::string& field_name
) {
    H5::DataSet dataset = h5file->openDataSet(field_name);
    H5::DataSpace dataspace = dataset.getSpace();
    hsize_t dims[1];
    int ndims = dataspace.getSimpleExtentDims(dims);

    if (ndims < 1 || dims[0] == 0) {
        return;
    }

    size_t total = dims[0];

    H5::CompType comp_type(sizeof(H5Str20Record));
    comp_type.insertMember("trade_date", HOFFSET(H5Str20Record, datetime),
                           H5::PredType::NATIVE_INT32);
    comp_type.insertMember("market_code", HOFFSET(H5Str20Record, market_code),
                           H5::StrType(H5::PredType::C_S1, 10));
    comp_type.insertMember("str_value", HOFFSET(H5Str20Record, str_value),
                           H5::StrType(H5::PredType::C_S1, 20));

    std::vector<H5Str20Record> records(total);
    dataset.read(records.data(), comp_type);

    std::unordered_map<std::string, std::vector<std::pair<Datetime, price_t>>> all_data;

    for (size_t i = 0; i < total; ++i) {
        try {
            Datetime date = parseDateInt(records[i].datetime);
            std::string code(records[i].market_code,
                             strnlen(records[i].market_code, 10));
            std::string str_val(records[i].str_value, strnlen(records[i].str_value, 20));
            all_data[code].emplace_back(date,
                static_cast<price_t>(std::hash<std::string>{}(str_val)));
        } catch (...) {
        }
    }

    {
        std::unique_lock<std::shared_mutex> lock(g_cache_mutex);
        auto& field_cache = g_cache[h5_path][field_name];
        for (auto& [code, data] : all_data) {
            field_cache[code] = std::move(data);
        }
    }
}

/**
 * 读取字符串型字段 (str_value: S8)，通过 hash 转为 price_t
 * 一次全表扫描，将所有 market_code 的数据全部分发到缓存
 */
static void loadAllStr8Field(
    H5FilePtr& h5file,
    const std::string& h5_path,
    const std::string& field_name
) {
    H5::DataSet dataset = h5file->openDataSet(field_name);
    H5::DataSpace dataspace = dataset.getSpace();
    hsize_t dims[1];
    int ndims = dataspace.getSimpleExtentDims(dims);

    if (ndims < 1 || dims[0] == 0) {
        return;
    }

    size_t total = dims[0];

    H5::CompType comp_type(sizeof(H5Str8Record));
    comp_type.insertMember("trade_date", HOFFSET(H5Str8Record, datetime),
                           H5::PredType::NATIVE_INT32);
    comp_type.insertMember("market_code", HOFFSET(H5Str8Record, market_code),
                           H5::StrType(H5::PredType::C_S1, 10));
    comp_type.insertMember("str_value", HOFFSET(H5Str8Record, str_value),
                           H5::StrType(H5::PredType::C_S1, 8));

    std::vector<H5Str8Record> records(total);
    dataset.read(records.data(), comp_type);

    std::unordered_map<std::string, std::vector<std::pair<Datetime, price_t>>> all_data;

    for (size_t i = 0; i < total; ++i) {
        try {
            Datetime date = parseDateInt(records[i].datetime);
            std::string code(records[i].market_code,
                             strnlen(records[i].market_code, 10));
            std::string str_val(records[i].str_value, strnlen(records[i].str_value, 8));
            all_data[code].emplace_back(date,
                static_cast<price_t>(std::hash<std::string>{}(str_val)));
        } catch (...) {
        }
    }

    {
        std::unique_lock<std::shared_mutex> lock(g_cache_mutex);
        auto& field_cache = g_cache[h5_path][field_name];
        for (auto& [code, data] : all_data) {
            field_cache[code] = std::move(data);
        }
    }
}

/**
 * 读取字符串型字段 (str_value: S20)，返回原始字符串
 * 一次全表扫描，将所有 market_code 的数据全部分发到字符串缓存
 */
static void loadAllStr20FieldAsString(
    H5FilePtr& h5file,
    const std::string& h5_path,
    const std::string& field_name
) {
    H5::DataSet dataset = h5file->openDataSet(field_name);
    H5::DataSpace dataspace = dataset.getSpace();
    hsize_t dims[1];
    int ndims = dataspace.getSimpleExtentDims(dims);

    if (ndims < 1 || dims[0] == 0) {
        return;
    }

    size_t total = dims[0];

    H5::CompType comp_type(sizeof(H5Str20Record));
    comp_type.insertMember("trade_date", HOFFSET(H5Str20Record, datetime),
                           H5::PredType::NATIVE_INT32);
    comp_type.insertMember("market_code", HOFFSET(H5Str20Record, market_code),
                           H5::StrType(H5::PredType::C_S1, 10));
    comp_type.insertMember("str_value", HOFFSET(H5Str20Record, str_value),
                           H5::StrType(H5::PredType::C_S1, 20));

    std::vector<H5Str20Record> records(total);
    dataset.read(records.data(), comp_type);

    std::unordered_map<std::string, std::vector<std::pair<Datetime, std::string>>> all_data;

    for (size_t i = 0; i < total; ++i) {
        try {
            Datetime date = parseDateInt(records[i].datetime);
            std::string code(records[i].market_code,
                             strnlen(records[i].market_code, 10));
            std::string str_val(records[i].str_value, strnlen(records[i].str_value, 20));
            all_data[code].emplace_back(date, std::move(str_val));
        } catch (...) {
        }
    }

    {
        std::unique_lock<std::shared_mutex> lock(g_str_cache_mutex);
        auto& field_cache = g_str_cache[h5_path][field_name];
        for (auto& [code, data] : all_data) {
            field_cache[code] = std::move(data);
        }
    }
}

/**
 * 读取字符串型字段 (str_value: S8)，返回原始字符串
 * 一次全表扫描，将所有 market_code 的数据全部分发到字符串缓存
 */
static void loadAllStr8FieldAsString(
    H5FilePtr& h5file,
    const std::string& h5_path,
    const std::string& field_name
) {
    H5::DataSet dataset = h5file->openDataSet(field_name);
    H5::DataSpace dataspace = dataset.getSpace();
    hsize_t dims[1];
    int ndims = dataspace.getSimpleExtentDims(dims);

    if (ndims < 1 || dims[0] == 0) {
        return;
    }

    size_t total = dims[0];

    H5::CompType comp_type(sizeof(H5Str8Record));
    comp_type.insertMember("trade_date", HOFFSET(H5Str8Record, datetime),
                           H5::PredType::NATIVE_INT32);
    comp_type.insertMember("market_code", HOFFSET(H5Str8Record, market_code),
                           H5::StrType(H5::PredType::C_S1, 10));
    comp_type.insertMember("str_value", HOFFSET(H5Str8Record, str_value),
                           H5::StrType(H5::PredType::C_S1, 8));

    std::vector<H5Str8Record> records(total);
    dataset.read(records.data(), comp_type);

    std::unordered_map<std::string, std::vector<std::pair<Datetime, std::string>>> all_data;

    for (size_t i = 0; i < total; ++i) {
        try {
            Datetime date = parseDateInt(records[i].datetime);
            std::string code(records[i].market_code,
                             strnlen(records[i].market_code, 10));
            std::string str_val(records[i].str_value, strnlen(records[i].str_value, 8));
            all_data[code].emplace_back(date, std::move(str_val));
        } catch (...) {
        }
    }

    {
        std::unique_lock<std::shared_mutex> lock(g_str_cache_mutex);
        auto& field_cache = g_str_cache[h5_path][field_name];
        for (auto& [code, data] : all_data) {
            field_cache[code] = std::move(data);
        }
    }
}

/**
 * 自动检测字段类型并全量加载字符串数据到 g_str_cache
 * 一次全表扫描后所有 market_code 的数据都已写入缓存
 */
static void loadAllStrFieldAuto(
    H5FilePtr& h5file,
    const std::string& h5_path,
    const std::string& field_name
) {
    H5::DataSet dataset = h5file->openDataSet(field_name);
    H5::CompType file_type(dataset);

    int num_members = file_type.getNmembers();
    for (int i = 0; i < num_members; ++i) {
        std::string member_name = file_type.getMemberName(i);
        if (member_name == "str_value") {
            H5::DataType member_type = file_type.getMemberDataType(i);
            size_t str_size = member_type.getSize();
            dataset.close();
            if (str_size <= 8) {
                loadAllStr8FieldAsString(h5file, h5_path, field_name);
            } else {
                loadAllStr20FieldAsString(h5file, h5_path, field_name);
            }
            return;
        }
    }

    dataset.close();
    HKU_WARN("Field [{}] is not a string field, use loadDailyInfoFromH5 for numeric fields", field_name);
}

/**
 * 自动检测字段类型并全量加载数值数据到 g_cache
 * 通过检查数据集的列名来确定：
 *   - 包含 "value" 列 -> 数值型 Float32
 *   - 包含 "str_value" 列 -> 字符串型，再根据 str_value 的字节数区分 S8/S20
 *
 * 核心优化：一次全表扫描后所有 market_code 的数据都已写入缓存，
 * 后续任何 market_code 的查询都直接命中缓存，复杂度从 O(N×M) 降为 O(M)。
 */
static void loadAllFieldAuto(
    H5FilePtr& h5file,
    const std::string& h5_path,
    const std::string& field_name
) {
    H5::DataSet dataset = h5file->openDataSet(field_name);
    H5::CompType file_type(dataset);

    // 检测表中是否有 "value" 或 "str_value" 列
    int num_members = file_type.getNmembers();
    for (int i = 0; i < num_members; ++i) {
        std::string member_name = file_type.getMemberName(i);
        if (member_name == "value") {
            dataset.close();
            loadAllFloatField(h5file, h5_path, field_name);
            return;
        } else if (member_name == "str_value") {
            // 获取字符串字段的大小
            H5::DataType member_type = file_type.getMemberDataType(i);
            size_t str_size = member_type.getSize();
            dataset.close();
            if (str_size <= 8) {
                loadAllStr8Field(h5file, h5_path, field_name);
            } else {
                loadAllStr20Field(h5file, h5_path, field_name);
            }
            return;
        }
    }

    dataset.close();
    HKU_ERROR("Unknown table format for field: {}", field_name);
}

#endif  // HKU_ENABLE_HDF5_KDATA

// ==================== 公共函数实现 ====================

const std::vector<std::pair<Datetime, price_t>>& loadDailyInfoFromH5(
    const std::string& h5_path,
    const std::string& market_code,
    const std::string& field_name
) {
    // 静态空向量，用于缓存未命中或 HDF5 未启用时返回
    static const std::vector<std::pair<Datetime, price_t>> s_empty;

#if HKU_ENABLE_HDF5_KDATA
    // 快速路径：检查缓存是否已命中
    {
        std::shared_lock<std::shared_mutex> lock(g_cache_mutex);
        auto path_it = g_cache.find(h5_path);
        if (path_it != g_cache.end()) {
            auto field_it = path_it->second.find(field_name);
            if (field_it != path_it->second.end()) {
                auto code_it = field_it->second.find(market_code);
                if (code_it != field_it->second.end()) {
                    return code_it->second;
                }
            }
        }
    }

    // 检查该 field 是否已经全量加载过（加载过但该 market_code 不存在于大表中）
    std::string field_key = _makeFieldKey(h5_path, field_name);
    {
        std::shared_lock<std::shared_mutex> lock(g_loaded_fields_mutex);
        if (g_loaded_fields.count(field_key)) {
            // 已经全量加载过，该 market_code 确实不存在
            return s_empty;
        }
    }

    // 未全量加载，需要一次性扫描整张大表
    // 使用写锁进行双重检查，确保多线程下只有一个线程执行 HDF5 读取
    {
        std::unique_lock<std::shared_mutex> lock(g_loaded_fields_mutex);
        if (g_loaded_fields.count(field_key)) {
            // 另一个线程已经完成加载，直接从缓存取数据
            lock.unlock();
            std::shared_lock<std::shared_mutex> cache_lock(g_cache_mutex);
            auto path_it = g_cache.find(h5_path);
            if (path_it != g_cache.end()) {
                auto field_it = path_it->second.find(field_name);
                if (field_it != path_it->second.end()) {
                    auto code_it = field_it->second.find(market_code);
                    if (code_it != field_it->second.end()) {
                        return code_it->second;
                    }
                }
            }
            return s_empty;
        }

        // 当前线程负责加载，持有写锁期间其他线程会阻塞在此
        H5FilePtr h5file = getH5File(h5_path);
        if (!h5file) {
            HKU_WARN("HDF5 file not found: {}", h5_path);
            return s_empty;
        }

        try {
            H5::Exception::dontPrint();

            // 检查表是否存在
            if (!h5file->exists(field_name)) {
                HKU_WARN("Table not found in HDF5: /{}", field_name);
                g_loaded_fields.insert(field_key);  // 标记已处理，避免重复尝试
                return s_empty;
            }

            // 一次性全量加载该 field 的所有 market_code 数据到 g_cache
            loadAllFieldAuto(h5file, h5_path, field_name);

            // 标记该 field 已全量加载
            g_loaded_fields.insert(field_key);

        } catch (H5::Exception& e) {
            HKU_ERROR("HDF5 read error for field [{}]: {}", field_name, e.getDetailMsg());
            return s_empty;
        } catch (std::exception& e) {
            HKU_ERROR("Error loading daily info [{}]: {}", field_name, e.what());
            return s_empty;
        }
    }

    // 从缓存中取出目标 market_code 的数据
    {
        std::shared_lock<std::shared_mutex> lock(g_cache_mutex);
        auto path_it = g_cache.find(h5_path);
        if (path_it != g_cache.end()) {
            auto field_it = path_it->second.find(field_name);
            if (field_it != path_it->second.end()) {
                auto code_it = field_it->second.find(market_code);
                if (code_it != field_it->second.end()) {
                    return code_it->second;
                }
            }
        }
    }

    return s_empty;
#else
    return s_empty;
#endif
}

const std::vector<std::pair<Datetime, std::string>>& loadDailyInfoStrFromH5(
    const std::string& h5_path,
    const std::string& market_code,
    const std::string& field_name
) {
    // 静态空向量，用于缓存未命中或 HDF5 未启用时返回
    static const std::vector<std::pair<Datetime, std::string>> s_empty;

#if HKU_ENABLE_HDF5_KDATA
    // 快速路径：检查字符串缓存是否已命中
    {
        std::shared_lock<std::shared_mutex> lock(g_str_cache_mutex);
        auto path_it = g_str_cache.find(h5_path);
        if (path_it != g_str_cache.end()) {
            auto field_it = path_it->second.find(field_name);
            if (field_it != path_it->second.end()) {
                auto code_it = field_it->second.find(market_code);
                if (code_it != field_it->second.end()) {
                    return code_it->second;
                }
            }
        }
    }

    // 检查该 field 是否已经全量加载过
    std::string field_key = _makeFieldKey(h5_path, field_name);
    {
        std::shared_lock<std::shared_mutex> lock(g_str_loaded_fields_mutex);
        if (g_str_loaded_fields.count(field_key)) {
            // 已经全量加载过，该 market_code 确实不存在
            return s_empty;
        }
    }

    // 未全量加载，需要一次性扫描整张大表
    // 使用写锁进行双重检查，确保多线程下只有一个线程执行 HDF5 读取
    {
        std::unique_lock<std::shared_mutex> lock(g_str_loaded_fields_mutex);
        if (g_str_loaded_fields.count(field_key)) {
            // 另一个线程已经完成加载，直接从缓存取数据
            lock.unlock();
            std::shared_lock<std::shared_mutex> cache_lock(g_str_cache_mutex);
            auto path_it = g_str_cache.find(h5_path);
            if (path_it != g_str_cache.end()) {
                auto field_it = path_it->second.find(field_name);
                if (field_it != path_it->second.end()) {
                    auto code_it = field_it->second.find(market_code);
                    if (code_it != field_it->second.end()) {
                        return code_it->second;
                    }
                }
            }
            return s_empty;
        }

        // 当前线程负责加载
        H5FilePtr h5file = getH5File(h5_path);
        if (!h5file) {
            HKU_WARN("HDF5 file not found: {}", h5_path);
            return s_empty;
        }

        try {
            H5::Exception::dontPrint();

            if (!h5file->exists(field_name)) {
                HKU_WARN("Table not found in HDF5: /{}", field_name);
                g_str_loaded_fields.insert(field_key);  // 标记已处理
                return s_empty;
            }

            // 一次性全量加载该 field 的所有 market_code 字符串数据到 g_str_cache
            loadAllStrFieldAuto(h5file, h5_path, field_name);

            // 标记该 field 已全量加载
            g_str_loaded_fields.insert(field_key);

        } catch (H5::Exception& e) {
            HKU_ERROR("HDF5 read error for str field [{}]: {}", field_name, e.getDetailMsg());
            return s_empty;
        } catch (std::exception& e) {
            HKU_ERROR("Error loading daily info str [{}]: {}", field_name, e.what());
            return s_empty;
        }
    }

    // 从缓存中取出目标 market_code 的数据
    {
        std::shared_lock<std::shared_mutex> lock(g_str_cache_mutex);
        auto path_it = g_str_cache.find(h5_path);
        if (path_it != g_str_cache.end()) {
            auto field_it = path_it->second.find(field_name);
            if (field_it != path_it->second.end()) {
                auto code_it = field_it->second.find(market_code);
                if (code_it != field_it->second.end()) {
                    return code_it->second;
                }
            }
        }
    }

    return s_empty;
#else
    return s_empty;
#endif
}

void HKU_API clearDailyInfoCache() {
#if HKU_ENABLE_HDF5_KDATA
    // 锁获取顺序必须与 loadDailyInfoFromH5/loadDailyInfoStrFromH5 一致：
    // 先 loaded_fields_mutex，再 cache_mutex，最后 h5file_mutex
    std::unique_lock<std::shared_mutex> lock1(g_loaded_fields_mutex);
    std::unique_lock<std::shared_mutex> lock2(g_str_loaded_fields_mutex);
    std::unique_lock<std::shared_mutex> lock3(g_cache_mutex);
    std::unique_lock<std::shared_mutex> lock4(g_str_cache_mutex);
    std::unique_lock<std::shared_mutex> lock5(g_h5file_mutex);
    g_loaded_fields.clear();
    g_str_loaded_fields.clear();
    g_cache.clear();
    g_str_cache.clear();
    g_h5file_cache.clear();
#endif
    // 同时清理 IDailyInfo 的 SQLite 缓存
    clearDailyInfoSQLiteCache();
}

}  // namespace hku
