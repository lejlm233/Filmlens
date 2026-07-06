import os

#创建各类文件和文件夹


# 创建文件夹
def create_directory_if_not_exists(directory_path):
    """如果指定的目录不存在，则创建它"""
    try:
        if not os.path.exists(directory_path):
            os.makedirs(directory_path)
    except OSError as e:
        print(f"创建目录时出错：{e}")
        
        


# 创建文件夹_批量
def create_directories(*directory_paths):
    for directory_path in directory_paths:
        create_directory_if_not_exists(directory_path)