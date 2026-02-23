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
 * 读取数值型字段 (value: Float32)
 * 采用分块读取 (Hyperslab) 方式，避免大表一次性加载导致 OOM
 */
static std::vector<std::pair<Datetime, price_t>> loadFloatField(
    H5FilePtr& h5file,
    const std::string& field_name,
    const std::string& market_code
) {
    std::vector<std::pair<Datetime, price_t>> result;

    H5::DataSet dataset = h5file->openDataSet(field_name);
    H5::DataSpace dataspace = dataset.getSpace();
    hsize_t dims[1];
    int ndims = dataspace.getSimpleExtentDims(dims);

    if (ndims < 1 || dims[0] == 0) {
        return result;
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

    // 分块读取，每次最多 50 万条（约 9MB），避免大表 OOM
    static constexpr hsize_t CHUNK_SIZE = 500000;
    result.reserve(4096);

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
            if (strncmp(records[i].market_code, market_code.c_str(), 10) != 0) {
                continue;
            }

            try {
                Datetime date = parseDateInt(records[i].datetime);
                result.emplace_back(date, static_cast<price_t>(records[i].value));
            } catch (...) {
                // 跳过无效日期
            }
        }
    }

    return result;
}

/**
 * 读取字符串型字段 (str_value: S20)，通过 hash 转为 price_t
 */
