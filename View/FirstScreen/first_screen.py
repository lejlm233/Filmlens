from kivy.core.window import Window
from kivymd.uix.screen import MDScreen
from kivy.lang import Builder
from kivy.clock import Clock
from kivy.animation import Animation
from kivy.core.audio import SoundLoader
from Logic.theme_color import get_theme_color
from Logic.ioprocess.data_json_process import write_data
import Logic.filmkey as Filmkey

# 第一次打开app使用
Builder.load_file("View/FirstScreen/first_screen.kv")




class FirstScreenView(MDScreen):
    guide_dialog = None
    privacy_modal_view = None

    # 进入界面执行
    def on_enter(self):
        Window.bind(on_key_down=self.on_key_down)
        Clock.schedule_once(self.anim_logo, 1.5)

    def anim_logo(self, *args):
        self.md_bg_color = get_theme_color("bg_color")

        anim = Animation(opacity=0.6, duration=1)
        anim.start(self.ids.bg_logo)
        
        Clock.schedule_once(self.show_entry_label_1, 1)

    def show_entry_label_1(self, *args):
        anim = Animation(opacity=1, duration=0.4)
        anim.start(self.ids.start_label_1)
        Clock.schedule_once(self.show_entry_label_2, 0.6)

    def show_entry_label_2(self, *args):
        anim = Animation(opacity=1, duration=0.4)
        anim.start(self.ids.start_label_2)
        Clock.schedule_once(self.show_entry_button, 1)

    def show_entry_button(self, *args):
        anim = Animation(opacity=1, duration=0.4)
        anim.start(self.ids.start_btn)
        Filmkey.first_open_key["app"] = "1"
        write_data("first_open_key", Filmkey.first_open_key, "user_data")

    # 切换页面,目前切换相册和菜单
    def switch_sc(self):
        path = "assets/sound/opensheet.mp3"
        shutter_sound = SoundLoader.load(path)
        shutter_sound.play()
        Clock.schedule_once(self.switch, 0.4)

    def switch(self, *args):
        name_screen = Filmkey.set_camera
        self.manager.switch_screen(name_screen)
        

    # 返回键事件处理
    def on_key_down(self, window, keycode, *args):
        if keycode == 27:  # 返回键的键值为27
            if self.privacy_modal_view is not None and self.privacy_modal_view._is_open:
                self.privacy_modal_view.dismiss()
            return True
        return False

    # 离开界面时
    def on_pre_leave(self):
        Window.unbind(on_key_down=self.on_key_down)
        self.guide_dialog = None
        self.privacy_modal_view = None

