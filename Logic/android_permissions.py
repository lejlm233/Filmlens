from kivymd.app import MDApp
from kivy.clock import mainthread
from kivy.clock import Clock
from kivy.uix.widget import Widget
from kivymd.uix.button import MDButton, MDButtonText
from kivymd.uix.dialog import (
    MDDialog,
    MDDialogIcon,
    MDDialogHeadlineText,
    MDDialogSupportingText,
    MDDialogButtonContainer,
    MDDialogContentContainer,
)
from android import api_version
from android.permissions import request_permissions, check_permission, Permission
from Logic.theme_color import get_theme_color
from Logic.ioprocess.data_json_process import write_data
import Logic.filmkey as Filmkey


class AndroidPermissions:
    camera_check_dialog = None

    def __init__(self, load_camera=None):
        self.load_camera = load_camera
        check = check_permission(Permission.CAMERA)
        if check:
            if self.load_camera:
                Clock.schedule_once(self.load_camera)
        Clock.schedule_once(self.show_camera_check_dialog)

    def camera_permission_dialog(self, *args):
        request_permissions([Permission.CAMERA,Permission.VIBRATE], self.on_request_complete)

    def on_request_complete(self, permissions, grants):
        if self.load_camera:
            Clock.schedule_once(self.load_camera)
        from Logic.ioprocess.load_config import load_config

        Clock.schedule_once(load_config)

    def stop_app(self, *args):
        MDApp().stop()

    @mainthread
    def show_camera_check_dialog(self, *args):
        if self.camera_check_dialog is not None:
            self.camera_check_dialog.open()
            return
        self.camera_check_dialog = MDDialog(
            # ----------------------------Icon-----------------------------
            MDDialogIcon(
                icon="",
            ),
            # -----------------------Headline text-------------------------
            MDDialogHeadlineText(
                text="点击下一步同意获取相机（摄像头权限）访问权限，以获取相机访问权限后进行拍摄照片和视频。",
            ),
            # -----------------------Supporting text-----------------------
            MDDialogSupportingText(text=""),
            # -----------------------Custom content------------------------
            MDDialogContentContainer(),
            # ---------------------Button container------------------------
            MDDialogButtonContainer(
                Widget(),
                MDButton(
                    MDButtonText(text="取消"),
                    style="text",
                    on_release=lambda x: self.camera_check_dialog.dismiss(),
                ),
                MDButton(
                    MDButtonText(
                        text="下一步",
                        theme_text_color="Custom",
                        text_color=get_theme_color("text_color"),
                        ),
                        style="filled",
                        theme_bg_color="Custom",
                        md_bg_color= get_theme_color("icon_color"),
                    on_release=lambda x: (
                        self.camera_check_dialog.dismiss(),
                        Clock.schedule_once(self.camera_permission_dialog),
                    ),
                ),
                spacing="8dp",
            ),
            # -------------------------------------------------------------
            theme_bg_color="Custom",
            md_bg_color=get_theme_color("third_color"),
            size_hint_x=0.9,
            focus_behavior=True,
            auto_dismiss=False,
        )
        self.camera_check_dialog.open()


class AndroidPermissionsGallery:
    image_check_dialog = None

    def __init__(self, load_gallery=None):
        self.load_gallery = load_gallery

        if Filmkey.first_open_key.get("gallery", "0") == "0":
            Clock.schedule_once(self.check_read_image_permission)
            Filmkey.first_open_key["gallery"] = "1"
            write_data("first_open_key", Filmkey.first_open_key, "user_data")
        else:
            if self.load_gallery:
                self.load_gallery()

    def check_read_image_permission(self, *args):
        self.permissions = []
        if api_version > 32:
            self.permissions.append(Permission.READ_MEDIA_IMAGES)
        if api_version > 29 and api_version < 33:
            self.permissions.append(Permission.READ_EXTERNAL_STORAGE)
        if api_version < 30:
            self.permissions.append(Permission.WRITE_EXTERNAL_STORAGE)

        granted = True
        for permission in self.permissions:
            granted = granted and check_permission(permission)

        if granted:
            if self.load_gallery:
                self.load_gallery()
        else:
            Clock.schedule_once(self.show_image_check_dialog)

    def check_read_image_permission_dialog(self, *args):
        request_permissions(self.permissions, self.check_read_image_request_complete)

    def check_read_image_request_complete(self, permissions, grants):
        granted = True
        for grant in grants:
            granted = granted and grant
        if granted:
            if self.load_gallery:
                self.load_gallery()

    @mainthread
    def show_image_check_dialog(self, *args):
        if self.image_check_dialog is not None:
            self.image_check_dialog.open()
            return
        self.image_check_dialog = MDDialog(
            # ----------------------------Icon-----------------------------
            MDDialogIcon(
                icon="",
            ),
            # -----------------------Headline text-------------------------
            MDDialogHeadlineText(
                text="点击下一步获取读取存储、图片、音视频访问权限，以读取和保存照片以及视频。",
            ),
            # -----------------------Supporting text-----------------------
            MDDialogSupportingText(text=""),
            # -----------------------Custom content------------------------
            MDDialogContentContainer(),
            # ---------------------Button container------------------------
            MDDialogButtonContainer(
                Widget(),
                MDButton(
                    MDButtonText(text="取消"),
                    style="text",
                    on_release=lambda x: self.image_check_dialog.dismiss(),
                ),
                MDButton(
                    MDButtonText(
                        text="下一步",
                        theme_text_color="Custom",
                        text_color=get_theme_color("text_color"),
                        ),
                        style="filled",
                        theme_bg_color="Custom",
                        md_bg_color= get_theme_color("icon_color"),
                    on_release=lambda x: (
                        self.image_check_dialog.dismiss(),
                        Clock.schedule_once(self.check_read_image_permission_dialog),
                    ),
                ),
                spacing="8dp",
            ),
            # -------------------------------------------------------------
            theme_bg_color="Custom",
            md_bg_color=get_theme_color("third_color"),
            size_hint_x=0.9,
            focus_behavior=True,
            auto_dismiss=False,
        )
        self.image_check_dialog.open()
