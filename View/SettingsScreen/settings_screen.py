from kivymd.app import MDApp
from kivy.clock import mainthread
import webbrowser
import Logic.config as AppConfig
from kivy.core.window import Window
from kivy.clock import Clock
from kivy.uix.image import Image
from kivy.properties import StringProperty, ListProperty
from kivymd.uix.screen import MDScreen
from kivy.lang import Builder

# from kivy.core.clipboard import Clipboard
from kivy.uix.colorpicker import ColorWheel
from kivymd.uix.sliverappbar import MDSliverAppbarContent
from kivymd.uix.selectioncontrol import MDSwitch
from kivymd.uix.snackbar import MDSnackbar, MDSnackbarText, MDSnackbarSupportingText
from kivymd.uix.card import MDCard
import Logic.filmkey as Filmkey
from View.CustomComponents.custom_components import LoadingDialog
from Logic.ioprocess.data_json_process import write_data
from Logic.ioprocess.hardware_process import open_xhs
from Logic.theme_color import get_theme_color

# 设置界面


class ColorCard(MDCard):
    # 颜色卡片
    color_rgba = ListProperty()
    color_name = StringProperty()

    def on_press(self, *args) -> None:
        app = MDApp.get_running_app()
        screen_manager = app.root
        current_screen = screen_manager.current_screen
        if isinstance(current_screen, SettingsScreenView):
            current_screen.on_color(None, self.color_rgba)


class NewSwitch(MDSwitch):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def on_touch_down(self, touch):
        pass


