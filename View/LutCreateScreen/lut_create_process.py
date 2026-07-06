from PIL import Image
import numpy as np
from PIL import Image as PilImage

# 创建原始图片的像素
def creat_raw(texture,num=4):
    # 将纹理数据转换为NumPy数组
    image_data = np.frombuffer(texture.pixels, np.uint8)
    image_data = image_data.reshape(texture.height, texture.width, 4)
    if num == 3:
        image_data = image_data[:, :, :3]
    
    return image_data






def resize_roll_image(path,width=200):
    # 打开图像
    image = Image.open(path)

    # 获取原始图像的宽度和高度
    original_width, original_height = image.size

    # 计算新的高度，保持比例
    new_height = int((width / original_width) * original_height)

    # 调整图像大小
    resized_image = image.resize((width, new_height), Image.ANTIALIAS)

    return resized_image