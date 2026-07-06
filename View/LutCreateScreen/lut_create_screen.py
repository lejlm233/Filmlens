import os
from kivymd.app import MDApp
from kivy.uix.actionbar import Label
from kivy.core.text import LabelBase
from kivy.core.window import Window
from kivy.properties import StringProperty, BooleanProperty
from kivy.lang import Builder
from kivy.clock import Clock, mainthread
from kivy.uix.colorpicker import ColorWheel
from kivy.uix.image import Image
from kivymd.uix.screen import MDScreen
from kivymd.uix.card import MDCard
from Logic.photoprocess.basic_parameter_process import change_hue
from .lut_create_process import creat_raw
from Logic.ioprocess.lut_json_process import lut_json_write, get_lut_list
from Logic.clutprocess.lut_create import  look_up_table
from Logic.ioprocess.data_json_process import load_local_data, write_data
import Logic.filmkey as Filmkey
from Logic.theme_color import get_theme_color
from View.CustomComponents.custom_components import LoadingDialog
from .lut_create_process import resize_roll_image
from PIL import Image as PilImage


LabelBase.register(
    name="ZiTiQuanXinYiGuanHeiTi4.0",
    fn_regular="assets/fonts/ZiTiQuanXinYiGuanHeiTi4.0.ttf",
)

LabelBase.register(
    name="OPPOSans-B",
    fn_regular="assets/fonts/OPPOSans-B.ttf",
)


LabelBase.register(
    name="SmileySans-Oblique",
    fn_regular="assets/fonts/SmileySans-Oblique-2.ttf",
)

Builder.load_file("View/LutCreateScreen/lut_create_screen.kv")

# 导入lut后定义lut样式界面


class CreateLutRollCard(MDCard):
    name = StringProperty()
    roll_path = StringProperty()
    is_selected = BooleanProperty(False)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.ids.check_lut_lut_roll.bind(active=self.on_checkbox_active)

    def on_press(self):
        self.ids.check_lut_lut_roll.active = True
        app = MDApp.get_running_app()
        screen_manager = app.root
        current_screen = screen_manager.current_screen
        if isinstance(current_screen, LutCreateScreenView):
            current_screen.update_roll_image(self.roll_path, self.name)

    def on_checkbox_active(self, instance, value):
        self.is_selected = value
        

class CreateLutIconCard(MDCard):
    name = StringProperty()
    roll_path = StringProperty()
    is_selected = BooleanProperty(False)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.ids.check_lut_lut_icon.bind(active=self.on_checkbox_active)

    def on_press(self):
        self.ids.check_lut_lut_icon.active = True
        app = MDApp.get_running_app()
        screen_manager = app.root
        current_screen = screen_manager.current_screen
        if isinstance(current_screen, LutCreateScreenView):
            current_screen.update_icon_image(self.roll_path, self.name)

    def on_checkbox_active(self, instance, value):
        self.is_selected = value



class LutCreatePreviewCard(MDCard):
    source = StringProperty()
    
    def reload(self):
        self.ids.roll_image.reload()
        
    def save_png(self, file_path):
        self.ids.roll_image.export_to_png(file_path)



