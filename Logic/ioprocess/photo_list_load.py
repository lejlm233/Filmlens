import os
import Logic.filmkey as Filmkey
import glob
from collections import defaultdict
from itertools import islice

# 获取相册里的所有照片列表

"""
def get_picture(read_item):

    photo_path_base = Filmkey.photo_path  # 获取相册路径"DCIM/懒相机/Filmlens"
    #photo_path_lower = Filmkey.photo_path_lower  # 获取相册路径"dcim/懒相机/Filmlens"

    #photo_paths = [photo_path_base, photo_path_lower]
    photo_paths = [photo_path_base]

    photo_list = []

    for path in photo_paths:
        if read_item != "all_files":
            full_path = os.path.join(path, f"*{read_item}*.jpg")
        else:
            full_path = os.path.join(path, "*.jpg")
        all_files = glob.glob(full_path)
        photo_list.extend(all_files)

    # 根据文件的修改时间进行排序
    photo_list.sort(key=lambda x: os.path.getmtime(x), reverse=True)
    photo_list_out = [os.path.basename(filename) for filename in photo_list]
    # photo_list = photo_list[::-1]  # 列表倒序
    return photo_list_out




def get_picture(read_item):
    photo_path_base = Filmkey.photo_path  # 获取相册路径"DCIM/懒相机/Filmlens"
    photo_path_lower = Filmkey.photo_path_lower  # 获取相册路径"dcim/懒相机/Filmlens"

    photo_paths = [photo_path_base, photo_path_lower]

    photo_list = []
    found_files = set()  # 用于存储已经找到的文件名

    for path in photo_paths:
        if read_item != "all_files":
            full_path = os.path.join(path, f"*{read_item}*.jpg")
        else:
            full_path = os.path.join(path, "*.jpg")
        
        # 使用列表推导式一次性获取所有文件
        all_files = [file for file in glob.glob(full_path) if os.path.basename(file) not in found_files]
        
        # 将新找到的文件添加到结果列表和集合中
        photo_list.extend(all_files)
        found_files.update(os.path.basename(file) for file in all_files)

    # 根据文件的修改时间进行排序
    photo_list.sort(key=os.path.getmtime, reverse=True)
    photo_list_out = [os.path.basename(filename) for filename in photo_list]
    
    return photo_list_out
"""
def get_picture(read_item):
    photo_path_base = Filmkey.photo_path  # 获取相册路径"DCIM/懒相机/Filmlens"
    photo_path_lower = Filmkey.photo_path_lower  # 获取相册路径"dcim/懒相机/Filmlens"

    photo_paths = [photo_path_base, photo_path_lower]

    photo_set = set()  # 用于存储已经找到的文件名

    for path in photo_paths:
        if read_item != "all_files":
            search_pattern = f"*{read_item}*.jpg"
        else:
            search_pattern = "*.jpg"
        
        # 使用 glob 查找文件并直接添加到集合中
        for file in glob.glob(os.path.join(path, search_pattern)):
            base_name = os.path.basename(file)
            if base_name not in photo_set:
                photo_set.add(base_name)

    # 将集合转换为列表并根据文件的修改时间进行排序
    photo_list = [os.path.join(photo_path_base, filename) for filename in photo_set]
    photo_list.sort(key=os.path.getmtime, reverse=True)
    photo_list_out = [os.path.basename(filename) for filename in photo_list]
    
    return photo_list_out





# 获取缓存里的所有照片列表
def get_picture_thum():
    allpath = Filmkey.thum_path
    jpg_files = glob.glob(os.path.join(allpath, "*.jpg"))
    # 根据文件的修改时间进行排序
    jpg_files.sort(key=lambda x: os.path.getmtime(x), reverse=True)
    photo_list = [os.path.basename(filename) for filename in jpg_files]
    # photo_list = photo_list[::-1]  # 列表倒序
    return photo_list

"""
# 获取使用每一种lut所拍的照片数量
def get_lut_number():
    photo_list = get_picture("all_files")
    classification = {}
    for item in photo_list:
        parts = item.split("_")
        if len(parts) >= 4:
            y = parts[3].split(".")[0]
            if y in classification:
                classification[y] += 1
            else:
                classification[y] = 1
    return classification
"""
# 获取使用每一种lut所拍的照片数量
def get_lut_number():
    photo_list = get_picture("all_files")
    classification = defaultdict(int)
    for item in photo_list:
        parts = item.rsplit('_', 3)  # 只分割最后三个部分，减少不必要的分割
        if len(parts) == 4:
            y = parts[-1].split('.')[0]
            classification[y] += 1
    return classification




"""
# 获取当前lut的每张照片
def get_lut_photo(lutname):
    photo_list = get_picture("all_files")
    lutname = "_" + lutname + "."
    filtered_list = [photo for photo in photo_list if lutname in photo]
    divided_list = [filtered_list[i : i + 16] for i in range(0, len(filtered_list), 16)]
    return divided_list
"""

def get_lut_photo(lutname):
    photo_list = get_picture("all_files")
    lutname = "_" + lutname + "."
    filtered_list = (photo for photo in photo_list if lutname in photo)
    
    # 转换为列表并倒序排列
    reversed_filtered_list = list(filtered_list)[::-1]  # 从新到旧排序
    
    def chunked(iterable, n):
        it = iter(iterable)
        while True:
            chunk = list(islice(it, n))
            if not chunk:
                break
            yield chunk
    
    return list(chunked(reversed_filtered_list, 16))[::-1]  # 从新到旧排序