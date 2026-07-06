import os
import json
from webdav4.client import Client
import Logic.filmkey as Filmkey
from Logic.ioprocess.compress_file import compress_to_zip, unzip_file
import shutil


def load_webdav_config():
    import Logic.config as AppConfig
    path = os.path.join(Filmkey.data_path, "webdav_config.json")
    # 检查文件是否存在
    if not os.path.exists(path):
        # 如果文件不存在，则创建文件并写入默认内容
        # 默认地址从环境变量读取，不再硬编码
        default_addr = AppConfig.WEBDAV_DEFAULT_ADDR if hasattr(AppConfig, 'WEBDAV_DEFAULT_ADDR') else ""
        default_content = {
            "addr": default_addr,
            "username": "",
            "password": "",
            "login_status": False,
        }
        with open(path, "w") as file:
            json.dump(default_content, file)
    # 读取文件内容
    with open(path, "r") as file:
        config_data = json.load(file)
        addr = config_data.get("addr")
        username = config_data.get("username")
        password = config_data.get("password")
        login_status = config_data.get("login_status")
    return addr, username, password, login_status


def write_webdav_config(addr, username, password, login_status):
    path = os.path.join(Filmkey.data_path, "webdav_config.json")
    # 创建要写入的数据字典
    config_data = {
        "addr": addr,
        "username": username,
        "password": password,
        "login_status": login_status,
    }

    # 写入文件
    with open(path, "w") as file:
        json.dump(config_data, file, indent=4)

    return True


def client_connect(addr, username, password):
    client = Client(addr, auth=(username, password))
    return client


async def check_login(client):
    try:
        client.ls("/")
    except Exception as e:
        print(e)
        return False
    return True


def folder_exists(client, path, folder_name):
    ls = client.ls(path)

    for item in ls:
        if item["name"] == folder_name and item["type"] == "directory":
            return True
    return False


async def show_folder(client, path):
    ls = client.ls(path)
    folder_list = []
    for item in ls:
        result_name = item["name"]
        name = result_name[
            result_name.index("/") + 1 :
        ]  # 从 '/' 后面的第一个字符开始截取到字符串结尾
        folder_list.append(name)
        
    return folder_list[::-1]


async def create_folder(client, path, folder_name):
    if not folder_exists(client, path, folder_name):
        folder = path + "/" + folder_name
        client.mkdir(folder)


async def delete_folder(client, path, folder_name):
    if folder_exists(client, path, "filmlens/" + folder_name):
        folder = path + "/" + folder_name
        client.remove(folder)


async def upload_file(client, path, folder_name):

    to_path = path + "/" + folder_name + "/" + folder_name + ".zip"
    from_path = os.path.join(Filmkey.app_cache_directory_path, folder_name + ".zip")
    roll_path = Filmkey.custom_lut_roll_path
    roll_grey_path = Filmkey.custom_lut_roll_grey_path
    icon_path = Filmkey.custom_lut_icon_path
    lut_path = Filmkey.custom_lut_path
    lut_json_custom_path = os.path.join(Filmkey.data_path, "lut_data_custom.json")
    capture_config_path = os.path.join(Filmkey.data_path, "capture_config.json")
    
    # 压缩文件
    compress_to_zip(
        from_path, roll_path, roll_grey_path, icon_path, lut_path, lut_json_custom_path, capture_config_path 
    )

    client.upload_file(from_path, to_path)


async def download_file(client, path, folder_name):
    from_path = path + "/" + folder_name + "/" + folder_name + ".zip"
    to_path = os.path.join(Filmkey.app_cache_directory_path, folder_name + ".zip")
    unpakz_path = os.path.join(Filmkey.app_cache_directory_path, folder_name)
    client.download_file(from_path, to_path)
    unzip_file(to_path, unpakz_path)

    down_json_path = os.path.join(unpakz_path, "lut_data_custom.json")
    down_roll_path = os.path.join(unpakz_path, "custom_lut_roll")
    down_roll_grey_path = os.path.join(unpakz_path, "custom_lut_roll_grey")
    down_icon_path = os.path.join(unpakz_path, "custom_lut_icon")
    down_lut_path = os.path.join(unpakz_path, "lut")
    down_capture_config_path = os.path.join(unpakz_path, "capture_config.json")
    

    to_json_path = os.path.join(Filmkey.data_path, "lut_data_custom.json")
    to_capture_config_path = os.path.join(Filmkey.data_path, "capture_config.json")

    with open(to_json_path, "r", encoding="utf-8") as file:
        origin_data = json.load(file)

    with open(down_json_path, "r", encoding="utf-8") as file:
        down_data = json.load(file)

    lut_list = down_data

    for item in lut_list:
        roll_name = item.get("roll")
        to_roll_path = os.path.join(Filmkey.custom_lut_roll_path, roll_name + ".png")
        to_roll_grey_path = os.path.join(
            Filmkey.custom_lut_roll_grey_path, roll_name + ".png"
        )
        to_icon_path = os.path.join(Filmkey.custom_lut_icon_path, roll_name + ".png")
        to_lut_path = os.path.join(Filmkey.custom_lut_path, roll_name + ".png")

        from_roll_path = os.path.join(down_roll_path, roll_name + ".png")
        from_roll_grey_path = os.path.join(down_roll_grey_path, roll_name + ".png")
        from_icon_path = os.path.join(down_icon_path, roll_name + ".png")
        from_lut_path = os.path.join(down_lut_path, roll_name + ".png")

        shutil.copy(from_roll_path, to_roll_path)
        shutil.copy(from_roll_grey_path, to_roll_grey_path)
        shutil.copy(from_icon_path, to_icon_path)
        shutil.copy(from_lut_path, to_lut_path)

    # 添加 origin_data 中不在 down_data 中的项

    for item in origin_data:
        if not any(d["name"] == item["name"] for d in down_data):
            down_data.append(item)

    with open(to_json_path, "w", encoding="utf-8") as file:
        json.dump(down_data, file, ensure_ascii=False, indent=4)
        
        
        
    with open(to_capture_config_path, "r", encoding="utf-8") as file:
        origin_capture_config = json.load(file)
    
    with open(down_capture_config_path, "r", encoding="utf-8") as file:
        down_capture_config = json.load(file)
    
    for item in origin_capture_config:
        if not any(d["set_lut"] == item["set_lut"] for d in down_capture_config):
            down_capture_config.append(item)
            
    with open(to_capture_config_path, "w", encoding="utf-8") as file:
        json.dump(down_capture_config, file, ensure_ascii=False, indent=4)
        
    
