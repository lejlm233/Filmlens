# 标准库
import os
import random
from time import time

# 第三方库
from kivy.core.window import Window
from kivy.clock import Clock
from kivy.lang import Builder
from kivy.properties import StringProperty, BooleanProperty, NumericProperty
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.modalview import ModalView
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.image import Image
from kivy.core.audio import SoundLoader

from kivymd.app import MDApp
from kivymd.uix.bottomsheet import MDBottomSheet
from kivymd.uix.navigationdrawer import MDNavigationDrawer
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.behaviors import RectangularRippleBehavior
from kivymd.uix.card import MDCard
from kivymd.uix.button import MDButton, MDButtonText
from kivymd.uix.label import MDLabel

import asynckivy

# 本地模块
import Logic.filmkey as Filmkey
from Logic.ioprocess.lut_json_process import get_lut_list
from Logic.ioprocess.parameter_match import match_capture_config, match_lut_path
from Logic.ioprocess.hardware_process import feedback
from Logic.ioprocess.data_json_process import (
    load_data,
    load_local_data,
    write_data,
    write_data_capture_config,
    write_data_style,
)

Builder.load_file("View/CustomNavigationDrawer/custom_navigation_drawer.kv")


class LutView(RectangularRippleBehavior, ButtonBehavior, MDBoxLayout):
    """LUT 滤镜视图项，显示滤镜预览并处理选择逻辑。"""
    
    name = StringProperty()
    description = StringProperty()
    roll_path = StringProperty()
    active = BooleanProperty()
    index = NumericProperty()

    def on_release(self):
        """处理 LUT 滤镜选择事件。"""
        if self.active:
            return
        if self.name in Filmkey.pro_lut_list:
            if not Filmkey.is_pro():
                self.show_pro()
                return
        feedback(0.03)
        self.active = True
        
        # 获取布局引用（通过多层 parent 访问是因为 KV 结构嵌套）
        main_layout = self.parent.parent.parent.parent
        father_layout = self.parent.parent.parent

        recycle_lut_scroll = father_layout.ids.recycle_lut_scroll
        # 将所有项的 'active' 属性设置为 False
        recycle_lut_scroll.data = [
            {**item, "active": False} for item in recycle_lut_scroll.data
        ]

        # 设置当前项的 'active' 属性为 True
        recycle_lut_scroll.data[self.index]["active"] = self.active
        # 更新 recycle_lut_scroll 的数据
        recycle_lut_scroll.refresh_from_data()

        if Filmkey.set_camera == "Metal":
            path = match_lut_path(self.name, "roll")
        else:
            path = match_lut_path(self.name, "icon")
        main_layout.ids.lut_image.source = path

        father_layout.set_state("close")

        # 选择 LUT 后更新 LUT 信息
        Filmkey.set_lut = self.name
        Filmkey.lut_change_key = 1  # 用于检测滤镜是否发生改变：0=未改变，1=已改变
        write_data("set_lut", self.name, "user_data")

        # 检查配置中是否已有该 LUT 的设置
        found_config = False
        capture_config = load_data("capture_config")
        for item in capture_config:
            if item.get("set_lut") == self.name:
                Filmkey.highlights_limit = match_capture_config(
                    item.get("highlights_limit"), "highlights_limit"
                )
                Filmkey.shadow_limit = match_capture_config(
                    item.get("shadow_limit"), "shadow_limit"
                )
                Filmkey.brightness = match_capture_config(
                    item.get("brightness"), "brightness"
                )
                Filmkey.highlight = match_capture_config(
                    item.get("highlight"), "highlight"
                )
                Filmkey.shadow = match_capture_config(item.get("shadow"), "shadow")
                Filmkey.saturation = match_capture_config(
                    item.get("saturation"), "saturation"
                )
                Filmkey.particle = match_capture_config(
                    item.get("particle"), "particle"
                )
                found_config = True
                break
        if not found_config:
            Filmkey.highlights_limit = 255
            Filmkey.shadow_limit = 0
            Filmkey.brightness = 1
            Filmkey.highlight = 1
            Filmkey.shadow = 1
            Filmkey.saturation = 1
            Filmkey.particle = 0
            config = {
                "set_lut": self.name,
                "highlights_limit": 255,
                "shadow_limit": 0,
                "brightness": 0,
                "highlight": 0,
                "shadow": 0,
                "saturation": 0,
                "particle": 0,
            }

            capture_config.append(config)

            write_data_capture_config(
                capture_config, "capture_config"
            )  # 写入修改到配置文件

    def show_pro(self, *args):
        """显示 Pro 会员推广弹窗。"""
        # 计算 3:4 比例的尺寸（以宽度为基准）
        window_width = Window.width

        # 设置 ModalView 宽度为窗口宽度的 90%
        modal_width = window_width * 0.9
        modal_height = modal_width * 4 / 3  # 根据 3:4 比例计算高度

        self.pro_view = ModalView(
            size_hint=(None, None),
            auto_dismiss=False,
            background_color=(0, 0, 0, 0),
        )

        self.pro_view.size = (modal_width, modal_height)
        box = FloatLayout(size_hint=(1, 1))
        self.pro_view.add_widget(
            Image(
                source="assets/Other/proadroll.jpg",
                fit_mode="contain",
            ),
        )
        self.pro_view.add_widget(box)
        not_now_btn = MDButton(
            MDButtonText(
                text="暂不需要",
                theme_text_color="Custom",
                text_color="white",
                font_style="Body",
                role="large",
            ),
            style="text",
            pos_hint={"center_x": 0.5, "center_y": 0.35},
        )

        now_btn = MDButton(
            MDButtonText(
                text="  立即获取！",
                theme_text_color="Custom",
                text_color="white",
                font_style="Body",
                role="large",
            ),
            style="filled",
            theme_bg_color="Custom",
            md_bg_color="red",
            pos_hint={"center_x": 0.5, "center_y": 0.5},
        )
        box.add_widget(not_now_btn)
        box.add_widget(now_btn)
        not_now_btn.bind(on_release=lambda __: self.pro_view.dismiss())
        now_btn.bind(on_release=lambda __: self.go_pro_page())
        self.pro_view.open()

    def go_pro_page(self):
        """关闭弹窗并跳转到 Pro 页面。"""
        self.pro_view.dismiss()
        app = MDApp.get_running_app()
        screen_manager = app.root
        current_screen = screen_manager.current_screen
        current_screen.drop_shutter_close()
        Clock.schedule_once(self.switch_pro_page, 0.8)

    def switch_pro_page(self, *args):
        """切换到 Pro 页面。"""
        app = MDApp.get_running_app()
        screen_manager = app.root
        screen_manager.switch_screen("Pro")


