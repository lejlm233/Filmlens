import os
from kivy.metrics import dp
from kivy.lang import Builder
from kivymd.app import MDApp
from kivy.properties import BooleanProperty
from kivy.core.window import Window
from kivy.animation import Animation
from kivy.core.audio import SoundLoader
from kivy.clock import Clock
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.image import Image
from kivy.uix.screenmanager import Screen
from kivymd.uix.behaviors import RotateBehavior,RectangularRippleBehavior
from kivymd.uix.boxlayout import MDBoxLayout
import asynckivy
import Logic.filmkey as Filmkey
from Logic.theme_color import get_theme_color
from Logic.photoprocess.capture_process import save_photo
from Logic.ioprocess.hardware_process import feedback, set_brightness
from Logic.ioprocess.data_json_process import load_data, write_data
from Logic.ioprocess.parameter_match import flash_animal, match_lut_path
from View.CustomComponents.custom_components import LoadingDialog, CustomElevationButton
from View.CustomNavigationDrawer.custom_navigation_drawer import (
    LUTNavigationDrawer,
    ConfigNavigationDrawer,
    CameraNavigationDrawer,
    CameraStyleBottomSheet,
)
from plyer import accelerometer

Builder.load_file("View/ClassicScreen/classic_screen.kv")


# 相机页面


class ImageButton(ButtonBehavior, Image):
    pass


class LutButton(RotateBehavior,RectangularRippleBehavior,ImageButton):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.rotate_value_angle = -90


class ZoomButton(RotateBehavior, Image):
    # 这个是旋钮变焦环
    _scale = 0
    switch = BooleanProperty(True)

    ev_lock_num_up = 0  # EV计数3次时生效一次加ev
    ev_lock_num_down = 0  # EV计数3次时生效一次减ev

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def on_touch_down(self, touch):
        if self.collide_point(*touch.pos):
            touch.grab(self)
            return True
        return super().on_touch_down(touch)

    def on_touch_move(self, touch):
        if touch.grab_current is self:
            if self.switch:
                if touch.dy < -2:
                    self.rotate_value_angle += 5
                    self.zoom_up()
                elif touch.dy > 2:
                    self.rotate_value_angle -= 5
                    self.zoom_down()
            else:
                if touch.dy < -2:
                    self.rotate_value_angle += 5
                    self.ev("up")
                elif touch.dy > 2:
                    self.rotate_value_angle -= 5
                    self.ev("down")

            return True
        return super().on_touch_move(touch)

    def zoom_up(self):
        # 放大
        feedback(0.01)
        app = MDApp.get_running_app()
        screen_manager = app.root
        current_screen = screen_manager.current_screen
        self._scale = 1.05
        current_screen.zoom_view(self._scale)

    def zoom_down(self):
        # 缩小
        feedback(0.01)
        app = MDApp.get_running_app()
        screen_manager = app.root
        current_screen = screen_manager.current_screen
        self._scale = 0.95
        current_screen.zoom_view(self._scale)

    def ev(self, value):
        feedback(0.01)
        app = MDApp.get_running_app()
        screen_manager = app.root
        current_screen = screen_manager.current_screen
        if value == "up":
            self.ev_lock_num_up += 1
            if self.ev_lock_num_up == 4:
                self.ev_lock_num_up = 0
                self.ev_lock_num_down = 0
                feedback(0.06)
                current_screen.exposure(value)

        else:
            self.ev_lock_num_down += 1
            if self.ev_lock_num_down == 4:
                self.ev_lock_num_down = 0
                self.ev_lock_num_up = 0
                feedback(0.06)
                current_screen.exposure(value)


