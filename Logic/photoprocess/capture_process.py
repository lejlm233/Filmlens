# 在文件开头导入所需模块
import os
import time
import cv2
import json
import concurrent.futures
from datetime import datetime
import numpy as np
from Logic.photoprocess.lut_parameter_process import lut_photo, lut_process_out
from Logic.photoprocess.basic_parameter_process import (
    gamma_brightness,
    gamma_adjustment,
    cut_brightness_and_saturation,
    generate_grainy,
    add_noise_to_image,
)
import Logic.filmkey as Filmkey  # 临时存放
from Logic.photoprocess.photo_create import (
    create_thumbnail,
    create_low_photo,
    create_thumbnail_preview,
)
from plyer import accelerometer
from Logic.ioprocess.photo_alteration_detection import add_photo_revision_time
from Logic.ioprocess.create_driectory import create_directories
from Logic.ioprocess.hardware_process import media_scan
from Logic.ioprocess.data_json_process import load_data, load_local_data

# 加载时间戳样式数据
def load_timestamp_styles():
    """加载时间戳样式配置"""
    try:
        # 使用load_local_data加载timestamp_data.json
        timestamp_list = load_local_data("timestamp_data")
        if timestamp_list is not None:
            # 将列表转换为以name为键的字典
            return {style["name"]: style for style in timestamp_list}
        else:
            print("时间戳样式配置数据为空")
            return {}
    except Exception as e:
        print(f"加载时间戳样式时出错: {e}")
        return {}

# 在图片上添加时间戳（优化版：使用OpenCV替代PIL）
def add_timestamp_to_image(image, timestamp_style_name):
    """
    根据指定样式在图片左下角添加时间戳
    
    Args:
        image: 输入的图片数组 (OpenCV格式)
        timestamp_style_name: 时间戳样式名称
    
    Returns:
        添加时间戳后的图片
    """
    if timestamp_style_name == "OFF":
        return image
    
    # 加载时间戳样式数据
    timestamp_styles = load_timestamp_styles()
    
    if timestamp_style_name not in timestamp_styles:
        print(f"未找到时间戳样式: {timestamp_style_name}")
        return image
    
    style_config = timestamp_styles[timestamp_style_name]
    
    # 获取当前时间并格式化
    now = datetime.now()
    if "S_1" in timestamp_style_name:
        timestamp_text = now.strftime("%Y.%m.%d")
    elif "S_2" in timestamp_style_name:
        timestamp_text = now.strftime("%Y-%m-%d")
    else:
        timestamp_text = now.strftime("%Y/%m/%d %H:%M")
    
    h, w = image.shape[:2]
    
    # 获取字体大小（根据图片大小调整）
    base_size = style_config.get("text_size", 30)
    font_size = int((base_size / 30.0) * (min(h, w) / 800.0) * 30)
    
    # 获取文本颜色（BGR格式，OpenCV使用BGR）
    rgba = style_config.get("rgba", [255, 255, 255, 255])
    # 转换为BGR格式
    color_bgr = (rgba[2], rgba[1], rgba[0])  # RGB -> BGR
    alpha = rgba[3] / 255.0 if len(rgba) > 3 else 1.0  # 透明度 (0-1)
    
    # 选择OpenCV字体（使用内置字体，避免加载外部字体文件）
    # cv2.FONT_HERSHEY_SIMPLEX 是最常用的无衬线字体
    font = cv2.FONT_HERSHEY_SIMPLEX
    
    # 获取文本尺寸（使用getTextSize）
    (text_width, text_height), baseline = cv2.getTextSize(timestamp_text, font, font_size / 30.0, 2)
    
    # 设置文本位置（左下角）
    margin_x = int(w * 0.05)
    margin_y = int(h * 0.05)
    x = margin_x
    y = h - margin_y
    
    # 优化：避免创建新图像，直接在原图上绘制
    # 如果需要透明度，创建一个临时图像
    if alpha < 1.0:
        # 创建带透明度的文本图层
        overlay = image.copy()
        cv2.putText(overlay, timestamp_text, (x, y), font, font_size / 30.0, color_bgr, 2, cv2.LINE_AA)
        # 混合图像
        cv2.addWeighted(overlay, alpha, image, 1 - alpha, 0, image)
    else:
        # 不透明文本，直接绘制
        cv2.putText(image, timestamp_text, (x, y), font, font_size / 30.0, color_bgr, 2, cv2.LINE_AA)
    
    return image

