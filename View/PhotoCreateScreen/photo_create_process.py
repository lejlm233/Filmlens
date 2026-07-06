import os
import numpy as np
import cv2
from PIL import Image as PilImage
import Logic.filmkey as Filmkey
from Logic.photoprocess.lut_parameter_process import lut_process_out
from Logic.photoprocess.basic_parameter_process import (
    gamma_brightness,
    cut_brightness_and_saturation,
    gamma_adjustment,
    overlay,
    generate_grainy,
    add_noise_to_image
)

# 创建原始图片的像素
def creat_raw(texture):
    # 获取RGB数据
    rgb_data = texture_to_rgb(texture)
    updated_pixels = PilImage.fromarray(rgb_data)
    pixels_array = np.array(updated_pixels)
    return pixels_array 



def texture_to_rgb(texture):
        
    pixels = texture.pixels
    # 根据纹理的尺寸计算图像的宽度和高度
    width_pixels = texture.width
    height_pixels = texture.height
    # 将像素数据转换为NumPy数组
    image_array = np.frombuffer(pixels, np.uint8)
    # 将一维数组重新形状为二维数组，表示图像的像素
    image_array = image_array.reshape(height_pixels, width_pixels, -1)
    # 创建PIL图像对象
    image = PilImage.fromarray(image_array)
    # 将图像转换为RGB模式
    image = image.convert("RGB")
    # 获取RGB数据
    rgb_data = np.array(image)
    return rgb_data



def config_process(rgb_string,
            highlights_limit,
            shadow_limit,
            brightness,
            highlight,
            shadow,
            saturation,
            particle):
    # 优化：只在参数不为默认值时才进行处理
    if brightness != 1:
        rgb_string = gamma_brightness(rgb_string, brightness)
    
    if shadow != 1 or highlight != 1:
        rgb_string = gamma_adjustment(rgb_string, shadow, highlight)
    
    if shadow_limit != 0 or highlights_limit != 255 or saturation != 1:
        rgb_string = cut_brightness_and_saturation(rgb_string, shadow_limit, highlights_limit, saturation)
    
    # 优化：只在颗粒强度不为0时才生成和应用噪点
    if particle != 0:
        # 将particle从0-100范围转换为0-1范围
        particle_normalized = particle / 100.0 if particle > 1 else particle
            
        noise_array = generate_grainy(rgb_string, particle_normalized)
        rgb_string = add_noise_to_image(rgb_string, noise_array, particle_normalized)
    
    return rgb_string



def photo_out_proess(
            lut_array,
            active_lut_name,
            highlights_limit,
            shadow_limit,
            brightness,
            highlight,
            shadow,
            saturation,
            particle,
            opacity_lut,
            opacity_config,
            opacity_soft,
            soft_thresholds,
            soft_light,
            pixel_soft
        ):
    
    image = None
    pixel_raw = None

    
    lut_out = None #lut处理输出
    config_out = None #参数处理输出
    pixel_soft_out = None #柔光处理输出
    
    pixel_lut_out = None

    
    
    image = cv2.imread(Filmkey.import_photo_path)
    pixel_raw  = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    
    if active_lut_name is not None:
        lut_out = lut_process_out(pixel_raw , lut_array)
        pixel_lut_out = overlay(pixel_raw, lut_out, opacity_lut)
        pixel_out = pixel_lut_out
    else:
        pixel_out = pixel_raw


    config_out = config_process(pixel_out,
            highlights_limit,
            shadow_limit,
            brightness,
            highlight,
            shadow,
            saturation,
            particle)
        
    pixel_out = overlay(pixel_out, config_out, opacity_config)
        
    if opacity_soft !=0:
        
        pixel = cv2.cvtColor(pixel_out, cv2.COLOR_RGB2RGBA)
        height, width, _ = pixel.shape  
        soft_palette = cv2.resize(pixel_soft, (width, height), interpolation=cv2.INTER_LINEAR)

        pixel_soft_out = cv2.addWeighted(pixel, float(1-opacity_soft), soft_palette, float(opacity_soft), 0)
        pixel_out = cv2.cvtColor(pixel_soft_out, cv2.COLOR_RGBA2RGB)
        
    return pixel_out
    
    
