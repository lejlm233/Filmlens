import os
import Logic.filmkey as Filmkey
from Logic.ioprocess.data_json_process import load_data, write_data_capture_config
import json


# 处理lut对应的json文件的查增删
# lut_json_path为保存lut列表数据的json文件位置
lut_json_path = os.path.join(Filmkey.local_data_path, "lut_data.json")
lut_json_custom_path = os.path.join(Filmkey.data_path, "lut_data_custom.json")
delete_path = os.path.join(Filmkey.data_path, "lut_delete.json")


def lut_json_read():
    # 读取JSON文件
    with open(lut_json_path, "r", encoding="utf-8") as file:
        data = json.load(file)

    try:
        # 尝试打开并读取 JSON 文件中的旧文件修改时间
        with open(delete_path, "r", encoding="utf-8") as file:
            delete_data = json.load(file)
    except FileNotFoundError:
        # 如果文件不存在，则创建并初始化为空字典
        delete_data = []
        with open(delete_path, "w") as file:
            json.dump(delete_data, file)

    new_data = [item for item in data if item.get("name") not in delete_data]
    return new_data


def lut_json_read_custom():
    # 读取JSON文件
    try:
        # 尝试打开并读取 JSON 文件中的旧文件修改时间
        with open(lut_json_custom_path, "r") as file:
            data = json.load(file)
    except FileNotFoundError:
        # 如果文件不存在，则创建并初始化为空字典
        with open(lut_json_custom_path, "w") as file:
            json.dump([], file)
        data = []
    return data


def lut_json_write(key1_value, key2_value, key3_value, key4_value):
    # 写入JSON文件
    data = lut_json_read_custom()
    # 创建新的数据
    new_data = {
        "name": key1_value,
        "description": key2_value,
        "icon": key3_value,
        "roll": key4_value,
    }
    # 将新数据添加到原有数据中
    data.append(new_data)
    with open(lut_json_custom_path, "w") as file:
        json.dump(data, file)


def lut_json_del_standard(key1_value):
    """删除标准 JSON 文件中符合条件的数据"""
    # data = lut_json_read()
    ##data = [item for item in data if item.get("name") != key1_value]
    # 将更新后的数据写回JSON文件
    # with open(lut_json_path, "w") as file:
    # json.dump(data, file)
    # 把删除的lut加入lut_delete文件标记
    with open(delete_path, "r", encoding="utf-8") as file:
        data = json.load(file)

    data.append(key1_value)

    with open(delete_path, "w") as file:
        json.dump(data, file)


def lut_json_del_custom(key1_value):
    """删除自定义 JSON 文件中符合条件的数据，以及图标和lut资源"""
    data = lut_json_read_custom()
    data = [item for item in data if item.get("name") != key1_value]
    with open(lut_json_custom_path, "w") as file:
        json.dump(data, file)
    for item in data:
        roll_name = item.get("roll")
        if key1_value == roll_name:
            roll_path = os.path.join(Filmkey.custom_lut_roll_path, roll_name + ".png")
            roll_grey_path = os.path.join(
                Filmkey.custom_lut_roll_grey_path, roll_name + ".png"
            )
            icon_path = os.path.join(Filmkey.custom_lut_icon_path, roll_name + ".png")
            lut_path = os.path.join(Filmkey.custom_lut_path, roll_name + ".png")
            if os.path.exists(roll_path):
                # 删除文件
                os.remove(roll_path)
            if os.path.exists(roll_grey_path):
                # 删除文件
                os.remove(roll_grey_path)
            if os.path.exists(icon_path):
                # 删除文件
                os.remove(icon_path)
            if os.path.exists(lut_path):
                # 删除文件
                os.remove(lut_path)


def lut_json_del(key1_value):
    # 删除符合条件的数据
    if key1_value in Filmkey.normal_lut_list:
        lut_json_del_standard(key1_value)
    else:
        lut_json_del_custom(key1_value)

    capture_data = load_data("capture_config")
    for item in capture_data:
        if item.get("set_lut") == key1_value:
            capture_data.remove(item)
            break
    write_data_capture_config(capture_data, "capture_config")  # 写入修改到配置文件



def load_lut_top_list():
    #  加载置顶列表
    path = os.path.join(Filmkey.data_path, "lut_top.json")
    try:
        # 尝试打开并读取 JSON 文件中的旧文件修改时间
        with open(path, "r") as file:
            data = json.load(file)
    except FileNotFoundError:
        # 如果文件不存在，则创建并初始化为空字典
        with open(path, "w") as file:
            json.dump([], file)
            data = []
    return data



def get_lut_list():
    lut_list_top = load_lut_top_list()  # 获取置顶列表
    lut_list_normal = lut_json_read()  # 标准 LUT 数据
    lut_list_custom = lut_json_read_custom()  # 自定义 LUT 数据

    # 创建一个字典，用于快速查找 lut_list 中的项
    lut_dict = {item["name"]: item for item in lut_list_normal + lut_list_custom}

    # 按照 lut_list_top 的顺序排列置顶的 LUT，并过滤掉不存在于 lut_dict 中的名称
    top_items = [lut_dict[name] for name in lut_list_top if name in lut_dict]

    # 剩下的未被置顶的 LUT
    remaining_items = [item for item in lut_list_normal + lut_list_custom if item["name"] not in lut_list_top]

    # 合并为新的列表：置顶项在前，其他项在后
    return top_items + remaining_items


def option_lut_top_list(option,name):
    #添加lut到置顶列表,lut置顶功能使用
    path = os.path.join(Filmkey.data_path, "lut_top.json")
    data = load_lut_top_list()
    if option == "delete":
        if name in data:
            data.remove(name)
    else:
        data.append(name)
    with open(path, "w") as file:
        json.dump(data, file)
    