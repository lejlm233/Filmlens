from kivy.config import Config
Config.set('graphics', 'gles_version', 2)
Config.set("graphics", "maxfps", 90)
Config.set("graphics", "multisamples", 1)
from android import api_version
if api_version < 35:
    from Logic.ioprocess.hardware_process import set_fullscreen
    set_fullscreen()

from kivy.clock import Clock
from kivy.core.text import LabelBase
from kivy.metrics import sp
from kivymd.app import MDApp
from View.CustomScreenManager.manager_screen import ManagerScreen
import Logic.filmkey as Filmkey
from Logic.initialization import initialize

try:
    initialize()
except Exception as e:
    # 获取详细的错误信息
    print(f"获取到错误信息：{e}")


class MyApp(MDApp):
    # 是否确认切换至后台
    leave = False
    sm = None

    def build(self):
        LabelBase.register(
            name="MaterialSymbols",
            fn_regular="assets/fonts/Material_Symbols_Outlined-20-200-1_200.ttf",
        )

        self.theme_cls.font_styles["MaterialSymbols"] = {
            "large": {
                "line-height": 1,
                "font-name": "MaterialSymbols",
                "font-size": sp(10),
            },
            "medium": {
                "line-height": 0.8,
                "font-name": "MaterialSymbols",
                "font-size": sp(8),
            },
            "small": {
                "line-height": 0.6,
                "font-name": "MaterialSymbols",
                "font-size": sp(6),
            },
        }
        # 设置主题样式
        self.theme_cls.theme_style = "Dark"
        self.theme_cls.primary_palette = "Olive"
        self.sm = ManagerScreen()
        return self.sm


    def on_start(self):
        if Filmkey.first_open_key.get("app", "0") == "0":
            from View.CustomComponents.custom_components import PrivacyDialog
            self.fv = PrivacyDialog(start_app=self.start_app)
        else:
            if Filmkey.set_homepage == "1":
                name_screen = "Go"
            else:
                name_screen = Filmkey.set_camera
            from Logic.ioprocess.load_config  import load_config
            Clock.schedule_once(load_config,2)
            self.sm.add_widget(self.sm.create_screen(name_screen))
        
        
        
    def start_app(self):
        self.fv =  None
        if Filmkey.first_open_key.get("app", "0") == "0":
            print("first_start")
            name_screen ="First"
            self.sm.add_widget(self.sm.create_screen(name_screen))
        


    def on_pause(self):
        # 切换后台的时候执行
        if self.sm.current == Filmkey.set_camera:
            try:
                self.sm.children[0].unload_camera()
            except Exception as e:
                print(e)
        self.leave = True
        return True

    def on_resume(self):
        # 从后台返回程序的时候执行
        # 重置 OpenGL 上下文
        # 强制更新屏幕
        self.root.canvas.ask_update()
        if self.sm.current == Filmkey.set_camera:
            if self.leave:
                try:
                    Clock.schedule_once(self.sm.children[0].load_camera, 1)
                except Exception as e:
                    print(e)
        if self.sm.current == "Gallery":
            self.sm.children[0].back_gallery()
        self.leave = False


MyApp().run()
