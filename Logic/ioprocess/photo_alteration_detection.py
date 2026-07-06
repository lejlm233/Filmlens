import os
import time
from Logic.ioprocess.data_json_process import load_data, write_data_capture_config
import Logic.filmkey as Filmkey

file_times = {}


def get_photo_revision_time(name):
    file_path = os.path.join(Filmkey.photo_path, name)
    modification_time = os.path.getmtime(file_path)
    # 可选：将Unix时间戳转换为可读性更好的日期格式
    readable_time = time.strftime(
        "%Y-%m-%d %H:%M:%S", time.localtime(modification_time)
    )
    return readable_time


def get_photo_revision_time_process(file_list):
    global file_times

    old_file_times = file_times = load_data("photo_revision_times")

    file_times = {}
    changed_files = []

    # 遍历文件列表
    for file_name in file_list:
        # 获取文件的最后修改时间（Unix时间戳形式）
        readable_time = get_photo_revision_time(file_name)
        file_times[file_name] = readable_time
        # 检查该文件在旧字典中的时间是否与新时间不同，如果不同则添加到changed_files列表中
        if file_name in old_file_times:
            if old_file_times[file_name] != readable_time:
                changed_files.append(file_name)
        else:
            changed_files.append(file_name)

    return changed_files


def save_photo_revision_time():
    global file_times
    # 定义一个空字典存放文件名与修改时间,加载完所有图片后使用
    # 将字典存储到 JSON 文件中
    try:
        write_data_capture_config(file_times, "photo_revision_times")
        return True
    except Exception as e:
        print("save_photo_revision_time error:", e)
        return False


def add_photo_revision_time(file_list):
    # 定义一个空字典存放文件名与修改时间

    file_times = load_data("photo_revision_times")
    # 遍历文件列表
    for file in file_list:
        # 获取文件的最后修改时间（Unix时间戳形式）
        readable_time = get_photo_revision_time(file)
        file_times[file] = readable_time
    # 将字典存储到 JSON 文件中
    write_data_capture_config(file_times, "photo_revision_times")
