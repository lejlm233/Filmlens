import os
from kivymd.app import MDApp
from kivy.core.window import Window
from kivy.lang import Builder
from kivymd.uix.screen import MDScreen
from kivy.clock import Clock
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.properties import StringProperty, BooleanProperty
from kivymd.uix.card import MDCard
import Logic.filmkey as Filmkey
from View.CustomComponents.custom_components import LoadingDialog
from Logic.ioprocess.hardware_process import feedback,media_scan
from Logic.ioprocess.data_json_process import load_local_data
from Logic.ioprocess.load_assets import load_logo_list
import asynckivy
from Logic.ioprocess.hardware_process import share_image
from Logic.ioprocess.log_out import bug_log_out

class LogoCard(MDCard):
    logo_path = StringProperty()

    def on_press(self):
        feedback(0.02)
        self.active = True
        app = MDApp.get_running_app()
        screen_manager = app.root
        current_screen = screen_manager.current_screen
        if isinstance(current_screen, FrameCreateScreenView):
            current_screen.update_logo(self.logo_path)


class FrameStyleCard(MDCard):
    show_name = StringProperty()
    frame_style_path = StringProperty()
    is_selected = BooleanProperty(False)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.ids.check_frame_style.bind(active=self.on_checkbox_active)
        if self.is_selected:
            self.ids.check_frame_style.active = True

    def on_press(self):
        if self.is_selected:
            return
        self.is_selected = True
        app = MDApp.get_running_app()
        screen_manager = app.root
        current_screen = screen_manager.current_screen
        feedback(0.03)
        self.ids.check_frame_style.active = True
        if isinstance(current_screen, FrameCreateScreenView):
            current_screen.update_frame_style(self.show_name)

    def on_checkbox_active(self, instance, value):
        self.is_selected = value


