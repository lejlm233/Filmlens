import os
from kivy.clock import Clock
from kivy.lang import Builder
from kivymd.app import MDApp
from kivymd.uix.screen import MDScreen
from kivy.core.window import Window
from kivy.animation import Animation
from kivy.uix.image import AsyncImage
from kivy.metrics import dp
from kivy.uix.colorpicker import ColorWheel
from kivy.properties import StringProperty, BooleanProperty, ListProperty
from kivymd.uix.card import MDCard
from .roll_play_process import create_roll_list_process
from Logic.ioprocess.hardware_process import feedback, set_brightness
from Logic.ioprocess.data_json_process import load_local_data, write_data
import asynckivy
import Logic.filmkey as Filmkey  # 临时存放
from View.CustomComponents.custom_components import LoadingDialog


Builder.load_file("View/RollPlayScreen/roll_play_screen.kv")
# 使用胶片形式查看照片界面


class RollPlayStyleCard(MDCard):
    show_name = StringProperty()
    roll_style_path = StringProperty()
    is_selected = BooleanProperty(False)

    activex = BooleanProperty(False)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.ids.check_roll_style.bind(active=self.on_checkbox_active)
        if self.activex:
            self.is_selected = True
            self.ids.check_roll_style.active = True

    def on_press(self):
        app = MDApp.get_running_app()
        screen_manager = app.root
        current_screen = screen_manager.current_screen
        if self.is_selected:
            return

        feedback(0.03)
        self.ids.check_roll_style.active = True
        write_data("set_rollplay", self.show_name, "user_data")  # 写入修改到配置文件
        Filmkey.set_rollplay = self.show_name
        if isinstance(current_screen, RollPlayScreenView):
            current_screen.update_rollplay_style()

    def on_checkbox_active(self, instance, value):
        self.is_selected = value


class RollPlayCard(MDCard):
    roll_path = StringProperty()
    show_name = StringProperty()
    lut_photo_list = ListProperty()
    is_selected = BooleanProperty(False)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.ids.check_roll_play.bind(active=self.on_checkbox_active)
        str = f"卷{ len(Filmkey.roll_photo_list_gallery)}"
        if self.show_name == str:
            self.is_selected = True
            self.ids.check_roll_play.active = True

    def on_press(self):
        app = MDApp.get_running_app()
        screen_manager = app.root
        current_screen = screen_manager.current_screen
        if current_screen.scroll_active_lock:
            return
        if self.is_selected:
            return
        feedback(0.03)
        self.ids.check_roll_play.active = True
        if isinstance(current_screen, RollPlayScreenView):
            current_screen.update_photo_scatter(self.show_name, self.lut_photo_list)

    def on_checkbox_active(self, instance, value):
        self.is_selected = value


