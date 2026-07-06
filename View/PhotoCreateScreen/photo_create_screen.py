import os
import threading
from kivy.metrics import dp
from kivymd.app import MDApp
from kivy.core.window import Window
from kivy.lang import Builder
from kivymd.uix.screen import MDScreen
from kivy.clock import Clock
from kivy.graphics import Color, Line
from kivy.graphics.texture import Texture
from kivy.uix.image import Image
from kivy.uix.widget import Widget
from kivy.uix.colorpicker import ColorWheel
from kivy.properties import StringProperty, BooleanProperty, ListProperty, NumericProperty
from kivy.animation import Animation
from kivymd.uix.card import MDCard
from kivymd.uix.snackbar import MDSnackbar, MDSnackbarText, MDSnackbarSupportingText
import Logic.filmkey as Filmkey
from Logic.photoprocess.lut_parameter_process import lut_process_out, lut_photo
from Logic.photoprocess.photo_cache_process import save_photo_for_photo_create
from Logic.photoprocess.basic_parameter_process import (
    gamma_brightness,
    gamma_adjustment,
    cut_brightness_and_saturation,
    overlay,
    mask_process,
    selection_image_ranges,
    soft_brightness,
    overlay_images,
    generate_grainy,
    add_noise_to_image,
)
from Logic.ioprocess.lut_json_process import get_lut_list
from Logic.ioprocess.parameter_match import match_capture_config,match_lut_path
from Logic.ioprocess.hardware_process import feedback
from .photo_create_process import creat_raw, photo_out_proess
from View.CustomComponents.custom_components import LoadingDialog
from PIL import Image as PilImage
import asynckivy as ak
import numpy as np
import cv2


class ConfigCard(MDCard):
    # 参数管理
    show_name = StringProperty()
    icon = StringProperty()
    active_config = StringProperty()
    is_selected = BooleanProperty(False)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.ids.config_switch.bind(active=self.on_checkbox_active)

    def on_press(self):
        if self.is_selected:
            return
        self.ids.config_switch.active = True
        app = MDApp.get_running_app()
        screen_manager = app.root
        current_screen = screen_manager.current_screen
        if isinstance(current_screen, PhotoCreateScreenView):
            current_screen.config_slider_open(self.show_name)

    def on_checkbox_active(self, instance, value):
        self.is_selected = value


class CreatePhotoLutCard(MDCard):
    name = StringProperty()
    roll_path = StringProperty()
    active = BooleanProperty()
    index = NumericProperty()


    def on_press(self):
        if self.name in Filmkey.pro_lut_list:
            if not Filmkey.is_pro():
                self.show_copy_compelete(text="当前胶卷为PRO+专属胶卷，获取PRO+后再使用吧~")
                return
        feedback(0.02)
        self.active = True
        
        app = MDApp.get_running_app()
        screen_manager = app.root
        current_screen = screen_manager.current_screen
        
        recycle_lut_scroll = current_screen.ids.recycle_scroll_photo_create
        # 将所有项的 'active' 属性设置为 False
        recycle_lut_scroll.data = [
            {**item, "active": False} for item in recycle_lut_scroll.data
        ]

        # 设置当前项的 'active' 属性为 True
        recycle_lut_scroll.data[self.index]["active"] = self.active
        # 更新 recycle_lut_scroll 的数据
        recycle_lut_scroll.refresh_from_data()

        if isinstance(current_screen, PhotoCreateScreenView):
            current_screen.update_photo_lut(self.name)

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



