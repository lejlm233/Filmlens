from kvdroid.tools.appsource import app_info


def check_version():
    version = app_info("version_name")  # 假设这里有一个获取应用信息的函数
    version_parts = version.split('.')
    last_part = int(version_parts[-1])
    
    return last_part % 2 != 0  # 如果最后部分为奇数返回True，否则返回False
    