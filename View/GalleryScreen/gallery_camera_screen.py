import os
from kivymd.app import MDApp
from kivymd.uix.screen import MDScreen
from kivy.core.window import Window
from kivy.lang import Builder
from kivy.metrics import dp
from kivy.properties import StringProperty, NumericProperty
from kivy.uix.scatter import ScatterPlane
from kivy.uix.behaviors import ButtonBehavior
from kivy.animation import Animation
from kivy.clock import Clock
from kivy.uix.image import Image
from kivy.uix.widget import Widget
from kivymd.uix.behaviors import TouchBehavior
from kivymd.uix.fitimage import FitImage
from kivymd.uix.button import MDButton, MDButtonText
from kivymd.uix.behaviors import RectangularRippleBehavior
from kivymd.uix.dialog import (
    MDDialog,
    MDDialogIcon,
    MDDialogHeadlineText,
    MDDialogSupportingText,
    MDDialogButtonContainer,
    MDDialogContentContainer,
)
import asynckivy
import Logic.filmkey as Filmkey
from View.CustomComponents.custom_components import LoadingDialog
from Logic.ioprocess.photo_list_load import get_picture
from Logic.theme_color import get_theme_color
from Logic.photoprocess.photo_cache_process import create_photo_cache
from .texture_list_process import (
    open_preview_process,
    get_near_photo_for_delete,
    delete_texture,
    calculate_scale,
    rotate_texture,
)
from Logic.ioprocess.photo_alteration_detection import (
    get_photo_revision_time_process,
    save_photo_revision_time,
)
from Logic.ioprocess.hardware_process import share_image
from Logic.ioprocess.log_out import bug_log_out

Builder.load_file("View/GalleryScreen/gallery_camera_screen.kv")


class GalleryImage(RectangularRippleBehavior, TouchBehavior, ButtonBehavior, FitImage):
    # 这里是预览界面“相机分类”显示图片流的每一张照片的配置
    image_name = StringProperty()
    long_touch = False

    def on_press(self):
        gallery_screen = self.parent.parent.parent
        if gallery_screen.scroll_show_active:
            gallery_screen.on_gpreview(self.image_name)



