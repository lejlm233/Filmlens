import os
import time
import Logic.config as AppConfig
from kivymd.uix.screen import MDScreen
from kivy.core.window import Window
from kivy.properties import StringProperty
from kivy.lang import Builder
from kivy.clock import Clock
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.widget import Widget
from kivymd.uix.label import MDLabel
from kivymd.uix.button import MDButton, MDButtonText
from kivymd.uix.dialog import (
    MDDialog,
    MDDialogHeadlineText,
    MDDialogSupportingText,
    MDDialogButtonContainer,
    MDDialogContentContainer,
)
from kivymd.uix.snackbar import MDSnackbar, MDSnackbarText, MDSnackbarSupportingText
from View.WebViewSimple.webview_modal import WebviewModal
import Logic.filmkey as Filmkey
import webbrowser
from kvdroid.tools import share_file
from android.storage import primary_external_storage_path
from Logic.theme_color import get_theme_color
from Logic.ioprocess.data_json_process import write_data
from Logic.webprocess.web_requests import get_version

Builder.load_file("View/AboutScreen/about_screen.kv")


class BeianLabel(ButtonBehavior, MDLabel):
    """
    专门给跳转备案网页使用
    """


# 关于界面
class AboutScreenView(MDScreen):
    version = StringProperty("1.0.0")
    webview = None
    privacy_tite_dialog = None
    cancel_dialog = None
    new_version_dialog = None

    def __init__(self, **args):
        super().__init__(**args)
        self._last_check_time = 0  # 初始化为 0 表示尚未执行过

    def on_enter(self):
        Window.bind(on_key_down=self.on_key_down)
        self.version = Filmkey.app_version

    def check_version(self):
        current_time = time.time()
        if current_time - self._last_check_time < 10:
            # 如果距离上次执行不足10秒，直接返回不执行
            return
        self._last_check_time = current_time  # 更新最后执行时间

        item = get_version(self.version)
        if item[0]:
            # 有新版本
            self.show_new_version_dialog(url=item[1], log_text=item[2])
        else:
            # 没有新版本
            self.show_copy_compelete(text="当前已是最新版本。")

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

    def log_out(self):
        # 获取日志历史记录
        path = os.path.join(primary_external_storage_path(), "download/log.txt")
        try:
            # 分享文件
            share_file(
                path,
                title="日志文件",
                chooser=True,
                app_package=None,
                call_playstore=False,
                error_msg="application unavailable",
            )
        except Exception as e:
            print(f"Error sharing file: {e}")

    def switch(self, screen):
        self.manager.switch_screen(screen)

    def show_privacy_tite_dialog(self, key):
        # 提醒用户隐私政策开关状态
        if key == "privacy":
            show_text = (
                "点击‘查看’，可以查看《隐私政策》;点击‘撤销’，则可以撤销《隐私政策》。"
            )
        else:
            show_text = (
                "点击‘查看’，可以查看《用户协议》;点击‘撤销’，则可以撤销《用户协议》。"
            )

        self.privacy_tite_dialog = MDDialog(
            # -----------------------Headline text-------------------------
            MDDialogHeadlineText(
                text="提示",
            ),
            # -----------------------Supporting text-----------------------
            MDDialogSupportingText(text=show_text),
            # -----------------------Custom content------------------------
            MDDialogContentContainer(),
            # ---------------------Button container------------------------
            MDDialogButtonContainer(
                Widget(),
                MDButton(
                    MDButtonText(text="取消"),
                    style="text",
                    on_release=lambda x: self.privacy_tite_dialog.dismiss(),
                ),
                MDButton(
                    MDButtonText(
                        text="撤销",
                        theme_text_color="Custom",
                        text_color=get_theme_color("text_color"),
                    ),
                    style="filled",
                    theme_bg_color="Custom",
                    md_bg_color=get_theme_color("warning_color"),
                    on_release=lambda x: (
                        self.privacy_tite_dialog.dismiss(),
                        Clock.schedule_once(lambda dt: self.show_cancel_dialog(key)),
                    ),
                ),
                MDButton(
                    MDButtonText(
                        text="查看",
                        theme_text_color="Custom",
                        text_color=get_theme_color("text_color"),
                    ),
                    style="filled",
                    theme_bg_color="Custom",
                    md_bg_color=get_theme_color("icon_color"),
                    on_release=lambda x: (
                        self.privacy_tite_dialog.dismiss(),
                        Clock.schedule_once(lambda dt: self.go_url(key)),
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
        self.privacy_tite_dialog.open()

    def go_url(self, key):
        if self.webview is None:
            self.webview = WebviewModal()
        if key == "privacy":
            url = AppConfig.WEB_PRIVACY_URL
        elif key == "agreements":
            url = AppConfig.WEB_AGREEMENT_URL
        elif key == "license":
            url = AppConfig.WEB_LICENSE_URL
        self.webview.url = url
        self.webview.open()

    def show_cancel_dialog(self, key):
        if Filmkey.is_pro():
            text = "当前为PRO+，撤销将会失去PRO+权限！如需撤销请发送邮件至" + AppConfig.CONTACT_EMAIL + "申请。"
        else:
            if key == "privacy":
                if Filmkey.set_privacy == "1":
                    text = "已撤销《隐私政策》，但您可以继续使用App，但无法继续获取PRO+信息。"
                    self.update_privacy("set_privacy")
                else:
                    text = "未同意《隐私政策》，无需撤销。"
            else:
                if Filmkey.set_agreements == "1":
                    text = "已撤销《用户协议》，但您可以继续使用App。但无法继续获取PRO+信息。"
                    self.update_privacy("set_agreements")
                else:
                    text = "未同意《用户协议》，无需撤销。"

        self.cancel_dialog = MDDialog(
            # -----------------------Headline text-------------------------
            MDDialogHeadlineText(
                text="提示",
            ),
            # -----------------------Supporting text-----------------------
            MDDialogSupportingText(text=text),
            # -----------------------Custom content------------------------
            MDDialogContentContainer(),
            # ---------------------Button container------------------------
            MDDialogButtonContainer(
                Widget(),
                MDButton(
                    MDButtonText(
                        text="确定",
                        theme_text_color="Custom",
                        text_color=get_theme_color("text_color"),
                    ),
                    style="filled",
                    theme_bg_color="Custom",
                    md_bg_color=get_theme_color("icon_color"),
                    on_release=lambda x: (self.cancel_dialog.dismiss()),
                ),
                spacing="8dp",
            ),
            # -------------------------------------------------------------
            theme_bg_color="Custom",
            md_bg_color=get_theme_color("third_color"),
            size_hint_x=0.9,
            focus_behavior=True,
        )
        self.cancel_dialog.open()

    def update_privacy(self, value):
        # 更新用户协议和隐私政策
        # value = "set_privacy" "set_agreements"
        write_data(value, "0", "user_data")  # 写入修改到配置文件
        if value == "set_privacy":
            Filmkey.set_privacy = "0"
        else:
            Filmkey.set_agreements = "0"

    def go_beian(self, url):
        webbrowser.open(url)

    def show_new_version_dialog(self, url, log_text):
        # 显示新版本对话框
        self.new_version_dialog = MDDialog(
            # -----------------------Headline text-------------------------
            MDDialogHeadlineText(
                text="新版本！",
            ),
            # -----------------------Supporting text-----------------------
            MDDialogSupportingText(text=log_text,halign='left'),
            # -----------------------Custom content------------------------
            MDDialogContentContainer(),
            # ---------------------Button container------------------------
            MDDialogButtonContainer(
                Widget(),
                MDButton(
                    MDButtonText(text="取消"),
                    style="text",
                    on_release=lambda x: (self.new_version_dialog.dismiss()),
                ),
                MDButton(
                    MDButtonText(
                        text="更新",
                        theme_text_color="Custom",
                        text_color=get_theme_color("text_color"),
                    ),
                    style="filled",
                    theme_bg_color="Custom",
                    md_bg_color=get_theme_color("icon_color"),
                    on_release=lambda x: (
                        self.new_version_dialog.dismiss(),
                        webbrowser.open(url),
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
        self.new_version_dialog.open()

    # 返回键事件处理
    def on_key_down(self, window, keycode, *args):
        if keycode == 27:  # 返回键的键值为27
            if self.webview is not None and self.webview._is_open:
                self.webview.dismiss()
            elif (
                self.privacy_tite_dialog is not None
                and self.privacy_tite_dialog._is_open
            ):
                self.privacy_tite_dialog.dismiss()
            elif self.cancel_dialog is not None and self.cancel_dialog._is_open:
                self.cancel_dialog.dismiss()
            elif (
                self.new_version_dialog is not None and self.new_version_dialog._is_open
            ):
                self.new_version_dialog.dismiss()
            else:
                self.switch("Settings")
            return True
        return False

    # 离开界面时
    def on_pre_leave(self):
        Window.unbind(on_key_down=self.on_key_down)
