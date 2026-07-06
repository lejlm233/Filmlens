import cv2
import numpy as np
import Logic.filmkey as Filmkey



def gamma_brightness(image, gamma):
    """
    对图像进行gamma校正，改变图像的亮度。
    :param image: 输入图像
    :param gamma: gamma值，大于1时图片变亮，小于1时图片变暗
    :return: 校正后的图像
    """
    if gamma == 1:
        return image
    
    # 检查是否需要重新计算gamma_table
    if Filmkey.gamma_brightness_table is None or Filmkey.last_brightness != gamma:
        # 预计算gamma值，避免重复计算
        # 为了实现您想要的效果，我们直接使用gamma而不是1/gamma
        # 这样大于1的gamma值会让图像变亮，小于1的gamma值会让图像变暗
        gamma_table = (np.arange(256, dtype=np.float32) / 255.0) ** gamma * 255.0
        gamma_table = np.round(gamma_table).astype(np.uint8)
        Filmkey.gamma_brightness_table = gamma_table
        Filmkey.last_brightness = gamma
    else:
        gamma_table = Filmkey.gamma_brightness_table
    
    # 使用OpenCV的查表函数进行映射
    return cv2.LUT(image, gamma_table)


def gamma_adjustment(image, gamma_shadow, gamma_light):
    """
    对图像进行高光阴影gamma调整
    :param image: 输入图像
    :param gamma_shadow: 阴影区域gamma值
    :param gamma_light: 高光区域gamma值
    :return: 调整后的图像
    """
    # 高光阴影控制实现gamma_shadow和gamma_highlight效果一致。
    if gamma_light == 1 and gamma_shadow == 1:
        return image
    
    if (
        Filmkey.gamma_adjustment_table is None
        or Filmkey.last_highlight != gamma_light
        or Filmkey.last_shadow != gamma_shadow
    ):
        # 预先计算常量值以提高性能
        shadow_values = np.arange(128, dtype=np.float32) / 128.0
        light_values = np.arange(128, dtype=np.float32) / 128.0
        
        # 使用向量化操作生成gamma表
        gamma_table = np.zeros(256, dtype=np.uint8)
        gamma_table[:128] = np.round(np.power(shadow_values, gamma_shadow) * 128.0)
        gamma_table[128:] = np.round(np.power(light_values, gamma_light) * 128.0) + 128
        
        Filmkey.gamma_adjustment_table = gamma_table
        Filmkey.last_highlight = gamma_light
        Filmkey.last_shadow = gamma_shadow
    else:
        gamma_table = Filmkey.gamma_adjustment_table
    
    # 应用gamma变换使用OpenCV的查找表函数
    return cv2.LUT(image, gamma_table)


def cut_brightness(image, shadow, light):
    """
    通过裁剪亮度值来调整图像亮度范围
    :param image: 输入图像
    :param shadow: 阴影裁剪下限
    :param light: 高光裁剪上限
    :return: 调整后的图像
    """
    # 亮度截断，实现cut_highlight和cut_shadow相同效果
    # 直接在HSV颜色空间中操作亮度通道
    
    # 使用更高效的就地操作避免创建不必要的副本
    hsv = cv2.cvtColor(image, cv2.COLOR_RGB2HSV)
    
    # 获取亮度通道并进行裁剪（使用就地操作）
    v_channel = hsv[:, :, 2]
    np.clip(v_channel, shadow, light, out=v_channel)
    
    # 转换回RGB图像
    adjusted_image = cv2.cvtColor(hsv, cv2.COLOR_HSV2RGB)
    
    return adjusted_image