class DrawingCanvas(Image):
    widegt = None
    widegt_list = []  # 画板列表
    lines = []
    use_pencil = BooleanProperty(False)
    bottom_sheet_soft = BooleanProperty(False)
    pencil_color = ListProperty([1, 0.75, 0.14, 0.02])  # 画笔颜色

    def __init__(self, **kwargs):
        super(DrawingCanvas, self).__init__(**kwargs)

    def create_lines(self, touch):
        if not self.use_pencil:
            return
        if self.bottom_sheet_soft:
            return
        with self.widegt.canvas:
            Color(
                self.pencil_color[0],
                self.pencil_color[1],
                self.pencil_color[2],
                self.pencil_color[3],
            )
            for width in range(30, 0, -3):
                line = Line(points=(touch.x, touch.y), width=width)
                self.lines.append(line)

    def update_lines(self, touch):
        for line in self.lines:
            line.points += [touch.x, touch.y]

    def clear_lines(self):
        self.lines = []

    def on_touch_down(self, touch):
        if self.collide_point(touch.x, touch.y):
            if not self.widegt:
                self.add_canvas()
            if not self.lines:
                self.create_lines(touch)

    def on_touch_move(self, touch):
        if self.collide_point(touch.x, touch.y):
            if self.lines:
                self.update_lines(touch)

    def on_touch_up(self, touch):
        self.clear_lines()

    def clear_widgets(self, children=None):
        self.widegt = None
        return super().clear_widgets(children)

    def add_canvas(self):
        self.widegt = Widget(size_hint=(None, None), size=(self.width, self.height))
        self.widegt.pos = (0, 0)
        self.add_widget(self.widegt)

    # 返回上一次画板
    def reset_canvas(self):
        self.widegt = self.widegt_list[0]
        self.widegt.pos = (0, 0)
        self.add_widget(self.widegt)

    def save_image(self, filename="image_soft.png"):
        # 保存为画笔图层PNG图像文件
        rgb_array = self.save_image_to_png(filename)
        self.clear_widgets()
        return rgb_array

    def save_image_to_png(self, filename="image_soft.png"):
        if not self.widegt:
            self.add_canvas()
        if len(self.widegt_list) == 0:
            self.widegt_list.append(self.widegt)
        else:
            self.widegt_list[0] = self.widegt
        self.export_to_png(filename)

        # 使用Pillow读取图片，包括Alpha通道
        image_pil = PilImage.open(filename)

        # 将PIL图像转换为numpy数组，注意这里会保留Alpha通道
        image_np = np.array(image_pil)
        return image_np


