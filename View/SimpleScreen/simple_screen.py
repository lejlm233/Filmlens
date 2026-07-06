from kivymd.app import MDApp
import os
from kivy.metrics import dp
from kivy.lang import Builder
from kivy.core.window import Window
from kivy.core.audio import SoundLoader
from kivy.clock import Clock
from kivy.uix.image import Image
from kivy.uix.behaviors import ButtonBehavior
from kivy.animation import Animation
from kivymd.uix.screen import MDScreen
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.snackbar import MDSnackbar, MDSnackbarText, MDSnackbarSupportingText
from kivymd.uix.label import MDLabel
from kivymd.uix.behaviors import RectangularRippleBehavior
from kivymd.uix.behaviors import StencilBehavior
import asynckivy
from Logic.photoprocess.capture_process import save_photo
from Logic.ioprocess.hardware_process import feedback, set_brightness
from Logic.theme_color import get_theme_color
from Logic.ioprocess.data_json_process import load_data, write_data
from Logic.ioprocess.parameter_match import flash_animal, match_lut_path
import Logic.filmkey as Filmkey
from plyer import accelerometer
from View.CustomComponents.custom_components import LoadingDialog, CustomElevationButton
from View.CustomNavigationDrawer.custom_navigation_drawer import (
    LUTNavigationDrawer,
    ConfigNavigationDrawer,
    CameraNavigationDrawer,
    CameraStyleBottomSheet,
)

# 相机页面
Builder.load_file("View/SimpleScreen/simple_screen.kv")


class SimpleImageButton(
    RectangularRippleBehavior, StencilBehavior, ButtonBehavior, Image
):
    pass


