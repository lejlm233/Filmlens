import os
from kivy.core.window import Window
from kivymd.app import MDApp
from kivymd.uix.screen import MDScreen
from kivy.clock import Clock
from kivy.lang import Builder
from kivy.animation import Animation
from kivy.properties import StringProperty, NumericProperty
from kivymd.uix.card import MDCard
from kivymd.uix.menu import MDDropdownMenu
from kivymd.uix.snackbar import MDSnackbar, MDSnackbarText, MDSnackbarSupportingText
import Logic.filmkey as Filmkey
from Logic.ioprocess.lut_json_process import (
    get_lut_list,
    load_lut_top_list,
    option_lut_top_list,
)
from Logic.ioprocess.photo_list_load import (
    get_lut_number,
    get_lut_photo,
)
from Logic.theme_color import get_theme_color
from Logic.ioprocess.parameter_match import match_lut_path

Builder.load_file("View/GalleryScreen/gallery_roll_screen.kv")


class RollCard(MDCard):
    # 胶卷页面显示的胶卷卡片
    lut_name = StringProperty()
    source = StringProperty()
    number = StringProperty()
    roll = StringProperty()
    index = NumericProperty()
    roll_photo_list = []  # 用于存储胶卷照片列表

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def on_press(self):
        # 初始化基础菜单项
        # 构建置顶/取消置顶项
        top_list = load_lut_top_list()
        is_topped = self.lut_name in top_list
        top_item = [
            {
                "leading_icon": "arrow-expand-down" if is_topped else "arrow-expand-up",
                "leading_icon_color": "cac7b6",
                "text_color": "cac7b6",
                "text": "取消置顶" if is_topped else "置顶胶卷",
                "on_release": self.untop_roll if is_topped else self.top_roll,
            }
        ]
        
        
        delete_menu = ([
            {
                "leading_icon": "delete-outline",
                "leading_icon_color": get_theme_color("warning_color"),
                "text_color": get_theme_color("warning_color"),
                "text": "删除胶卷",
                "on_release": self.delete_roll,
            }
        ] 
        if not is_topped
        else [])

        # 获取照片列表
        self.roll_photo_list = get_lut_photo(self.lut_name)
        has_photos = len(self.roll_photo_list) != 0

        # 构建查看胶卷项
        view_item = (
            [
                {
                    "leading_icon": "eye-outline",
                    "leading_icon_color": "cac7b6",
                    "text_color": "cac7b6",
                    "text": "查看胶卷",
                    "on_release": self.on_rollplay,
                }
            ]
            if has_photos
            else []
        )
        # 合并菜单项：置顶项 > 查看项 > 基础项
        menu_items = top_item + view_item + delete_menu

        # 创建并打开菜单
        self.menu = MDDropdownMenu(
            position="center",
            width=self.width * 0.9,
            theme_bg_color="Custom",
            md_bg_color=get_theme_color("second_color"),
            focus_behavior=True,
            caller=self,
            show_duration=0,
            hide_duration=0,
            items=menu_items,
        )
        self.menu.open()
 

    def on_rollplay(self):
        self.menu.dismiss()
        Filmkey.roll_photo_list_gallery = self.roll_photo_list
        Filmkey.roll_source_gallery = self.source
        Filmkey.roll_name_gallery = self.lut_name
        gallery_screen = self.parent.parent.parent
        gallery_screen.on_rollplay()

    def delete_roll(self):
        self.menu.dismiss()
        app = MDApp.get_running_app()
        screen_manager = app.root
        current_screen = screen_manager.current_screen
        current_screen.show_lut_delete_check_dialog(self)

    def top_roll(self):
        # 添加lut到置顶列表,lut置顶功能使用
        self.menu.dismiss()
        top_list = load_lut_top_list()
        if len(top_list) > 5:
            self.show_snackbar(text="当前置顶胶卷数量已达上限！")
            return
        option_lut_top_list("add", self.lut_name)
        self.reload_roll_list()

    def untop_roll(self):
        # 删除lut的置顶列表,lut置顶功能使用
        self.menu.dismiss()
        option_lut_top_list("delete", self.lut_name)
        self.reload_roll_list()

    def reload_roll_list(self):
        app = MDApp.get_running_app()
        screen_manager = app.root
        current_screen = screen_manager.current_screen
        current_screen.reload_roll_list()

    def show_snackbar(self, text):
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


class GalleryRollScreen(MDScreen):
    roll_list_load = False

    def on_enter(self):
        Window.bind(on_key_down=self.on_key_down)

        if Filmkey.lut_build_pass_for_gallery == 1:
            self.roll_list_load = False
            Filmkey.lut_build_pass_for_gallery = 0

        if not self.roll_list_load:
            Clock.schedule_once(self.load_lut_content, 0)
            return

        if Filmkey.capture_key == 1:
            number_list = get_lut_number()
            Clock.schedule_once(lambda dt: self.upate_lut_number(number_list), 0)
            Filmkey.capture_key = 0

    def load_lut_content(self, *args):
        lut_list = get_lut_list()
        number_list = get_lut_number()
        recycle_data = []
        index = 0
        for item in lut_list:
            name = item.get("name")
            roll = item.get("roll")
            number = number_list.get(name, 0)
            if number == 0:
                roll_path = match_lut_path(name, "grey_roll")
            else:
                roll_path = match_lut_path(name, "roll")
            recycle_data.append(
                {
                    "lut_name": name,
                    "source": roll_path,
                    "roll": roll,
                    "number": str(number),
                    "index": index,
                }
            )
            index += 1
        self.ids.rv_roll.data = recycle_data
        self.roll_list_load = True

    def upate_lut_number(self, number_list):

        data = self.ids.rv_roll.data
        for item in data:
            lut_name = item["lut_name"]
            child_source = item["source"]
            new_number = number_list.get(lut_name, 0)
            if new_number == 0:
                if "grey" not in child_source:
                    roll_path = match_lut_path(lut_name, "grey_roll")
                    item["source"] = roll_path
            else:
                if "grey" in child_source:
                    roll_path = match_lut_path(lut_name, "roll")
                    item["source"] = roll_path
            item["number"] = str(new_number)

        self.ids.rv_roll.data = data
        # 更新 recycle_lut_scroll 的数据
        self.ids.rv_roll.refresh_from_data()

    def on_rollplay(self):
        # 进入胶卷预览模式
        gallery_screen = self.parent.parent.parent
        gallery_screen.manager.switch_screen("RollPlay")

    # 返回键事件处理
    def on_key_down(self, window, keycode, *args):
        if keycode == 27:  # 返回键的键值为27
            app = MDApp.get_running_app()
            screen_manager = app.root
            current_screen = screen_manager.current_screen
            current_screen.on_close()
            return True
        return False

    # 离开界面时
    def on_pre_leave(self):
        Window.unbind(on_key_down=self.on_key_down)