class ZoomButtonLens(RotateBehavior, Image):
    # 这个是镜头变焦环
    _scale = 0

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        center = (
            self.x + self.width / 2,
            self.y + self.height / 2,
        )  # 计算并存储按钮中心坐标
        self.center_x, self.center_y = center
        self.color = (1, 1, 1, 0)

    def on_touch_down(self, touch):
        if self.collide_point(*touch.pos):
            touch.grab(self)
            return True
        return super().on_touch_down(touch)

    def on_touch_move(self, touch):
        r, g, b, a = self.color
        if int(a) == 0:
            return super().on_touch_move(touch)

        if touch.grab_current is self:
            touch_x, touch_y = touch.x, touch.y

            # 简化条件判断
            dx, dy = touch.dx, touch.dy
            if touch_y > self.center_y:
                if touch_x > self.center_x:
                    # 右上
                    if dx < -2 or dy > 2:
                        self.rotate_value_angle -= 5
                        self.zoom_up()
                    elif dx > 2 or dy < -2:
                        self.rotate_value_angle += 5
                        self.zoom_down()
                else:  # 左上
                    if dx < -2 or dy < -2:
                        self.rotate_value_angle -= 5
                        self.zoom_up()
                    elif dx > 2 or dy > 2:
                        self.rotate_value_angle += 5
                        self.zoom_down()
            else:
                if touch_x > self.center_x:
                    # 右下
                    if dx > 2 or dy > 2:
                        self.rotate_value_angle -= 5
                        self.zoom_up()
                    elif dx < -2 or dy < -2:
                        self.rotate_value_angle += 5
                        self.zoom_down()
                else:  # 左下
                    if dx > 2 or dy < -2:
                        self.rotate_value_angle -= 5
                        self.zoom_up()
                    elif dx < -2 or dy > 2:
                        self.rotate_value_angle += 5
                        self.zoom_down()

            return True
        return super().on_touch_move(touch)

    def zoom_up(self):
        # 放大
        feedback(0.01)
        app = MDApp.get_running_app()
        screen_manager = app.root
        current_screen = screen_manager.current_screen
        self._scale = 1.05
        current_screen.zoom_view(self._scale)

    def zoom_down(self):
        # 缩小
        feedback(0.01)
        app = MDApp.get_running_app()
        screen_manager = app.root
        current_screen = screen_manager.current_screen
        self._scale = 0.95
        current_screen.zoom_view(self._scale)


