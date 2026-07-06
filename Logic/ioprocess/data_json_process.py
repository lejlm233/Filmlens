import Logic.filmkey as Filmkey
import json


# 处理各种针对data文件夹的json使用


################################
# -----------加载配置------------#
################################
def load_data(json_data):
    # 加载用户配置文件
    # 定义文件路径
    # 打开文件,r是读取,encoding是指定编码格式
    path = Filmkey.data_path + "/" + json_data + ".json"
    try:
        # 尝试打开并读取 JSON 文件中的旧文件修改时间
        with open(path, "r", encoding="utf-8") as file:
            data = json.load(file)
        if json_data == "style_active":
            # 如果是 style_active 文件，检查是否有 "Classic" 键
            if "Metal" not in data:
                # 如果没有，则添加默认值
                data["Metal"] = {"active": "Metal_white", "sound": "B_1","timestamp":"OFF"}
            for key in ["Classic", "Simple", "Metal"]:
                if key in data and "timestamp" not in data[key]:
                    data[key]["timestamp"] = "OFF"
    except FileNotFoundError:
        # 如果文件不存在，则创建并初始化为空字典
        if json_data == "style_active":
            data = {
                "Classic": {"active": "CLASSIC_black", "sound": "C_1","timestamp":"OFF"},
                "Simple": {"active": "simple_black", "sound": "C_2","timestamp":"OFF"},
                "Metal": {"active": "Metal_white", "sound": "B_1","timestamp":"OFF"}
            }
        elif json_data == "photo_revision_times":
            data = {}
        elif json_data == "user_data":
            data = {
                "first_open_key": {
                    "app": "1",
                    "live": "0",
                    "live_settings": "0",
                    "import_lut": "0",
                    "gallery": "0",
                },
                "set_lut": "Standard",
                "set_camera": "Classic",
                "set_rollplay": "S_1",
                "set_homepage": "0",
                "set_grid_line": "0",
                "set_save_original_image": "0",
                "set_feedback": "1",
                "set_live": "1",
                "set_live_quality": "1",
                "set_privacy": "0",
                "set_agreements": "0",
                "set_flash_light_color": "",
                "upgrade_item": ["这个是给更新lut等项目时替换相应的json文件用的"],
                "version": "1.0.2",
            }
        else:
            data = []

        with open(path, "w") as file:
            json.dump(data, file)

    return data


def load_local_data(json_data):
    # 加载用户配置文件
    # 定义文件路径
    # 打开文件,r是读取,encoding是指定编码格式
    path = Filmkey.local_data_path + "/" + json_data + ".json"
    try:
        with open(path, "r", encoding="utf-8") as fp:
            data = json.load(fp)
    except Exception as e:
        print(e)
        data = None
    return data


def write_data(key, value, json_data):
    # 写入用户配置文件

    data = load_data(json_data)
    data[key] = value

    path = Filmkey.data_path + "/" + json_data + ".json"
    try:
        # 保存修改后的JSON文件
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f)
    except Exception as e:
        print(e)


def write_data_capture_config(config, json_data):
    # 写入用户配置文件
    path = Filmkey.data_path + "/" + json_data + ".json"
    # 保存修改后的JSON文件
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(config, f)
    except Exception as e:
        print(e)


def write_data_style(key, active, value, json_data):
    # 写入用户配置文件,style
    try:
        style_data = load_data(json_data)
        style_data[key][active] = value
        path = Filmkey.data_path + "/" + json_data + ".json"
        # 保存修改后的JSON文件
        with open(path, "w", encoding="utf-8") as f:
            json.dump(style_data, f)
    except Exception as e:
        print(e)