class PreviewPhoto(ScatterPlane):
    zoom_max = NumericProperty(2)
    bounce_duration = NumericProperty(0.3)
    bounce_animation = StringProperty("out_cubic")
    zoom_min = NumericProperty(1)
    
    pos_x = NumericProperty(0)  # 用于记录图片在容器中的位置
    pos_y = NumericProperty(0)  # 用于记录图片在容器中的位置

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        #self.size = Window.width, Window.height
        self.auto_center = False
        self.auto_bring_to_front = True
        self.zoom_max_exceeded = False
        self.zoom_min_exceeded = False
        self.scale = self.zoom_min

    def on_touch_down(self, touch):
        if touch.is_double_tap:
            if round(self.scale, 2) == round(self.zoom_min, 2):
                self.reset_max_zoom()
            elif self.zoom_max >= self.scale > self.zoom_min:
                self.reset_min_zoom()
        else:
            app = MDApp.get_running_app()
            screen_manager = app.root
            gallery_current_screen = screen_manager.current_screen
            camera_screen = (
                gallery_current_screen.ids.gallery_screen_manager.current_screen
            )
            self.rect_x_min, self.rect_x_max = (0, Window.width)
            self.rect_y_min = camera_screen.ids.recycle_scroll.height
            self.rect_y_max = (
                Window.height - (gallery_current_screen.ids.top_title_gallery.height) * 2
            )

            if (
                self.rect_x_min <= touch.x <= self.rect_x_max
                and self.rect_y_min <= touch.y <= self.rect_y_max
            ):
                if round(self.scale, 2) == round(self.zoom_min, 2):
                    if camera_screen.scroll_show_active:
                        type = "max"
                    else:
                        type = "min"
                    self.scroll_active(type)

        if round(self.scale, 2) == round(self.zoom_min, 2):
            self.do_translation = False
        else:
            self.do_translation = True

        return super().on_touch_down(touch)

    def on_touch_up(self, touch):
        angle = self.reset_rotation()
        if angle != 0:
            current_screen = self.parent.parent
            current_screen.rotation_image(angle)
            return super().on_touch_up(touch)
        if self.zoom_max_exceeded:
            self.reset_max_zoom()

        if self.zoom_min_exceeded:
            Clock.schedule_once(self.reset_min_zoom, 0.2)
            # self.reset_min_zoom()

        if touch.is_double_tap is False:
            pass

        self.zoom_max_exceeded = False
        self.zoom_min_exceeded = False

        return super().on_touch_up(touch)

    def on_touch_move(self, touch):
        super().on_touch_move(touch)
        if self.scale > self.zoom_max:
            self.zoom_max_exceeded = True
        else:
            self.zoom_max_exceeded = False

        if self.scale < self.zoom_min:
            self.zoom_min_exceeded = True
        else:
            self.zoom_min_exceeded = False

    def reset_max_zoom(self):
        max_zoom_anim = Animation(
            scale=self.zoom_max,
            duration=self.bounce_duration,
            t=self.bounce_animation,
        )
        max_zoom_anim.bind(on_complete=self.on_animation_complete2)
        max_zoom_anim.start(self)

    def reset_min_zoom(self, *args):
        min_zoom_anim = Animation(
            scale=self.zoom_min,
            duration=self.bounce_duration,
            t=self.bounce_animation,
        )
        min_zoom_anim.start(self)
        self.reset_position()

    def reset_position(self):
        position_anim = Animation(
            pos=(self.pos_x, self.pos_y), duration=self.bounce_duration, t=self.bounce_animation
        )
        position_anim.bind(on_complete=self.on_animation_complete)
        position_anim.start(self)

    def on_animation_complete(self, animation, widget):
        self.scale = self.zoom_min
        self.scroll_active("min")

    def on_animation_complete2(self, animation, widget):
        self.scale = self.zoom_max
        self.scroll_active("max")

    def scroll_active(self, type):
        current_screen = self.parent.parent
        current_screen.scroll_active(type)

    def reset_rotation(self):
        if self.rotation >= 0 and self.rotation <= 45:
            self.rotation = 0
            angle = 0
        elif self.rotation > 45 and self.rotation <= 135:
            # self.rotation = 90
            angle = 90
        elif self.rotation > 135 and self.rotation <= 225:
            # self.rotation = 180
            angle = 180
        elif self.rotation > 225 and self.rotation <= 315:
            # self.rotation = 270
            angle = 270
        else:
            self.rotation = 0
            angle = 0

        return angle