class ClassicScreenView(Screen):
    """主界面"""

    ev = 0  # 曝光补偿
    ev_min = -1  # 最小曝光补偿
    ev_max = 1
    ev_suppot = False  # 是否支持曝光补偿

    _scale = 0  # 缩放倍数
    lut_list_layout = None

    load_lut_key = False  # 是否加载LUT

    # 是否已经加载lut列表
    load_done = False
    # 打开默认在lut页面
    lut_page = True

    # 拍照定时
    time_step_key = 0
    # 拍照锁定
    capture_lock = False
    # 选择相机锁定
    select_camera_lock = False

    # 当前是前置镜头还是后置镜头，默认后置
    camera_id = "back"
    
    frame = "4:3"  # 默认画幅

    live_warning_dialog = None  # 拍照过热警告

    lens1 = None
    lens2 = None

    lut_bottom_sheet = None
    config_bottom_sheet = None
    camera_bottom_sheet = None
    camera_style_bottom_sheet = None

    open_config_button = None

    def on_pre_enter(self):

        Clock.schedule_once(self.load_camera_style)

    # 进入页面后执行
    def on_enter(self):
        Window.bind(on_key_down=self.on_key_down)
        # 开启监听加速度计传感器数据变化
        accelerometer.enable()
        if Filmkey.first_open_key.get("camera", "0") == "1":
            Clock.schedule_once(self.load_camera, 0.1)
        else:
            from Logic.android_permissions import AndroidPermissions

            self.apg = AndroidPermissions(self.load_camera)
            Filmkey.first_open_key["camera"] = "1"
            write_data("first_open_key", Filmkey.first_open_key, "user_data")
        Clock.schedule_once(self.switch_screen_png, 1.5)

    def load_camera_style(self, *args):
        # 加载相机背景等样式
        style_data = load_data("style_active")
        style = style_data.get(Filmkey.set_camera)
        style_active = style.get("active")
        sound_name = style.get("sound")
        if style_active is not None:
            # 加载相机背景
            self.ids.background_style.source = os.path.join(
                "assets/CLASSIC", style_active + ".jpg"
            )
        if sound_name is not None:
            # 加载快门声音文件
            shutter_sound = os.path.join(Filmkey.sound_path, sound_name + ".mp3")
            self.shutter_sound = SoundLoader.load(shutter_sound)

    # 启用网格线还原计时图标
    def switch_screen_png(self, *args):
        if self.time_step_key == 3:
            self.ids.time_step.source = "atlas://assets/CLASSIC/classic/time3s"

        elif self.time_step_key == 10:
            self.ids.time_step.source = "atlas://assets/CLASSIC/classic/time10s"
        else:
            self.ids.time_step.source = "atlas://assets/CLASSIC/classic/time0s"

        if Filmkey.set_live == "1":
            self.ids.pilotlamp.source = "atlas://assets/CLASSIC/classic/pilotlamp_on"
        else:
            self.ids.pilotlamp.source = "atlas://assets/CLASSIC/classic/pilotlamp_off"

        if Filmkey.set_grid_line == "1":
            self.ids.screen_png.source = "atlas://assets/CLASSIC/classic/screenbox_line"
        else:
            self.ids.screen_png.source = "atlas://assets/CLASSIC/classic/screenbox"
            
        Filmkey.frame = self.frame  # 默认画幅     
        
        Clock.schedule_once(self.load_lut_icon_thread, 1)

    # 加载lut_icon图标,更新config参数
    def load_lut_icon_thread(self, *args):
        path = match_lut_path(Filmkey.set_lut, "icon")
        self.ids.lut_image.source = path

    # 打开快门帘动画
    def drop_shutter(self, *args):
        anim = Animation(color=(1, 1, 1, 0), duration=0.1)
        anim.start(self.ids.drop_shutter)
        self.canvas.ask_update()

    def drop_shutter_close(self, *args):
        anim = Animation(color=(1, 1, 1, 1), duration=0.1)
        # 启动动画
        anim.start(self.ids.drop_shutter)

    # 加载相机
    def load_camera(self, *args):
        #if Filmkey.set_live_quality == "1":
            #resolution = 720
        #else:
            #resolution = 480
        resolution = 720   #以后的新相机默认720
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
        await asynckivy.sleep(0.5)
        while True:
            await asynckivy.sleep(0.1)
            self.ids.preview.select_camera("front")
            if self.ids.preview.preview_live:
                await asynckivy.sleep(0.1)
                self.ids.preview.select_camera(self.camera_id)
                break
            await asynckivy.sleep(0.1)
            self.ids.preview.select_camera("back")

        Clock.schedule_once(self.drop_shutter, 1)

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
                self.ids.preview.exposure(self.ev)

        if "on" in self.ids.flash.source:
            self.ids.preview.flash(state="on")

        Clock.schedule_once(self.load_live, 2)

    # 开启实时预览
    def load_live(self, *args):
        if Filmkey.set_live == "1":
            self.ids.preview.set_live = True

    # 断开相机的连接
    def unload_camera(self):
        try:
            self.ids.preview.disconnect_camera()
        except Exception as e:
            pass
        self.ids.preview.on_leave()
        self.ids.preview.preview_live = False

    # 完成拍照后执行以下方法
    def capture_path(self, file_path):
        asynckivy.start(self.capture_finish(file_path))

    async def capture_finish(self, file_path):
        await save_photo(file_path, self.camera_id)
        await asynckivy.sleep(0.5)
        self.ids.preview_image.source = Filmkey.last_photo
        await asynckivy.sleep(0.4)
        self.smooth_reset_carousel_position()
        
        

    # 或者如果您想要更平滑的滚动效果
    def smooth_reset_carousel_position(self):
        """平滑重置carousel到初始位置"""
        anim = Animation(scroll_y=1.0, duration=0.3)
        anim.start(self.ids.carousel_box)

    # 快门按钮使用
    def photo(self):
        if not self.ids.preview.preview_live:
            return
        if self.capture_lock is False:
            self.capture_lock = True
            asynckivy.start(self.time_photo(self.time_step_key))  # 加载后面的界面

    async def blink_pilotlamp(self, time_step_key):
        """
        # 定时拍照指示灯闪烁
        """
        source = self.ids.pilotlamp.source
        for i in range(time_step_key * 2 - 1):
            await asynckivy.sleep(0.5)
            now_actve = self.ids.pilotlamp.source
            if "on" in now_actve:
                self.ids.pilotlamp.source = (
                    "atlas://assets/CLASSIC/classic/pilotlamp_off"
                )
            else:
                self.ids.pilotlamp.source = (
                    "atlas://assets/CLASSIC/classic/pilotlamp_on"
                )
        await asynckivy.sleep(0.5)
        self.ids.pilotlamp.source = source

    # 定时拍照，在photo里调用
    async def time_photo(self, step_time):
        """定时拍照"""

        Filmkey.frame = self.frame 
        # 震动反馈
        feedback(0.02)
        await asynckivy.sleep(0.2)
        feedback(0.04)

        if step_time != 0:
            await self.blink_pilotlamp(step_time)

        if "front" in self.ids.other.source and "on" in self.ids.flash.source:
            self.ids.preview.flash(state="off")
            try:
                x, y, z = accelerometer.acceleration
                # 计算设备的倾斜角度
                angle = abs(y) / (abs(x) + abs(y) + abs(z))
            except Exception as e:
                angle = 0

            # 执行图像旋转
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
        self.ids.preview.capture_photo(subdir="Filmlens_Original")

        self.shutter_sound.play()
        self.drop_shutter_close()
        Clock.schedule_once(self.drop_shutter, 0.3)

        if "front" in self.ids.other.source and "on" in self.ids.flash.source:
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

    # 打开相册
    def play(self):
        # if not self.ids.preview.preview_live:
        # return
        # self.unload_camera()
        if Filmkey.first_open_key.get("classic_carousel_tips", "0") == "1":
            self.drop_shutter_close() 
            Clock.schedule_once(self.switch_play, 0.8)
        else:
            
            Filmkey.first_open_key["classic_carousel_tips"] = "1"
            write_data("first_open_key", Filmkey.first_open_key, "user_data")
            asynckivy.start(self.show_carousel_tips())

        
    async def show_carousel_tips(self, *args):
        """
        self.ids.carousel_box.load_next(mode='next')
        await asynckivy.sleep(0.8)
        self.ids.carousel_box.load_next(mode='next')
        await asynckivy.sleep(0.8)
        self.ids.carousel_box.load_next(mode='next')
        await asynckivy.sleep(1.2)
        self.ids.carousel_box.load_next(mode='next')
        """
        from kivymd.uix.button import MDButton, MDButtonText
        from kivy.uix.modalview import ModalView
        # 计算 3:4 比例的尺寸（以宽度为基准）
        window_width = Window.width

        # 设置 ModalView 宽度为窗口宽度的 80%
        modal_width = window_width * 0.9
        modal_height = modal_width * 4 / 3  # 根据 3:4
        self.tips_view = ModalView(
            size_hint=(None, None),
            size = (modal_width, modal_height),
            auto_dismiss=False,
            background = "assets/Other/tips.jpg",
        )
        self.tips_view.add_widget(
            MDButton(
                MDButtonText(
                    text="  了解！",
                    theme_text_color="Custom",
                    text_color=get_theme_color("text_color")
                ),
                style="filled",
                theme_bg_color="Custom",
                md_bg_color= get_theme_color("icon_color"),
                on_press=lambda _: self.tips_view.dismiss(),
                pos_hint={"center_x": 0.5, "center_y": 0.5},
            )
        )
        self.tips_view.open()


    def switch_play(self, *args):
        self.manager.switch_screen("Gallery")

    # 打开设置
    def menu(self):
        # if not self.ids.preview.preview_live:
        # return
        # self.unload_camera()
        self.drop_shutter_close()
        Clock.schedule_once(self.switch_menu, 0.8)

    def switch_menu(self, *args):
        self.manager.switch_screen("Settings")

    # 切换前后镜头使用
    def select_camera(self, facing):
        if self.capture_lock:
            return
        if self.select_camera_lock:
            return
        if not self.ids.preview.preview_live:
            return
        self.ids.preview.preview_live = False
        self.select_camera_lock = True
        feedback(0.02)
        self.drop_shutter_close()
        self.ids.preview.select_camera(facing)
        asynckivy.start(self.select_camera_process())

    async def select_camera_process(self):
        icon = self.ids.other.source
        if "back" in icon:
            self.ids.other.source = "atlas://assets/CLASSIC/classic/front_view"

            if self.lens1 is None:
                self.lens1 = ZoomButtonLens(
                    source="atlas://assets/CLASSIC/classic_lens/lens1",
                    size_hint=(None, None),
                    size=(dp(10), dp(10)),
                    pos_hint= {'center_x':.4,'center_y':.6},
                )
                self.lens2 = Image(
                    source="atlas://assets/CLASSIC/classic_lens/lens2",
                    fit_mode="fill",
                    size_hint=(None, None),
                    size=(dp(10), dp(10)),
                    pos_hint= {'center_x':.4,'center_y':.6},
                    color=(1, 1, 1, 0),
                )
                
                self.ids.button_box.add_widget(self.lens1)
                self.ids.button_box.add_widget(self.lens2)

            anim = Animation(color=(1, 1, 1, 0), duration=0.2)
            anim.start(self.ids.screen_png)
            anim = Animation(color=(1, 1, 1, 1), duration=0.2)
            anim.start(self.lens1)
            anim = Animation(color=(1, 1, 1, 1), duration=0.2)
            anim.start(self.lens2)
            
            
            preview_size = self.ids.preview_box.size
            lens1_size = (preview_size[0] * 1.7, preview_size[0] * 1.7)
            lens2_size = (preview_size[0] * 1.6, preview_size[0] * 1.6)
            anim = Animation(size = lens1_size, duration=0.2)
            anim.start(self.lens1)
            anim = Animation(size = lens2_size, duration=0.2)
            anim.start(self.lens2)

            self.camera_id = "front"
        else:
            self.ids.other.source = "atlas://assets/CLASSIC/classic/back_view"
            
            anim = Animation(size = (dp(10), dp(10)), duration=0.2)
            anim.start(self.lens1)
            anim = Animation(size = (dp(10), dp(10)), duration=0.2)
            anim.start(self.lens2)

            anim = Animation(color=(1, 1, 1, 0), duration=0.2)
            anim.start(self.lens1)
            anim = Animation(color=(1, 1, 1, 0), duration=0.2)
            anim.start(self.lens2)
            anim = Animation(color=(1, 1, 1, 1), duration=0.2)
            anim.start(self.ids.screen_png)
            self.camera_id = "back"

        while not self.ids.preview.preview_live:
            await asynckivy.sleep(0.2)
        # if self.camera_id == "back":
        # self.ids.preview.size_hint_x=0.9
        # else:
        # self.ids.preview.size_hint_x=0.6
        # self.ids.preview.select_camera('toggle')
        # await asynckivy.sleep(0.1)
        # self.ids.preview.select_camera('toggle')
        await asynckivy.sleep(1)
        self.drop_shutter()
        self.select_camera_lock = False

    # 启用闪光灯
    def flash(self):
        if self.capture_lock:
            return
        feedback(0.03)
        state = self.ids.flash.source
        if "off" in state:
            self.ids.flash.source = "atlas://assets/CLASSIC/classic/flash_on"
            self.ids.preview.flash(state="on")
            # self.ids.preview.exposure(2)
        else:
            self.ids.preview.flash(state="off")
            self.ids.flash.source = "atlas://assets/CLASSIC/classic/flash_off"

    # 设置定时拍照按钮使用
    def time_step(self):
        feedback(0.02)
        if self.time_step_key == 0:
            self.ids.time_step.source = "atlas://assets/CLASSIC/classic/time3s"
            self.time_step_key = 3

        elif self.time_step_key == 3:
            self.ids.time_step.source = "atlas://assets/CLASSIC/classic/time10s"
            self.time_step_key = 10

        else:
            self.ids.time_step.source = "atlas://assets/CLASSIC/classic/time0s"
            self.time_step_key = 0

    # 旋钮功能切换变焦/曝光补偿
    def switch_ev_zoom(self):
        feedback(0.02)
        if "zoom" in self.ids.switch.source:
            self.ids.switch.source = "atlas://assets/CLASSIC/classic/switch_ev"
            self.ids.zoom.switch = False
        else:
            self.ids.switch.source = "atlas://assets/CLASSIC/classic/switch_zoom"
            self.ids.zoom.switch = True

    # 变焦按钮使用
    def zoom_view(self, scale):
        # 预览缩放
        self.ids.preview.zoom2(scale)

    # 曝光补偿
    def exposure(self, value):
        if not self.ev_suppot:
            return

        if value == "up":
            if self.ev == self.ev_max:
                return
            self.ev += 1
        else:
            if self.ev == self.ev_min:
                return
            self.ev -= 1
        self.ids.preview.exposure(self.ev)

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
        # 开启监听加速度计传感器数据变化
        accelerometer.disable()

    def on_leave(self):
        self.unload_camera()

    # 实时预览按钮使用
    def live(self):
        if not self.ids.preview.preview_live:
            return
        pilotlamp = self.ids.pilotlamp
        if "off" in pilotlamp.source:
            pilotlamp.source = "atlas://assets/CLASSIC/classic/pilotlamp_on"
            Filmkey.set_live = "1"
            write_data("set_live", "1", "user_data")  # 写入修改到配置文件
            self.show_live_warning_dialog()
            self.ids.preview.set_live = True
            # if Filmkey.first_open_key["live"] == "0":
            # self.show_live_warning_dialog()
            # Filmkey.first_open_key["live"] = "1"
            # write_data("first_open_key", Filmkey.first_open_key, "user_data")
        else:
            pilotlamp.source = "atlas://assets/CLASSIC/classic/pilotlamp_off"
            Filmkey.set_live = "0"
            write_data("set_live", "0", "user_data")  # 写入修改到配置文件
            self.ids.preview.set_live = False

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
