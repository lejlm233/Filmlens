import os
from kivymd.app import MDApp
from kivy.clock import Clock, mainthread
from kivy.lang import Builder
from kivy.properties import StringProperty
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.modalview import ModalView
from kivymd.uix.appbar import MDTopAppBar,MDActionTopAppBarButton
from kivymd.uix.navigationbar import MDNavigationBar
from kivymd.uix.behaviors import  CommonElevationBehavior
from kivymd.uix.floatlayout import MDFloatLayout
from kivymd.uix.dialog import MDDialog
from kivymd.uix.tab import MDTabsItem,MDTabsPrimary
from kivymd.uix.label import MDLabel
from kivymd.uix.slider import MDSlider
from kivymd.uix.bottomsheet import MDBottomSheet
from kivymd.uix.dialog import (
    MDDialog,
    MDDialogIcon,
    MDDialogHeadlineText,
    MDDialogSupportingText,
    MDDialogButtonContainer,
    MDDialogContentContainer,
)
from kivymd.uix.divider import MDDivider
from kivymd.uix.scrollview import MDScrollView
from kivymd.uix.gridlayout import MDGridLayout
from kivy.uix.widget import Widget
from kivymd.uix.button import MDButton, MDButtonText,MDIconButton
from kivymd.uix.behaviors import RotateBehavior
from Logic.theme_color import get_theme_color
from Logic.ioprocess.data_json_process import write_data
import Logic.filmkey as Filmkey
Builder.load_file("View/CustomComponents/custom_components.kv")


class CustomTabs(MDTabsItem):
    icon = StringProperty()
    text = StringProperty()

class CustomMDTabsPrimary(MDTabsPrimary):
    pass



class CustomTopAppBar(MDTopAppBar):
    pass

class CustomNavigationBar(MDNavigationBar):
    pass

class CustomElevationButton(RotateBehavior,MDIconButton
):
    icon=StringProperty()


    
class CustomActionTopAppBarButton(MDActionTopAppBarButton):
    pass

class CustomActionTopAppBarLabelButton(MDButton):
    text=StringProperty()

    
class LoadingDialog(MDDialog):
    icon=StringProperty()
    head_text=StringProperty()
    body_text=StringProperty()
    
    
    
#快门处的面板
class ElevationPanel(
    CommonElevationBehavior,
    MDFloatLayout
):
    pass



#文本按钮
class LabelButton(ButtonBehavior, MDLabel):
    pass

#用于标题，类似相机样式配置栏的文本
class TitleText(MDLabel):
    text = StringProperty()
    
    
#弧形滑动条
class MDRoundSlider(MDSlider):
    pass


class CustomBottomSheet(MDBottomSheet):
    pass






#隐私政策弹窗
class PrivacyModal(ModalView):

    def __init__(self, **kwargs):
        super(PrivacyModal, self).__init__(**kwargs)
        
    @mainthread
    def on_open(self):
        return super().on_open()

    def add_widget(self, widget, *args, **kwargs):
        if isinstance(widget, MDLabel):

            return self.ids.text_content.add_widget(widget)
        # 调用父类的 add_widget 方法
        return super(PrivacyModal, self).add_widget(widget, *args, **kwargs)
    
    
    
    
