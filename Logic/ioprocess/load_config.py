#加载参数
 
def load_config(self, *agrs):
        # 获取参数信息
        try:
            import Logic.filmkey as Filmkey
            from Logic.webprocess.web_requests import check_local_pro,auto_login
            
            from plyer import uniqueid
            from kvdroid.tools.deviceinfo import device_info
            from kvdroid.tools.appsource import app_info

            Filmkey.uuid = uniqueid.id
            Filmkey.model = device_info("model")
            Filmkey.brand = device_info("brand")
            Filmkey.app_version = app_info("version_name")
            # 获取激活状态
            staus, start_time, end_time = check_local_pro(
                Filmkey.app_cache_directory_path, Filmkey.uuid, Filmkey.model
            )
            Filmkey.start_time = start_time
            Filmkey.end_time = end_time
            Filmkey.jihuo = staus
            
            # 调用自动登录功能（已优化：auto_login 内部会检查是否在有效期内）
            # 如果在 24 小时有效期内且已有登录状态，不会重新登录
            auto_login(Filmkey.uuid, Filmkey.app_cache_directory_path)

        except Exception as e:
            print(e)