from kivy.lang import Builder
from kivymd.app import MDApp
from kivymd.uix.screen import MDScreen
import Logic.config as AppConfig
from kivy.core.window import Window
from kivy.clock import Clock
from kivy.uix.widget import Widget
from kivy.core.clipboard import Clipboard
# import webbrowser
import asynckivy
from kivy.properties import StringProperty,BooleanProperty
from kivymd.uix.card import MDCard
from kivymd.uix.button import MDButton, MDButtonText
from kivymd.uix.selectioncontrol import MDCheckbox
from kivymd.uix.menu import MDDropdownMenu
from kivymd.uix.dialog import (
    MDDialog,
    MDDialogHeadlineText,
    MDDialogSupportingText,
    MDDialogButtonContainer,
    MDDialogContentContainer,
)
from kivymd.uix.textfield import MDTextField, MDTextFieldHintText
from kivymd.uix.snackbar import MDSnackbar, MDSnackbarText, MDSnackbarSupportingText
import Logic.filmkey as Filmkey  # 临时存放
from Logic.webprocess.web_requests import (
    get_pro_requests,
    up_pro_uuid,
    timestamp_to_date,
    calculate_days_difference,
    up_local_pro,
    get_timestamp,
    get_pro_plan,
    signup,
    login,
    auto_login,
    delete_account,
    load_saved_credentials,
    get_version
)
from Logic.webprocess.encryption_utils import clear_saved_credentials
from Logic.ioprocess.data_json_process import write_data
from Logic.ioprocess.hardware_process import open_app
from View.CustomComponents.custom_components import LoadingDialog, LabelButton
from View.WebViewSimple.webview_modal import WebviewModal
from Logic.theme_color import get_theme_color
import webbrowser

# PRO+界面


class CardBannerTwo(MDCard):
    """
    展示面板2
    """

    def up_pro(self):
        if Filmkey.pro_activate:
            return
        app = MDApp.get_running_app()
        screen_manager = app.root
        current_screen = screen_manager.current_screen
        asynckivy.start(current_screen.get_pro_data())
        
        
    def delete_account(self):
        app = MDApp.get_running_app()
        screen_manager = app.root
        current_screen = screen_manager.current_screen
        current_screen.show_delete_account()


class CardBannerThree(MDCard):
    """
    展示面板3
    """

    def show_check_trade_on(self):
        app = MDApp.get_running_app()
        screen_manager = app.root
        current_screen = screen_manager.current_screen
        current_screen.show_input_trade_no_dialog()
        
class CardBannerFour(MDCard):
    username = StringProperty()
    login_status = BooleanProperty(False)


    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.load_data()
    
    def load_data(self):
        if Filmkey.login_status:  # 登录状态
            self.username = Filmkey.username
            self.login_status = True
        else:
            self.username = "未登录"
            self.login_status = False
            
    def login(self):
        if Filmkey.login_status:
            return
        app = MDApp.get_running_app()
        screen_manager = app.root
        current_screen = screen_manager.current_screen
        current_screen.ids.login_bottom_sheet.set_state("toggle")
            
    def logout(self):
        if not Filmkey.login_status:
            return
        clear_saved_credentials(Filmkey.app_cache_directory_path)   
        self.username = "未登录"
        self.login_status = False
        Filmkey.login_status = False
        Filmkey.pro_activate = False
        Filmkey.username = ""
        Filmkey.login_timestamp = 0  # 清除登录时间戳
    

        