class Content(MDSliverAppbarContent):
    live_warning_dialog = None

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        self.sw_original = self.ids.sw_original
        self.sw_feedback = self.ids.sw_feedback
        self.sw_gridline = self.ids.sw_gridline
        self.sw_live = self.ids.sw_live
        #self.sw_live_quality = self.ids.sw_live_quality
        self.sw_homepage = self.ids.sw_homepage

    def open_color_picker(self):
        app = MDApp.get_running_app()
        screen_manager = app.root
        current_screen = screen_manager.current_screen
        if isinstance(current_screen, SettingsScreenView):
            current_screen.open_color_picker()

    def original(self):
        # 保存原图
        if self.sw_original.active is False:
            Filmkey.set_save_original_image = "1"
            write_data(
                "set_save_original_image", "1", "user_data"
            )  # 写入修改到配置文件
            self.sw_original.active = True
        else:
            Filmkey.set_save_original_image = "0"
            write_data(
                "set_save_original_image", "0", "user_data"
            )  # 写入修改到配置文件
            self.sw_original.active = False

    def live(self):
        # 实时预览,现在默认使用高质量实时预览
        if self.sw_live.active is False:
            Filmkey.set_live = "1"
            Filmkey.set_live_quality = "1"
            write_data("set_live", "1", "user_data")  # 写入修改到配置文件
            write_data("set_live_quality", "1", "user_data")  # 写入修改到配置文件
            self.sw_live.active = True
            self.show_live_warning_dialog()
            # if Filmkey.first_open_key["live_settings"] == "0":
            # self.show_live_warning_dialog()
            # Filmkey.first_open_key["live_settings"] = "1"
            # write_data(
            # "first_open_key", Filmkey.first_open_key, "user_data"
            # )
        else:
            Filmkey.set_live = "0"
            Filmkey.set_live_quality = "0"
            write_data("set_live", "0", "user_data")  # 写入修改到配置文件
            write_data("set_live_quality", "0", "user_data")  # 写入修改到配置文件
            self.sw_live.active = False

    """
    def live_quality(self):
        # 实时预览质量
        if self.sw_live_quality.opacity != 1:
            return
        if self.sw_live_quality.active is False:
            Filmkey.set_live_quality = "1"
            write_data("set_live_quality", "1", "user_data")  # 写入修改到配置文件
            self.sw_live_quality.active = True
        else:
            Filmkey.set_live_quality = "0"
            write_data("set_live_quality", "0", "user_data")  # 写入修改到配置文件
            self.sw_live_quality.active = False
    由于高质量实时预览已实现流畅预览，现已取消该选，故注释掉"""        
            

    def home_page(self):
        # 默认页面
        if self.sw_homepage.active is False:
            Filmkey.set_homepage = "1"
            write_data("set_homepage", "1", "user_data")  # 写入修改到配置文件
            self.sw_homepage.active = True
        else:
            Filmkey.set_homepage = "0"
            write_data("set_homepage", "0", "user_data")  # 写入修改到配置文件
            self.sw_homepage.active = False

    def feedback(self):
        # 快门震动反馈
        if self.sw_feedback.active is False:
            Filmkey.set_feedback = "1"
            write_data("set_feedback", "1", "user_data")  # 写入修改到配置文件
            self.sw_feedback.active = True
        else:
            Filmkey.set_feedback = "0"
            write_data("set_feedback", "0", "user_data")  # 写入修改到配置文件
            self.sw_feedback.active = False

    def gridline(self):
        # 启用网格线
        if self.sw_gridline.active is False:
            Filmkey.set_grid_line = "1"
            write_data("set_grid_line", "1", "user_data")  # 写入修改到配置文件
            self.sw_gridline.active = True
        else:
            Filmkey.set_grid_line = "0"
            write_data("set_grid_line", "0", "user_data")  # 写入修改到配置文件
            self.sw_gridline.active = False

    def on_switch(self, switch):
        # 跳转页面
        app = MDApp.get_running_app()
        screen_manager = app.root
        current_screen = screen_manager.current_screen
        if isinstance(current_screen, SettingsScreenView):
            current_screen.on_switch(switch)

    # Feedback survey (replace with your own URL or remove)
    # def suggest(self):
    #     url = "https://www.wenjuan.com/s/JRVJjiZ/"
    #     webbrowser.open(url)

    def on_copy_email(self):
        # Clipboard.copy(AppConfig.CONTACT_EMAIL)
        self.show_copy_compelete(text="反馈邮箱：" + AppConfig.CONTACT_EMAIL)

    def show_copy_compelete(self, text):
        MDSnackbar(
            MDSnackbarText(
                text="提示",
            ),
            MDSnackbarSupportingText(
                text=text,
            ),
            orientation="horizontal",
            pos_hint={"center_x": 0.5},
            size_hint_x=1,
        ).open()

    def go_redbook(self):
        # 如需添加社交链接，请在 config_local.py 中配置
        url = AppConfig.XHS_URL if hasattr(AppConfig, 'XHS_URL') else ""
        if url:
            open_xhs(url)

    def show_live_warning_dialog(self):
        self.live_warning_dialog = LoadingDialog(
            icon="thermometer-alert",
            head_text="警告！",
            body_text="开启实时预览需要消耗大量性能，会导致预览界面显示缓慢，甚至无法正常预览，谨慎开启！ ",
            size_hint_x=0.8,
        )
        self.live_warning_dialog.open()

        Clock.schedule_once(self.live_warning_dialog_close, 3)

    def live_warning_dialog_close(self, *agrs):
        if self.live_warning_dialog is not None and self.live_warning_dialog._is_open:
            self.live_warning_dialog.dismiss()