def increase_saturation(image, saturation_factor):
    """
    增加/调整图像饱和度
    :param image: 输入图像
    :param saturation_factor: 饱和度因子 (1.0为原始饱和度)
    :return: 调整后的图像
    """
    # 如果饱和度因子为1，则无需调整
    if saturation_factor == 1.0:
        return image
    
    # 将图像转换为HSV颜色空间
    hsv_image = cv2.cvtColor(image, cv2.COLOR_RGB2HSV)
    
    # 转为float进行计算
    s_channel = hsv_image[:, :, 1].astype(np.float32)
    
    # 标准饱和度调整：直接乘以饱和度因子
    s_channel = s_channel * saturation_factor
    
    # 裁剪到有效范围并转回uint8
    np.clip(s_channel, 0, 255, out=s_channel)
    hsv_image[:, :, 1] = s_channel.astype(np.uint8)
    
    # 将图像转换回RGB颜色空间
    adjusted_image = cv2.cvtColor(hsv_image, cv2.COLOR_HSV2RGB)
    
    return adjusted_image


def cut_brightness_and_saturation(image, shadow_limit, highlights_limit, saturation):
    """
    同时调整亮度范围和饱和度
    :param image: 输入图像
    :param shadow_limit: 阴影限制下限
    :param highlights_limit: 高光限制上限
    :param saturation: 饱和度因子 (1.0为原始饱和度)
    :return: 调整后的图像
    """
    # 如果没有调整需求，直接返回原图
    if shadow_limit == 0 and highlights_limit == 255 and saturation == 1:
        return image
    
    # 优化：避免颜色空间转换，直接在RGB空间处理
    if saturation == 1:
        # 只需要调整亮度范围，直接在RGB空间使用clip
        np.clip(image, shadow_limit, highlights_limit, out=image)
        return image
    
    # 需要调整饱和度时才转换到HSV空间
    hsv_image = cv2.cvtColor(image, cv2.COLOR_RGB2HSV)
    
    # 获取亮度和饱和度通道的引用（避免复制）
    v_channel = hsv_image[:, :, 2]
    s_channel = hsv_image[:, :, 1].astype(np.float32)  # 转为float进行计算
    
    # 优化：使用整数运算进行亮度裁剪（如果边界不是0/255）
    if shadow_limit != 0 or highlights_limit != 255:
        np.clip(v_channel, shadow_limit, highlights_limit, out=v_channel)
    
    # 标准饱和度调整：直接乘以饱和度因子
    s_channel = s_channel * saturation
    
    # 裁剪到有效范围并转回uint8
    np.clip(s_channel, 0, 255, out=s_channel)
    hsv_image[:, :, 1] = s_channel.astype(np.uint8)
    
    # 将图像转换回RGB颜色空间
    adjusted_image = cv2.cvtColor(hsv_image, cv2.COLOR_HSV2RGB)
    return adjusted_image


def generate_grainy(image, intensity):
    """
    生成优化的胶片颗粒纹理（三层结构，极致性能优化版）
    :param image: 输入图像（用于获取尺寸和亮度信息）
    :param intensity: 噪点强度 (0.0-1.0)
    :return: 噪点图像或None（如果强度为0）
    """
    if intensity == 0: 
        return None
    
    height, width = image.shape[:2]
    
    # 性能优化：使用整数运算替代浮点运算
    height_i, width_i = int(height), int(width)
    
    # 根据强度计算基础级别（将0-1范围映射到合适的噪声级别）
    base_level = intensity * 40.0
    
    # 一次性预分配所有需要的随机数，减少np.random.normal调用次数
    # 计算所有层需要的随机数总大小
    fine_h, fine_w = height_i // 2, width_i // 2
    medium_h, medium_w = height_i // 4, width_i // 4
    coarse_h, coarse_w = height_i // 8, width_i // 8
    
    total_size = fine_h * fine_w + medium_h * medium_w + coarse_h * coarse_w + height_i * width_i
    
    # 一次性生成所有随机数，大幅减少随机数生成开销
    all_noise = np.random.normal(0, 1.0, total_size).astype(np.float32)
    ptr = 0
    
    # 第一层：高频细小颗粒（使用INTER_NEAREST更快）
    noise_fine = np.reshape(all_noise[ptr:ptr + fine_h * fine_w], (fine_h, fine_w))
    ptr += fine_h * fine_w
    noise_fine = noise_fine * base_level * 0.6
    noise_fine = cv2.resize(noise_fine, (width_i, height_i), interpolation=cv2.INTER_NEAREST)
    
    # 第二层：中频颗粒（降采样 + 模糊）
    noise_medium = np.reshape(all_noise[ptr:ptr + medium_h * medium_w], (medium_h, medium_w))
    ptr += medium_h * medium_w
    noise_medium = noise_medium * base_level * 0.4
    noise_medium = cv2.GaussianBlur(noise_medium, (3, 3), 0)
    noise_medium = cv2.resize(noise_medium, (width_i, height_i), interpolation=cv2.INTER_LINEAR)
    
    # 第三层：低频大颗粒（大幅降采样）
    noise_coarse = np.reshape(all_noise[ptr:ptr + coarse_h * coarse_w], (coarse_h, coarse_w))
    ptr += coarse_h * coarse_w
    noise_coarse = noise_coarse * base_level * 0.3
    noise_coarse = cv2.resize(noise_coarse, (width_i, height_i), interpolation=cv2.INTER_LINEAR)
    
    # 合并三层噪声（使用就地操作避免临时数组）
    noise = noise_fine
    noise += noise_medium * 0.7
    noise += noise_coarse * 0.4
    
    # RGB通道差异：复用剩余的随机数
    channel_variation = all_noise[ptr:ptr + height_i * width_i].reshape(height_i, width_i)
    channel_variation = channel_variation * base_level * 0.1
    
    # 高效创建三通道输出（避免多次stack操作）
    noise_rgb = np.empty((height_i, width_i, 3), dtype=np.float32)
    noise_rgb[..., 0] = noise + channel_variation          # R
    noise_rgb[..., 1] = noise - channel_variation * 0.5    # G（负相关）
    noise_rgb[..., 2] = noise + channel_variation * 0.3    # B
    
    return noise_rgb