class PrivacyDialog: 
    guide_dialog = None
    
    def __init__(self, start_app=None):
        self.start_app = start_app
        Clock.schedule_once(self.show_guide_dialog)
    def go_privacy(self, instance, value):
        if value == "privacy":
            self.show_privacy_modal_view("privacy")
        elif value == "agreements":
            self.show_privacy_modal_view("agreements")
            
            
    def go_first_start(self, *args):
        if self.start_app:
            self.start_app()
    
    
    def stop_app(self, *args):
        Filmkey.first_open_key["app"] = "1"
        write_data("first_open_key", Filmkey.first_open_key, "user_data")
        MDApp().stop()
    
    @mainthread
    def show_guide_dialog(self, *args):
        if self.guide_dialog is None:
            privacy_label = LabelButton(
                text="[color=#FAFAFA]请点击查看，并阅读[/color][ref=privacy][color=#428EFF]《隐私政策》[/color][/ref][color=#FAFAFA]和[ref=agreements][/color][color=#428EFF]《用户协议》[/color][/ref]",
                markup=True,
            )
            privacy_label.bind(on_ref_press=self.go_privacy)
            self.guide_dialog = MDDialog(
                # ----------------------------Icon-----------------------------
                MDDialogIcon(
                    icon="alert-circle",
                ),
                # -----------------------Headline text-------------------------
                MDDialogHeadlineText(
                    text="个人信息保护指引",
                ),
                # -----------------------Supporting text-----------------------
                MDDialogSupportingText(
                    text="欢迎使用懒相机！请仔细阅读以下内容，了解程序正常运行所需要的权限和信息。点击同意则继续使用本程序。 ",
                    halign="left",
                ),
                # -----------------------Custom content------------------------
                MDDialogContentContainer(
                    MDDivider(),
                    MDScrollView(
                        MDGridLayout(
                            MDLabel(
                                text="1.获取设备型号、设备 MAC 地址、AndriodID和uniqueid：程序需要获取设备型号、设备 MAC 地址、AndriodID和uniqueid等唯一标识以用来识别设备，以提供'PRO+'服务；",
                                halign="left",
                                adaptive_height=True,
                            ),
                            MDLabel(
                                text="2.获取相机访问权限：程序需要相机访问权限，以进行拍摄照片和视频；",
                                halign="left",
                                adaptive_height=True,
                            ),
                            MDLabel(
                                text="3.读取存储、图片、音视频：程序需要照片访问权限以进行拍摄照片和视频时保存照片和视频到本地存储，并进行查看、修改、导入以及删除等；",
                                halign="left",
                                adaptive_height=True,
                            ),
                            MDLabel(
                                text="4.读取特定类型传感器列表：程序需要使用加速度计传感器检查设备倾斜角度以进行照片旋转操作，程序需要获取振动传感器来实现按键震动反馈；",
                                halign="left",
                                adaptive_height=True,
                            ),
                            MDLabel(
                                text="5.访问网络：程序需要访问网络以获取最新版本信息、'PRO+'状态以及程序其它信息获取；",
                                halign="left",
                                adaptive_height=True,
                            ),
                            MDLabel(
                                text="6.其它：如后续需要获取'PRO+'服务，请仔细阅读《用户协议》和《隐私政策》。",
                                halign="left",
                                adaptive_height=True,
                            ),
                            adaptive_height=True,
                            cols=1,
                        ),
                        size_hint_y=None,
                        height="300dp",
                    ),
                    MDDivider(),
                    MDGridLayout(
                        privacy_label,
                        rows=1,
                        size_hint_y=None,
                        height="50dp",
                    ),
                    orientation="vertical",
                ),
                # ---------------------Button container------------------------
                MDDialogButtonContainer(
                    Widget(),
                    MDButton(
                        MDButtonText(text="不同意"),
                        style="text",
                        on_release=lambda x: self.stop_app(),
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
                            self.guide_dialog.dismiss(),
                            Clock.schedule_once(self.go_first_start),
                        ),
                    ),
                    spacing="8dp",
                ),
                # -------------------------------------------------------------
                theme_bg_color="Custom",
                md_bg_color="2d4a50",
                auto_dismiss=False,
                size_hint_x=1,
                focus_behavior=True,
            )
        self.guide_dialog.open()

    def show_privacy_modal_view(self, item):
        path = os.path.join("assets/markup", f"{item}.md")
        with open(path, "r", encoding="utf-8") as file:
            content = file.read()

        self.privacy_modal_view = PrivacyModal()
        label = MDLabel(
            text=content,
            halign="left",
            adaptive_height=True,
            allow_copy=True,
            markup=True,
        )
        self.privacy_modal_view.add_widget(label)
        self.privacy_modal_view.open()



