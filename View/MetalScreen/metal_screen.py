import os
from kivy.metrics import dp
from kivy.lang import Builder
from kivy.core.window import Window
from kivy.animation import Animation
from kivy.core.audio import SoundLoader
from kivy.clock import Clock
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.image import Image
from kivy.uix.carousel import Carousel
from kivy.uix.screenmanager import Screen
from kivymd.uix.behaviors import RotateBehavior, RectangularRippleBehavior
from kivymd.uix.behaviors import StencilBehavior
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.label import MDLabel
import asynckivy
import Logic.filmkey as Filmkey
from Logic.photoprocess.capture_process import save_photo
from Logic.ioprocess.hardware_process import feedback, set_brightness
from Logic.ioprocess.data_json_process import load_data, write_data
from Logic.ioprocess.parameter_match import flash_animal, match_lut_path
from View.CustomComponents.custom_components import CustomElevationButton
from View.CustomNavigationDrawer.custom_navigation_drawer import (
    LUTNavigationDrawer,
    ConfigNavigationDrawer,
    CameraNavigationDrawer,
    CameraStyleBottomSheet,
)
from plyer import accelerometer

Builder.load_file("View/MetalScreen/metal_screen.kv")


# 相机页面


class CarouselImage(StencilBehavior, Carousel):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)


class LutButtonMetal(RotateBehavior, RectangularRippleBehavior, ButtonBehavior, Image):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.rotate_value_angle = -90


class LabelMetal(RotateBehavior, MDLabel):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.rotate_value_angle = -90