# 保存图片
async def save_photo(filepath, camera_id):
    """
    保存照片的函数
    :param filepath: 照片的路径
    """
    timestr = time.strftime("%Y%m%d_%H%M%S")  # 获取当前时间
    _start_time = time.time()  # 性能监控：记录开始时间
    _timings = []  # 存储各阶段耗时
    
    def _log_time(phase):
        """记录各阶段耗时"""
        elapsed = (time.time() - _start_time) * 1000
        _timings.append(f"{phase}: {elapsed:.2f}ms")

    # 获取加速度计传感器的数据
    try:
        x, y, z = accelerometer.acceleration
        # 计算设备的倾斜角度
        angle = abs(y) / (abs(x) + abs(y) + abs(z))
    except Exception as e:
        angle = 0

    # 读取lut
    lut = lut_photo(Filmkey.set_lut)
    _log_time("LUT加载完成")
    # 处理图片
    dir_name, out_name = os.path.split(filepath)
    photo_out_path = os.path.join(Filmkey.photo_out_path, out_name)
    image_input = cv2.imread(photo_out_path)
    image_rgb = cv2.cvtColor(image_input, cv2.COLOR_BGR2RGB)
    image_cut = frame_cut(image_rgb)

    if camera_id == "front":
        image_cut = cv2.flip(image_cut, 1)
    # 执行图像旋转
    if angle < 0.3:
        image_cut = cv2.flip(cv2.transpose(image_cut), 0)
        #if camera_id == "front":
            #image_cut = cv2.flip(image_cut, 0)
    # 应用lut
    rgb_string = lut_process_out(image_cut, lut)
    
    # 优化：只在参数不为默认值时才进行处理
    if Filmkey.brightness != 1:
        rgb_string = gamma_brightness(rgb_string, Filmkey.brightness)
    
    if Filmkey.shadow != 1 or Filmkey.highlight != 1:
        rgb_string = gamma_adjustment(rgb_string, Filmkey.shadow, Filmkey.highlight)
    
    if Filmkey.shadow_limit != 0 or Filmkey.highlights_limit != 255 or Filmkey.saturation != 1:
        rgb_string = cut_brightness_and_saturation(
            rgb_string, Filmkey.shadow_limit, Filmkey.highlights_limit, Filmkey.saturation
        )
    
    # 优化：只在颗粒强度不为0时才生成和应用噪点
    if Filmkey.particle != 0:
        noise_array = generate_grainy(rgb_string, Filmkey.particle)
        rgb_string = add_noise_to_image(rgb_string, noise_array, Filmkey.particle)

    # 色彩转换
    image_out = cv2.cvtColor(rgb_string, cv2.COLOR_RGB2BGR)
    _log_time("图像处理完成")
    
    # 优化：只在需要时添加时间戳
    style_active_data = load_data("style_active")
    current_camera = Filmkey.set_camera
    timestamp_style = "OFF"  # 默认关闭
    
    if current_camera in style_active_data and "timestamp" in style_active_data[current_camera]:
        timestamp_style = style_active_data[current_camera]["timestamp"]
    
    if timestamp_style != "OFF":
        image_out = add_timestamp_to_image(image_out, timestamp_style)

    # 优化：使用ThreadPoolExecutor并行生成所有需要的图像尺寸
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as executor:
        # 提交三个任务并行执行
        future_low = executor.submit(create_low_photo, image_out)
        future_thumb = executor.submit(create_thumbnail, image_out)
        future_preview = executor.submit(create_thumbnail_preview, image_out)
        
        # 获取结果（会自动等待所有任务完成）
        low_photo = future_low.result()
        thumbnail_photo = future_thumb.result()
        thumbnail_preview = future_preview.result()

    # 确保目录存在（优化：只检查一次）
    if not os.path.exists(Filmkey.thum_path):
        os.makedirs(Filmkey.thum_path)

    save_name = "{}_{}_{}.jpg".format(
        timestr, Filmkey.set_camera, Filmkey.set_lut
    )  # 实际保存照片的名字
    create_directories(
        Filmkey.thum_path,
        Filmkey.photo_path,
        Filmkey.lowphoto_path,
        Filmkey.photo_cache_path,
    )

    photo_path = os.path.join(Filmkey.photo_path, save_name)  # 保存的路径和文件名
    # 确保 DCIM 总是大写
    photo_path = photo_path.replace("dcim", "DCIM")

    thum_path = os.path.join(Filmkey.thum_path, save_name)  # 缩略图路径
    path_lowphoto = os.path.join(Filmkey.lowphoto_path, save_name)  # 缓存图路径
    thumbnail_preview_path = os.path.join(Filmkey.photo_cache_path, save_name)

    # 优化：使用更快的JPEG编码参数
    # IMWRITE_JPEG_QUALITY: 质量(0-100)
    # IMWRITE_JPEG_OPTIMIZE: 启用Huffman优化(1=启用)
    # IMWRITE_JPEG_PROGRESSIVE: 渐进式JPEG(0=禁用，更快)
    jpeg_params_main = [int(cv2.IMWRITE_JPEG_QUALITY), 85, 
                        int(cv2.IMWRITE_JPEG_OPTIMIZE), 1,
                        int(cv2.IMWRITE_JPEG_PROGRESSIVE), 0]
    jpeg_params_thumb = [int(cv2.IMWRITE_JPEG_QUALITY), 70,
                         int(cv2.IMWRITE_JPEG_OPTIMIZE), 1,
                         int(cv2.IMWRITE_JPEG_PROGRESSIVE), 0]

    # 优化：使用ThreadPoolExecutor并行保存文件
    save_errors = []
    
    def save_image(path, img, params):
        """保存图片"""
        try:
            return cv2.imwrite(path, img, params)
        except Exception as e:
            save_errors.append(f"{path}: {str(e)}")
            return False
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
        # 提交四个保存任务
        futures = [
            executor.submit(save_image, thum_path, thumbnail_photo, jpeg_params_thumb),
            executor.submit(save_image, thumbnail_preview_path, thumbnail_preview, jpeg_params_thumb),
            executor.submit(save_image, path_lowphoto, low_photo, jpeg_params_main),
            executor.submit(save_image, photo_path, image_out, jpeg_params_main)
        ]
        # 等待所有任务完成
        concurrent.futures.wait(futures)
    
    # 检查是否有错误
    if save_errors:
        print(f"保存文件时出现错误: {save_errors}")

    _log_time("文件保存完成")
    
    # 输出性能日志
    total_time = (time.time() - _start_time) * 1000
    print(f"[性能监控] 拍照处理总耗时: {total_time:.2f}ms")
    for timing in _timings:
        print(f"  {timing}")
    
    Filmkey.last_photo = thumbnail_preview_path

    photo_list = [save_name]
    add_photo_revision_time(photo_list)

    # 告诉系统更新相册
    media_scan(photo_path)

    # 删除原文件
    if Filmkey.set_save_original_image == "0":
        remove_path = os.path.join(Filmkey.photo_out_path, out_name)
        os.remove(remove_path)

    Filmkey.capture_key = 1
    return True

# 画幅裁切
def frame_cut(image):
    """
    根据给定的电影画面比例，裁剪原始照片。

    参数：
    image：原始照片，类型为ndarray，shape为(height, width, channels)

    返回值：
    cropped_image：裁剪后的照片，类型为ndarray，shape为(new_height, new_width, channels)
    """
    height, width = image.shape[:2]  # 获取原始照片的高和宽
    frame = Filmkey.frame
    if frame == "4:3":
        cropped_image = image
    elif frame == "16:9":
        # 计算裁剪后的宽度
        new_width = int(height * 9 / 16)
        # 计算需要从左右两侧裁剪的宽度
        crop_width = int((width - new_width) / 2)
        # 裁剪图像
        cropped_image = image[:, crop_width : width - crop_width]
    elif frame == "18:6":
        new_width = int(height * 6 / 18)
        crop_width = int((width - new_width) / 2)
        cropped_image = image[:, crop_width : width - crop_width]
    elif frame == "1:1":
        new_size = min(height, width)
        crop_height = int((height - new_size) / 2)
        crop_width = int((width - new_size) / 2)
        cropped_image = image[
            crop_height : crop_height + new_size, crop_width : crop_width + new_size
        ]
    return cropped_image