class CustomCameraView(MDCard):
    """相机选择卡片视图，显示相机预览和名称。"""
    
    source = StringProperty()
    text = StringProperty()
    model = StringProperty()
    is_selected = BooleanProperty(False)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.ids.switch_cam_drawer.bind(active=self.on_checkbox_active)

    def switch_cam_active(self, *args):
        """检查并激活当前选中的相机。"""
        if self.model == Filmkey.set_camera:
            self.ids.switch_cam_drawer.active = True

    def on_press(self):
        """处理相机选择事件。"""
        if self.model != Filmkey.set_camera_last:
            feedback(0.02)
            self.ids.switch_cam_drawer.active = True
            Filmkey.set_camera = self.model
            write_data("set_camera", self.model, "user_data")  # 写入修改到配置文件
            Filmkey.set_camera_last = self.model
            self.parent.parent.parent.parent.set_state("toggle")
            app = MDApp.get_running_app()
            screen_manager = app.root
            current_screen = screen_manager.current_screen
            current_screen.drop_shutter_close()
            Clock.schedule_once(self.switch_camera, 0.8)

    def switch_camera(self, *args):
        """切换到选中的相机屏幕。"""
        app = MDApp.get_running_app()
        screen_manager = app.root
        screen_manager.switch_screen(self.model)

    def on_checkbox_active(self, instance, value):
        """处理复选框状态变化。"""
        self.is_selected = value