class SimpleScreenView(MDScreen):
    """主界面"""

    ev = 0  # 曝光补偿
    ev_min = -1  # 最小曝光补偿
    ev_max = 1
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

    # 当前是前置镜头还是后置镜头，默认后置
    camera_id = "back"

    frame = "4:3"  # 默认画幅

    live_warning_dialog = None  # 拍照过热警告

    lut_bottom_sheet = None
    config_bottom_sheet = None
    camera_bottom_sheet = None
    camera_style_bottom_sheet = None

    open_config_button = None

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
        style_active = style.get("active")
        sound_name = style.get("sound")

        if style_active is not None:
            # 加载相机背景
            self.md_bg_color = get_theme_color(style_active)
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
            self.ids.time_step.icon = "timer-3"

        elif self.time_step_key == 10:
            self.ids.time_step.icon = "timer-10"
        else:
            self.ids.time_step.icon = "camera-timer"

        # 还原画幅
        Filmkey.frame = self.frame  # 传入画幅

        # if Filmkey.set_live == "1":
        # self.ids.live.icon = "image-filter-vintage"
        Clock.schedule_once(self.load_lut_icon_thread, 2)

    # 加载界面的lut图标
    def load_lut_icon_thread(self, *args):
        path = match_lut_path(Filmkey.set_lut, "icon")
        self.ids.lut_image.source = path

    # 加载相机
    def load_camera(self, *args):
        self.ids.zoom_switch.active = False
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
                self.ev_min = minCompensation * 10
                self.ev_max = maxCompensation * 10
                self.ev_suppot = isSupported
                self.ids.Ev.range = (self.ev_min, self.ev_max)

        if "on" in self.ids.flash.icon:
            self.ids.preview.flash(state="on")

        self.canvas.ask_update()

        Clock.schedule_once(self.load_live, 2)

    # 开启实时预览
    def load_live(self, *args):
        if Filmkey.set_live == "1":
            self.ids.preview.set_live = True

    # 关闭相机
    def unload_camera(self):
        self.ids.Ev.value = 0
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
        anim.start(self.ids.photo_view)
        await save_photo(file_path, self.camera_id)
        await asynckivy.sleep(0.5)
        self.ids.photo_view.source = Filmkey.last_photo
        anim = Animation(opacity=1, duration=0.3)
        anim.start(self.ids.photo_view)

    # 快门按钮使用
    def photo(self):
        if not self.ids.preview.preview_live:
            return

        if self.capture_lock is False:
            self.capture_lock = True
            # 震动反馈
            feedback(0.04)
            asynckivy.start(self.time_photo(self.time_step_key))
            # Clock.schedule_once(self.time_photo, self.time_step_key)  # 加载后面的界面

    async def show_time_step(self, time):
        step_time = time
        label = MDLabel(
            text=str(step_time),
            halign="center",
            font_style="Display",
            role="large",
            bold=True,
            theme_text_color="Custom",
            text_color="white",
            pos_hint={"center_x": 0.5, "center_y": 0.5},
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
        if self.camera_id == "front" and self.ids.flash.icon == "flash":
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

        if self.camera_id == "front" and self.ids.flash.icon == "flash":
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
        self.ids.zoom_switch.active = False
        asynckivy.start(self.select_camera_unlock())

    async def select_camera_unlock(self):
        await asynckivy.sleep(2)
        self.select_camera_lock = False

    # 启用闪光灯
    def flash(self):
        if self.capture_lock:
            return
        state = self.ids.flash.icon
        if "off" in state:
            self.ids.flash.icon = "flash"
            self.ids.preview.flash(state="on")
        else:
            self.ids.preview.flash(state="off")
            self.ids.flash.icon = "flash-off"

    # 设置定时拍照按钮使用
    def time_step(self):
        """设置拍照定时"""
        icon = self.ids.time_step.icon
        if "camera" in icon:
            self.ids.time_step.icon = "timer-3"
            self.time_step_key = 3
        elif "3" in icon:
            self.ids.time_step.icon = "timer-10"
            self.time_step_key = 10
        else:
            self.ids.time_step.icon = "camera-timer"
            self.time_step_key = 0

    # 预览缩放按钮使用
    def zoom_view(self, active):
        # 预览缩放
        if active:
            self.ids.preview.zoom2(1.5)
            self._scale = 1.5
        else:
            self.ids.preview.zoom2(0)
            self._scale = 0

    # 曝光补偿
    def exposure(self, value):
        if not self.ev_suppot:
            return
        # feedback(0.02)
        self.ids.preview.exposure(value)

    # 切换画幅使用
    def select_frame(self):
        """选择画幅"""
        text = self.ids.frame_text.text
        frame_mapping = {
            "4:3": ("16:9", "screenbox_169"),
            "16:9": ("18:6", "screenbox_618"),
            "18:6": ("1:1", "screenbox_11"),
            "1:1": ("4:3", "screenbox"),
        }

        if text in frame_mapping:
            new_frame_text, new_source = frame_mapping[text]
            self.ids.frame_text.text = new_frame_text
            self.ids.screen_box.source = os.path.join(
                "atlas://assets/Simple/simple", new_source
            )
            self.frame = new_frame_text
        # if Filmkey.frame in ["16:9", "18:6"]:
        # Clock.schedule_once(self.show_tooltip, 1)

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

    def show_live_warning_dialog(self):
        self.live_warning_dialog = LoadingDialog(
            icon="thermometer-alert",
            head_text="警告！",
            body_text="开启实时预览需要消耗大量性能，会导致预览界面显示缓慢，甚至无法正常预览，谨慎开启！",
            size_hint_x=0.8,
        )
        self.live_warning_dialog.open()

        Clock.schedule_once(self.live_warning_dialog_close, 3)

    def live_warning_dialog_close(self, *agrs):
        if self.live_warning_dialog is not None and self.live_warning_dialog._is_open:
            self.live_warning_dialog.dismiss()

    def show_tooltip(self, *args):
        try:
            x, y, z = accelerometer.acceleration
            # 计算设备的倾斜角度
            angle = abs(y) / (abs(x) + abs(y) + abs(z))
        except Exception as e:
            angle = 0
        # 执行图像旋转
        if angle < 0.3:
            return
        MDSnackbar(
            MDSnackbarText(
                text="提示",
            ),
            MDSnackbarSupportingText(
                text="建议使用横屏，拍照体验最好噢~",
            ),
            orientation="horizontal",
            pos_hint={"center_x": 0.5},
            size_hint_x=0.8,
        ).open()