class SettingsScreenView(MDScreen):
    content_load = False

    color_picker_sheet = None

    light_bg_color = ListProperty([1, 1, 1, 1])  # 补光灯颜色默认白色
    light_text_color = ListProperty([0, 0, 0, 1])  # 补光灯文字默认黑色

    def __init__(self, **args):
        Builder.load_file("View/SettingsScreen/settings_screen.kv")
        super().__init__(**args)

    @mainthread
    def on_enter(self):
        Window.bind(on_key_down=self.on_key_down)
        Clock.schedule_once(self.load_settings, 0.1)

    def load_settings(self, *args):
        if self.content_load is False:
            self.content = Content()
            self.ids.settings_box.add_widget(self.content)
            self.sw_original = self.content.ids.sw_original
            self.sw_feedback = self.content.ids.sw_feedback
            self.sw_gridline = self.content.ids.sw_gridline
            self.sw_live = self.content.ids.sw_live
            #self.sw_live_quality = self.content.ids.sw_live_quality
            self.sw_homepage = self.content.ids.sw_homepage
            self.content_load = True

        # 这里是设置界面添加小动物
        self.banner_image = Image(
            source=(
                "assets/animal/banner/pro_0.gif"
                if Filmkey.is_pro()
                else "assets/animal/banner/normal_0.gif"
            ),
            anim_delay=0.032,
            anim_loop=1,
            fit_mode="contain",
        )
        self.ids.appbar_header.add_widget(self.banner_image)

        Clock.schedule_once(self.load_config, 0.3)

    def load_config(self, *args):
        # 下面这段代码等同于
        # if set_save_original_image == "1":
        # self.sw_original.active = True
        # else:
        # self.sw_original.active = False
        mapping = {"1": True, "0": False}
        self.sw_original.active = mapping.get(Filmkey.set_save_original_image, False)
        self.sw_feedback.active = mapping.get(Filmkey.set_feedback, False)
        self.sw_gridline.active = mapping.get(Filmkey.set_grid_line, False)
        self.sw_live.active = mapping.get(Filmkey.set_live, False)
        #self.sw_live_quality.active = mapping.get(Filmkey.set_live_quality, False)
        self.sw_homepage.active = mapping.get(Filmkey.set_homepage, False)

    def open_color_picker(self):
        self.light_bg_color = Filmkey.set_flash_light_color
        self.light_text_color = [
            1 - self.light_bg_color[0],  # R 反色
            1 - self.light_bg_color[1],  # G 反色
            1 - self.light_bg_color[2],  # B 反色
            1,  # A 保持不变
        ]
        if self.color_picker_sheet is None:
            self.color_picker_sheet = ColorWheel()
            self.ids.color_wheel_container.add_widget(self.color_picker_sheet)
            self.color_picker_sheet.bind(color=self.on_color)
        self.ids.setting_bottom_sheet_color_picker.set_state("toggle")
        Clock.schedule_once(self.load_color_list, 0)

    def load_color_list(self, *args):
        if self.ids.color_list.children == []:
            color_list = [
                "水光肌",
                "嫩肤色",
                "冷色调",
                "冰霜白",
                "日落黄",
                "丁香紫",
                "罗兰紫",
            ]
            for color in color_list:
                color_rgba = get_theme_color(color, 1)
                color_widget = ColorCard(color_rgba=color_rgba, color_name=color)
                self.ids.color_list.add_widget(color_widget)

    def on_color(self, instance, value):
        r = value[0]
        g = value[1]
        b = value[2]
        a = 1
        self.light_bg_color = (r, g, b, a)
        self.light_text_color = (1-r, 1-g, 1-b, a)
        Filmkey.set_flash_light_color = (r, g, b, a)
        write_data(
            "set_flash_light_color", [r, g, b, a], "user_data"
        )  # 写入修改到配置文件

    def on_switch(self, switch):
        # 跳转页面
        self.manager.switch_screen(switch)

    def on_switch_main(self):
        # 跳转页面
        if Filmkey.set_homepage=='1':
            self.manager.switch_screen("Go")
        else:
            self.manager.switch_screen(Filmkey.set_camera)

        # 返回键事件处理

    def on_key_down(self, window, keycode, *args):
        if keycode == 27:  # 返回键的键值为27
            if (
                self.color_picker_sheet is not None
                and self.ids.setting_bottom_sheet_color_picker.state == "open"
            ):
                self.ids.setting_bottom_sheet_color_picker.set_state("toggle")
            else:
                self.on_switch_main()
            return True
        return False

    # 离开界面时
    def on_pre_leave(self):
        Window.unbind(on_key_down=self.on_key_down)
        self.ids.appbar_header.remove_widget(self.banner_image)