class MetalScreenView(Screen):
    """主界面"""

    _ev = 0  # 曝光补偿
    ev_min = -1  # 最小曝光补偿
    ev_max = 1
    ev_range = (ev_min, ev_max)  # 曝光补偿范围
    ev_suppot = False  # 是否支持曝光补偿

    _scale = 0  # 缩放倍数
    lut_list_layout = None
    # 是否加载LUT
    load_lut_key = False
    # 拍照定时
    time_step_key = 0
    # 是否在定时拍照模式
    capture_lock = False
    # 选择相机锁定
    select_camera_lock = False

    # 打开默认在lut页面
    lut_page = True

    frame = "4:3"  # 默认画幅

    # 当前是前置镜头还是后置镜头，默认后置
    camera_id = "back"

    lut_bottom_sheet = None
    config_bottom_sheet = None
    camera_bottom_sheet = None
    camera_style_bottom_sheet = None

    open_config_button = None

    @property
    def ev(self):
        return self._ev

    @ev.setter
    def ev(self, value):
        self._ev = max(self.ev_min, min(value, self.ev_max))  # 自动限制在范围内

    def on_pre_enter(self):

        Clock.schedule_once(self.load_camera_style)

    # 进入界面后执行
    def on_enter(self):
        Window.bind(on_key_down=self.on_key_down)
        # 开启监听加速度计传感器数据变化
        accelerometer.enable()
        Clock.schedule_once(self.load_camera, 0.1)
        Clock.schedule_once(self.switch_screen_png, 1.5)

    def load_camera_style(self, *args):
        # 加载相机背景等样式
        style_data = load_data("style_active")
        style = style_data.get(Filmkey.set_camera)
        #style_active = style.get("active")
        sound_name = style.get("sound")

        #if style_active is not None:
            # 加载相机背景
            #self.ids.background_style.source = os.path.join(
                #"assets/Metal", style_active + ".jpg"
            #)
        if sound_name is not None:
            # 加载快门声音文件
            shutter_sound = os.path.join(Filmkey.sound_path, sound_name + ".mp3")
            self.shutter_sound = SoundLoader.load(shutter_sound)

    # 启用网格线
    def switch_screen_png(self, *args):

        if Filmkey.set_grid_line == "1":
            self.ids.screen_png.source = "atlas://assets/Simple/simple/screenbox_line"
        else:
            self.ids.screen_png.source = "atlas://assets/Simple/simple/screenbox"

        # 还原计时图标
        if self.time_step_key == 3:
            self.ids.time_step.source = "atlas://assets/Metal/metal/timer3"

        elif self.time_step_key == 10:
            self.ids.time_step.source = "atlas://assets/Metal/metal/timer10"
        else:
            self.ids.time_step.source = "atlas://assets/Metal/metal/timer0"

        # 还原画幅
        Filmkey.frame = self.frame  # 传入画幅

        Clock.schedule_once(self.load_lut_icon_thread, 2)

    # 加载界面的lut图标
    def load_lut_icon_thread(self, *args):
        path = match_lut_path(Filmkey.set_lut, "roll")
        self.ids.lut_image.source = path

    # 加载相机
    def load_camera(self, *args):
        self.ids.zoom_switch.source = "atlas://assets/Metal/metal/zoom1x"
        if Filmkey.set_live_quality == "1":
            resolution = 720
        else:
            resolution = 480
        self.ids.preview.connect_camera(
            enable_analyze_pixels=True,
            analyze_pixels_resolution=resolution,
            filepath_callback=self.capture_path,
            optimize="latency",
            default_zoom=0,
            camera_id="back",
        )
        asynckivy.start(self.wait_camera())

    async def wait_camera(self):
        await asynckivy.sleep(0.4)
        while True:
            await asynckivy.sleep(0.1)
            self.ids.preview.select_camera("front")
            if self.ids.preview.preview_live:
                await asynckivy.sleep(0.1)
                self.ids.preview.select_camera(self.camera_id)
                break
            await asynckivy.sleep(0.1)
            self.ids.preview.select_camera("back")

        if self.ev_suppot:
            pass
        else:
            compensation_values = self.ids.preview.get_exposure_state()
            if compensation_values:
                (
                    compensationIndex,
                    minCompensation,
                    maxCompensation,
                    compensationStep,
                    isSupported,
                ) = compensation_values
                self.ev = compensationIndex
                self.ev_min = minCompensation
                self.ev_max = maxCompensation
                self.ev_suppot = isSupported
                self.ev_range = (self.ev_min, self.ev_max)

        if "flash_on" in self.ids.flash.source:
            self.ids.preview.flash(state="on")

        self.canvas.ask_update()

        Clock.schedule_once(self.load_live, 2)

    # 开启实时预览
    def load_live(self, *args):
        if Filmkey.set_live == "1":
            self.ids.preview.set_live = True

    # 关闭相机
    def unload_camera(self):
        self.ids.show_text.text = "EV ±0"
        try:
            self.ids.preview.disconnect_camera()
        except Exception as e:
            print(e)
        self.ids.preview.on_leave()
        self.ids.preview.preview_live = False

    def drop_shutter_close(self, *args):
        pass

    # 完成拍照后执行以下方法
    def capture_path(self, file_path):
        asynckivy.start(self.capture_finish(file_path))

    async def capture_finish(self, file_path):
        anim = Animation(opacity=0, duration=0.3)
        anim.start(self.ids.preview_image)
        await save_photo(file_path, self.camera_id)
        await asynckivy.sleep(0.5)
        self.ids.preview_image.source = Filmkey.last_photo
        anim = Animation(opacity=1, duration=0.3)
        anim.start(self.ids.preview_image)
        await asynckivy.sleep(0.4)
        carousel_box = self.ids.carousel_box
        first_slide = carousel_box.slides[0]
        carousel_box.load_slide(first_slide)

    # 快门按钮使用
    def photo(self):
        # 震动反馈
        feedback(0.04)
        if self.ids.show_text.opacity == 1:
            self.open_exposure()
        if not self.ids.preview.preview_live:
            return

        if self.capture_lock is False:
            self.capture_lock = True
            asynckivy.start(self.time_photo(self.time_step_key))
            # Clock.schedule_once(self.time_photo, self.time_step_key)  # 加载后面的界面

    async def show_time_step(self, time):
        step_time = time
        label = LabelMetal(
            text=str(step_time),
            halign="center",
            font_style="Display",
            role="large",
            bold=True,
            theme_text_color="Custom",
            text_color="white",
            pos_hint={"center_x": 0.5, "center_y": 0.68},
        )
        self.add_widget(label)
        for x in range(time - 1, -1, -1):
            ainm = Animation(opacity=0, duration=0.5)
            ainm.start(label)
            await asynckivy.sleep(0.5)
            ainm = Animation(opacity=1, duration=0.2)
            ainm.start(label)
            label.text = str(x)
            await asynckivy.sleep(0.5)

        self.remove_widget(label)
        return

    # 定时拍照
    async def time_photo(self, step_time):
        """定时拍照"""
        Filmkey.frame = self.frame  # 传入画幅
        if step_time != 0:
            await self.show_time_step(step_time)
        if self.camera_id == "front" and "flash_on" in self.ids.flash.source:
            self.ids.preview.flash(state="off")

            try:
                x, y, z = accelerometer.acceleration
                # 计算设备的倾斜角度
                angle = abs(y) / (abs(x) + abs(y) + abs(z))
            except Exception as e:
                angle = 0

            if angle < 0.3:
                path = flash_animal("landscape")
                cat = Image(
                    source=path,
                    size_hint=(None, None),
                    size=(dp(150), dp(150)),
                    anim_delay=1 / 25,
                    anim_loop=1,
                )
                cat.pos = (0, (Window.height - cat.height) / 2)
            else:
                path = flash_animal("portrait")
                cat = Image(
                    source=path,
                    size_hint=(None, None),
                    size=(dp(150), dp(150)),
                    anim_delay=1 / 25,
                    anim_loop=1,
                )
                cat.pos = ((Window.width - cat.width) / 2, 0)

            light_box = MDBoxLayout(
                md_bg_color=Filmkey.set_flash_light_color,
                height=Window.height,
                width=Window.width,
                pos_hint={"center_x": 0.5, "center_y": 0.5},
                opacity=0,
            )

            self.add_widget(cat)
            self.add_widget(light_box)

            await asynckivy.sleep(1.6)

            set_brightness(1)
            ainm = Animation(opacity=0.94, duration=0.2)
            ainm.start(light_box)

            await asynckivy.sleep(0.6)

        self.shutter_sound.play()
        ainm = Animation(opacity=1, duration=0.1) + Animation(opacity=0, duration=0.1)
        ainm.start(self.ids.shutter_box)
        self.ids.preview.capture_photo(subdir="Filmlens_Original")

        if self.camera_id == "front" and "flash_on" in self.ids.flash.source:
            await asynckivy.sleep(2)

            set_brightness(-1)
            ainm = Animation(opacity=0, duration=0.2)
            ainm.start(cat)
            ainm = Animation(opacity=0, duration=0.3)
            ainm.start(light_box)

            await asynckivy.sleep(0.3)

            self.remove_widget(light_box)
            self.remove_widget(cat)

            self.ids.preview.flash(state="on")

        self.capture_lock = False

    # 打开LUT侧边栏
    def change_film(self):
        if not self.ids.preview.preview_live:
            return
        if self.lut_bottom_sheet is None:
            self.lut_bottom_sheet = LUTNavigationDrawer()
            self.add_widget(self.lut_bottom_sheet)
            self.lut_bottom_sheet.bind(on_close=self.close_config_button_ainm)

        shutter_sound = os.path.join(Filmkey.sound_path, "opensheet.mp3")
        shutter_sound = SoundLoader.load(shutter_sound)
        shutter_sound.play()

        self.lut_bottom_sheet.set_state("open")
        if self.open_config_button is None:
            self.open_config_button = CustomElevationButton(
                icon="grain", pos=(self.lut_bottom_sheet.width + dp(2), -dp(100))
            )
            self.open_config_button.bind(on_press=self.change_config)
            self.add_widget(self.open_config_button)
        Clock.schedule_once(self.open_config_button_ainm)

    # 显示打开参数按钮
    def open_config_button_ainm(self, *args):
        y = dp(10)
        anim = Animation(y=y, duration=0.3)
        anim.start(self.open_config_button)

    # 关闭打开参数按钮
    def close_config_button_ainm(self, *args):
        y = -dp(100)
        anim = Animation(y=y, duration=0.3)
        anim.start(self.open_config_button)

    # 打开相机侧边栏
    def change_camera(self):
        if self.camera_bottom_sheet is None:
            self.camera_bottom_sheet = CameraNavigationDrawer()
            self.add_widget(self.camera_bottom_sheet)

        shutter_sound = os.path.join(Filmkey.sound_path, "opensheet.mp3")
        shutter_sound = SoundLoader.load(shutter_sound)
        shutter_sound.play()

        self.camera_bottom_sheet.set_state("open")

    # 打开配置参数侧边栏
    def change_config(self, *agrs):
        if self.lut_bottom_sheet is not None and self.lut_bottom_sheet.state == "open":
            self.lut_bottom_sheet.set_state("toggle")
        if self.config_bottom_sheet is None:
            self.config_bottom_sheet = ConfigNavigationDrawer()
            self.add_widget(self.config_bottom_sheet)

        shutter_sound = os.path.join(Filmkey.sound_path, "opensheet.mp3")
        shutter_sound = SoundLoader.load(shutter_sound)
        shutter_sound.play()

        self.config_bottom_sheet.set_state("open")

    # 打开相机样式侧边栏
    def change_camera_style(self):
        if self.camera_style_bottom_sheet is None:
            self.camera_style_bottom_sheet = CameraStyleBottomSheet()
            self.add_widget(self.camera_style_bottom_sheet)

        shutter_sound = os.path.join(Filmkey.sound_path, "opensheet.mp3")
        shutter_sound = SoundLoader.load(shutter_sound)
        shutter_sound.play()

        self.camera_style_bottom_sheet.set_state("open")

    # 打开相册
    def play(self):
        # if not self.ids.preview.preview_live:
        # return
        # self.unload_camera()
        Clock.schedule_once(self.switch_play, 0.8)

    def switch_play(self, *args):
        self.manager.switch_screen("Gallery")

    # 打开设置
    def menu(self):
        # if not self.ids.preview.preview_live:
        # return
        # self.unload_camera()
        Clock.schedule_once(self.switch_menu, 0.8)

    def switch_menu(self, *args):
        self.manager.switch_screen("Settings")

    # 实时预览按钮使用
    def live(self):
        if not self.ids.preview.preview_live:
            return
        pilotlamp = self.ids.live
        if "off" in pilotlamp.icon:
            pilotlamp.icon = "image-filter-vintage"
            Filmkey.set_live = "1"
            write_data("set_live", "1", "user_data")  # 写入修改到配置文件

            self.show_live_warning_dialog()
            self.ids.preview.set_live = True
            # if Filmkey.first_open_key["live"] == "0":
            # self.show_live_warning_dialog()
            # Filmkey.first_open_key["live"] = "1"
            # write_data("first_open_key", Filmkey.first_open_key, "user_data")
        else:
            pilotlamp.icon = "checkbox-blank-off"
            Filmkey.set_live = "0"
            write_data("set_live", "0", "user_data")  # 写入修改到配置文件
            self.ids.preview.set_live = False

    # 切换镜头
    def select_camera(self, facing):
        if self.capture_lock:
            return
        if self.select_camera_lock:
            return
        if not self.ids.preview.preview_live:
            return
        self.ids.preview.preview_live = False
        self.select_camera_lock = True
        self.camera_id = self.ids.preview.select_camera(facing)
        self.ids.zoom_switch.source = "atlas://assets/Metal/metal/zoom1x"
        asynckivy.start(self.select_camera_unlock())

    async def select_camera_unlock(self):
        await asynckivy.sleep(2)
        self.select_camera_lock = False

    # 启用闪光灯
    def flash(self):
        if self.capture_lock:
            return
        state = self.ids.flash.source
        if "off" in state:
            self.ids.flash.source = "atlas://assets/Metal/metal/flash_on"
            self.ids.preview.flash(state="on")
        else:
            self.ids.preview.flash(state="off")
            self.ids.flash.source = "atlas://assets/Metal/metal/flash_off"

    # 设置定时拍照按钮使用
    def time_step(self):
        """设置拍照定时"""
        icon = self.ids.time_step.source
        if "timer0" in icon:
            self.ids.time_step.source = "atlas://assets/Metal/metal/timer3"
            self.time_step_key = 3
        elif "timer3" in icon:
            self.ids.time_step.source = "atlas://assets/Metal/metal/timer10"
            self.time_step_key = 10
        else:
            self.ids.time_step.source = "atlas://assets/Metal/metal/timer0"
            self.time_step_key = 0

    # 预览缩放按钮使用
    def zoom_view(self):
        # 预览缩放
        text = self.ids.zoom_switch.source
        if "1x" in text:
            self.ids.zoom_switch.source = "atlas://assets/Metal/metal/zoom2x"
            self.ids.preview.zoom2(1.5)
            self._scale = 1.5
        else:
            self.ids.zoom_switch.source = "atlas://assets/Metal/metal/zoom1x"
            self.ids.preview.zoom2(0)
            self._scale = 0

    def open_exposure(self):
        if self.ids.show_text.opacity == 0:
            self.ids.show_text.opacity = 1
            self.ids.carousel_box.opacity = 0
        else:
            self.ids.show_text.opacity = 0
            self.ids.carousel_box.opacity = 1

    # 曝光补偿
    def exposure(self, value):
        if not self.ev_suppot:
            return
        # feedback(0.02)
        self.ids.preview.exposure(value)

    # 切换画幅使用
    def select_frame(self):
        """选择画幅"""
        text = self.ids.frame.source

        if "43" in text:
            self.ids.frame.source = "atlas://assets/Metal/metal/frame11"
            self.ids.screen_box.source = os.path.join(
                "atlas://assets/Simple/simple", "screenbox_11"
            )
            self.frame = "1:1"
        elif "11" in text:
            self.ids.frame.source = "atlas://assets/Metal/metal/frame618"
            self.ids.screen_box.source = os.path.join(
                "atlas://assets/Simple/simple", "screenbox_618"
            )
            self.frame = "18:6"
        elif "618" in text:
            self.ids.frame.source = "atlas://assets/Metal/metal/frame43"
            self.ids.screen_box.source = os.path.join(
                "atlas://assets/Simple/simple", "screenbox"
            )
            self.frame = "4:3"

    def option_left(self):
        feedback(0.03)
        if self.capture_lock is True:
            return
        if self.ids.show_text.opacity == 1:
            self.ev += 1  # 自动受 ev_range 限制
            self.exposure(self.ev)
            if self.ev == 0:
                self.ids.show_text.text = "EV ±0"
            else:
                sign = "+" if self.ev > 0 else ""
                self.ids.show_text.text = f"EV {sign}{self.ev}"
        else:
            self.ids.carousel_box.load_previous()

    def option_right(self):
        feedback(0.03)
        if self.capture_lock is True:
            return
        if self.ids.show_text.opacity == 1:
            self.ev -= 1  # 自动受 ev_range 限制
            self.exposure(self.ev)
            if self.ev == 0:
                self.ids.show_text.text = "EV ±0"
            else:
                sign = "+" if self.ev > 0 else ""
                self.ids.show_text.text = f"EV {sign}{self.ev}"
        else:
            self.ids.carousel_box.load_next(mode="next")

    def option(self, btn):
        feedback(0.03)
        if self.capture_lock is True:
            return
        key = btn.source

        # 定义关键词到方法的映射
        actions = {
            "photo_view": self.play,
            "jpg": self.play,
            "lut_roll": self.change_film,
            "png": self.change_camera,
            "frame": self.select_frame,
            "zoom": self.zoom_view,
            "ev": self.open_exposure,
            "timer": self.time_step,
            "orbit-variant": lambda: self.select_camera("toggle"),
            "flash": self.flash,
            "cog": self.menu,
        }

        # 匹配并执行对应动作
        for keyword, action in actions.items():
            if keyword in key:
                action()
                return

    # 返回键事件处理
    def on_key_down(self, window, keycode, *args):

        if keycode == 27:  # 返回键的键值为27
            if (
                self.lut_bottom_sheet is not None
                and self.lut_bottom_sheet.state == "open"
            ):
                self.lut_bottom_sheet.set_state("toggle")
            elif (
                self.config_bottom_sheet is not None
                and self.config_bottom_sheet.state == "open"
            ):
                self.config_bottom_sheet.set_state("toggle")
            elif (
                self.camera_bottom_sheet is not None
                and self.camera_bottom_sheet.state == "open"
            ):
                self.camera_bottom_sheet.set_state("toggle")
            elif (
                self.camera_style_bottom_sheet is not None
                and self.camera_style_bottom_sheet.state == "open"
            ):
                self.camera_style_bottom_sheet.set_state("toggle")
            elif (
                self.live_warning_dialog is not None
                and self.live_warning_dialog._is_open
            ):
                self.live_warning_dialog.dismiss()
            return True
        return False

    # 离开界面时
    def on_pre_leave(self):
        Window.unbind(on_key_down=self.on_key_down)
        accelerometer.disable()

    def on_leave(self):
        self.unload_camera()
