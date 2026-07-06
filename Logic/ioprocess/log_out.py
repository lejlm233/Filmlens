import os
import Logic.filmkey as Filmkey
    
def bug_log_out(e):
    """
    将错误日志写入应用私有目录（不再存储到DCIM用户可见目录）
    """
    import traceback
    
    tb = traceback.format_exception(type(e), e, e.__traceback__)
    detailed_error = "".join(tb)
    
    # 使用应用私有目录存储日志，避免用户可见
    log_dir = os.path.join(Filmkey.app_cache_directory_path, "logs")
    os.makedirs(log_dir, exist_ok=True)
    path = os.path.join(log_dir, "error.log")

    try:
        # 将日志内容追加到文件中
        with open(path, "a", encoding="utf-8") as log_file:
            log_file.write(detailed_error + "\n")
        return True
    except Exception:
        # 静默处理日志写入失败
        return False