class CardPro(MDCard):
    uuid = StringProperty()
    model = StringProperty()
    one_code = StringProperty()  # 唯一识别码 
    status = StringProperty("Normal")  # 会员状态
    pro_time = StringProperty("0")  # 会员时间
    pro_date = StringProperty("0")  # 会员到期时间

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.uuid = "UUID：" + Filmkey.uuid
        self.model = "Device：" + Filmkey.model
        self.one_code = f"{Filmkey.uuid}FilM{Filmkey.model}"
        self._last_check_time = 0  # 初始化为 0 表示尚未执行过



    def go_pro(self,opacity):
        if opacity == 0:
            return
        app = MDApp.get_running_app()
        screen_manager = app.root
        current_screen = screen_manager.current_screen
        #item = get_version(Filmkey.app_version)
        #if item[0]:
            # 有新版本
            #current_screen.show_new_version_dialog(url=item[1], log_text=item[2])
            #return
        
        # 如果已激活（包括 jihuo 或 pro_activate），直接返回
        if Filmkey.is_pro():
            return
        # 注意：自动登录已在 load_config.py 和 on_enter 中处理，此处不再重复调用
        if Filmkey.login_status:
            current_screen.show_pro_program()
        else:
            current_screen.ids.login_bottom_sheet.set_state("toggle")
        
        
        
    def attempt_auto_login(self, *args):
        """
        尝试自动登录（已优化：24 小时内且已登录则不重新登录）
        """
        # 如果已经是 PRO 会员（包括 jihuo 或 pro_activate），直接返回
        if Filmkey.is_pro():
            return
            
        # 调用自动登录功能
        login_result = auto_login(Filmkey.uuid, Filmkey.app_cache_directory_path)
    
        if login_result is not None:
            if login_result.get("success"):
                # 自动登录成功，恢复所有状态
                Filmkey.username = login_result["data"]["username"]
                Filmkey.login_status = True
                Filmkey.pro_activate = login_result["data"]["activate"]
                # 如果登录成功且是离线模式，打印提示
                if login_result.get("message") == "离线登录成功":
                    print("[INFO] 离线登录模式：使用缓存的登录状态")
                elif login_result.get("message") == "离线模式（PRO 会员已过期）":
                    print("[INFO] 离线模式：PRO 会员已过期，需要联网验证")
            
    
    def on_copy(self):
        Clipboard.copy(self.one_code)
        self.show_copy_compelete(text="已复制'唯一识别码'到剪贴板。")

    def show_copy_compelete(self,text):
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



class ProScreenView(MDScreen):
    webview = None
    buy_compelet_dialog = None  # 购买完成对话框
    privacy_dialog = None  # 隐私协议对话框
    input_trade_no_dialog = None  # 输入交易号对话框
    uuid_update_error_dialog = None  # 更新uuid失败对话框
    pro_loading_dialog = None  # 加载中对话框
    uuid_update_dialog = None  # 更新uuid对话框
    repro_complete_dialog = None  # 重置完成对话框
    new_version_dialog = None # 新版本对话框
    delete_account_dialog = None # 注销账号对话框
    login_dialog = None  # 登录中对话框
    car_banner_two = None # 卡片二实例
    car_banner_four = None # 卡片四实例
    

    def __init__(self, **args):
        Builder.load_file("View/ProScreen/pro_screen.kv")
        super().__init__(**args)

    def on_enter(self):
        Window.bind(on_key_down=self.on_key_down)
        Clock.schedule_once(self.load_content, 0)
        
        # 应用启动时尝试自动登录（仅在未登录时）
        if not Filmkey.login_status:
            Clock.schedule_once(self.attempt_auto_login, 0.5)

    def load_content(self, *args):
        # 使用统一的UI更新方法
        self._update_ui_based_on_activation_status()
        if self.car_banner_four is None:
            self.car_banner_four = CardBannerFour()
            self.ids.pro_screen_content.add_widget(self.car_banner_four)           
        if self.car_banner_two is None:
            self.car_banner_two = CardBannerTwo()
            self.ids.pro_screen_content.add_widget(self.car_banner_two)
        self.ids.banner.opacity=1
        
        
    def attempt_auto_login(self, *args):
        """
        尝试自动登录
        """
        # 调用自动登录功能
        auto_login(Filmkey.uuid, Filmkey.app_cache_directory_path)
        try:
            self.car_banner_four.load_data()
        except Exception as e:
            print(e)
        
        

                



    async def update_pro_uuid(self, out_trade_no):
        # uuid改变后更新uuid
        
        #if len(out_trade_no) != 25 :
            #if 'FilM' not in out_trade_no:
                #self.show_uuid_update_error_dialog()
                #return

        self.show_uuid_update_dialog()
        await asynckivy.sleep(1)
        staus = await up_pro_uuid(Filmkey.uuid, Filmkey.model, out_trade_no)
        if staus:

            self.uuid_update_dialog.dismiss()
            self.input_trade_no_dialog.dismiss()

            self.show_repro_complete_dialog()
            await self.get_pro_data()
        else:
            self.uuid_update_dialog.dismiss()
            await asynckivy.sleep(1)

            self.show_uuid_update_error_dialog()