static std::vector<std::pair<Datetime, price_t>> loadStr20Field(
    H5FilePtr& h5file,
    const std::string& field_name,
    const std::string& market_code
) {
    std::vector<std::pair<Datetime, price_t>> result;

    H5::DataSet dataset = h5file->openDataSet(field_name);
    H5::DataSpace dataspace = dataset.getSpace();
    hsize_t dims[1];
    int ndims = dataspace.getSimpleExtentDims(dims);

    if (ndims < 1 || dims[0] == 0) {
        return result;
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

    result.reserve(4096);

    for (size_t i = 0; i < total; ++i) {
        if (strncmp(records[i].market_code, market_code.c_str(), 10) != 0) {
            continue;
        }

        try {
            Datetime date = parseDateInt(records[i].datetime);
            // 字符串字段通过 hash 转换为 price_t
            std::string str_val(records[i].str_value, strnlen(records[i].str_value, 20));
            result.emplace_back(date, static_cast<price_t>(std::hash<std::string>{}(str_val)));
        } catch (...) {
        }
    }

    return result;
}

/**
 * 读取字符串型字段 (str_value: S8)，通过 hash 转为 price_t
 */
static std::vector<std::pair<Datetime, price_t>> loadStr8Field(
    H5FilePtr& h5file,
    const std::string& field_name,
    const std::string& market_code
) {
    std::vector<std::pair<Datetime, price_t>> result;

    H5::DataSet dataset = h5file->openDataSet(field_name);
    H5::DataSpace dataspace = dataset.getSpace();
    hsize_t dims[1];
    int ndims = dataspace.getSimpleExtentDims(dims);

    if (ndims < 1 || dims[0] == 0) {
        return result;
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

    result.reserve(4096);

    for (size_t i = 0; i < total; ++i) {
        if (strncmp(records[i].market_code, market_code.c_str(), 10) != 0) {
            continue;
        }

        try {
            Datetime date = parseDateInt(records[i].datetime);
            std::string str_val(records[i].str_value, strnlen(records[i].str_value, 8));
            result.emplace_back(date, static_cast<price_t>(std::hash<std::string>{}(str_val)));
        } catch (...) {
        }
    }

    return result;
}

/**
 * 读取字符串型字段 (str_value: S20)，返回原始字符串
 */
static std::vector<std::pair<Datetime, std::string>> loadStr20FieldAsString(
    H5FilePtr& h5file,
    const std::string& field_name,
    const std::string& market_code
) {
    std::vector<std::pair<Datetime, std::string>> result;

    H5::DataSet dataset = h5file->openDataSet(field_name);
    H5::DataSpace dataspace = dataset.getSpace();
    hsize_t dims[1];
    int ndims = dataspace.getSimpleExtentDims(dims);

    if (ndims < 1 || dims[0] == 0) {
        return result;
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

    result.reserve(4096);

    for (size_t i = 0; i < total; ++i) {
        if (strncmp(records[i].market_code, market_code.c_str(), 10) != 0) {
            continue;
        }

        try {
            Datetime date = parseDateInt(records[i].datetime);
            std::string str_val(records[i].str_value, strnlen(records[i].str_value, 20));
            result.emplace_back(date, std::move(str_val));
        } catch (...) {
        }
    }

    return result;
}

/**
 * 读取字符串型字段 (str_value: S8)，返回原始字符串
 */
static std::vector<std::pair<Datetime, std::string>> loadStr8FieldAsString(
    H5FilePtr& h5file,
    const std::string& field_name,
    const std::string& market_code
) {
    std::vector<std::pair<Datetime, std::string>> result;

    H5::DataSet dataset = h5file->openDataSet(field_name);
    H5::DataSpace dataspace = dataset.getSpace();
    hsize_t dims[1];
    int ndims = dataspace.getSimpleExtentDims(dims);

    if (ndims < 1 || dims[0] == 0) {
        return result;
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

    result.reserve(4096);

    for (size_t i = 0; i < total; ++i) {
        if (strncmp(records[i].market_code, market_code.c_str(), 10) != 0) {
            continue;
        }

        try {
            Datetime date = parseDateInt(records[i].datetime);
            std::string str_val(records[i].str_value, strnlen(records[i].str_value, 8));
            result.emplace_back(date, std::move(str_val));
        } catch (...) {
        }
    }

    return result;
}

/**
 * 自动检测字段类型并选择读取方式（字符串版本）
 * 字符串字段返回原始字符串，数值字段返回空结果
 */
static std::vector<std::pair<Datetime, std::string>> loadStrFieldAuto(
    H5FilePtr& h5file,
    const std::string& field_name,
    const std::string& market_code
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
                return loadStr8FieldAsString(h5file, field_name, market_code);
            } else {
                return loadStr20FieldAsString(h5file, field_name, market_code);
            }
        }
    }

    dataset.close();
    HKU_WARN("Field [{}] is not a string field, use loadDailyInfoFromH5 for numeric fields", field_name);
    return {};
}

/**
 * 自动检测字段类型并选择读取方式
 * 通过检查数据集的列名来确定：
 *   - 包含 "value" 列 -> 数值型 Float32
 *   - 包含 "str_value" 列 -> 字符串型，再根据 str_value 的字节数区分 S8/S20
 */
static std::vector<std::pair<Datetime, price_t>> loadFieldAuto(
    H5FilePtr& h5file,
    const std::string& field_name,
    const std::string& market_code
) {
    H5::DataSet dataset = h5file->openDataSet(field_name);
    H5::CompType file_type(dataset);

    // 检测表中是否有 "value" 或 "str_value" 列
    int num_members = file_type.getNmembers();
    for (int i = 0; i < num_members; ++i) {
        std::string member_name = file_type.getMemberName(i);
        if (member_name == "value") {
            dataset.close();
            return loadFloatField(h5file, field_name, market_code);
        } else if (member_name == "str_value") {
            // 获取字符串字段的大小
            H5::DataType member_type = file_type.getMemberDataType(i);
            size_t str_size = member_type.getSize();
            dataset.close();
            if (str_size <= 8) {
                return loadStr8Field(h5file, field_name, market_code);
            } else {
                return loadStr20Field(h5file, field_name, market_code);
            }
        }
    }

    dataset.close();
    HKU_ERROR("Unknown table format for field: {}", field_name);
    return {};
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
    // 检查缓存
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
            return s_empty;
        }

        // 自动检测字段类型并读取
        auto result = loadFieldAuto(h5file, field_name, market_code);

        // 无论是否为空都写入缓存，避免重复尝试加载不存在的数据
        {
            std::unique_lock<std::shared_mutex> lock(g_cache_mutex);
            g_cache[h5_path][field_name][market_code] = std::move(result);
            return g_cache[h5_path][field_name][market_code];
        }

    } catch (H5::Exception& e) {
        HKU_ERROR("HDF5 read error for field [{}]: {}", field_name, e.getDetailMsg());
    } catch (std::exception& e) {
        HKU_ERROR("Error loading daily info [{}]: {}", field_name, e.what());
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
    // 检查字符串缓存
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

    H5FilePtr h5file = getH5File(h5_path);
    if (!h5file) {
        HKU_WARN("HDF5 file not found: {}", h5_path);
        return s_empty;
    }

    try {
        H5::Exception::dontPrint();

        if (!h5file->exists(field_name)) {
            HKU_WARN("Table not found in HDF5: /{}", field_name);
            return s_empty;
        }

        // 自动检测字段类型并读取字符串
        auto result = loadStrFieldAuto(h5file, field_name, market_code);

        // 无论是否为空都写入缓存，避免重复尝试加载不存在的数据
        {
            std::unique_lock<std::shared_mutex> lock(g_str_cache_mutex);
            g_str_cache[h5_path][field_name][market_code] = std::move(result);
            return g_str_cache[h5_path][field_name][market_code];
        }

    } catch (H5::Exception& e) {
        HKU_ERROR("HDF5 read error for str field [{}]: {}", field_name, e.getDetailMsg());
    } catch (std::exception& e) {
        HKU_ERROR("Error loading daily info str [{}]: {}", field_name, e.what());
    }

    return s_empty;
#else
    return s_empty;
#endif
}

void HKU_API clearDailyInfoCache() {
#if HKU_ENABLE_HDF5_KDATA
    std::unique_lock<std::shared_mutex> lock1(g_cache_mutex);
    std::unique_lock<std::shared_mutex> lock2(g_str_cache_mutex);
    std::unique_lock<std::shared_mutex> lock3(g_h5file_mutex);
    g_cache.clear();
    g_str_cache.clear();
    g_h5file_cache.clear();
#endif
    // 同时清理 IDailyInfo 的 SQLite 缓存
    clearDailyInfoSQLiteCache();
}

}  // namespace hku
