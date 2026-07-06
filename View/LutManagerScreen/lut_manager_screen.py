import os
import asyncio
from datetime import datetime
from kivymd.app import MDApp
from kivymd.uix.screen import MDScreen
from kivy.core.window import Window
from kivy.lang import Builder
from kivy.clock import Clock, mainthread
from kivy.properties import StringProperty, NumericProperty
from kivy.uix.widget import Widget
from kivy.uix.behaviors import ButtonBehavior
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.behaviors import RectangularRippleBehavior
from kivymd.uix.behaviors import TouchBehavior
from kivymd.uix.button import MDButton, MDButtonText
from kivymd.uix.dialog import (
    MDDialog,
    MDDialogIcon,
    MDDialogHeadlineText,
    MDDialogSupportingText,
    MDDialogButtonContainer,
    MDDialogContentContainer,
)
from kivymd.uix.list import (
    MDList,
    MDListItem,
    MDListItemHeadlineText,
    MDListItemTrailingIcon,
)
from kivymd.uix.textfield import MDTextField, MDTextFieldHintText
from kivymd.uix.divider import MDDivider
from kivymd.uix.scrollview import MDScrollView
from kivymd.uix.behaviors import CircularRippleBehavior
from Logic.clutprocess.lut_create import look_up_table
import asynckivy
import Logic.filmkey as Filmkey
from Logic.ioprocess.lut_json_process import (
    lut_json_del,
    lut_json_read_custom,
    get_lut_list,
)
from Logic.ioprocess.data_json_process import write_data
from Logic.webprocess.webdav import (
    client_connect,
    check_login,
    upload_file,
    create_folder,
    delete_folder,
    download_file,
    load_webdav_config,
    write_webdav_config,
    show_folder,
)
from Logic.ioprocess.parameter_match import match_lut_path
from Logic.theme_color import get_theme_color
from View.CustomComponents.custom_components import LoadingDialog
from androidstorage4kivy import SharedStorage, Chooser


class DownItem(ButtonBehavior, MDListItemHeadlineText):
    def on_release(self):
        app = MDApp.get_running_app()
        screen_manager = app.root
        current_screen = screen_manager.current_screen
        if isinstance(current_screen, LutManagerScreenView):
            current_screen.show_webdav_download_check_dialog(self.text)


class DeleteButton(CircularRippleBehavior, ButtonBehavior, MDListItemTrailingIcon):
    folde_text = StringProperty()

    def on_release(self):
        app = MDApp.get_running_app()
        screen_manager = app.root
        current_screen = screen_manager.current_screen
        if isinstance(current_screen, LutManagerScreenView):
            current_screen.show_webdav_delete_check_dialog(self.folde_text)


# LUT管理界面


class LutItem(RectangularRippleBehavior, TouchBehavior, MDBoxLayout):
    name = StringProperty()
    description = StringProperty()
    roll_path = StringProperty()
    index = NumericProperty()

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def on_long_touch(self, *args):
        app = MDApp.get_running_app()
        screen_manager = app.root
        current_screen = screen_manager.current_screen
        if isinstance(current_screen, LutManagerScreenView):
            current_screen.show_lut_delete_check_dialog(self)


