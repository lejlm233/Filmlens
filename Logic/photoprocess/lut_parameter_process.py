import numpy as np
import cv2
from Logic.ioprocess.parameter_match import match_lut_path

# LUT 缓存字典：{name: lut_array}
_lut_cache = {}


def _on_load_lut_image(name):
    """
    加载LUT图像并转换为RGB格式（带缓存）
    :param name: LUT名称
    :return: RGB格式的LUT图像
    """
    path = match_lut_path(name, "lut")
    # 读取LUT图像
    lut_bgr = cv2.imread(path)
    if lut_bgr is None:
        raise FileNotFoundError(f"LUT file not found: {path}")
    # 将LUT图像从BGR格式转换为RGB格式
    lut = cv2.cvtColor(lut_bgr, cv2.COLOR_BGR2RGB)
    return lut


def clear_lut_cache():
    """清空 LUT 缓存"""
    global _lut_cache
    _lut_cache.clear()


def _lut_preview_fast(name, row=8, size=64):
    """
    快速LUT预览处理（无缩放场景专用，完全向量化）
    :param name: LUT名称
    :param row: LUT图像中的行数
    :param size: LUT块大小
    :return: 重组后的LUT数组 (512, 64, 64, 3)
    """
    cache_key = f"{name}_preview"
    
    # 检查缓存
    if cache_key in _lut_cache:
        return _lut_cache[cache_key]
    
    # 加载LUT图像
    lut = _on_load_lut_image(name)
    
    blocks_count = size  # 512个块
    
    # 预计算所有块的起始坐标
    indices = np.arange(blocks_count)
    x_starts = (indices % row) * size
    y_starts = (indices // row) * size
    
    # 使用列表推导提取所有块（比循环赋值更快）
    blocks = [lut[y:y+size, x:x+size].copy() for y, x in zip(y_starts, x_starts)]
    
    # 堆叠成最终数组
    reshapelut = np.stack(blocks, axis=0)
    
    # 缓存结果
    _lut_cache[cache_key] = reshapelut
    
    return reshapelut


def lut_resize(name, row=8, size_input=64, size_output=256, scale=None):
    """
    优化后的LUT处理函数（带缓存）
    :param name: LUT名称
    :param row: LUT图像中的行数
    :param size_input: 输入LUT块大小
    :param size_output: 输出LUT块大小
    :param scale: 缩放比例
    :return: 重塑后的LUT数组
    """
    # 生成缓存键
    cache_key = f"{name}_{size_output}"
    
    # 检查缓存
    if cache_key in _lut_cache:
        return _lut_cache[cache_key]
    
    # 预览场景特殊优化：无需缩放，使用快速路径
    if size_input == size_output:
        result = _lut_preview_fast(name, row, size_input)
        _lut_cache[cache_key] = result
        return result
    
    # 加载LUT图像
    lut = _on_load_lut_image(name)
    if scale is None:
        scale = size_output // size_input

    # 验证输入参数
    if size_output % size_input != 0:
        raise ValueError("size_output must be divisible by size_input")
    
    if scale != size_output // size_input:
        raise ValueError("scale must equal size_output // size_input")

    # 预计算缩放参数
    blocks_count = size_input  # 块的数量等于输入大小
    total_output_size = blocks_count * scale

    # 创建输出数组
    reshapelut = np.empty((total_output_size, size_output, size_output, 3), dtype=np.uint8)

    # 预计算resize参数（如果需要）
    need_resize = size_input != size_output
    resize_args = (size_output, size_output) if need_resize else None
    
    # 向量化处理：预先计算所有块位置
    x_coords = [(i % row) * size_input for i in range(blocks_count)]
    y_coords = [(i // row) * size_input for i in range(blocks_count)]
    
    # 处理每个块
    for i in range(blocks_count):
        # 计算块的位置
        x = x_coords[i]
        y = y_coords[i]
        
        # 提取块（使用视图而非复制）
        lut_block = lut[y:y+size_input, x:x+size_input]
        
        # 缩放块 - 使用最近邻插值提高性能
        if need_resize:
            resized_block = cv2.resize(
                lut_block, 
                resize_args, 
                interpolation=cv2.INTER_NEAREST  # 更快的插值方法
            )
        else:
            resized_block = lut_block
        
        # 填充到输出数组
        start_row = i * scale
        end_row = start_row + scale
        reshapelut[start_row:end_row, :, :, :] = resized_block[np.newaxis, :, :, :] if scale == 1 else \
                                                np.repeat(resized_block[np.newaxis, :, :, :], scale, axis=0)
    
    # 缓存结果
    _lut_cache[cache_key] = reshapelut
    
    return reshapelut


def lut_photo(name, row=8, size_input=64, size_output=256, scale=4):
    """
    缩放64大小LUT图片为256后生成LUT应用数据
    :param name: LUT名称
    :param row: LUT图像中的行数
    :param size_input: 输入LUT块大小
    :param size_output: 输出LUT块大小
    :param scale: 缩放比例
    :return: 处理后的LUT数据
    """
    return lut_resize(name, row, size_input, size_output, scale)


def lut_preview(name, row=8, size_input=64, size_output=64, scale=1):
    """
    64大小LUT给预览用（优化版本）
    :param name: LUT名称
    :param row: LUT图像中的行数
    :param size_input: 输入LUT块大小
    :param size_output: 输出LUT块大小
    :param scale: 缩放比例
    :return: 处理后的LUT数据
    """
    # 预览场景特殊优化：直接调用快速路径
    return _lut_preview_fast(name, row, size_input)


def lut_process_out(src, lut):
    """
    将LUT应用到图像上
    :param src: 源图像
    :param lut: LUT查找表
    :return: 应用LUT后的图像
    """
    # 确保输入图像为uint8类型
    if src.dtype != np.uint8:
        src = src.astype(np.uint8)
    
    # 使用高级索引应用LUT
    return lut[src[..., 2], src[..., 1], src[..., 0]]