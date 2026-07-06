import os
import io
from PIL import Image
import Logic.filmkey as Filmkey
from kivy.graphics.texture import Texture
import numpy as np
from collections import OrderedDict
from threading import Lock

# 放内存里的图片列表用，使用有序字典并限制大小
class LimitedTextureDict:
    def __init__(self, max_size=30):
        self._dict = OrderedDict()
        self._max_size = max_size
        self._lock = Lock()
    
    def __getitem__(self, key):
        with self._lock:
            value = self._dict.pop(key)  # 移除并重新插入，保持最新
            self._dict[key] = value
            return value
    
    def __setitem__(self, key, value):
        with self._lock:
            if key in self._dict:
                del self._dict[key]
            elif len(self._dict) >= self._max_size:
                self._dict.popitem(last=False)  # 删除最老的项目
            self._dict[key] = value
    
    def __contains__(self, key):
        with self._lock:
            return key in self._dict
    
    def __delitem__(self, key):
        with self._lock:
            if key in self._dict:
                del self._dict[key]
    
    def clear(self):
        with self._lock:
            self._dict.clear()
    
    def keys(self):
        with self._lock:
            return list(self._dict.keys())
    
    def pop(self, key, default=None):
        with self._lock:
            return self._dict.pop(key, default)
    
    def __len__(self):
        with self._lock:
            return len(self._dict)

texture_dict = LimitedTextureDict(max_size=30)


def get_near_photo_list(photo_list, name):
    """
    获取当前照片左右两边的照片
    """
    try:
        index = photo_list.index(name)
    except ValueError:
        return [name]  # 如果没找到，返回自身
    
    # 直接计算范围，避免重复的条件检查
    start_idx = max(0, index - 2)
    end_idx = min(len(photo_list), index + 3)
    
    near_photos = photo_list[start_idx:end_idx]
    
    # 确保当前照片在列表中（虽然通常已经在）
    if name not in near_photos:
        near_photos.insert(0, name)
    
    return near_photos


def get_near_photo_for_delete(photo_list, name):
    """
    获取删除照片后应该跳转到的照片
    """
    try:
        index = photo_list.index(name)
    except ValueError:
        return None  # 如果没有找到指定的名称，返回None

    # 简化逻辑：优先返回左边，否则返回右边，最后返回None
    if index - 1 >= 0:
        return photo_list[index - 1]
    elif index + 1 < len(photo_list):
        return photo_list[index + 1]
    else:
        return None


def _load_single_texture(name):
    """
    加载单个纹理的辅助函数
    """
    photo_path = os.path.join(Filmkey.lowphoto_path, name)
    
    # 检查文件是否存在
    if not os.path.exists(photo_path):
        print(f"Warning: Photo path does not exist: {photo_path}")
        return None
    
    try:
        image = Image.open(photo_path)
        # 确保图像为RGB模式
        if image.mode != 'RGB':
            image = image.convert('RGB')
        
        # 创建纹理
        texture = Texture.create(size=(image.width, image.height), colorfmt='rgb')
        texture.blit_buffer(image.tobytes(), colorfmt='rgb', bufferfmt='ubyte')
        texture.flip_vertical()
        
        return texture
    except Exception as e:
        print(f"Error loading texture for {name}: {e}")
        return None


def get_near_photo_texture_direct(near_photo_list):
    """
    获取当前照片左右两边的照片并生成纹理后加入字典
    """
    for name in near_photo_list:
        if name not in texture_dict:
            texture = _load_single_texture(name)
            if texture:
                texture_dict[name] = texture
    return texture_dict


def delete_texture(name):
    """
    删除指定名称的纹理
    """
    if name in texture_dict:
        del texture_dict[name]


def open_preview_process(photo_list, name):
    """
    打开预览处理
    """
    # 不再手动清空字典，因为LimitedTextureDict会自动管理大小
    near_photo_list = get_near_photo_list(photo_list, name)
    texture_dict_out = get_near_photo_texture_direct(near_photo_list)
    return texture_dict_out


def calculate_scale(image_width, base_width=1080):
    """
    计算图片的缩放比例，使得当图片宽度不等于基准宽度时，能够按比例缩放。
    
    :param image_width: 图片的实际宽度
    :param base_width: 缩放参照的基准宽度，默认为1080像素
    :return: 适应新宽度的缩放比例
    """
    if image_width <= 0:
        return 1.0  # 防止除零错误
    return base_width / image_width


def rotate_texture(name, angle):
    global texture_dict
    try:
        # 获取原始纹理
        original_texture = texture_dict[name]
        
        pixels = original_texture.pixels
        # 根据纹理的尺寸计算图像的宽度和高度
        width_pixels = original_texture.width
        height_pixels = original_texture.height
        # 将像素数据转换为NumPy数组
        image_array = np.frombuffer(pixels, np.uint8)
        # 将一维数组重新形状为二维数组，表示图像的像素
        image_array = image_array.reshape(height_pixels, width_pixels, -1)
        # 创建PIL图像对象
        image = Image.fromarray(image_array)
        # 将图像转换为RGB模式
        image = image.convert("RGB")

        if angle == 90:
            rotate = Image.ROTATE_90
        elif angle == 180:
            rotate = Image.ROTATE_180
        elif angle == 270:
            rotate = Image.ROTATE_270
        else:
            print(f"不支持的旋转角度{angle}")
 
        rotated_pil_image = image.transpose(rotate)

        texture = Texture.create(size=(rotated_pil_image .width, rotated_pil_image .height), colorfmt='rgb')
        texture.blit_buffer(rotated_pil_image.tobytes(), colorfmt='rgb', bufferfmt='ubyte')
        # 翻转纹理的Y轴坐标
        texture.flip_vertical()
        
        # 更新texture_dict
        texture_dict[name] = texture
    except Exception as e:
       print(e)