class LUTNavigationDrawer(MDNavigationDrawer):
    """LUT 导航抽屉，管理滤镜列表的加载和展示。"""
    
    first_load = False

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def on_open(self):
        """处理导航抽屉打开事件。"""
        # 判断是否加载过 lut 列表，如果没加载过则进行初始化
        if not self.first_load:
            asynckivy.start(self.load_lut_thread())
            self.first_load = True
            Filmkey.lut_build_pass_for_camera = 0

        elif Filmkey.lut_build_pass_for_camera == 1:
            asynckivy.start(self.load_lut_thread())
            Filmkey.lut_build_pass_for_camera = 0

        if not Filmkey.is_pro():
            Clock.schedule_once(self.show_pro, 0)

    async def load_lut_thread(self):
        """异步加载 LUT 列表数据。"""
        recycle_data = []
        index = 0
        lut_list = get_lut_list()
        for item in lut_list:
            name = item.get("name")
            description = item.get("description")
            roll_path = match_lut_path(name, "roll")

            active = name == Filmkey.set_lut

            recycle_data.append(
                {
                    "name": name,
                    "description": description,
                    "roll_path": roll_path,
                    "active": active,
                    "index": index,
                }
            )
            index += 1
        self.ids.recycle_lut_scroll.data = recycle_data

    def show_pro(self, *args):
        """显示 Pro 会员推广弹窗（带频率限制）。"""
        current_ts = int(time())  # 当前时间戳（秒级）

        # 获取上次记录的时间戳
        last_ts = Filmkey.first_open_key.get("proad_date_ts", 0)

        # 如果上次弹出时间距今不足 3 天，则跳过
        if current_ts - last_ts < 3 * 24 * 3600:  # 3 天 = 3 * 24 * 3600 秒
            return

        # 更新时间为当前时间戳并写入配置
        Filmkey.first_open_key["proad_date_ts"] = current_ts
        write_data("first_open_key", Filmkey.first_open_key, "user_data")

        # 计算 3:4 比例的尺寸（以宽度为基准）
        window_width = Window.width

        # 设置 ModalView 宽度为窗口宽度的 90%
        modal_width = window_width * 0.9
        modal_height = modal_width * 4 / 3  # 根据 3:4 比例计算高度

        self.pro_view = ModalView(
            size_hint=(None, None),
            auto_dismiss=False,
            background_color=(0, 0, 0, 0),
        )

        self.pro_view.size = (modal_width, modal_height)
        box = FloatLayout(size_hint=(1, 1))
        self.pro_view.add_widget(
            Image(
                source=f"assets/Other/proad{random.randint(1, 2)}.jpg",
                fit_mode="contain",
            ),
        )
        self.pro_view.add_widget(box)
        not_now_btn = MDButton(
            MDButtonText(
                text="暂不需要",
                theme_text_color="Custom",
                text_color="white",
                font_style="Body",
                role="large",
            ),
            style="text",
            pos_hint={"center_x": 0.5, "center_y": 0.35},
        )

        now_btn = MDButton(
            MDButtonText(
                text="  立即获取！",
                theme_text_color="Custom",
                text_color="white",
                font_style="Body",
                role="large",
            ),
            style="filled",
            theme_bg_color="Custom",
            md_bg_color="red",
            pos_hint={"center_x": 0.5, "center_y": 0.5},
        )
        box.add_widget(not_now_btn)
        box.add_widget(now_btn)
        not_now_btn.bind(on_release=lambda __: self.pro_view.dismiss())
        now_btn.bind(on_release=lambda __: self.go_pro_page())
        self.pro_view.open()

    def go_pro_page(self):
        """关闭弹窗并跳转到 Pro 页面。"""
        self.pro_view.dismiss()
        app = MDApp.get_running_app()
        screen_manager = app.root
        current_screen = screen_manager.current_screen
        current_screen.drop_shutter_close()
        Clock.schedule_once(self.switch_pro_page, 0.8)

    def switch_pro_page(self, *args):
        """切换到 Pro 页面。"""
        app = MDApp.get_running_app()
        screen_manager = app.root
        screen_manager.switch_screen("Pro")


