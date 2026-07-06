import os
import shutil
from pillow_lut import load_cube_file
import Logic.filmkey as Filmkey
from PIL import Image


# 导入cube文件后生成(look up table)图片用
def look_up_table(cube_file, lut_name,chcek):
    """
    从给定的.cube文件中加载查找表，并将其应用于默认图像。
    将处理后的图像保存为PNG格式的文件。
    :param cube_file: .cube文件路径
    :param lut_name: 查找表名称
    :param chcek: 是否检查文件符合标准lut 文件
    :return: 如果成功加载查找表并保存图像，则返回True；否则返回False
    """
    
    try:
        lut_path = Filmkey.normal_lut_path+"/"
        image = Image.open(lut_path+"Standard.png")  # 打开默认图像
        lut_3d = load_cube_file(cube_file)  # 加载.cube文件中的查找表
        filtered_image = image.filter(lut_3d)  # 将查找表应用于图像
        if chcek:
            return True
        save_path = os.path.join(Filmkey.custom_lut_path, lut_name + ".png")  # 生成保存路径
        filtered_image.save(save_path, "PNG")  # 保存处理后的图像
        return True
    except Exception as e:
        print(e)  # 打印异常信息
        return False  # 返回False表示加载查找表失败


# 生成自定义LUT小图标和胶卷图标资源后，并复制到data文件夹里
def lut_assets_create(cahce_icon_path, cahce_roll_path,cahce_roll_grey_path,lut_name):
    
    # 使用shutil.copy()移动文件
    shutil.copy(cahce_icon_path, Filmkey.custom_lut_icon_path+"/"+lut_name+".png")
    shutil.copy(cahce_roll_path, Filmkey.custom_lut_roll_path+"/"+lut_name+".png")
    shutil.copy(cahce_roll_grey_path, Filmkey.custom_lut_roll_grey_path+"/"+lut_name+".png")