class FrameCreateScreenView(MDScreen):
    load_logo_list_key = False

    style_list = []

    photo_process_dialog = None  # 图片处理对话框

    bg_widget = None
    logo_widget = None
    label_1 = None
    label_2 = None

    active_style = None
    active_logo = None

    text_1 = None
    text_2 = None
    text_3 = None
    chang_text_1 = "Short on "
    chang_text_2 = "Filmlens"
    chang_text_3 = "f1.8 ISO100 1/100s"

    def __init__(self, **kwargs):
        Builder.load_file("View/FrameCreateScreen/frame_create_screen.kv")
        super().__init__(**kwargs)

    def on_enter(self):
        Window.bind(on_key_down=self.on_key_down)
        self.ids.frame_box.clear_widgets()
        if self.style_list == []:
            self.style_list = load_local_data("frame_data")
        Clock.schedule_once(self.load_preview_photo, 0.2)

    def on_tab_switch(self, *args):
        tab_item = args[1].text
        if tab_item == "样式":
            self.ids.frame_edit_bottom_sheet_style.set_state("toggle")
        elif tab_item == "图标":
            self.ids.frame_edit_bottom_sheet_logo.set_state("toggle")
        elif tab_item == "参数":
            if self.active_style in ["S_1"]:
                return
            self.ids.frame_edit_bottom_sheet_config.set_state("toggle")

    def open_style_sheet(self, *args):
        self.ids.frame_edit_bottom_sheet_style.set_state("open")

    # 加载预览图片到组件
    def load_preview_photo(self, *args):
        self.import_photo_path = Filmkey.edit_frame_photo_path
        dir_name, file_name = os.path.split(self.import_photo_path)
        self.photo_name, extension = os.path.splitext(file_name)
        if self.active_style is None:
            self.active_style = "S_1"
        self.load_frame_photo(self.active_style)

    def load_frame_photo(self, item_name):

        for item in self.style_list:
            name = item.get("name")
            if name == item_name:
                break

        image = Image(
            source=self.import_photo_path,
        )
        image_size = image.texture.size
        if image_size[0] > image_size[1]:
            add_width = image_size[1] * item.get("frame")[0]
        else:
            add_width = image_size[0] * item.get("frame")[0]
        add_height = add_width * item.get("frame")[1]

        if item_name in ["S_1", "S_2"]:
            bg_size = (image_size[0] + add_width, image_size[1] + add_height)
        elif item_name in ["S_3"]:
            bg_size = (image_size[0] + add_width * item.get("frame")[1], image_size[1])

        scale_factor = Window.width * 0.9 / bg_size[0]

        self.bg_widget = self.ids.frame_box
        self.bg_widget.size = bg_size
        self.bg_widget.md_bg_color = item.get("frame_color")
        self.bg_widget.add_widget(image)
        if item_name in ["S_1", "S_2"]:
            image.pos = (0, add_width + add_width // 2)
        elif item_name in ["S_3"]:
            image.pos = (add_width * 2, 0)

        # 创建 logo_widget 并设置其大小
        if self.active_logo is None:
            logo_path = "assets/logo/filmlens.png"
        else:
            logo_path = self.active_logo
        self.logo_widget = Image(source=logo_path, size_hint=(None, None))
        value = self.ids.logo_scale.value
        self.change_logo_scale(value)

        # 添加 logo_widget 到 bg_widget
        self.bg_widget.add_widget(self.logo_widget)

        if item_name == "S_1":
            self.logo_widget.pos_hint = {"center_x": 0.5, "center_y": 0.12}
        elif item_name == "S_2":
            self.logo_widget.pos_hint = {"center_x": 0.5, "center_y": 0.16}
            self.label_1 = Label(text="", markup=True, halign="center")
            self.bg_widget.add_widget(self.label_1)
            self.label_1.pos_hint = {"center_x": 0.5, "center_y": 0.1}
            self.label_2 = Label(text="", markup=True, halign="center")
            self.bg_widget.add_widget(self.label_2)
            self.label_2.pos_hint = {"center_x": 0.5, "center_y": 0.05}
        elif item_name == "S_3":
            self.logo_widget.pos_hint = {"center_x": 0.14, "center_y": 0.5}
            self.label_1 = Label(text="", markup=True, halign="center")
            self.bg_widget.add_widget(self.label_1)
            self.label_1.pos_hint = {"center_x": 0.14, "center_y": 0.2}
            self.label_2 = Label(text="", markup=True, halign="center")
            self.bg_widget.add_widget(self.label_2)
            self.label_2.pos_hint = {"center_x": 0.14, "center_y": 0.1}

        bg_x = (Window.width - bg_size[0] * scale_factor) // 2
        bg_y = (
            Window.height
            + self.ids.frame_edit_bottom_sheet_style.height //2
            - bg_size[1] * scale_factor
        ) // 2
        self.ids.frame_scatter.scale = scale_factor
        self.ids.frame_scatter.pos = (bg_x, bg_y)
        self.md_bg_color = item.get("bg_color")
        if item_name in ["S_2", "S_3"]:
            self.text_1 = item.get("text_1")
            self.text_2 = item.get("text_2")
            self.text_3 = item.get("text_3")
            self.label_1.text = self.text_1.replace(
                "STR1", self.chang_text_1
            ) + self.text_2.replace("STR2", self.chang_text_2)
            self.label_2.text = self.text_3.replace("STR3", self.chang_text_3)

            self.ids.title_1.text = self.chang_text_1
            self.ids.title_2.text = self.chang_text_2
            self.ids.title_3.text = self.chang_text_3

    def load_frame_style(self):
        if not self.ids.frame_edit_style_list.children:
            for item in self.style_list:
                name = item.get("name")
                if name == "S_1":
                    is_selected = True
                else:
                    is_selected = False
                frame_style_path = os.path.join(Filmkey.frame_style_path, f"{name}.png")
                self.ids.frame_edit_style_list.add_widget(
                    FrameStyleCard(
                        show_name=name,
                        frame_style_path=frame_style_path,
                        is_selected=is_selected,
                    )
                )

    def on_load_logo_list(self):
        if self.load_logo_list_key:
            return
        recycle_data = []
        logo_list = load_logo_list()
        for item in logo_list:
            recycle_data.append({"logo_path": item})
        self.ids.recycle_scroll_logo.data = recycle_data

    def update_frame_style(self, itme):
        self.ids.frame_box.clear_widgets()
        self.label_1 = None
        self.label_2 = None
        self.active_style = itme
        self.load_frame_photo(itme)

    def update_logo(self, logo_path):
        self.logo_widget.source = logo_path
        self.active_logo = logo_path

        value = self.ids.logo_scale.value
        self.change_logo_scale(value)

    def change_logo_scale(self, scale):
        scale = scale / 10
        if self.logo_widget is None:
            return
        # 获取 logo_widget 的原始尺寸
        if not self.logo_widget.texture.size:
            return

        # 计算 size_hint 的增量
        size_hint_increment = scale * 0.1
        original_size = self.logo_widget.texture.size
        original_width, original_height = original_size

        # 计算新的高度
        new_height = original_height * (1 + size_hint_increment)

        # 计算新的宽度，保持原始的宽高比
        new_width = (original_width / original_height) * new_height

        # 设置 logo_widget 的新尺寸
        self.logo_widget.size = (new_width, new_height)

    def uptate_title(self, text, title):
        if self.label_1 is None:
            return
        if len(text) == 0:
            text = ""
        if title == "title_1":
            self.label_1.text = self.text_1.replace("STR1", text) + self.text_2.replace(
                "STR2", self.chang_text_2
            )
            self.chang_text_1 = text
        elif title == "title_2":
            self.label_1.text = self.text_1.replace(
                "STR1", self.chang_text_1
            ) + self.text_2.replace("STR2", text)
            self.chang_text_2 = text
        elif title == "title_3":
            self.label_2.text = self.text_3.replace("STR3", text)
            self.chang_text_3 = text

    def on_photo_out(self):
        # 导出部件为PNG图像
        asynckivy.start(self.on_photo_out_async())

    async def on_photo_out_async(self):
        self.show_photo_process_alert_dialog()
        await asynckivy.sleep(1)
        png_path = os.path.join(Filmkey.photo_out_path, f"{self.photo_name}_frame.jpg")
        img = self.bg_widget.export_as_image()
        img.save(png_path)
        self.photo_process_dialog.dismiss()
        self.share_image(png_path)
        media_scan(png_path)
        self.on_close()
  

    def share_image(self,path):
        # 分享照片
        try:
            share_image(path)
        except Exception as e:
            bug_log_out(e)


    # 返回键事件处理
    def on_key_down(self, window, keycode, *args):
        if keycode == 27:  # 返回键的键值为27
            if (
                self.photo_process_dialog is not None
                and self.photo_process_dialog._is_open
            ):
                pass
            elif self.ids.frame_edit_bottom_sheet_style.state == "open":
                self.ids.frame_edit_bottom_sheet_style.set_state("toggle")
            elif self.ids.frame_edit_bottom_sheet_logo.state == "open":
                self.ids.frame_edit_bottom_sheet_logo.set_state("toggle")
            elif self.ids.frame_edit_bottom_sheet_config.state == "open":
                self.ids.frame_edit_bottom_sheet_config.set_state("toggle")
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