class ConfigNavigationDrawer(MDBottomSheet):
    """配置底栏，调节相机参数（亮度、高光、阴影等）。"""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def on_open(self):
        """加载当前 LUT 的配置参数。"""
        capture_data = load_data("capture_config")
        for item in capture_data:
            if item.get("set_lut") == Filmkey.set_lut:
                self.ids.highlights_limit.value = item["highlights_limit"]
                self.ids.shadow_limit.value = item["shadow_limit"]
                self.ids.brightness.value = item["brightness"]
                self.ids.highlight.value = item["highlight"]
                self.ids.shadow.value = item["shadow"]
                self.ids.saturation.value = item["saturation"]
                self.ids.particle.value = item["particle"]
                break
        self.ids.config_show.text = "参数调节"

    def on_close(self):
        """保存配置参数到配置文件。"""
        capture_data = load_data("capture_config")
        for item in capture_data:
            if item.get("set_lut") == Filmkey.set_lut:
                item["highlights_limit"] = int(self.ids.highlights_limit.value)
                item["shadow_limit"] = int(self.ids.shadow_limit.value)
                item["brightness"] = int(self.ids.brightness.value)
                item["highlight"] = int(self.ids.highlight.value)
                item["shadow"] = int(self.ids.shadow.value)
                item["saturation"] = int(self.ids.saturation.value)
                item["particle"] = int(self.ids.particle.value)
                break
        write_data_capture_config(capture_data, "capture_config")

    def update_config(self):
        """实时更新配置参数。"""
        if self.state != "open":
            return
        feedback(0.02)
        Filmkey.highlights_limit = match_capture_config(
            int(self.ids.highlights_limit.value), "highlights_limit"
        )
        Filmkey.shadow_limit = match_capture_config(
            int(self.ids.shadow_limit.value), "shadow_limit"
        )
        Filmkey.brightness = match_capture_config(
            int(self.ids.brightness.value), "brightness"
        )
        Filmkey.highlight = match_capture_config(
            int(self.ids.highlight.value), "highlight"
        )
        Filmkey.shadow = match_capture_config(int(self.ids.shadow.value), "shadow")
        Filmkey.saturation = match_capture_config(
            int(self.ids.saturation.value), "saturation"
        )
        Filmkey.particle = match_capture_config(
            int(self.ids.particle.value), "particle"
        )


class CameraNavigationDrawer(MDBottomSheet):
    """相机导航底栏，管理相机列表。"""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def on_open(self):
        """处理底栏打开事件。"""
        Clock.schedule_once(self.load_camera_list, 0)

    def load_camera_list(self, *args):
        """加载相机列表。"""
        camera_list = load_local_data("camera_data")
        style_data = load_data("style_active")
        if len(self.ids.camera_list_drawer.children) == 0:
            for item in camera_list:
                name = item.get("name")
                model = item.get("model")
                modelx = style_data.get(model)
                activex = modelx.get("active")

                source = os.path.join("assets/style", activex + ".png")
                self.ids.camera_list_drawer.add_widget(
                    CustomCameraView(source=source, text=name, model=model)
                )
        else:
            for item in self.ids.camera_list_drawer.children:
                model = item.model
                modelx = style_data.get(model)
                activex = modelx.get("active")
                item.source = os.path.join("assets/style", activex + ".png")
        Clock.schedule_once(self.load_camera_select, 0.5)

    def load_camera_select(self, *args):
        """加载当前选择的相机状态。"""
        children = self.ids.camera_list_drawer.children
        for child in children:
            child.switch_cam_active()

    def open_camera_style_drawer(self):
        """打开相机样式底栏。"""
        self.set_state("toggle")
        app = MDApp.get_running_app()
        screen_manager = app.root
        current_screen = screen_manager.current_screen
        current_screen.change_camera_style()


class CameraStyleBottomSheet(MDBottomSheet):
    """相机样式底栏，管理材质、快门声、时间戳。"""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def on_open(self):
        """处理底栏打开事件。"""
        Clock.schedule_once(self.load_style_list, 0)

    def load_style_list(self, *args):
        """加载样式、声音和时间戳列表。"""
        model = Filmkey.set_camera
        style_data = load_local_data("style_data")
        style_active = load_data("style_active")
        model_active = style_active.get(model)
        model_data = style_data.get(model)
        activex = model_active.get("active")
        style_list = model_data.get("style")
        active_sound = model_active.get("sound")
        active_timestamp = model_active.get("timestamp")
        
        # 加载样式列表
        if not self.ids.camera_style_list.children:
            for item in style_list:
                name = item.get("name")
                show_name = item.get("show_name")
                source = os.path.join("assets/style", name + ".png")
                if name == activex:
                    active = True
                else:
                    active = False
                self.ids.camera_style_list.add_widget(
                    StyleCard(
                        name=name,
                        show_name=show_name,
                        source=source,
                        active=active,
                        model=model,
                    )
                )
        else:
            children = self.ids.camera_style_list.children
            for child in children:
                if activex == child.name:
                    child.ids.check_style.active = True

        # 加载声音列表
        if not self.ids.camera_sound_list.children:
            sound_list = load_local_data("sound_data")
            for item in sound_list:
                sound_name = item.get("name")
                self.ids.camera_sound_list.add_widget(
                    SoundCard(
                        sound_name=sound_name,
                        camera_name=model,
                        active_sound=active_sound,
                    )
                )
        else:
            children = self.ids.camera_sound_list.children
            for child in children:
                if active_sound == child.sound_name:
                    child.ids.sound_switch.active = True
                    
        # 加载时间戳列表
        if not self.ids.camera_timestamp_list.children:
            timestamp_list = load_local_data("timestamp_data")
            for item in timestamp_list:
                timestamp_name = item.get("name")
                timestamp_text = item.get("text")
                self.ids.camera_timestamp_list.add_widget(
                    TimestampCard(
                        timestamp_name=timestamp_name,
                        camera_name=model,
                        timestamp_text=timestamp_text,
                        active=active_timestamp,
                    )
                )
        else:
            children = self.ids.camera_timestamp_list.children
            for child in children:
                if active_timestamp == child.timestamp_name:
                    child.ids.timestamp_switch.active = True
                    child.is_selected = True