class GalleryCameraScreen(MDScreen):
    last_photo_texture = None
    pic_widget = None
    thum_path = Filmkey.thum_path
    last_camera = None
    scroll_show_active = True  # 图片列表是否打开状态
    active_photo = None  # 当前打开的照片名称
    preview_process_lock = False  # 照片预览锁

    default_scale = 1  # 默认缩放

    erorr_alert_dialog = None  # 所有报错或无确认操作相关对话框
    photo_loading_dialog = None  # 照片加载中对话框
    photo_delete_dialog = None  # 照片删除对话框
    photo_share_dialog = None  # 照片分享对话框

    def on_enter(self):
        Window.bind(on_key_down=self.on_key_down)
        try:
            all_files_list = get_picture("all_files")
            # self.load_photo_list = get_picture(Filmkey.set_camera)
            self.load_photo_list = all_files_list
            changed_files = get_photo_revision_time_process(all_files_list)
            if len(changed_files) == 0:
                asynckivy.start(self.load_photo_content(self.load_photo_list))
            else:
                asynckivy.start(self.load_photo(changed_files))
        except Exception as e:
            bug_log_out(e)

    async def load_photo_content(self, photo_list):
        if len(photo_list) != 0:
            first_photo = photo_list[0]
            self.active_photo = first_photo
            self.photo_path = Filmkey.lowphoto_path + "/"

            if Filmkey.set_camera != self.last_camera:
                self.last_camera = Filmkey.set_camera
                if self.pic_widget is not None:
                    self.ids.photo_box_gallery.remove_widget(self.pic_widget)
                    self.pic_widget = None

            if self.pic_widget is None:
                self.load_photo_in_scatter(photo_list, first_photo)

        data = [
            {"image_name": img, "source": self.thum_path + "/" + img}
            for img in photo_list
        ]
        self.ids.recycle_scroll.data = data

    def on_gpreview(self, image_name):
        # 预览照片
        asynckivy.start(self.preview_process(name=image_name))

    def rotation_image(self, rotation):
        rotate_texture(self.active_photo, rotation)
        asynckivy.start(self.preview_process(name=self.active_photo))

    async def preview_process(self, name):
        # 打开图片
        if self.preview_process_lock:
            return
        self.preview_process_lock = True
        self.active_photo = name
        self.ids.photo_box_gallery.remove_widget(self.pic_widget)

        if name is None:
            return
        self.load_photo_in_scatter(self.load_photo_list, name)
        self.preview_process_lock = False

    def load_photo_in_scatter(self, photo_list, name):
        texture_dict = open_preview_process(photo_list, name)
        texture = texture_dict[name]

        photo_box_height = (
            self.ids.gallery_preview_container.height
        )  # 放置图片的容器高度
        photo_box_width = self.ids.gallery_preview_container.width  # 放置图片的容器宽度

        # 确保图片适应容器
        # 计算图片的缩放比例
        scale_1 = min(
            calculate_scale(texture.width, photo_box_width),
            calculate_scale(texture.height, photo_box_height),
        )
        if texture.width * scale_1 > photo_box_width:
            scale_1 = calculate_scale(texture.width, Window.width)

        self.default_scale = scale_1

        # 根据缩放比例计算图片的预览尺寸
        photo_preive_width = texture.width * self.default_scale
        photo_preive_height = texture.height * self.default_scale

        self.pic_widget = Image(
            texture=texture,
            size_hint=(None, None),
            size=(texture.width, texture.height),
        )

        self.ids.photo_box_gallery.add_widget(self.pic_widget)
        self.ids.photo_box_gallery.pos_x = (photo_box_width - photo_preive_width) / 2
        self.ids.photo_box_gallery.pos_y = (photo_box_height - photo_preive_height) / 2
        self.ids.photo_box_gallery.zoom_min = self.default_scale
        #self.ids.photo_box_gallery.size = [photo_preive_width,photo_preive_height,]
        self.ids.photo_box_gallery.rotation = 0
        self.roll_reset_zoom()

    def trash_can(self, image_name):
        # 删除照片
        try:
            os.remove(Filmkey.photo_path + "/" + image_name)
        except Exception as e:
            self.show_erorr_alert_dialog(
                "删除失败！",
                "无法删除该照片！",
                "未授予所有文件访问权限,存在部分照片无法删除，请前往相册自行删除。 ",
            )
            return
        try:
            os.remove(Filmkey.lowphoto_path + "/" + image_name)
            os.remove(Filmkey.thum_path + "/" + image_name)
        except Exception as e:
            bug_log_out(e)

        delete_texture(image_name)
        last_list = self.load_photo_list
        # self.load_photo_list = get_picture(Filmkey.set_camera)
        self.load_photo_list = get_picture("all_files")
        if image_name == self.active_photo:
            near_photo = get_near_photo_for_delete(last_list, image_name)
            asynckivy.start(self.preview_process(near_photo))

        data = [
            {"image_name": img, "source": self.thum_path + "/" + img}
            for img in self.load_photo_list
        ]
        if len(self.load_photo_list) == 0:
            self.active_photo = None
        self.ids.recycle_scroll.data = data
        Filmkey.capture_key = 1

    async def load_photo(self, changed_files_list):
        await asynckivy.sleep(0.5)
        self.show_photo_loading_alert_dialog()
        await asynckivy.sleep(2.5)
        # 加载照片至缓存
        # 创建一个线程去加载缓存，结束后关闭弹窗
        create_photo_cache(changed_files_list)
        complete = save_photo_revision_time()
        if complete:
            Clock.schedule_once(self.complete_spinner)
        else:
            self.show_erorr_alert_dialog(
                "invoice-import",
                "导入照片失败！",
                "未授予相关权限或照片不存在！请重启软件后重试。 ",
            )

    def complete_spinner(self, *args):
        asynckivy.start(self.load_photo_content(self.load_photo_list))
        self.photo_loading_dialog.dismiss()

    # 离开界面时执行
    def on_pre_leave(self):
        app = MDApp.get_running_app()
        screen_manager = app.root
        current_screen = screen_manager.current_screen
        gallery_navigationbar = current_screen.ids.gallery_navigationbar
        if gallery_navigationbar.opacity != 1:
            self.scroll_active("min")
            self.roll_reset_zoom()
        Window.unbind(on_key_down=self.on_key_down)

    def roll_reset_zoom(self):
        show_box = self.ids.photo_box_gallery

        min_zoom_anim = Animation(
            scale=self.default_scale,
            duration=0.3,
            t="out_cubic",
        )
        min_zoom_anim.start(show_box)
        position_anim = Animation(pos=(self.ids.photo_box_gallery.pos_x,self.ids.photo_box_gallery.pos_y), duration=0.3, t="out_cubic")
        position_anim.start(show_box)

    def scroll_active(self, active):
        # 显示和隐藏滚动图片列表
        app = MDApp.get_running_app()
        screen_manager = app.root
        current_screen = screen_manager.current_screen
        top_title_gallery = current_screen.ids.top_title_gallery
        gallery_navigationbar = current_screen.ids.gallery_navigationbar

        if active == "min":
            self.scroll_show_active = True
            anim = Animation(y=(Window.height-top_title_gallery.height), duration=0.3)
            anim.start(top_title_gallery)
            
            anim = Animation(opacity=1, duration=0.3)
            anim.start(gallery_navigationbar)

            anim = Animation(y=0, duration=0.3)
            anim.start(self.ids.recycle_scroll)
            
            icon_y = (self.ids.recycle_scroll.height + self.ids.frame_button.height//3)
            position_anim = Animation(y=icon_y,duration=0.3,t="out_cubic",)
            position_anim.start(self.ids.frame_button)
            
            position_anim = Animation(y=icon_y,duration=0.35,t="out_cubic",)
            position_anim.start(self.ids.share_button)
            
            position_anim = Animation(y=icon_y,duration=0.4,t="out_cubic",)
            position_anim.start(self.ids.delete_button)

        else:

            self.scroll_show_active = False
            anim = Animation(y=(Window.height+top_title_gallery.height), duration=0.3)
            anim.start(top_title_gallery)
            
            anim = Animation(opacity=0.2, duration=0.3)
            anim.start(gallery_navigationbar)

            anim = Animation(y=dp(-100), duration=0.3)
            anim.start(self.ids.recycle_scroll)

            position_anim = Animation(y= dp(-100), duration=0.3, t="out_cubic")
            position_anim.start(self.ids.frame_button)             
            position_anim = Animation(y=dp(-100), duration=0.3, t="out_cubic")
            position_anim.start(self.ids.share_button)
            position_anim = Animation(y=dp(-100), duration=0.3, t="out_cubic")
            position_anim.start(self.ids.delete_button)

    def share_image(self):
        # 分享照片
        if self.active_photo is None:
            return
        path = os.path.join(Filmkey.photo_path, self.active_photo)
        try:
            share_image(path)
        except Exception as e:
            bug_log_out(e)

    def open_edit_frame_sheet(self):
        if self.active_photo is None:
            return
        path = os.path.join(Filmkey.photo_path, self.active_photo)
        Filmkey.edit_frame_photo_path = path
        app = MDApp.get_running_app()
        screen_manager = app.root
        screen_manager.switch_screen("FrameCreate")

    # 返回键事件处理
    def on_key_down(self, window, keycode, *args):
        if keycode == 27:  # 返回键的键值为27
            if (
                self.photo_delete_dialog is not None
                and self.photo_delete_dialog._is_open
            ):
                self.photo_delete_dialog.dismiss()
            elif (
                self.erorr_alert_dialog is not None and self.erorr_alert_dialog._is_open
            ):
                self.erorr_alert_dialog.dismiss()
            elif (
                self.photo_loading_dialog is not None
                and self.photo_loading_dialog._is_open
            ):
                pass
            else:
                app = MDApp.get_running_app()
                screen_manager = app.root
                current_screen = screen_manager.current_screen
                current_screen.on_close()
            return True
        return False

    def show_photo_loading_alert_dialog(self):
        if self.photo_loading_dialog is None:
            self.photo_loading_dialog = LoadingDialog(
                head_text="正在导入图片",
                body_text="导入本地图片中，请稍候... ",
                size_hint_x=1,
                size_hint_y=1,
                auto_dismiss=False,
            )
        self.photo_loading_dialog.open()
        self.photo_loading_dialog.ids.progress.start()

    # 显示错误弹窗
    def show_erorr_alert_dialog(self, icon, title, body):
        if self.erorr_alert_dialog is None:
            self.erorr_alert_dialog = LoadingDialog(
                icon=icon,
                head_text=title,
                body_text=body,
                size_hint_x=0.9,
                auto_dismiss=True,
            )
        else:
            self.erorr_alert_dialog.icon = icon
            self.erorr_alert_dialog.head_text = title
            self.erorr_alert_dialog.body_text = body
        self.erorr_alert_dialog.open()

    def show_photo_delete_alert_dialog(self):
        image_name = self.active_photo
        if image_name is None:
            return
        self.photo_delete_dialog = MDDialog(
            # ----------------------------Icon-----------------------------
            MDDialogIcon(icon="delete-outline"),
            # -----------------------Headline text-------------------------
            MDDialogHeadlineText(
                text="是否删除照片？",
            ),
            # -----------------------Supporting text-----------------------
            MDDialogSupportingText(text="是删除本地相册中的照片噢！"),
            # -----------------------Custom content------------------------
            MDDialogContentContainer(),
            # ---------------------Button container------------------------
            MDDialogButtonContainer(
                Widget(),
                MDButton(
                    MDButtonText(text="取消"),
                    style="text",
                    on_release=lambda x: self.photo_delete_dialog.dismiss(),
                ),
                MDButton(
                    MDButtonText(
                        text="删除",
                        theme_text_color="Custom",
                        text_color=get_theme_color("text_color"),
                    ),
                    style="filled",
                    theme_bg_color="Custom",
                    md_bg_color=get_theme_color("warning_color"),
                    on_release=lambda x: (
                        self.photo_delete_dialog.dismiss(),
                        Clock.schedule_once(lambda dt: self.trash_can(image_name)),
                    ),
                ),
                spacing="8dp",
            ),
            # -------------------------------------------------------------
            theme_bg_color="Custom",
            md_bg_color=get_theme_color("third_color"),
            size_hint_x=0.9,
            focus_behavior=True,
        )
        self.photo_delete_dialog.open()

    def show_photo_share_alert_dialog(self):
        image_name = self.active_photo
        if image_name is None:
            return
        self.photo_share_dialog = MDDialog(
            # ----------------------------Icon-----------------------------
            MDDialogIcon(icon="share-variant-outline"),
            # -----------------------Headline text-------------------------
            MDDialogHeadlineText(
                text="是否分享？",
            ),
            # -----------------------Supporting text-----------------------
            MDDialogSupportingText(
                text="分享照片至其它APP或社交平台。",
            ),
            # -----------------------Custom content------------------------
            MDDialogContentContainer(),
            # ---------------------Button container------------------------
            MDDialogButtonContainer(
                Widget(),
                MDButton(
                    MDButtonText(text="取消"),
                    style="text",
                    on_release=lambda x: self.photo_share_dialog.dismiss(),
                ),
                MDButton(
                    MDButtonText(
                        text="分享",
                        theme_text_color="Custom",
                        text_color=get_theme_color("text_color"),
                    ),
                    style="filled",
                    theme_bg_color="Custom",
                    md_bg_color=get_theme_color("icon_color"),
                    on_release=lambda x: (
                        self.photo_share_dialog.dismiss(),
                        self.share_image(),
                    ),
                ),
                spacing="8dp",
            ),
            # -------------------------------------------------------------
            theme_bg_color="Custom",
            md_bg_color=get_theme_color("third_color"),
            size_hint_x=0.9,
            focus_behavior=True,
        )
        self.photo_share_dialog.open()