class RollPlayScreenView(MDScreen):
    segments_textures_dict = {}  # 生成的卷字典
    scroll_active_lock = False  # 胶卷列表是否打开状态

    active_roll_photo_list = []  # 当前激活的卷列表
    active_show_name = None  # 当前显示的卷名
    active_roll_name = None  # 当前显示的卷名

    color_picker = None  # 颜色选择器
    light_color = (1, 1, 1, 1)  # 背景颜色

    loading_dialog = None  # 加载中对话框
    output_error_dialog = None  # 输出错误对话框

    change_roll_style = False  # 是否需要改变卷样式

    roll_y = None  # 卷的Y轴位置
    roll_x = None  # 卷的X轴位置
    
    roll_height = None # 卷的高度
    
    initial_y = None # 卷的初始Y轴位置 给移动卷时震动使用

    def on_enter(self):
        Window.bind(on_key_down=self.on_key_down)
        self.last_open_roll = Filmkey.roll_name_gallery
        self.segments_textures_dict = {}  # 初始化字典
        if self.ids.roll_list:
            self.ids.roll_list.clear_widgets()
        try:
            Clock.schedule_once(self.load_photo_roll, 0)
        except Exception as e:
            print(e)

    def load_photo_roll(self, *args):
        photo_list = Filmkey.roll_photo_list_gallery
        source = Filmkey.roll_source_gallery
        first_num = len(photo_list)
        num = first_num
        for item in photo_list:
            if num ==first_num:
                first_list = item
            self.ids.roll_list.add_widget(
                RollPlayCard(
                    show_name="卷" + str(num),
                    roll_path=source,
                    lut_photo_list=item,
                )
            )
            num -= 1

        Clock.schedule_once(
            lambda dt: self.ids.roll_play_bottom_sheet_roll_list.set_state("open"), 0
        )
        Clock.schedule_once(lambda dt: self.update_photo_scatter(f"卷{first_num}", first_list), 0)

    def update_rollplay_style(self):
        show_name = self.active_show_name
        lut_photo_list = self.active_roll_photo_list
        self.change_roll_style = True
        asynckivy.start(self.update_photo_scatter_process(show_name, lut_photo_list))

    def update_photo_scatter(self, show_name, lut_photo_list):
        asynckivy.start(self.update_photo_scatter_process(show_name, lut_photo_list))

    async def update_photo_scatter_process(self, show_name, lut_photo_list):
        roll_name = Filmkey.roll_name_gallery

        self.active_roll_photo_list = lut_photo_list
        self.active_show_name = show_name
        self.active_roll_name = roll_name

        self.roll_reset_zoom()

        if self.segments_textures_dict.get(show_name):
            segments_textures = self.segments_textures_dict[show_name]
            if self.change_roll_style:
                self.segments_textures_dict = {}
                self.show_loading_dialog("加载中", "正在加载胶卷中...")
                await asynckivy.sleep(self.loading_dialog.show_duration + 0.1)
                # 调用异步函数并获取返回值
                segments_textures = await create_roll_list_process(
                    False, lut_photo_list, roll_name, show_name
                )
                self.segments_textures_dict[show_name] = segments_textures
                self.change_roll_style = False
            else:
                await asynckivy.sleep(1.1)
        else:
            self.show_loading_dialog("加载中", "正在加载胶卷中...")
            await asynckivy.sleep(self.loading_dialog.show_duration + 0.1)
            segments_textures = await create_roll_list_process(
                False, lut_photo_list, roll_name, show_name
            )
            self.segments_textures_dict[show_name] = segments_textures

        children = self.ids.roll_show.children
        if children:
            self.ids.roll_show.clear_widgets()

        i = 0
        last_y = 0
        self.roll_height = None
        for item in segments_textures:
            if i != 0:
                last_y += item.height
            self.ids.roll_show.add_widget(
                AsyncImage(
                    texture=item,
                    size_hint=(None, None),
                    size=(item.width, item.height),
                    pos=(0, -(last_y)),
                )
            )
            if self.roll_height is None:
                self.roll_height = item.height
            i += 1
        if self.loading_dialog:
            self.loading_dialog.dismiss()
        self.roll_reset_local()

    def roll_reset_zoom(self):
        roll_show = self.ids.roll_show
        pos_x = (Window.width - roll_show.width * 0.6) / 2
        pox_y = -(roll_show.height + Window.height * 2)
        position_anim = (
            Animation(pos=(pos_x, pox_y), duration=1, t="out_cubic")
            + Animation(
                scale=0.6,
                duration=0.01,
                t="out_cubic",
            )
            + Animation(rotation=(0), duration=0.01, t="out_cubic")
        )
        position_anim.start(roll_show)
        return position_anim.duration

    def roll_reset_local(self):
        roll_show = self.ids.roll_show
        pos_x = (Window.width - roll_show.width * 0.6) / 2
        pos_y =-(self.roll_height* 0.6-Window.height*0.7)
        position_anim = Animation(pos=(pos_x, pos_y), duration=1, t="out_cubic")
        position_anim.start(roll_show)
        return position_anim.duration

    def on_rest_roll(self):
        asynckivy.start(self.reset_roll_process())
        anim = Animation(rotate_value_angle=180, duration=0.5, t="out_circ")+Animation(rotate_value_angle=0, duration=0.5, t="in_quad")
        anim.start(self.ids.reset_roll)
        

    async def reset_roll_process(self):
        duration = self.roll_reset_zoom()
        await asynckivy.sleep(duration+0.1)
        self.roll_reset_local()

    def save_roll(self):
        # 保存胶片
        if self.active_roll_name is None:
            return

        if Filmkey.is_pro():
            self.show_loading_dialog("导出中", "正在导出胶卷中...")
            asynckivy.start(self.save_roll_process())
        else:
            self.show_pro_alert_dialog()

    async def save_roll_process(self):
        await asynckivy.sleep(self.loading_dialog.show_duration + 0.1)
        try:
            await create_roll_list_process(
                True,
                self.active_roll_photo_list,
                self.active_roll_name,
                self.active_show_name,
            )
        except Exception as e:
            print(e)
        if self.loading_dialog:
            self.loading_dialog.dismiss()

    # 离开界面时
    def on_pre_leave(self):
        self.active_roll_name = None
        self.ids.roll_play_bottom_sheet_roll_list.set_state("close")
        self.ids.roll_show.clear_widgets()
        self.ids.roll_list.clear_widgets()
        Window.unbind(on_key_down=self.on_key_down)

    def on_close(self):
        if self.scroll_active_lock:
            return
        self.manager.switch_screen("Gallery")

    # 返回键事件处理
    def on_key_down(self, window, keycode, *args):
        if keycode == 27:  # 返回键的键值为27
            if self.loading_dialog is not None and self.loading_dialog._is_open:
                pass
            elif (
                self.output_error_dialog is not None
                and self.output_error_dialog._is_open
            ):
                self.output_error_dialog.dismiss()
            elif self.ids.roll_play_bottom_sheet_color_picker.state == "open":
                self.ids.roll_play_bottom_sheet_color_picker.set_state("toggle")
            elif self.ids.roll_play_bottom_sheet_roll_style.state == "open":
                self.ids.roll_play_bottom_sheet_roll_style.set_state("toggle")
            else:
                self.on_close()
            return True
        return False

    def light(self):
        active = self.ids.light.icon
        if "on" in active:

            self.ids.roll_play_bottom_sheet_roll_list.set_state("close")

            self.scroll_active_lock = True

            self.ids.light.icon = "lightbulb-off-outline"
            anim = Animation(md_bg_color=self.light_color, duration=1, t="out_elastic")
            anim.start(self.ids.light_box)

            self.move_icon_anim(False)
            self.ids.roll_show.do_rotation = True
            self.ids.roll_show.do_translation_x = True

            set_brightness(1)
            feedback(0.03)
        else:
            self.ids.light.icon = "lightbulb-on-outline"
            anim = Animation(md_bg_color=(0, 0, 0, 1), duration=1, t="out_elastic")
            anim.start(self.ids.light_box)
            self.move_icon_anim(True)

            self.ids.roll_play_bottom_sheet_roll_list.set_state("open")

            self.scroll_active_lock = False

            self.ids.roll_show.do_rotation = False
            self.ids.roll_show.do_translation_x = False

            set_brightness(-1)

            asynckivy.start(self.rest_y(0))

    def get_roll_pos(self):
        roll_show = self.ids.roll_show
        scale = roll_show.scale
        now_y = roll_show.y
        self.roll_y = now_y * (0.6 / scale)

    def roll_move_feedback(self,touch):
        if self.scroll_active_lock:
            return
        if self.initial_y is None:
            self.initial_y = touch.y
        y_diff = abs(touch.y - self.initial_y)
        if y_diff > 20:    
            feedback(0.015)
            self.initial_y  = touch.y
        

    async def rest_y(self,time):
        await asynckivy.sleep(time)
        if self.roll_y is None:
            self.get_roll_pos()
        roll_show = self.ids.roll_show
        position_anim = (
            Animation(
                scale=0.6,
                duration=0.3,
                t="out_cubic",
            )
            + Animation(rotation=(0), duration=0.3, t="out_cubic")
         
        )
        position_anim.start(roll_show)
        await asynckivy.sleep(position_anim.duration+0.1)
        pos_x = (Window.width - roll_show.width * 0.6) / 2
        position_anim =Animation(pos=(pos_x, self.roll_y), duration=0.4, t="out_cubic")
        position_anim.start(roll_show)

    def move_icon_anim(self, active):
        if not active:
            anim = Animation(opacity=0, duration=0.3)
            anim.start(self.ids.close_roll_play)

            position_anim = Animation(y=dp(10), duration=0.3, t="out_cubic")
            position_anim.start(self.ids.light)
            position_anim = Animation(y=dp(-50), duration=0.3, t="out_cubic")
            position_anim.start(self.ids.reset_roll)
            position_anim = Animation(y=dp(-50), duration=0.3, t="out_cubic")
            position_anim.start(self.ids.save_roll)

            position_anim = Animation(y=dp(-50), duration=0.3, t="out_cubic")
            position_anim.start(self.ids.roll_style)

            position_anim = Animation(y=dp(10), duration=0.3, t="out_cubic")
            position_anim.start(self.ids.light_color)

        else:
            anim = Animation(opacity=1, duration=0.3)
            anim.start(self.ids.close_roll_play)

            height_y = (
                self.ids.roll_play_bottom_sheet_roll_list.height
                + self.ids.light.height // 3
            )
            position_anim = Animation(y=height_y, duration=0.3, t="out_cubic")
            position_anim.start(self.ids.light)
            position_anim = Animation(y=height_y, duration=0.3, t="out_cubic")
            position_anim.start(self.ids.reset_roll)
            position_anim = Animation(y=height_y, duration=0.3, t="out_cubic")
            position_anim.start(self.ids.save_roll)

            position_anim = Animation(y=-(dp(50)), duration=0.5, t="out_cubic")
            position_anim.start(self.ids.light_color)

            position_anim = Animation(y=height_y, duration=0.3, t="out_cubic")
            position_anim.start(self.ids.roll_style)

    def light_box_color_picker(self):
        if self.ids.light_color.opacity == 0:
            return
        if self.color_picker is None:
            self.color_picker = ColorWheel()
            self.ids.roll_play_container_color_picker.add_widget(self.color_picker)
            self.color_picker.bind(color=self.on_select_color)
        self.ids.roll_play_bottom_sheet_color_picker.set_state("toggle")

    def on_select_color(self, instance, value):
        self.light_color = value
        anim = Animation(md_bg_color=self.light_color, duration=0.3, t="out_elastic")
        anim.start(self.ids.light_box)

    def on_load_roll_style(self):
        asynckivy.start(self.load_roll_style_process())

    async def load_roll_style_process(self):
        self.ids.roll_play_bottom_sheet_roll_style.set_state("toggle")
        await asynckivy.sleep(0.5)
        if not self.ids.roll_style_list.children:
            style_list = load_local_data("rollplay_data")
            for item in style_list:
                name = item.get("name")
                if name == Filmkey.set_rollplay:
                    activex = True
                else:
                    activex = False
                roll_style_path = os.path.join(
                    Filmkey.rollplay_style_path, "show_" + name + ".png"
                )
                self.ids.roll_style_list.add_widget(
                    RollPlayStyleCard(
                        show_name=name, roll_style_path=roll_style_path, activex=activex
                    )
                )

    """
    #对话框
    """

    # 显示导出和加载弹窗
    def show_loading_dialog(self, title, body):
        if self.loading_dialog is None:
            self.loading_dialog = LoadingDialog(
                head_text=title,
                body_text=body,
                size_hint_x=0.9,
                auto_dismiss=False,
            )
        else:
            self.loading_dialog.head_text = title
            self.loading_dialog.body_text = body
        self.loading_dialog.open()
        self.loading_dialog.ids.progress.start()

    def show_pro_alert_dialog(self):
        if self.output_error_dialog is None:
            self.output_error_dialog = LoadingDialog(
                icon="professional-hexagon",
                head_text="无法导出",
                body_text="未订阅PRO+，无法进行导出。",
                size_hint_x=0.9,
                auto_dismiss=True,
            )
        self.output_error_dialog.open()