class TimestampCard(MDCard):
    """时间戳卡片，管理时间戳样式选择。"""
    
    timestamp_name = StringProperty()
    camera_name = StringProperty()
    timestamp_text = StringProperty()
    active = StringProperty()
    is_selected = BooleanProperty(False)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.ids.timestamp_switch.bind(active=self.on_checkbox_active)
        Clock.schedule_once(self.switch_sound_active, 0.2)

    def switch_sound_active(self, *args):
        """激活当前选中的时间戳样式。"""
        if self.timestamp_name == self.active:
            self.ids.timestamp_switch.active = True
            self.is_selected = True

    def on_press(self):
        """处理时间戳选择事件。"""
        if self.is_selected:
            return
        self.ids.timestamp_switch.active = True

        write_data_style(self.camera_name, "timestamp", self.timestamp_name, "style_active")

    def on_checkbox_active(self, instance, value):
        """处理复选框状态变化。"""
        self.is_selected = value


class SoundCard(MDCard):
    """快门声音卡片，管理快门声选择和播放。"""
    
    sound_name = StringProperty()
    camera_name = StringProperty()
    active_sound = StringProperty()
    is_selected = BooleanProperty(False)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.ids.sound_switch.bind(active=self.on_checkbox_active)
        Clock.schedule_once(self.switch_sound_active, 0.2)

    def switch_sound_active(self, *args):
        """激活当前选中的快门声音。"""
        if self.sound_name == self.active_sound:
            self.ids.sound_switch.active = True
            self.is_selected = True

    def on_press(self):
        """处理快门声选择事件，播放预览声音。"""
        shutter_sound = os.path.join(Filmkey.sound_path, self.sound_name + ".mp3")
        shutter_sound = SoundLoader.load(shutter_sound)
        shutter_sound.play()
        if self.is_selected:
            return
        self.ids.sound_switch.active = True

        write_data_style(self.camera_name, "sound", self.sound_name, "style_active")
        app = MDApp.get_running_app()
        screen_manager = app.root
        current_screen = screen_manager.current_screen
        Clock.schedule_once(current_screen.load_camera_style, 0)

    def on_checkbox_active(self, instance, value):
        """处理复选框状态变化。"""
        self.is_selected = value


class StyleCard(MDCard):
    """样式卡片，管理相机材质/颜色选择。"""
    
    show_name = StringProperty()
    name = StringProperty()
    is_selected = BooleanProperty(False)
    source = StringProperty()
    active = BooleanProperty(False)
    model = StringProperty()

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.ids.check_style.bind(active=self.on_checkbox_active)
        Clock.schedule_once(self.switch_style_active, 0.2)

    def switch_style_active(self, *args):
        """激活当前选中的样式。"""
        if self.active:
            self.is_selected = True
            self.ids.check_style.active = True

    def on_press(self):
        """处理样式选择事件。"""
        if self.is_selected:
            return
        self.ids.check_style.active = True
        Clock.schedule_once(self.update_style, 0.2)

    def update_style(self, *args):
        """更新相机样式配置。"""
        write_data_style(self.model, "active", self.name, "style_active")
        app = MDApp.get_running_app()
        screen_manager = app.root
        current_screen = screen_manager.current_screen
        Clock.schedule_once(current_screen.load_camera_style, 0)

    def on_checkbox_active(self, instance, value):
        """处理复选框状态变化。"""
        self.is_selected = value
