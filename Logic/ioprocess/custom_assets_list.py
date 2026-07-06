import os

#获取自定义lut底图的列表
def get_assets_list(folder_path):
    """
    获取指定文件夹下的所有文件列表

    参数:
    folder_path (str): 文件夹路径

    返回:
    list: 文件列表
    """
    file_list = []
    for root, dirs, files in os.walk(folder_path):
        for file_name in files:
            file_list.append(file_name)
    return file_list