# ... existing code ...
    async def get_pro_data(self):
        # 获取激活状态
        self.show_pro_loading_dialog()
        await asynckivy.sleep(1)

        try:
            status, start_time, end_time = get_pro_requests(
                Filmkey.uuid, Filmkey.model
            )

            Filmkey.start_time = start_time
            Filmkey.end_time = end_time

            if status:
                Filmkey.jihuo = True
            else:
                Filmkey.jihuo = False

            up_local_pro(
                Filmkey.app_cache_directory_path, Filmkey.uuid, status, start_time, end_time
            )
        except Exception as e:
            print(f"[ERROR] 获取PRO数据失败: {e}")
            Filmkey.jihuo = False

        # 更新基于账户登录的激活状态并刷新UI
        await self.update_pro_activate()
        await asynckivy.sleep(2)
        self.pro_loading_dialog.dismiss()
# ... existing code ...
        
        
    async def update_pro_activate(self):
        # 获取激活信息，针对账号登录的
        self.attempt_auto_login()  # 修正语法错误，添加括号
        await asynckivy.sleep(2)
        
        # 使用统一的状态更新方法
        self._update_ui_based_on_activation_status()

    def _update_ui_based_on_activation_status(self):
        """根据激活状态统一更新UI"""
        if Filmkey.pro_activate:
            self.ids.banner.source = "assets/Other/banner_pro.jpg"
            self.ids.card_pro.status = "PRO+"
            self.ids.card_pro.pro_date = "永久"
        elif Filmkey.jihuo:
            self.ids.banner.source = "assets/Other/banner_pro.jpg"
            self.ids.card_pro.status = "PRO+"
            day = calculate_days_difference(Filmkey.start_time, Filmkey.end_time)
            date = timestamp_to_date(Filmkey.end_time)
            self.ids.card_pro.pro_time = str(day)
            if day > 1825:
                self.ids.card_pro.pro_date = "永久"
            else:
                self.ids.card_pro.pro_date = str(date)
        else:
            self.ids.banner.source = "assets/Other/banner_normal.jpg"
            self.ids.card_pro.status = "Normal"
        
    
    def switch(self, screen):
        self.manager.switch_screen(screen)

    def show_pro_program(self):
        self.ids.get_pro_bottom_sheet.set_state("toggle")

    def get_plan(self):
        if Filmkey.uuid == "Unkown" or Filmkey.model == "Unkown":
            return
        month_price, year_price = get_pro_plan()
        if month_price is None:
            month_text = ""
            year_text = ""
        else:
            month_text = "限时特惠   ¥" + str(month_price)
            year_text = "限时特惠   ¥" + str(year_price)
        self.ids.card_banner_month.text = month_text
        self.ids.card_banner_year.text = year_text
        
    def get_pro(self, project):
        if len(self.ids.card_banner_year.text) == 0:  # 没有计划
            return
        self.check_privacy(project)


    # 返回键事件处理
    def on_key_down(self, window, keycode, *args):
        if keycode == 27:  # 返回键的键值为27
            if (
                self.uuid_update_error_dialog is not None
                and self.uuid_update_error_dialog._is_open
            ):
                self.uuid_update_error_dialog.dismiss()
            elif (
                self.pro_loading_dialog is not None and self.pro_loading_dialog._is_open
            ):
                pass
            elif (
                self.uuid_update_dialog is not None and self.uuid_update_dialog._is_open
            ):
                pass
            elif self.webview is not None and self.webview._is_open:
                self.webview.dismiss()
            elif self.privacy_dialog is not None and self.privacy_dialog._is_open:
                self.privacy_dialog.dismiss()
            elif (
                self.buy_compelet_dialog is not None
                and self.buy_compelet_dialog._is_open
            ):
                self.buy_compelet_dialog.dismiss()
            elif (
                self.input_trade_no_dialog is not None
                and self.input_trade_no_dialog._is_open
            ):
                self.input_trade_no_dialog.dismiss()
            elif (
                self.repro_complete_dialog is not None
                and self.repro_complete_dialog._is_open
            ):
                self.repro_complete_dialog.dismiss()
            elif (
                self.new_version_dialog is not None and self.new_version_dialog._is_open
            ):
                self.new_version_dialog.dismiss()
            elif self.ids.get_pro_bottom_sheet.state == "open":
                self.ids.get_pro_bottom_sheet.set_state("toggle")
            else:
                self.switch("Settings")
            return True
        return False

    # 离开界面时
    def on_pre_leave(self):
        Window.unbind(on_key_down=self.on_key_down)

    def check_privacy(self, project):
        if (Filmkey.set_privacy != "1") or (Filmkey.set_agreements != "1"):
            self.show_privacy_dialog(project)
            return
        self.go_pro_web(project)

    def go_pro_web(self, project):
        # 同意隐私政策和用户协议并跳转支付页面
        self.show_buy_compelet_dialog()
        write_data("set_privacy", "1", "user_data")  # 写入修改到配置文件
        write_data("set_agreements", "1", "user_data")  # 写入修改到配置文件
        Filmkey.set_privacy = "1"
        Filmkey.set_agreements = "1"


        username = Filmkey.username
        if len(username) ==0:
            return
        model = Filmkey.model
        uuid = Filmkey.uuid
        timestamp = get_timestamp()
        url = AppConfig.WEB_PAY_URL + "?username="+str(username)+"&model="+str(model)+"&uuid="+str(uuid)+"&project="+str(project)+"&timestamp="+str(timestamp)
        open_app(url)

        

    def go_url(self, instance, value):
        if self.webview is None:
            self.webview = WebviewModal()
        if value == "privacy":
            url = AppConfig.WEB_PRIVACY_URL
        elif value == "agreements":
            url = AppConfig.WEB_AGREEMENT_URL
        self.webview.url = url
        self.webview.open()
        
    # 注册
    def signup(self):
        username = self.ids.signup_username.text
        password = self.ids.signup_password.text
        password_confirm = self.ids.signup_password_confirm.text
        if password != password_confirm:
            self.show_copy_compelete(text="两次输入的密码不一致！")
            return
        if len(username) ==0 or len(password) ==0:
            self.show_copy_compelete(text="用户名或密码不能为空！")
            return
        # 验证用户名格式（只允许英文、数字以及 . @ 符号）
        if not all(c.isalnum() or c in ['.', '@', '_'] for c in username):
            self.show_copy_compelete(text="用户名只能包含英文字母、数字以及 . @ _ 符号！")
            return
        # 验证密码格式（只允许英文字母和数字）
        if not all(c.isalnum() for c in password):
            self.show_copy_compelete(text="密码只能包含英文字母和数字！")
            return
        asynckivy.start(self.show_login_dialog("注册中","正在注册账号，请稍候..."))
        signupmsg = signup(username, password,uuid = Filmkey.uuid)
        if signupmsg["success"]:
            self.show_copy_compelete(text="注册成功！请前往登录。")
            self.ids.signup_bottom_sheet.set_state("toggle")
        else:
            self.show_copy_compelete(text=signupmsg["message"])
            
            
    def login(self):
        username = self.ids.login_username.text
        password = self.ids.login_password.text
        if len(username) ==0 or len(password) ==0:
            self.show_copy_compelete(text="用户名或密码不能为空！")
            return
        asynckivy.start(self.show_login_dialog("登录中","正在登录，请稍候..."))
        loginmsg = login(username, password, uuid = Filmkey.uuid)
        if loginmsg["success"]:
            self.car_banner_four.load_data()
            self.show_copy_compelete(text="登录成功！")
            self.ids.login_bottom_sheet.set_state("toggle")
            if Filmkey.pro_activate:
                self.ids.banner.source = "assets/Other/banner_pro.jpg"
                self.ids.card_pro.status = "PRO+"
                self.ids.card_pro.pro_date = "永久"
            return
        else:
            self.show_copy_compelete(text=loginmsg["message"])
            
            
            
    def open_options(self):
        menu_items = [
            {
                "leading_icon": "account-cancel-outline",
                "text": "注销账号",
                "on_release": self.show_delete_account,
            }
            
        ]
        self.menu =MDDropdownMenu(
            hor_growth="left",
            position="bottom",
            theme_bg_color="Custom",
            md_bg_color=get_theme_color("second_color"),
            focus_behavior=True,
            caller=self.ids.more_button,
            items=menu_items,
        )
        self.menu.open()        
        
    def show_delete_account(self):
        if Filmkey.login_status:
            self.show_delete_account_dialog()
        else:
            self.show_copy_compelete(text="当前未登录账号，请先登录！")

    """
    所有对话框
    """
    def show_copy_compelete(self,text):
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
        
        
    async def show_login_dialog(self,title,text):
        if self.login_dialog is None:
            self.login_dialog = LoadingDialog(
                head_text=title,
                body_text=text,
                auto_dismiss=False,
                size_hint_x=0.9,
            )
        else:
            self.login_dialog.head_text = title
            self.login_dialog.body_text = text
        self.login_dialog.open()
        self.login_dialog.ids.progress.start()
        await asynckivy.sleep(5)
        self.login_dialog.dismiss()

    def show_pro_loading_dialog(self):
        if self.pro_loading_dialog is None:
            self.pro_loading_dialog = LoadingDialog(
                head_text="正在查询'PRO+'",
                body_text="获取'PRO+'状态中... ",
                auto_dismiss=False,
                size_hint_x=0.9,
            )
        self.pro_loading_dialog.open()
        self.pro_loading_dialog.ids.progress.start()

    def show_uuid_update_dialog(self):
        if self.uuid_update_dialog is None:
            self.uuid_update_dialog = LoadingDialog(
                head_text="恢复'PRO+'",
                body_text="正在恢复'PRO+'订阅... ",
                auto_dismiss=False,
                size_hint_x=0.9,
            )
        self.uuid_update_dialog.open()
        self.uuid_update_dialog.ids.progress.start()

    def show_uuid_update_error_dialog(self):
        if self.uuid_update_error_dialog is None:
            self.uuid_update_error_dialog = LoadingDialog(
                head_text="恢复失败！",
                body_text="查询不到'PRO+'订阅信息，如存在疑问请发邮件至'" + AppConfig.CONTACT_EMAIL + "'。",
                size_hint_x=1,
                auto_dismiss=True,
            )
        self.uuid_update_error_dialog.open()

    def show_privacy_dialog(self, project):
        if self.privacy_dialog is None:
            check_box = MDCheckbox()
            privacy_label = LabelButton(
                text="[color=#808080]已阅读并同意[/color][ref=privacy][color=#0000EE]《隐私政策》[/color][/ref][color=#808080]和[ref=agreements][/color][color=#0000EE]《用户协议》[/color][/ref]",
                markup=True,
            )
            privacy_label.bind(on_ref_press=self.go_url)
            self.privacy_dialog = MDDialog(
                # -----------------------Headline text-------------------------
                MDDialogHeadlineText(
                    text="温馨提示",
                ),
                # -----------------------Supporting text-----------------------
                MDDialogSupportingText(
                    text="订阅30天/永久计划需要您阅读并同意《隐私政策》和《用户协议》。如不同意，您将无法继续订阅。点击下方链接了解相关协议内容。"
                ),
                # -----------------------Custom content------------------------
                MDDialogContentContainer(check_box, privacy_label),
                # ---------------------Button container------------------------
                MDDialogButtonContainer(
                    Widget(),
                    MDButton(
                        MDButtonText(text="不同意"),
                        style="text",
                        on_release=lambda x: self.privacy_dialog.dismiss(),
                    ),
                    MDButton(
                        MDButtonText(
                            text="同意",
                            theme_text_color="Custom",
                            text_color=get_theme_color("text_color"),
                        ),
                        style="filled",
                        theme_bg_color="Custom",
                        md_bg_color= get_theme_color("icon_color"),
                        on_release=lambda x: (
                            self.privacy_dialog.dismiss() if check_box.active else None,
                            (
                                Clock.schedule_once(lambda dt: self.go_pro_web(project))
                                if check_box.active
                                else None
                            ),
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
        self.privacy_dialog.open()

    def show_buy_compelet_dialog(self):
        if self.buy_compelet_dialog is None:
            self.buy_compelet_dialog = MDDialog(
                # -----------------------Headline text-------------------------
                MDDialogHeadlineText(
                    text="已完成支付？",
                ),
                # -----------------------Supporting text-----------------------
                MDDialogSupportingText(
                    text="点击更新按钮以更新状态，当前仅开放'支付宝APP'支付通道。"
                ),
                # -----------------------Custom content------------------------
                MDDialogContentContainer(),
                # ---------------------Button container------------------------
                MDDialogButtonContainer(
                    Widget(),
                    MDButton(
                        MDButtonText(text="取消"),
                        style="text",
                        on_release=lambda x: (
                            self.buy_compelet_dialog.dismiss(),
                            self.ids.get_pro_bottom_sheet.set_state("close"),
                        ),
                    ),
                    MDButton(
                        MDButtonText(
                            text="更新",
                            theme_text_color="Custom",
                            text_color=get_theme_color("text_color"),
                        ),
                        style="filled",
                        theme_bg_color="Custom",
                        md_bg_color= get_theme_color("icon_color"),
                        on_release=lambda x: (
                            self.buy_compelet_dialog.dismiss(),
                            asynckivy.start(self.get_pro_data()),
                            self.ids.get_pro_bottom_sheet.set_state("close"),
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
        self.buy_compelet_dialog.open()

    def show_input_trade_no_dialog(self):
        if self.input_trade_no_dialog is None:
            self.trade_no_text = MDTextField(
                MDTextFieldHintText(text="商家订单号/唯一识别码"), text="", mode= "outlined"
            )
            self.input_trade_no_dialog = MDDialog(
                # ----------------------------Icon-----------------------------,
                # -----------------------Headline text-------------------------
                MDDialogHeadlineText(
                    text="订阅恢复",
                ),
                # -----------------------Supporting text-----------------------
                MDDialogSupportingText(
                    text="1.在下方输入框中输入'商家订单号'/旧设备'唯一识别码'，点击'恢复'按钮以恢复订阅；\n \
                    2.如果您在恢复过程中遇到问题，请前往小红书反馈。",
                    halign='left'
                    
                ),
                # -----------------------Custom content------------------------
                MDDialogContentContainer(
                    self.trade_no_text,
                    orientation="vertical",
                ),
                # ---------------------Button container------------------------
                MDDialogButtonContainer(
                    Widget(),
                    MDButton(
                        MDButtonText(text="取消"),
                        style="text",
                        on_release=lambda x: self.input_trade_no_dialog.dismiss(),
                    ),
                    MDButton(
                        MDButtonText(
                            text="恢复",
                            theme_text_color="Custom",
                            text_color=get_theme_color("text_color"),
                        ),
                        style="filled",
                        theme_bg_color="Custom",
                        md_bg_color= get_theme_color("icon_color"),
                        on_release=lambda x: asynckivy.start(
                            self.update_pro_uuid(
                                self.trade_no_text.text,
                            )
                        ),
                    ),
                    spacing="8dp",
                ),
                # -------------------------------------------------------------
                pos_hint= {'center_x': .5,'center_y': .7},
                theme_bg_color="Custom",
                md_bg_color=get_theme_color("third_color"),
                auto_dismiss=False,
                size_hint_x=1,
                focus_behavior=True,
            )
        self.input_trade_no_dialog.open()

    def show_repro_complete_dialog(self):
        if self.repro_complete_dialog is None:
            self.repro_complete_dialog = LoadingDialog(
                head_text="恢复完成！",
                body_text="PRO+已恢复，重启App后生效。",
                auto_dismiss=True,
                size_hint_x=0.9,
            )
        self.repro_complete_dialog.open()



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
                    md_bg_color= get_theme_color("icon_color"),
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
        
    
    def show_delete_account_dialog(self):
        if self.delete_account_dialog is None:
            self.remarks_text = MDTextField(
                MDTextFieldHintText(text="请输入"), text="", mode= "outlined",multiline= True
            )
            self.delete_account_dialog = MDDialog(
                # -----------------------Headline text-------------------------
                MDDialogHeadlineText(
                    text="您确定要注销账号吗？",
                ),
                # -----------------------Supporting text-----------------------
                MDDialogSupportingText(
                    text="注销后将产生以下后果，请谨慎操作：服务器将永久删除该账号的所有数据，包括但不限于个人信息、使用记录等；账号已购买的「PRO+」权益将同步终止且无法恢复，未使用时长不予退还或补偿。若您已了解风险并坚持注销，请在下方输入框中完整填写：\n \
                    “我确认注销当前账号，因此所造成的所有损失我自行承担” "
                ),
                # -----------------------Custom content------------------------
                MDDialogContentContainer(
                    self.remarks_text 
                    ),
                # ---------------------Button container------------------------
                MDDialogButtonContainer(
                    Widget(),
                    MDButton(
                        MDButtonText(text="取消"),
                        style="text",
                        on_release=lambda x: self.delete_account_dialog.dismiss(),
                    ),
                    MDButton(
                        MDButtonText(
                            text="确定",
                            theme_text_color="Custom",
                            text_color=get_theme_color("text_color"),
                        ),
                        style="filled",
                        theme_bg_color="Custom",
                        md_bg_color= get_theme_color("icon_color"),
                        on_release=lambda x: (
                            self.delete_account_check(self.remarks_text.text) if self.remarks_text.text == "我确认注销当前账号，因此所造成的所有损失我自行承担" else self.show_copy_compelete(text="请输入“我确认注销当前账号，因此所造成的所有损失我自行承担”（不用输入双引号）"),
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
        self.delete_account_dialog.open()
        
    def delete_account_check(self, remarks):
        # 尝试加载保存的凭据
        username, password = load_saved_credentials(Filmkey.uuid, Filmkey.app_cache_directory_path)
        # 如果没有保存的凭据，返回None
        if username is None or password is None:
            self.show_copy_compelete(text="未找到保存的账户信息！")
            return
    
        # 调用删除账户API
        result = delete_account(username, password, remarks)
    
        if result.get("success"):
            # 删除成功
            clear_saved_credentials(Filmkey.app_cache_directory_path)
            self.car_banner_four.load_data()
            self.delete_account_dialog.dismiss()
            self.show_copy_compelete(text="账号已注销！")
        
            # 重置应用中的用户状态
            Filmkey.login_status = False
            Filmkey.pro_activate = False
            Filmkey.username = ""
        
            # 更新UI显示
            self.ids.card_pro.status = "Normal"
            self.ids.card_pro.pro_date = "0"
            self.ids.banner.source = "assets/Other/banner_normal.jpg"
        else:
            # 删除失败
            error_message = result.get("message", "注销失败，请稍后再试！")
            self.show_copy_compelete(text=error_message)