class PhotoCreateScreenView(MDScreen):
    photo_process_dialog = None  # 图片处理对话框
    color_picker = None  # 颜色选择器

    active_lut_name = None  # 当前设置的LUT名称
    active_cofig_name = None  # 当前设置的参数
    load_lut_list_key  = False # 是否加载LUT列表
    
    light_bg_color = ListProperty([1, 0.75, 0.14, 1])  # 画笔颜色默认白色
    light_text_color = ListProperty([0, 0, 0, 1])  # 画笔文字默认黑色

    def __init__(self, **kwargs):
        Builder.load_file("View/PhotoCreateScreen/photo_create_screen.kv")
        super().__init__(**kwargs)

    def on_enter(self):
        Window.bind(on_key_down=self.on_key_down)

        self.lut_array = None  # LUT数组,当前LUT

        self.preview_widget = None  # 预览图片组件
        self.pixel_raw = None  # 初始预览图片像素数组
        self.pixel_lut = None  # 预览图片处理LUT的像素数组
        self.pixel_config = None  # 预览图片处理各类调节参数数组
        self.pixel_soft = None  # 预览图片处理软光处理数组
        self.blur_mask = None  # 预览图片处理柔光处理蒙版
        self.image_soft_mask = None  # 预览图片处理柔光处理蒙版
        self.noise_array = None  # 噪点数组

        # 以下处理顺序pixel_raw -> pixel_lut_out -> pixel_config_out -> pixel_soft_out
        self.pixel_lut_out = None  # 预览图片处理LUT输出的像素数组
        self.pixel_config_out = None  # 预览图片处理各类调节参数输出的像素数组
        self.pixel_soft_out = None  # 预览图片处理软光处理输出的像素数组
        self.pixel_process_out = None  # 预览图片处理输出的像素数组

        # 全局初始化参数
        self.opacity_lut = 1  # 预览图片处理LUT透明度(还没使用)
        self.opacity_config = 1  # 预览图片处理各类调节参数透明度(还没使用)
        self.opacity_soft = 0  # 预览图片处理软光处理透明度

        self.active_lut_name = None  # 当前设置的LUT名称
        self.last_lut_name = None  # 上一次设置的LUT名称
        self.load_lut_list_key = False # 是否加载LUT列表

        self.highlights_limit = 255
        self.shadow_limit = 0
        self.brightness = 1
        self.highlight = 1
        self.shadow = 1
        self.saturation = 1
        self.particle = 0

        self.soft_thresholds = None
        self.soft_light = None

        self.config_and_lut_change = True  # 参数喝LUT发生改变
        self.ids.photo_create_scatter.clear_widgets()

        Clock.schedule_once(self.load_preview_photo, 0.2)

    # 加载预览图片到组件
    def load_preview_photo(self, *args):
        import_photo_path = Filmkey.import_photo_path
        dir_name, file_name = os.path.split(import_photo_path)
        self.photo_name, extension = os.path.splitext(file_name)
        self.photo_cache_path = os.path.join(
            Filmkey.photo_cache_path, self.photo_name + ".jpg"
        )  # 预览图路径

        # 创建一个Image的image_texture纹理和image_pixels像素数组
        image = Image(source=self.photo_cache_path)
        image.reload()
        image_texture = image.texture
        self.pixel_raw = creat_raw(image_texture)

        width = image_texture.width
        height = image_texture.height
        # 创建一个Widget实例，并使用纹理作为其纹理
        self.preview_widget = DrawingCanvas(
            texture=image_texture,
            size_hint=(None, None),
            size=(width, height),
        )

        # 将Widget添加到布局中
        self.ids.photo_create_scatter.add_widget(self.preview_widget)
        self.preview_widget.pos = (
            self.width / 2 - width / 2,
            self.height / 2 - height / 2,
        )
        self.roll_reset_zoom()
        self.config_rest()

    # 重置调节参数
    def config_rest(self):
        self.ids.highlights_limit.value = 255
        self.ids.shadow_limit.value = 0
        self.ids.brightness.value = 0
        self.ids.highlight.value = 0
        self.ids.shadow.value = 0
        self.ids.saturation.value = 0
        self.ids.particle.value = 0

        self.ids.soft_level.value = 10
        self.ids.soft_light.value = 20
        self.ids.soft_thresholds.value = 50
        self.ids.lut_opacity.value = 100

        self.ids.lut_opacity.opacity = 0

    def change_opacity(self, item, value):
        if self.ids.lut_opacity.opacity == 0:
            return
        if item == "lut":
            if self.active_lut_name is None:
                return
            if self.ids.photo_create_bottom_sheet_lut.status == "opened":
                feedback(0.02)
            self.opacity_lut = value
            self.update_preview("lut")

    # 更新预览图片
    def update_preview(self, item):
        """
        item：调节的项目
        """
        ak.start(self.update_preview_process(item))

    async def update_preview_process(self, item):
        if item == "lut":
            self.pixel_lut_out = overlay(
                self.pixel_raw, self.pixel_lut, self.opacity_lut
            )
            pixel_process = self.pixel_lut_out
            ak.start(self.update_photo_config_process())
            return

        elif item == "config":
            if self.pixel_lut is not None:
                self.pixel_config_out = overlay(
                    self.pixel_lut_out, self.pixel_config, self.opacity_config
                )
            else:
                self.pixel_config_out = overlay(
                    self.pixel_raw, self.pixel_config, self.opacity_config
                )

            # 添加噪点
            self.pixel_config_out = add_noise_to_image(
                self.pixel_config_out, self.noise_array, self.particle
            )

            pixel_process = self.pixel_config_out

        elif item == "soft":
            if self.pixel_config is not None:
                pixel_0 = self.pixel_config_out
            elif self.pixel_lut is not None:
                pixel_0 = self.pixel_lut_out
            else:
                pixel_0 = self.pixel_raw
            pixel_0 = cv2.cvtColor(pixel_0, cv2.COLOR_RGB2RGBA)

            pixel_soft_out = overlay(pixel_0, self.pixel_soft, self.opacity_soft)
            self.pixel_soft_out = cv2.cvtColor(pixel_soft_out, cv2.COLOR_RGBA2RGB)
            pixel_process = self.pixel_soft_out
        pixels = PilImage.fromarray(pixel_process)
        self.pixel_process_out = pixels
        # 获取更新后的像素数据
        pixels_bytes = pixels.tobytes()

        # 更新纹理的像素数据
        texture = self.preview_widget.texture
        texture.blit_buffer(pixels_bytes, colorfmt="rgb", bufferfmt="ubyte")

    def update_photo_lut(self, name):

        state = self.ids.photo_create_bottom_sheet_lut.state
        if state == "close":
            return
        if name == self.last_lut_name:
            return
        if self.ids.lut_opacity.opacity == 0:
            position_anim = Animation(opacity=1, duration=0.3, t="out_cubic")
            position_anim.start(self.ids.lut_opacity)

        # 修改调节参数或lut后把柔光值重置
        if not self.config_and_lut_change:
            self.opacity_soft = 0
            self.config_and_lut_change = True
            self.preview_widget.reset_canvas()
            # 重置噪点数组，以便下次使用新的图像内容重新生成
            self.noise_array = None

        self.lut_array = lut_photo(name)
        self.last_lut_name = name
        self.active_lut_name = name
        # 获取纹理的像素数据
        self.pixel_lut = lut_process_out(self.pixel_raw, self.lut_array)
        self.update_preview("lut")

    def config_slider_open(self, active_name):
        # 打开参数调节滑块

        # 定义一个字典来映射组件名称和对应的 ID
        component_mapping = {
            "高光限制": "photo_create_bottom_sheet_config_highlights_limit",
            "阴影限制": "photo_create_bottom_sheet_config_shadow_limit",
            "亮度": "photo_create_bottom_sheet_config_brightness",
            "高光": "photo_create_bottom_sheet_config_highlight",
            "阴影": "photo_create_bottom_sheet_config_shadow",
            "色彩强度": "photo_create_bottom_sheet_config_saturation",
            "颗粒效果": "photo_create_bottom_sheet_config_particle",
        }

        # 关闭所有组件
        for component_id in component_mapping.values():
            if (
                hasattr(self.ids, component_id)
                and getattr(self.ids, component_id).state == "open"
            ):
                getattr(self.ids, component_id).set_state("toggle")

        # 打开指定的组件
        if active_name in component_mapping:
            component_id = component_mapping[active_name]
            if hasattr(self.ids, component_id):
                getattr(self.ids, component_id).set_state("open")
                self.active_cofig_name = active_name

        if active_name == "open":
            if self.active_cofig_name is not None:
                self.config_slider_open(self.active_cofig_name)

    def update_photo_config(self, name):
        # 定义一个字典来映射组件名称和对应的 ID
        component_mapping = {
            "高光限制": "photo_create_bottom_sheet_config_highlights_limit",
            "阴影限制": "photo_create_bottom_sheet_config_shadow_limit",
            "亮度": "photo_create_bottom_sheet_config_brightness",
            "高光": "photo_create_bottom_sheet_config_highlight",
            "阴影": "photo_create_bottom_sheet_config_shadow",
            "色彩强度": "photo_create_bottom_sheet_config_saturation",
            "颗粒效果": "photo_create_bottom_sheet_config_particle",
        }
        for component_id in component_mapping.values():
            if (
                hasattr(self.ids, component_id)
                and getattr(self.ids, component_id).status == "opened"
            ):
                feedback(0.02)
                ak.start(self.update_photo_config_process())

    async def update_photo_config_process(self):
        # 创建PIL图像对象，使用rgb_values

        # 修改调节参数或lut后把柔光值重置
        if not self.config_and_lut_change:
            self.opacity_soft = 0
            self.config_and_lut_change = True
            self.preview_widget.reset_canvas()
            # 重置噪点数组，以便下次使用新的图像内容重新生成
            self.noise_array = None

        # 读取并转换参数值
        self.highlights_limit = match_capture_config(
            int(self.ids.highlights_limit.value), "highlights_limit"
        )
        self.shadow_limit = match_capture_config(
            int(self.ids.shadow_limit.value), "shadow_limit"
        )
        self.brightness = match_capture_config(
            int(self.ids.brightness.value), "brightness"
        )
        self.highlight = match_capture_config(
            int(self.ids.highlight.value), "highlight"
        )
        self.shadow = match_capture_config(int(self.ids.shadow.value), "shadow")
        self.saturation = match_capture_config(
            int(self.ids.saturation.value), "saturation"
        )
        self.particle = match_capture_config(int(self.ids.particle.value), "particle")

        # 确定输入图像
        if self.pixel_lut_out is not None:
            rgb_string = self.pixel_lut_out
        else:
            rgb_string = self.pixel_raw
        
        # 应用所有参数调节（函数内部有快速返回优化）
        rgb_string = gamma_brightness(rgb_string, self.brightness)
        rgb_string = gamma_adjustment(rgb_string, self.shadow, self.highlight)
        rgb_string = cut_brightness_and_saturation(
            rgb_string, self.shadow_limit, self.highlights_limit, self.saturation
        )
        
        # 只在第一次生成最强颗粒，之后通过强度参数控制显示
        if self.particle != 0 and self.noise_array is None:
            # 使用最大强度(1.0)生成噪点数组
            self.noise_array = generate_grainy(rgb_string, 1.0)
            
        self.pixel_config = rgb_string
        self.update_preview("config")

    # 柔光
    def soft_update(self):
        state = self.ids.photo_create_bottom_sheet_soft.state
        if state == "close":
            return
        feedback(0.02)
        self.ids.photo_create_bottom_sheet_soft.set_state("toggle")
        self.show_photo_process_alert_dialog()
        ak.start(self.soft_update_process())

    async def soft_update_process(self):
        await ak.sleep(0.3)
        self.opacity_soft = int(self.ids.soft_level.value) / 100
        soft_palette_path = os.path.join(
            Filmkey.app_cache_directory_path, "soft_palette.png"
        )

        if self.config_and_lut_change:
            self.config_and_lut_change = False

            texture = self.preview_widget.texture
            texture_none = Texture.create(
                size=(texture.width, texture.height), colorfmt="rgba"
            )
            self.preview_widget.texture = texture_none
            await ak.sleep(1.5)
            self.soft_palette = self.preview_widget.save_image(
                soft_palette_path
            )  # 获取柔光画板
            await ak.sleep(0.5)
            self.preview_widget.texture = texture
            await ak.sleep(1)

        if self.pixel_config_out is not None:
            pixel = self.pixel_config_out
        elif self.pixel_lut_out is not None:
            pixel = self.pixel_lut_out
        else:
            pixel = self.pixel_raw

        pixel = cv2.cvtColor(pixel, cv2.COLOR_RGB2RGBA)
        soft_palette = soft_brightness(self.soft_palette, 1.8)
        self.image_soft_mask = overlay_images(pixel, soft_palette)

        self.soft_thresholds = int(self.ids.soft_thresholds.value)
        soft_pixel = selection_image_ranges(self.image_soft_mask, self.soft_thresholds)

        self.soft_light = match_capture_config(
            int(self.ids.soft_light.value), "soft_light"
        )

        soft_pixel = soft_brightness(soft_pixel, self.soft_light)

        soft_pixel = mask_process(soft_pixel)
        self.pixel_soft = overlay_images(pixel, soft_pixel)

        self.update_preview("soft")

        self.ids.pencil.icon = "pencil"
        self.ids.photo_create_scatter.do_rotation = True
        self.ids.photo_create_scatter.do_scale = True
        self.ids.photo_create_scatter.do_translation = True

        self.preview_widget.use_pencil = False

        await ak.sleep(0.5)
        self.photo_process_dialog.dismiss()

    def on_tab_switch(self, *args):
        tab_item = args[1].text
        if tab_item == "胶卷":
            self.ids.pencil.opacity = 0
            self.ids.color_picker_palette.opacity = 0
            self.ids.clear_pencil.opacity = 0
            self.ids.pencil.icon = "pencil"
            self.ids.photo_create_scatter.do_rotation = True
            self.ids.photo_create_scatter.do_scale = True
            self.ids.photo_create_scatter.do_translation = True

            self.preview_widget.use_pencil = False

            self.ids.photo_create_bottom_sheet_lut.set_state("toggle")
        elif tab_item == "参数":
            self.ids.pencil.opacity = 0
            self.ids.color_picker_palette.opacity = 0
            self.ids.clear_pencil.opacity = 0
            self.ids.pencil.icon = "pencil"
            self.ids.photo_create_scatter.do_rotation = True
            self.ids.photo_create_scatter.do_scale = True
            self.ids.photo_create_scatter.do_translation = True

            self.preview_widget.use_pencil = False

            self.ids.photo_create_bottom_sheet_config.set_state("toggle")
            Clock.schedule_once(self.load_config_thread, 0.3)
        elif tab_item == "柔光":
            self.ids.pencil.opacity = 1
            self.ids.color_picker_palette.opacity = 1
            self.ids.clear_pencil.opacity = 1
            self.ids.photo_create_bottom_sheet_soft.set_state("toggle")
        self.move_icon_anim(True)

    # 加载lut列表
    def load_lut_thread(self):
        if self.load_lut_list_key:
            if Filmkey.lut_build_pass_for_photo == 0:
                return
            Filmkey.lut_build_pass_for_photo = 0
        recycle_data = []
        index = 0
        lut_list = get_lut_list()
        for item in lut_list:
            name = item.get("name")
            roll_path = match_lut_path(name, "roll")
            recycle_data.append(
                {
                    "name": name,
                    "roll_path": roll_path,
                    "active": False,
                    "index": index,
                }
            )
            index += 1
        self.ids.recycle_scroll_photo_create.data = recycle_data
        self.load_lut_list_key = True

    def load_config_thread(self,*args):
        # 加载修图参数页面
        children = self.ids.photo_create_config_list.children
        if len(children) != 0:
            return
        config_dict = [
            {"name": "亮度", "icon": "white-balance-sunny"},
            {"name": "高光", "icon": "sun-wireless"},
            {"name": "阴影", "icon": "box-shadow"},
            {"name": "高光限制", "icon": "square-rounded-outline"},
            {"name": "阴影限制", "icon": "square-rounded"},
            {"name": "色彩强度", "icon": "format-paint"},
            {"name": "颗粒效果", "icon": "dots-hexagon"},
        ]
        for item in config_dict:
            name = item.get("name")
            icon = item.get("icon")
            self.ids.photo_create_config_list.add_widget(
                ConfigCard(show_name=name, icon=icon)
            )

    # 开启画笔
    def use_pencil(self):
        opacity = self.ids.pencil.opacity
        if opacity == 1:
            if self.ids.pencil.icon == "pencil-outline":
                self.ids.pencil.icon = "pencil-off-outline"
                self.ids.photo_create_scatter.do_rotation = False
                self.ids.photo_create_scatter.do_scale = False
                self.ids.photo_create_scatter.do_translation = False

                self.preview_widget.use_pencil = True

                # 修改调节参数或lut后把柔光值重置
                if not self.config_and_lut_change:
                    ak.start(self.update_photo_config_process())

            else:
                self.ids.pencil.icon = "pencil-outline"
                self.ids.photo_create_scatter.do_rotation = True
                self.ids.photo_create_scatter.do_scale = True
                self.ids.photo_create_scatter.do_translation = True

                self.preview_widget.use_pencil = False

    def clear_canvas(self):
        if self.ids.clear_pencil.opacity == 0:
            return
        self.preview_widget.clear_widgets()

    def soft_color_picker(self):
        if self.ids.color_picker_palette.opacity == 0:
            return
        if self.color_picker is None:
            self.color_picker = ColorWheel()
            self.ids.content_container_color_picker.add_widget(self.color_picker)
            self.color_picker.bind(color=self.on_color)
        self.ids.photo_create_bottom_sheet_color_picker.set_state("toggle")

    def on_color(self, instance, value):
        r = value[0]
        g = value[1]
        b = value[2]
        pencil_color = (r, g, b, 0.02)
        self.light_bg_color = value
        self.light_text_color = (1-r, 1-g, 1-b, 1)
        self.preview_widget.pencil_color = pencil_color

    def bottom_sheet_lock(self, item):
        if item == "lock":
            self.preview_widget.bottom_sheet_soft = True
        elif item == "unlock":
            self.preview_widget.bottom_sheet_soft = False

    # 按下查看原图
    def on_raw(self):
        if self.pixel_process_out is None:
            return
        # 获取更新后的像素数据
        pixels_bytes = self.pixel_raw.tobytes()
        # 更新纹理的像素数据
        texture = self.preview_widget.texture
        texture.blit_buffer(pixels_bytes, colorfmt="rgb", bufferfmt="ubyte")
        
        self.ids.photo_create_bottom_sheet_lut.close_on_click = False
        self.ids.photo_create_bottom_sheet_config.close_on_click = False
        self.ids.photo_create_bottom_sheet_soft.close_on_click = False

    # 松开显示效果图
    def on_process(self):
        if self.pixel_process_out is None:
            return
        # 获取更新后的像素数据
        pixels_bytes = self.pixel_process_out.tobytes()
        # 更新纹理的像素数据
        texture = self.preview_widget.texture
        texture.blit_buffer(pixels_bytes, colorfmt="rgb", bufferfmt="ubyte")
        
        self.ids.photo_create_bottom_sheet_lut.close_on_click = True
        self.ids.photo_create_bottom_sheet_config.close_on_click = True
        self.ids.photo_create_bottom_sheet_soft.close_on_click = True


    def move_icon_anim(self, active):
        if active:
            height_y = (
                self.ids.photo_create_bottom_sheet_lut.height
                + self.ids.select_compare.height // 3
            )
        else:
            height_y = self.ids.photo_create_tabs.height+dp(10)
        position_anim = Animation(y=height_y, duration=0.3, t="out_cubic")
        position_anim.start(self.ids.select_compare)



    # 重置photo_create_scatter里的预览图缩放和位置
    def roll_reset_zoom(self):
        show_box = self.ids.photo_create_scatter
        min_zoom_anim = Animation(
            scale=1,
            duration=0.3,
            t="out_cubic",
        )
        min_zoom_anim.start(show_box)

        position_anim = Animation(pos=(0, 0), duration=0.3, t="out_cubic")
        position_anim.start(show_box)

        position_anim = Animation(rotation=(0), duration=0.3, t="out_cubic")
        position_anim.start(show_box)

    def on_create_photo(self):
        self.show_photo_process_alert_dialog()
        # 创建一个线程去加载，结束后关闭弹窗
        thread = threading.Thread(target=self.process_photo_thread)
        thread.start()

    def process_photo_thread(self):
        rgb_string = photo_out_proess(
            self.lut_array,
            self.active_lut_name,
            self.highlights_limit,
            self.shadow_limit,
            self.brightness,
            self.highlight,
            self.shadow,
            self.saturation,
            self.particle,
            self.opacity_lut,
            self.opacity_config,
            self.opacity_soft,
            self.soft_thresholds,
            self.soft_light,
            self.pixel_soft,
        )
        save_photo_for_photo_create(rgb_string, self.active_lut_name)
        try:
            soft_palette_path = os.path.join(
                Filmkey.app_cache_directory_path, "soft_palette.png"
            )
            os.remove(soft_palette_path)
        except Exception as e:
            print(e)
        Clock.schedule_once(self.dismiss_process_dialog)

    def dismiss_process_dialog(self, *args):
        Filmkey.capture_key = 1
        self.photo_process_dialog.dismiss()
        self.on_close()

    # 返回键事件处理
    def on_key_down(self, window, keycode, *args):
        if keycode == 27:  # 返回键的键值为27
            if (
                self.photo_process_dialog is not None
                and self.photo_process_dialog._is_open
            ):
                pass
            elif self.ids.photo_create_bottom_sheet_lut.state == "open":
                self.ids.photo_create_bottom_sheet_lut.set_state("toggle")
            elif self.ids.photo_create_bottom_sheet_config.state == "open":
                self.ids.photo_create_bottom_sheet_config.set_state("toggle")
            elif self.ids.photo_create_bottom_sheet_soft.state == "open":
                self.ids.photo_create_bottom_sheet_soft.set_state("toggle")
            elif self.ids.photo_create_bottom_sheet_color_picker.state == "open":
                self.ids.photo_create_bottom_sheet_color_picker.set_state("toggle")
            else:
                self.on_close()
            return True
        return False

    def on_close(self):
        # 关闭界面
        self.manager.switch_screen("Gallery")

    # 离开界面时
    def on_pre_leave(self):
        Window.unbind(on_key_down=self.on_key_down)

    def show_photo_process_alert_dialog(self):
        if self.photo_process_dialog is None:
            self.photo_process_dialog = LoadingDialog(
                head_text="处理图片",
                body_text="处理图片中，请稍候...  ",
                size_hint_x=0.9,
                auto_dismiss=False,
            )
        self.photo_process_dialog.open()
        self.photo_process_dialog.ids.progress.start()