class LutCreateScreenView(MDScreen):
    pixel_raw_roll = None
    pixel_raw_icon = None
    
    roll_title = None
    icon_title = None

    roll_title_text = None
    icon_title_text = None

    erorr_alert_dialog = None  # 错误提示

    @mainthread
    def on_enter(self):
        Window.bind(on_key_down=self.on_key_down)
        self.ids.lut_name.text = Filmkey.lut_create_name
        self.ids.roll_color_slider.value = 0
        self.ids.icon_color_slider.value = 0
        self.roll_title_text = None
        self.icon_title_text = None

    def load_custom_roll_process(self, *args):
        roll_custom_list = load_local_data("custom_roll_data")
        for item in roll_custom_list:
            roll_name = item.get("name")
            roll_path = os.path.join(Filmkey.custom_roll_path, roll_name + ".png")
            self.ids.lut_create_roll_list.add_widget(
                CreateLutRollCard(roll_path=roll_path, name=roll_name)
            )
            
    def load_custom_icon_process(self, *args):
        roll_custom_list = load_local_data("custom_roll_data")
        for item in roll_custom_list:
            roll_name = item.get("name")
            roll_path = os.path.join(Filmkey.custom_icon_path, roll_name + ".png")
            self.ids.lut_create_icon_list.add_widget(
                CreateLutIconCard(roll_path=roll_path, name=roll_name)
            )

    def edit_custom_roll(self,item):
        roll_name = "C_1"
        if item =="roll":
            self.ids.roll_edit_sottom_sheet.set_state("toggle")
            parent = self.ids.lut_create_roll_list
            if parent.children == []:
                Clock.schedule_once(self.load_custom_roll_process, 0)
                roll_path = os.path.join(Filmkey.custom_roll_path, roll_name + ".png")
                self.update_roll_image(roll_path, roll_name)
        else:
            self.ids.icon_edit_sottom_sheet.set_state("toggle")
            parent = self.ids.lut_create_icon_list
            if parent.children == []:
                Clock.schedule_once(self.load_custom_icon_process, 0)
                roll_path = os.path.join(Filmkey.custom_icon_path, roll_name + ".png")
                self.update_icon_image(roll_path, roll_name)
                
        if Filmkey.first_open_key.get("lutcreate_tips", "0") == "0": 
            Filmkey.first_open_key["lutcreate_tips"] = "1"
            write_data("first_open_key", Filmkey.first_open_key, "user_data")
            self.show_carousel_tips()
        

    def update_roll_image(self, roll_path, name):
        image = Image(source=roll_path)
        image.reload()
        image_texture = image.texture
        self.ids.roll_edit_image.texture = image_texture
        
        self.pixel_raw_roll = creat_raw(image_texture)
        roll_custom_list = load_local_data("custom_roll_data")
        for item in roll_custom_list:
            if item.get("name") == name:
                font_size = item.get("font_size")
                font_name = item.get("font_name")
                font_color = item.get("color")
                rotate = item.get("rotate")

        if self.roll_title_text is not None:
            text = self.roll_title_text
        else:
            text = self.ids.lut_name.text
        self.roll_title_text = text
        self.roll_title = Label(
            text=text, font_size=font_size, font_name=font_name, color=font_color
        )

        if self.ids.roll_edit_image_scatter.children != []:
            self.ids.roll_edit_image_scatter.clear_widgets()
        self.ids.roll_edit_image_scatter.add_widget(self.roll_title)
        self.ids.roll_edit_image_scatter.do_rotation = True
        self.ids.roll_edit_image_scatter.rotation = rotate
        self.ids.roll_edit_image_scatter.do_rotation = False
        
        self.ids.roll_color_slider.value = 0
        
        
    def update_icon_image(self, roll_path, name):
        image = Image(source=roll_path)
        image.reload()
        image_texture = image.texture
        self.ids.icon_edit_image.texture = image_texture
        
        self.pixel_raw_icon = creat_raw(image_texture,3)
        roll_custom_list = load_local_data("custom_roll_data")
        for item in roll_custom_list:
            if item.get("name") == name:
                font_size = item.get("font_size")
                font_name = item.get("font_name")
                font_color = item.get("color")
                #rotate = item.get("rotate")

        if self.icon_title_text is not None:
            text = self.icon_title_text
        else:
            text = self.ids.lut_name.text
        self.icon_title_text = text
        self.icon_title = Label(
            text=text, font_size=font_size, font_name=font_name, color=font_color
        )

        if self.ids.icon_edit_image_scatter.children != []:
            self.ids.icon_edit_image_scatter.clear_widgets()
        self.ids.icon_edit_image_scatter.add_widget(self.icon_title)
        self.ids.icon_edit_image_scatter.do_rotation = False
        
        self.ids.icon_color_slider.value = 0        


    def title_color_picker(self):
        if self.ids.roll_edit_container_color_picker.children == []:
            color_picker = ColorWheel()
            self.ids.roll_edit_container_color_picker.add_widget(color_picker)
            color_picker.bind(color=self.on_select_color)
        self.ids.roll_edit_bottom_sheet_color_picker.set_state("toggle")

    def on_select_color(self, instance, value):
        if self.ids.roll_edit_sottom_sheet.state == "open":
            self.roll_title.color = value
        else:
            self.icon_title.color = value
        
    def update_roll_color(self,value):
        if self.ids.roll_edit_sottom_sheet.state !="open":return
        if self.pixel_raw_roll is None: return
        pixel_process = change_hue(self.pixel_raw_roll,value)
        pixels = PilImage.fromarray(pixel_process)
        # 获取更新后的像素数据
        pixels_bytes = pixels.tobytes()
        # 更新纹理的像素数据
        texture = self.ids.roll_edit_image.texture
        texture.blit_buffer(pixels_bytes, colorfmt="rgba", bufferfmt="ubyte")
        
    def update_icon_color(self,value):
        if self.ids.icon_edit_sottom_sheet.state !="open":return
        if self.pixel_raw_icon is None: return
        pixel_process = change_hue(self.pixel_raw_icon,value)
        pixels = PilImage.fromarray(pixel_process)
        # 获取更新后的像素数据
        pixels_bytes = pixels.tobytes()
        # 更新纹理的像素数据
        texture = self.ids.icon_edit_image.texture
        texture.blit_buffer(pixels_bytes, colorfmt="rgb", bufferfmt="ubyte")


    def uptate_roll_title(self, text):
        if self.roll_title is None:
            return
        self.roll_title.text = text
        self.roll_title_text = text
        
    def uptate_icon_title(self, text):
        if self.icon_title is None:
            return
        self.icon_title.text = text
        self.icon_title_text = text
        

    def update_preview_roll(self,item):
        if item=="roll":
            cache_directory_path = os.path.join(
            Filmkey.app_cache_directory_path,  "roll_preview.png"
            )
            self.ids.roll_edit_image.export_to_png(cache_directory_path)
            self.ids.roll_image.source = cache_directory_path
            self.ids.roll_image.reload()
            self.ids.roll_edit_sottom_sheet.set_state("toggle")
        else:
            cache_directory_path = os.path.join(
            Filmkey.app_cache_directory_path,  "icon_preview.png"
            )
            self.ids.icon_edit_image.export_to_png(cache_directory_path)
            self.ids.icon_image.source = cache_directory_path
            self.ids.icon_image.reload()
            self.ids.icon_edit_sottom_sheet.set_state("toggle")

    def on_create(self):
        lut_name = self.ids.lut_name.text
        description = self.ids.lut_description.text
        if len(lut_name) == 0:
            self.show_erorr_alert_dialog(
                "创建失败！", "LUT的名称不能为空噢！请重新设置。"
            )
            return
        if len( lut_name) > 14:
            self.show_erorr_alert_dialog(
                "创建失败！", "当前LUT的名称太长啦！请重新设置。"
            )
            return
        
        if len(description) > 35:
            self.show_erorr_alert_dialog(
                "创建失败！", "当前LUT的描述太长啦！请重新设置。"
            )
            return
        if len(description) == 0:
            self.show_erorr_alert_dialog(
                "创建失败！", "LUT的描述不能为空噢！请重新设置。"
            )
            return
        lut_list = get_lut_list()
        
        if lut_name in Filmkey.normal_lut_list:
            self.show_erorr_alert_dialog(
                "创建失败！", "当前名称和默认lUT名称冲突！请重新设置。"
            )
            return
        for item in lut_list:
            name = item.get("name")
            if lut_name == name:
                self.show_erorr_alert_dialog(
                    "创建失败！", "当前名称已存在！请重新设置。"
                )
                return
        
        
        cahce_roll_path = os.path.join(
            Filmkey.app_cache_directory_path, lut_name + "_roll.png"
        )
        cahce_icon_path= os.path.join(
            Filmkey.app_cache_directory_path, lut_name + "_icon.png"
        )
        
        roll_path = os.path.join(Filmkey.custom_lut_roll_path, lut_name + ".png")
        roll_gery_path = os.path.join(Filmkey.custom_lut_roll_grey_path, lut_name + ".png")
        icon_path = os.path.join(Filmkey.custom_lut_icon_path, lut_name + ".png")
        self.ids.roll_image.save_png(cahce_roll_path)
        self.ids.icon_image.save_png(cahce_icon_path)

        image_roll = resize_roll_image(cahce_roll_path)
        image_icon = resize_roll_image(cahce_icon_path,300)
        image_roll_gery = image_roll.convert('LA')
        image_roll.save(roll_path)
        image_roll_gery.save(roll_gery_path)
        image_icon.save(icon_path)
        
        look_up_table(Filmkey.lut_create_path, lut_name, False)
        lut_json_write(lut_name, description, lut_name, lut_name)
        
        Filmkey.lut_build_pass_for_camera = 1
        Filmkey.lut_build_pass_for_lutmanager = 1
        Filmkey.lut_build_pass_for_gallery = 1
        Filmkey.lut_build_pass_for_photo = 1
        self.on_close()


    def on_close(self):
        # 关闭界面
        self.manager.switch_screen("Gallery")

    # 返回键事件处理
    def on_key_down(self, window, keycode, *args):
        if keycode == 27:  # 返回键的键值为27
            if self.erorr_alert_dialog is not None and self.erorr_alert_dialog._is_open:
                self.erorr_alert_dialog.dismiss()
            elif self.ids.roll_edit_bottom_sheet_color_picker.state == "open":
                self.ids.roll_edit_bottom_sheet_color_picker.set_state("toggle")  
            elif self.ids.roll_edit_sottom_sheet.state == "open":
                self.ids.roll_edit_sottom_sheet.set_state("toggle")
            elif self.ids.icon_edit_sottom_sheet.state == "open":
                self.ids.icon_edit_sottom_sheet.set_state("toggle")
            else:
                self.on_close()
            return True
        return False

    # 离开界面时
    def on_pre_leave(self):
        Window.unbind(on_key_down=self.on_key_down)

    def show_erorr_alert_dialog(self, title, body):
        if self.erorr_alert_dialog is None:
            self.erorr_alert_dialog = LoadingDialog(
                head_text=title,
                body_text=body,
                size_hint_x=0.9,
                auto_dismiss=True,
            )
        else:
            self.erorr_alert_dialog.head_text = title
            self.erorr_alert_dialog.body_text = body
        self.erorr_alert_dialog.open()

        
    def show_carousel_tips(self):
        from kivymd.uix.button import MDButton, MDButtonText
        from kivy.uix.modalview import ModalView
        # 计算 3:4 比例的尺寸（以宽度为基准）
        window_width = Window.width

        # 设置 ModalView 宽度为窗口宽度的 80%
        modal_width = window_width * 0.9
        modal_height = modal_width * 4 / 3  # 根据 3:4
        self.tips_view = ModalView(
            size_hint=(None, None),
            auto_dismiss=True,
            background = "assets/Other/tips2.jpg",
        )
        self.tips_view.size = (modal_width, modal_height)

        self.tips_view.add_widget(
            MDButton(
                MDButtonText(
                    text="  了解！",
                    theme_text_color="Custom",
                    text_color=get_theme_color("text_color"),
                ),
                style="filled",
                theme_bg_color="Custom",
                md_bg_color=get_theme_color("icon_color"),
                on_press=lambda _: self.tips_view.dismiss(),
                pos_hint={"center_x": 0.5, "center_y": 0.5},
            )
        )
        self.tips_view.open()