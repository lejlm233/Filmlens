####
#专门写用于各种参数换算用的
import os
import random
import Logic.filmkey as Filmkey
from .lut_json_process import get_lut_list

# 参数匹配,从配置文件读取参数后正确输出给拍照和导入照片用  从
def match_capture_config(value,item):
    gama_list = [1.6, 1.4, 1.3, 1.2, 1, 0.8, 0.7, 0.6, 0.4] # 亮度调节列表
    saturation_list = [0.01, 0.3, 0.6, 0.8, 1, 1.2, 1.3, 1.5, 1.7] # 饱和度调节列表
    soft_light_list = [1, 1.2, 1.4, 1.6, 1.8, 2]  # 柔光亮度调节列表

    if item =="highlights_limit":
        return value
    elif item =="shadow_limit":
        return value
    elif item =="brightness":
        value = value /10
        return gama_list[int(value + 4)] 
    elif item =="highlight":
        value = value /10
        return gama_list[int(value + 4)] 
    elif item =="shadow":
        value = value /10
        return gama_list[int(value + 4)] 
    elif item =="saturation":
        value = value /10
        return saturation_list[int(value + 4)]
    elif item =="particle":
        return value /100
    elif item =="soft_light":
        return soft_light_list[int(value / 10)]
    
    
    
    
    
# lut路径匹配    
def match_lut_path(lut_name,type):
    """
    匹配lut资源路径
    lut_name: lut名称
    item: 资源类型，如lut文件、icon、roll、grey_roll
    直接返回完整路径
    """    
    all_lut_list = get_lut_list()
    
    for item in all_lut_list:
        if item["name"] == lut_name:
            lut_icon_name = item.get("icon")
    
    if lut_name in Filmkey.normal_lut_list:
        if type == "lut":
            path = os.path.join(
                Filmkey.normal_lut_path ,lut_icon_name + ".png"
            )
        elif type == "icon":
            path = os.path.join(
                Filmkey.normal_lut_icon_path, lut_icon_name + ".png"
            )
        elif type == "roll":
            path = os.path.join(
                Filmkey.normal_lut_roll_path,lut_icon_name + ".png"
            )
        elif type == "grey_roll":
            path = os.path.join(
                Filmkey.normal_lut_roll_grey_path,lut_icon_name + ".png"
            )
    else:
        if type == "lut":
            path = os.path.join(
                Filmkey.custom_lut_path,lut_icon_name+ ".png"
            )
        elif type == "icon":
            path = os.path.join(
                Filmkey.custom_lut_icon_path,lut_icon_name + ".png"
            )
        elif type == "roll":
            path = os.path.join(
                Filmkey.custom_lut_roll_path,lut_icon_name + ".png"
            )
        elif type == "grey_roll":
            path = os.path.join(
                Filmkey.custom_lut_roll_grey_path,lut_icon_name + ".png"
            )
            
    return path
    

def flash_animal(orientation,number=-1):
    """
    匹配闪光灯小动物,返回路径
    输入参数
    portrait:为纵向
    landscape:为横向
    number:为-1时随机，为0时返回第一只，为1时返回第二只
    """
    if number != -1:
        random_number = str(number)
    else:
        # 生成一个0到2之间的随机整数
        random_number = str(random.randint(0, 3))
    
    if orientation == "portrait":
        path = os.path.join("assets/animal/portrait",random_number+".gif")
    else:
        path = os.path.join("assets/animal/landscape",random_number+".gif")
    return path