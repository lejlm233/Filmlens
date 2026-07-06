import os
import shutil
import Logic.filmkey as Filmkey
from Logic.ioprocess.create_driectory import create_directories
from Logic.ioprocess.parameter_match import match_capture_config
from Logic.ioprocess.data_json_process import load_data
#加载用户配置文件，初始化参数

################################
# ---------首次打开软件----------#
################################
def initialize():
    create_directories(
        Filmkey.custom_lut_path,
        Filmkey.custom_lut_icon_path,
        Filmkey.custom_lut_roll_path,
        Filmkey.custom_lut_roll_grey_path,
        Filmkey.photo_out_path,
        Filmkey.roll_out_path,
        Filmkey.thum_path,
        Filmkey.lowphoto_path,
        Filmkey.photo_path,
    )
    
    source_file = os.path.join(Filmkey.local_data_path, "user_data.json")
    destination_file = os.path.join(Filmkey.data_path, "user_data.json")

    try:
        # 检查目标文件是否存在
        if not os.path.exists(destination_file):
            # 如果目标文件不存在，则进行复制
            shutil.copy(source_file, destination_file)
    except Exception as e:
        print(f"复制失败！{e}")
    data = load_data("user_data")
    Filmkey.first_open_key = data.get("first_open_key")
    Filmkey.set_lut = data.get("set_lut")
    Filmkey.set_camera = data.get("set_camera")
    Filmkey.set_rollplay = data.get("set_rollplay")
    Filmkey.set_grid_line = data.get("set_grid_line")
    Filmkey.set_save_original_image = data.get("set_save_original_image")
    Filmkey.set_feedback = data.get("set_feedback")
    Filmkey.set_live = data.get("set_live")
    Filmkey.set_live_quality = data.get("set_live_quality")
    Filmkey.set_homepage = data.get("set_homepage")
    Filmkey.set_camera_last = Filmkey.set_camera
    Filmkey. set_privacy = data.get("set_privacy")
    Filmkey.set_agreements = data.get("set_agreements")
    
    # 获取 set_flash_light_color 的值
    value = data.get("set_flash_light_color")
    # 检查值是否为 []
    if isinstance(value, list):
        # 将 [] 转换为 ()
        result = tuple(value)
    else:
        # 如果值不是 [], 则直接返回值
        result = (1,1,1,1)
    Filmkey.set_flash_light_color = result
    

    capture_data = load_data("capture_config")
    for item in capture_data:
        if item.get("set_lut") == Filmkey.set_lut:
            Filmkey.highlights_limit = match_capture_config(
                item.get("highlights_limit"), "highlights_limit"
            )
            Filmkey.shadow_limit = match_capture_config(
                item.get("shadow_limit"), "shadow_limit"
            )
            Filmkey.brightness = match_capture_config(item.get("brightness"), "brightness")
            Filmkey.highlight = match_capture_config(item.get("highlight"), "highlight")
            Filmkey.shadow = match_capture_config(item.get("shadow"), "shadow")
            Filmkey. saturation = match_capture_config(item.get("saturation"), "saturation")
            Filmkey.particle = match_capture_config(item.get("particle"), "particle")