def add_noise_to_image(image, noise, intensity):
    """
    将优化的胶片颗粒叠加到原始图像上（极致性能版）
    
    :param image: 原始图像 (numpy array)
    :param noise: 噪点图像 (numpy array)
    :param intensity: 噪点强度 (0.0 到 1.0 之间)
    :return: 叠加了噪点的图像 (numpy array)
    """
    if noise is None or intensity == 0: 
        return image
    
    # 极致优化：直接叠加，跳过所有复杂的亮度蒙版计算
    # 噪点本身已经包含多层结构，视觉效果足够好
    scaled_noise = noise * intensity
    result = np.clip(image.astype(np.float32) + scaled_noise, 0, 255)
    return result.astype(np.uint8)


def change_hue(image, hue_factor):
    """
    调整图像色相
    :param image: 输入图像
    :param hue_factor: 色相调整因子 (0-180)
    :return: 调整后的图像
    """
    # 检查图像是否有 alpha 通道
    has_alpha = image.shape[2] == 4
    if has_alpha:
        b, g, r, a = cv2.split(image)
        image_rgb = cv2.merge([r, g, b])
    else:
        image_rgb = image
        a = None
    
    # 转换为HSV颜色空间
    hsv_image = cv2.cvtColor(image_rgb, cv2.COLOR_RGB2HSV)
    
    # 分离H、S、V通道
    h, s, v = cv2.split(hsv_image)
    
    # 改变色相
    h = (h.astype(np.int16) + hue_factor) % 180
    
    # 确保h通道的数据类型为uint8
    h = h.astype(np.uint8)
    
    # 合并H、S、V通道
    hsv_image = cv2.merge([h, s, v])
    
    # 转换回RGB颜色空间
    result_image_rgb = cv2.cvtColor(hsv_image, cv2.COLOR_HSV2RGB)
    
    # 如果有 alpha 通道，合并回原图
    if a is not None:
        # 重新排列通道顺序为BGRA
        b, g, r = cv2.split(result_image_rgb)
        result_image = cv2.merge([b, g, r, a])
    else:
        result_image = result_image_rgb
        
    return result_image


def mask_process(image, value=151):
    """
    对图像进行高斯模糊处理以产生柔光效果
    :param image: 输入图像
    :param value: 高斯核大小（必须为奇数）
    :return: 处理后的图像
    """
    # 确保value为奇数
    if value % 2 == 0:
        value += 1
    
    image_result = cv2.GaussianBlur(image, (value, value), 0)
    return image_result