class LutManagerScreenView(MDScreen):
    roll_list_load = False  # 列表是否加载
    import_lock = False

    lut_delete_check_dialog = None  # 删除提示对话框
    webdav_config_dialog = None  # webdav列表对话框
    webdav_login_dialog = None  # 登录webdav对话框
    webdav_download_check_dialog = None  # webdav下载确认对话框
    webdav_delete_check_dialog = None  # webdav删除确认对话框
    webdav_loading_dialog = None  # webdav加载对话框
    erorr_alert_dialog = None  # 所有报错或无确认操作相关对话框
    tip_dialog = None  # 提示对话框

    sync_list = None  # webdav同步列表

    def __init__(self, **kwargs):
        Builder.load_file("View/LutManagerScreen/lut_manager_screen.kv")
        super().__init__(**kwargs)
        self.chooser = Chooser(self.chooser_callback)
        self.sharedstorage = SharedStorage()

    def on_enter(self):
        Window.bind(on_key_down=self.on_key_down)
        if Filmkey.lut_build_pass_for_lutmanager == 1:
            self.roll_list_load = False
            Filmkey.lut_build_pass_for_lutmanager = 0
        if not self.roll_list_load:
            Clock.schedule_once(self.load_lut_list_async, 0)

    def load_lut_list_async(self, *args):
        recycle_data = []
        index = 0
        lut_list = get_lut_list()

        for item in lut_list:
            name = item.get("name")
            description = item.get("description")
            roll_path = match_lut_path(name, "roll")
            recycle_data.append(
                {
                    "name": name,
                    "description": description,
                    "roll_path": roll_path,
                    "index": index,
                }
            )
            index += 1
        self.ids.rv_lutmager_roll_list.data = recycle_data

    def on_close(self):
        # 关闭界面
        self.manager.switch_screen("Gallery")

    # 返回键事件处理
    def on_key_down(self, window, keycode, *args):
        if keycode == 27:  # 返回键的键值为27
            if self.erorr_alert_dialog is not None and self.erorr_alert_dialog._is_open:
                self.erorr_alert_dialog.dismiss()
            elif (
                self.lut_delete_check_dialog is not None
                and self.lut_delete_check_dialog._is_open
            ):
                self.lut_delete_check_dialog.dismiss()
            elif (
                self.webdav_config_dialog is not None
                and self.webdav_config_dialog._is_open
            ):
                self.webdav_config_dialog.dismiss()
            elif (
                self.webdav_login_dialog is not None
                and self.webdav_login_dialog._is_open
            ):
                self.webdav_login_dialog.dismiss()
            elif (
                self.webdav_download_check_dialog is not None
                and self.webdav_download_check_dialog._is_open
            ):
                self.webdav_download_check_dialog.dismiss()
            elif (
                self.webdav_delete_check_dialog is not None
                and self.webdav_delete_check_dialog._is_open
            ):
                self.webdav_delete_check_dialog.dismiss()
            elif self.tip_dialog is not None and self.tip_dialog._is_open:
                self.tip_dialog.dismiss()
            elif (
                self.webdav_loading_dialog is not None
                and self.webdav_loading_dialog._is_open
            ):
                pass

            else:
                self.on_close()
            return True
        return False

    # 离开界面时
    def on_pre_leave(self):
        Window.unbind(on_key_down=self.on_key_down)

    def remove_item(self, instance):
        name = instance.name
        if name == Filmkey.set_lut:
            self.show_erorr_alert_dialog(
                "delete-alert", "无法删除！", "当前胶卷正在使用中，无法删除！"
            )
            return
        if name == "Standard":
            self.show_erorr_alert_dialog(
                "delete-alert", "无法删除！", "当前胶卷为默认胶卷，无法删除！"
            )
            return
        print(f"删除胶卷: {name}")
        lut_json_del(name)
        Clock.schedule_once(self.load_lut_list_async, 0)
        Filmkey.lut_build_pass_for_camera = 1
        Filmkey.lut_build_pass_for_gallery = 1

    def show_lut_delete_check_dialog(self, instance):
        self.lut_delete_check_dialog = MDDialog(
            # ----------------------------Icon-----------------------------
            MDDialogIcon(
                icon="delete-outline",
            ),
            # -----------------------Headline text-------------------------
            MDDialogHeadlineText(
                text="是否删除胶卷？",
            ),
            # -----------------------Supporting text-----------------------
            MDDialogSupportingText(text="删除后将无法继续使用该胶卷"),
            # -----------------------Custom content------------------------
            MDDialogContentContainer(),
            # ---------------------Button container------------------------
            MDDialogButtonContainer(
                Widget(),
                MDButton(
                    MDButtonText(text="取消"),
                    style="text",
                    on_release=lambda x: self.lut_delete_check_dialog.dismiss(),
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
                        self.remove_item(instance),
                        self.lut_delete_check_dialog.dismiss(),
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
        self.lut_delete_check_dialog.open()

    """
    以下为所有导入lut操作
    """

    def select_file(self):
        if Filmkey.first_open_key["live_settings"] == "0":
            self.show_tip_dialog()
            Filmkey.first_open_key["live_settings"] = "1"
            write_data("first_open_key", Filmkey.first_open_key, "user_data")
            return
        lut_list_custom = lut_json_read_custom()
        if len(lut_list_custom) > 5 and not Filmkey.is_pro():
            self.show_erorr_alert_dialog(
                "professional-hexagon",
                "达到最大限制！",
                "未订阅PRO+，无法导入更多胶卷！",
            )
            return
        if len(lut_list_custom) > 999:
            self.show_erorr_alert_dialog(
                "professional-hexagon",
                "达到最大限制！",
                "已达到当前版本导入最大值，无法导入更多胶卷！",
            )
            return
        if self.import_lock:
            return
        self.import_lock = True
        self.chooser.choose_content("*/*")
        self.import_lock = False

    def chooser_callback(self, shared_file_list):
        file_path = shared_file_list[0]
        private_files = self.sharedstorage.copy_from_shared(file_path)
        self.on_result(private_files)
        """
        ss = SharedStorage()
        for shared_file in shared_file_list:
            private_files =ss.copy_from_shared(shared_file)

        self.on_result(private_files)
        """

    @mainthread
    def on_result(self, result):
        dir_name, file_name = os.path.split(result)
        name, extension = os.path.splitext(file_name)
        if extension != ".cube":
            self.show_erorr_alert_dialog(
                "invoice-import", "无法导入！", "当前仅支持'*.cube'文件导入！ "
            )
            return
        else:
            complete = look_up_table(result, name, True)
            if not complete:
                self.show_erorr_alert_dialog(
                    "invoice-import", "无法导入！", "当前LUT文件无法解析！"
                )
                return
            Filmkey.lut_create_name = name
            Filmkey.lut_create_path = result
        Clock.schedule_once(self.go_lut_create, 0.5)

    def go_lut_create(self, *args):
        self.manager.switch_screen("LutCreate")

    """
    以下为所有WebDAV操作
    """

    def check_login_state(self):
        asynckivy.start(self.check_login_state_async())

    async def check_login_state_async(self):
        if not Filmkey.is_pro():
            self.show_erorr_alert_dialog(
                "professional-hexagon",
                "WebDAV使用受限",
                "未订阅PRO+，无法进行WebDAV同步！",
            )
            return

        self.show_webdav_loading_dialog()
        await asynckivy.sleep(0.5)

        addr, username, password, login_status = load_webdav_config()
        self.client = client_connect(addr, username, password)

        check = await check_login(self.client)
        self.webdav_loading_dialog.dismiss()
        await asynckivy.sleep(0.5)

        if check and login_status:
            await create_folder(self.client, "/", "filmlens")
            self.show_webdav_config_dialog(self.client)
        else:
            self.show_webdav_login_dialog(addr, username, password)

        self.webdav_loading_dialog.dismiss()

    async def webdav_login(self, addr, username, password):
        if len(username) == 0 or len(password) == 0 or len(addr) == 0:
            self.show_erorr_alert_dialog("alert-circle", "登录失败！", "存在参数为空！")
            return
        self.show_webdav_loading_dialog()
        await asynckivy.sleep(0.5)

        self.client = client_connect(addr, username, password)
        check = await check_login(self.client)
        if check:
            await create_folder(self.client, "/", "filmlens")
            write_webdav_config(addr, username, password, True)

            self.webdav_login_dialog.dismiss()
            self.webdav_loading_dialog.dismiss()
            await asynckivy.sleep(0.5)
            self.show_webdav_config_dialog(self.client)
        else:
            self.show_erorr_alert_dialog(
                "alert-circle", "登录失败！", "请检查WebDAV地址、账号和密码是否正确！"
            )
            self.webdav_loading_dialog.dismiss()

    async def webdav_logout(self):
        self.show_webdav_loading_dialog()
        await asynckivy.sleep(0.5)

        addr, username, password, login_status = load_webdav_config()
        write_webdav_config(addr, username, password, False)

        self.webdav_loading_dialog.dismiss()

    async def webdav_sync(self, client):
        await asynckivy.sleep(0.5)
        self.show_webdav_loading_dialog()
        await asynckivy.sleep(0.5)

        if self.sync_list is None:
            self.sync_list = MDList(
                theme_bg_color="Custom", md_bg_color=get_theme_color("second_color")
            )
        self.sync_list.clear_widgets()
        folder_list = await show_folder(client, "filmlens")
        for folder in folder_list:
            sync_item = MDListItem(
                DownItem(text=folder),
                DeleteButton(
                    icon="trash-can-outline",
                    theme_icon_color="Custom",
                    icon_color=get_theme_color("warning_color"),
                    folde_text=folder,
                ),
                theme_bg_color="Custom",
                md_bg_color=get_theme_color("second_color"),
            )
            self.sync_list.add_widget(sync_item)

        if self.webdav_container.children == []:
            self.webdav_container.add_widget(self.sync_list)

        await asynckivy.sleep(0.5)
        self.webdav_loading_dialog.dismiss()

    async def webdav_create(self, client):
        self.show_webdav_loading_dialog()
        await asynckivy.sleep(0.5)

        # 获取当前日期时间
        current_datetime = datetime.now()
        # 格式化输出，只保留到秒
        formatted_datetime = current_datetime.strftime("%Y-%m-%d-%H-%M%S")
        await create_folder(client, "filmlens", formatted_datetime)
        await upload_file(client, "filmlens", formatted_datetime)

        self.webdav_loading_dialog.dismiss()
        await asynckivy.sleep(0.5)

        asynckivy.start(self.webdav_sync(client))

    async def webdav_download(self, folder_name):
        self.show_webdav_loading_dialog()
        await asynckivy.sleep(0.5)

        await download_file(self.client, "filmlens", folder_name)

        Filmkey.lut_build_pass_for_lutmanager == 1

        self.load_lut_list_async()

        self.webdav_config_dialog.dismiss()
        Filmkey.lut_build_pass_for_camera = 1
        Filmkey.lut_build_pass_for_gallery = 1

        await asynckivy.sleep(0.5)
        self.webdav_loading_dialog.dismiss()
        await asynckivy.sleep(0.2)
        self.show_erorr_alert_dialog(
            "check-circle-outline",
            "下载完成！",
            "胶卷数据已恢复到本地，请重启App后使用。",
        )

    async def webdav_delete(self, folder_name):
        self.show_webdav_loading_dialog()
        await asynckivy.sleep(0.5)

        await delete_folder(self.client, "filmlens", folder_name)

        self.webdav_loading_dialog.dismiss()
        await asynckivy.sleep(0.5)

        asynckivy.start(self.webdav_sync(self.client))

    """
    以下为所有操作对应WebDAV对话框
    """

    def show_webdav_config_dialog(self, client):
        asynckivy.start(self.webdav_sync(client))

        if self.webdav_config_dialog is None:
            self.webdav_container = MDScrollView(
                size_hint_y=None,
                height="200dp"
            )
            self.webdav_config_dialog = MDDialog(
                # ----------------------------Icon-----------------------------
                MDDialogIcon(
                    icon="web-sync",
                ),
                # -----------------------Headline text-------------------------
                MDDialogHeadlineText(
                    text="WebDAV",
                ),
                # -----------------------Supporting text-----------------------
                MDDialogSupportingText(text="点击对应日期即可将预设同步至本地。"),
                # -----------------------Custom content------------------------
                MDDialogContentContainer(
                    MDDivider(),
                    self.webdav_container,
                    MDDivider(),
                    orientation="vertical",
                ),
                # ---------------------Button container------------------------
                MDDialogButtonContainer(
                    Widget(),
                    MDButton(
                        MDButtonText(text="关闭"),
                        style="text",
                        on_release=lambda x: self.webdav_config_dialog.dismiss(),
                    ),
                    MDButton(
                        MDButtonText(
                            text="注销",
                            theme_text_color="Custom",
                            text_color=get_theme_color("text_color"),
                        ),
                        style="filled",
                        theme_bg_color="Custom",
                        md_bg_color=get_theme_color("warning_color"),
                        on_release=lambda x: (
                            self.webdav_config_dialog.dismiss(),
                            asynckivy.start(self.webdav_logout()),
                        ),
                    ),
                    MDButton(
                        MDButtonText(
                            text="上传",
                            theme_text_color="Custom",
                            text_color=get_theme_color("text_color"),
                        ),
                        style="filled",
                        theme_bg_color="Custom",
                        md_bg_color=get_theme_color("icon_color"),
                        on_release=lambda x: asynckivy.start(
                            self.webdav_create(client)
                        ),
                    ),
                    spacing="8dp",
                ),
                # -------------------------------------------------------------
                theme_bg_color="Custom",
                size_hint_x=1,
                md_bg_color=get_theme_color("third_color"),
                focus_behavior=True,
            )

        self.webdav_config_dialog.open()

    def show_webdav_login_dialog(self, addr, username, password):
        if self.webdav_login_dialog is None:
            self.addr_text = MDTextField(
                MDTextFieldHintText(text="地址"), text=addr, mode="filled"
            )
            self.username_text = MDTextField(
                MDTextFieldHintText(text="账号"),
                text=username,
                mode="filled",
            )
            self.password_text = MDTextField(
                MDTextFieldHintText(text="密码"), text=password, mode="filled"
            )
            self.webdav_login_dialog = MDDialog(
                # ----------------------------Icon-----------------------------
                MDDialogIcon(
                    icon="web-sync",
                ),
                # -----------------------Headline text-------------------------
                MDDialogHeadlineText(
                    text="WebDAV 登录",
                ),
                # -----------------------Supporting text-----------------------
                MDDialogSupportingText(
                    text="登录后，您可以将自定义胶卷同步到云端，支持使用坚果云。"
                ),
                # -----------------------Custom content------------------------
                MDDialogContentContainer(
                    MDDivider(),
                    self.addr_text,
                    self.username_text,
                    self.password_text,
                    MDDivider(),
                    orientation="vertical",
                    spacing="8dp",
                ),
                # ---------------------Button container------------------------
                MDDialogButtonContainer(
                    Widget(),
                    MDButton(
                        MDButtonText(text="取消"),
                        style="text",
                        on_release=lambda x: self.webdav_login_dialog.dismiss(),
                    ),
                    MDButton(
                        MDButtonText(
                            text="登录",
                            theme_text_color="Custom",
                            text_color=get_theme_color("text_color"),
                        ),
                        style="filled",
                        theme_bg_color="Custom",
                        md_bg_color=get_theme_color("icon_color"),
                        on_release=lambda x: asynckivy.start(
                            self.webdav_login(
                                self.addr_text.text,
                                self.username_text.text,
                                self.password_text.text,
                            )
                        ),
                    ),
                    spacing="8dp",
                ),
                # -------------------------------------------------------------
                pos_hint={"center_x": 0.5, "center_y": 0.7},
                theme_bg_color="Custom",
                md_bg_color=get_theme_color("third_color"),
                size_hint_x=0.9,
                auto_dismiss=False,
                focus_behavior=True,
            )
        self.webdav_login_dialog.open()

    def show_webdav_download_check_dialog(self, folder_name):
        self.webdav_download_check_dialog = MDDialog(
            # ----------------------------Icon-----------------------------
            MDDialogIcon(
                icon="web-sync",
            ),
            # -----------------------Headline text-------------------------
            MDDialogHeadlineText(
                text="是否下载？",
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
                    on_release=lambda x: self.webdav_download_check_dialog.dismiss(),
                ),
                MDButton(
                    MDButtonText(
                        text="下载",
                        theme_text_color="Custom",
                        text_color=get_theme_color("text_color"),
                    ),
                    style="filled",
                    theme_bg_color="Custom",
                    md_bg_color=get_theme_color("icon_color"),
                    on_release=lambda x: (
                        asynckivy.start(self.webdav_download(folder_name)),
                        self.webdav_download_check_dialog.dismiss(),
                    ),
                ),
                spacing="8dp",
            ),
            # -------------------------------------------------------------
            theme_bg_color="Custom",
            md_bg_color=get_theme_color("third_color"),
            size_hint_x=0.5,
            focus_behavior=True,
        )
        self.webdav_download_check_dialog.open()

    def show_webdav_delete_check_dialog(self, folder_name):
        self.webdav_delete_check_dialog = MDDialog(
            # ----------------------------Icon-----------------------------
            MDDialogIcon(
                icon="web-sync",
            ),
            # -----------------------Headline text-------------------------
            MDDialogHeadlineText(
                text="是否删除？",
            ),
            # -----------------------Supporting text-----------------------
            MDDialogSupportingText(text="将会从云端删除该备份！"),
            # -----------------------Custom content------------------------
            MDDialogContentContainer(),
            # ---------------------Button container------------------------
            MDDialogButtonContainer(
                Widget(),
                MDButton(
                    MDButtonText(text="取消"),
                    style="text",
                    on_release=lambda x: self.webdav_delete_check_dialog.dismiss(),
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
                        asynckivy.start(self.webdav_delete(folder_name)),
                        self.webdav_delete_check_dialog.dismiss(),
                    ),
                ),
                spacing="8dp",
            ),
            # -------------------------------------------------------------
            theme_bg_color="Custom",
            md_bg_color=get_theme_color("third_color"),
            size_hint_x=0.5,
            focus_behavior=True,
        )
        self.webdav_delete_check_dialog.open()

    def show_webdav_loading_dialog(self):
        if self.webdav_loading_dialog is None:
            self.webdav_loading_dialog = LoadingDialog(
                head_text="请求数据",
                body_text="正在获取WebDav数据，请稍后...",
                auto_dismiss=False,
                size_hint_x=0.5,
            )
        self.webdav_loading_dialog.open()
        self.webdav_loading_dialog.ids.progress.start()

    """
    以下为所有报错或无确认操作相关对话框
    """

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

    def show_tip_dialog(self):
        self.tip_dialog = MDDialog(
            # ----------------------------Icon-----------------------------
            MDDialogIcon(
                icon="tooltip-text-outline",
            ),
            # -----------------------Headline text-------------------------
            MDDialogHeadlineText(
                text="提示",
            ),
            # -----------------------Supporting text-----------------------
            MDDialogSupportingText(text="当前只允许导入'*.cube'文件。"),
            # -----------------------Custom content------------------------
            MDDialogContentContainer(),
            # ---------------------Button container------------------------
            MDDialogButtonContainer(
                Widget(),
                MDButton(
                    MDButtonText(text="取消"),
                    style="text",
                    on_release=lambda x: self.tip_dialog.dismiss(),
                ),
                MDButton(
                    MDButtonText(
                        text="导入",
                        theme_text_color="Custom",
                        text_color=get_theme_color("text_color"),
                    ),
                    style="filled",
                    theme_bg_color="Custom",
                    md_bg_color=get_theme_color("icon_color"),
                    on_release=lambda x: (
                        self.select_file(),
                        self.tip_dialog.dismiss(),
                    ),
                ),
                spacing="8dp",
            ),
            # -------------------------------------------------------------
            theme_bg_color="Custom",
            md_bg_color=get_theme_color("third_color"),
            size_hint_x=0.5,
            focus_behavior=True,
        )
        self.tip_dialog.open()