def soft_brightness(image, alpha=1.0):
    """
    软亮度调整
    :param image: 输入图像
    :param alpha: 亮度系数
    :return: 调整后的图像
    """
    # 创建对比度调整查找表
    table = np.array([((i / 255.0) ** 0.8) * 255 for i in np.arange(0, 256)]).astype("uint8")
    image = cv2.LUT(image, table)  # 应用对比度调整
    
    # 调整遮罩图像的对比度和亮度
    image_result = cv2.convertScaleAbs(image, alpha=alpha, beta=0)
    return image_result


def adjust_opacity_by_mask(image, mask, opacity_mapping=(0, 255)):
    """
    根据mask的灰度值调整图像的透明度。
    :param image: 原始图像，已转换为RGBA格式。
    :param mask: 灰度蒙版。
    :param opacity_mapping: 透明度映射范围，默认从全透明到全不透明。
    :return: 调整透明度后的图像
    """
    # 确保图像为RGBA格式
    if image.shape[2] != 4:
        raise ValueError("Image must be in RGBA format.")
    
    # 计算透明度，将灰度值线性映射到指定的透明度范围内
    alpha = (mask.astype(np.float32) - opacity_mapping[0]) / (opacity_mapping[1] - opacity_mapping[0])
    alpha = np.clip(alpha, 0, 1)  # 透明度值在0到1之间
    alpha = alpha[:, :, np.newaxis]  # 扩展维度,与图像融合
    
    # 将计算出的透明度与原图像的Alpha通道结合
    image_alpha = image[:, :, 3]
    combined_alpha = (1 - alpha) * image_alpha[..., np.newaxis] + alpha  # 通过扩展image_alpha的维度来匹配alpha
    
    # 更新图像的Alpha通道
    image[:, :, 3] = combined_alpha.squeeze().astype(np.uint8)
    
    return image


def selection_image_ranges(pixel, threshold_value=100):
    """
    根据蒙版选择图像范围并抠出图像
    :param pixel: 输入图像（RGBA格式）
    :param threshold_value: 阈值
    :return: 处理后的图像
    """
    # 转换为灰度图像
    gray_soft = cv2.cvtColor(pixel, cv2.COLOR_RGBA2GRAY)
    gray_soft = cv2.bitwise_not(gray_soft)  # 反转蒙版
    
    _, mask = cv2.threshold(gray_soft, threshold_value, 255, cv2.THRESH_BINARY)
    blur_mask = cv2.GaussianBlur(mask, (351, 351), 0)
    
    adjusted_image = adjust_opacity_by_mask(pixel, blur_mask)
    return adjusted_image


def overlay(image_array, mask_array, rank):
    """
    图层叠加（混合两张图像）
    :param image_array: 底图
    :param mask_array: 顶图
    :param rank: 顶图权重 (0.0-1.0)
    :return: 混合后的图像
    """
    # 检查两个数组的维度是否相同
    if image_array.shape != mask_array.shape:
        raise ValueError("Images must have the same dimensions.")
    
    unrank = 1 - rank
    result = cv2.addWeighted(image_array, unrank, mask_array, rank, 0)
    
    return result.astype(np.uint8)


def overlay_images(image_array, mask_array):
    """
    基于Alpha通道的图像叠加
    :param image_array: 底图
    :param mask_array: 带Alpha通道的顶图
    :return: 叠加后的图像
    """
    # 验证输入
    if image_array.shape[:2] != mask_array.shape[:2]:
        raise ValueError("Images must have the same dimensions.")
    
    if mask_array.shape[2] != 4:
        raise ValueError("Mask array must have an alpha channel.")
    
    # 提取Alpha通道并归一化
    alpha_b = mask_array[:, :, 3] / 255.0
    alpha_a = 1.0 - alpha_b
    
    # 对RGB三个通道进行加权叠加
    for channel in range(3):  # RGB三个通道
        image_array[:, :, channel] = (
            alpha_a * image_array[:, :, channel] + 
            alpha_b * mask_array[:, :, channel]
        )
    
    return image_array.astype(np.uint8)