from kivymd.uix.screenmanager import MDScreenManager
from kivymd.uix.dialog import (
    MDDialog,
    MDDialogIcon,
    MDDialogHeadlineText,
    MDDialogSupportingText,
    MDDialogButtonContainer,
    MDDialogContentContainer,
)
from kivy.clock import Clock
from kivymd.uix.progressindicator.progressindicator import MDLinearProgressIndicator
from kivymd.uix.transition import MDSharedAxisTransition, MDSlideTransition
from .screens import screens
from Logic.theme_color import get_theme_color
from Logic.ioprocess.log_out import bug_log_out
from functools import lru_cache
import weakref

# 页面管理管理
class ManagerScreen(MDScreenManager):
    dialog_wait = None
    progress_indicator = None
    screen_list = []  # 保存屏幕列表，如果添加了就放里面
    last_screen = None  # 上一个屏幕
    _screen_cache = {}  # 屏幕实例缓存
    _preloaded_screens = weakref.WeakSet()  # 预加载屏幕的弱引用集合

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.transition_cache = {}  # 缓存过渡动画实例

    def on_current(self, *args):
        super().on_current(*args)

    def create_screen(self, name_screen):
        """创建屏幕实例，带有缓存机制"""
        # 检查缓存中是否存在屏幕实例
        if name_screen in self._screen_cache:
            return self._screen_cache[name_screen]
        
        if name_screen not in self.screen_list:
            self.screen_list.append(name_screen)
            try:
                # 动态导入并创建屏幕视图
                module_path = f"View.{screens[name_screen]}"
                class_name = f"{name_screen}ScreenView"
                
                # 使用更安全的导入方式
                module = __import__(module_path, fromlist=[class_name])
                screen_class = getattr(module, class_name)
                
                view = screen_class()
                view.name = name_screen
                
                if self.last_screen is None:
                    self.last_screen = name_screen
                
                # 缓存屏幕实例
                self._screen_cache[name_screen] = view
                return view
            except Exception as e:
                print(f"创建屏幕 {name_screen} 失败: {e}")
                bug_log_out(e)
                return None
        return None

    def switch_screen(self, screen_name: str) -> None:
        """优化的屏幕切换方法"""
        def switch_screen(*args):
            try:
                # 检查屏幕是否已存在或可创建
                if screen_name not in self.screen_list:
                    screen = self.create_screen(screen_name)
                    if screen:
                        self.add_screen(screen)
                    else:
                        raise Exception(f"无法创建屏幕: {screen_name}")
                
                self.switch_anim(screen_name)
                self.current = screen_name
                
                # 关闭对话框（如果打开）
                if self.dialog_wait and self.dialog_wait.is_open:
                    self.dialog_wait.dismiss()
                    
            except Exception as e:
                print(f"切换到屏幕 {screen_name} 失败: {e}")
                bug_log_out(e)
                # 确保对话框关闭
                if self.dialog_wait and self.dialog_wait.is_open:
                    self.dialog_wait.dismiss()

        # 检查目标屏幕是否已加载
        if screen_name not in self.screen_list:
            # 异步加载屏幕以避免阻塞UI
            Clock.schedule_once(switch_screen, 0)
        else:
            # 屏幕已存在，直接切换
            self.switch_anim(screen_name)
            self.current = screen_name

    def open_dialog(self) -> None:
        """优化的加载对话框"""
        # 使用单例模式确保只有一个对话框实例
        if not self.dialog_wait:
            self.progress_indicator = MDLinearProgressIndicator(
                type="determinate",
                pos_hint={"center_x": 0.5, "center_y": 0.5},
                running_determinate_duration=1,
            )
            self.dialog_wait = MDDialog(
                MDDialogIcon(),
                MDDialogHeadlineText(
                    text="加载中...",
                ),
                MDDialogSupportingText(),
                MDDialogContentContainer(
                    self.progress_indicator,
                ),
                MDDialogButtonContainer(),
                theme_bg_color="Custom",
                md_bg_color=get_theme_color("third_color"),
                size_hint_x=0.9,
                auto_dismiss=False,
                focus_behavior=True,
            )
        
        # 只在未打开时启动进度条和打开对话框
        if not self.dialog_wait.is_open:
            self.progress_indicator.start()
            self.dialog_wait.open()

    def add_screen(self, view) -> None:
        """优化的添加屏幕方法"""
        if view and view.name not in [screen.name for screen in self.screens]:
            super().add_widget(view)

    @lru_cache(maxsize=32)
    def _get_transition(self, transition_type, direction_or_axis, duration=0.3):
        """缓存过渡动画实例以提高性能"""
        if transition_type == "slide":
            return MDSlideTransition(direction=direction_or_axis, duration=duration)
        elif transition_type == "shared_axis":
            return MDSharedAxisTransition(
                transition_axis=direction_or_axis, 
                duration=duration
            )
        return None

    def switch_anim(self, screen_name) -> None:
        """优化的屏幕切换动画"""
        # 定义屏幕组
        camera_list = {"First", "Go", "Classic", "Simple", "Metal"}
        setting_children_list = {"About", "Pro"}
        lutmanager_children_list = {"LutCreate"}
        gallery_children_list = {"PhotoCreate", "LutManager", "FrameCreate"}
        roll_children_list = {"RollPlay"}

        # 确定过渡动画类型和参数
        transition_config = self._determine_transition(screen_name, camera_list, 
                                                     setting_children_list, 
                                                     gallery_children_list,
                                                     roll_children_list,
                                                     lutmanager_children_list)
        
        if transition_config:
            transition_type, direction_or_axis, duration = transition_config
            # 使用缓存的过渡动画实例
            self.transition = self._get_transition(transition_type, direction_or_axis, duration)
        else:
            # 默认过渡动画
            self.transition = self._get_transition("shared_axis", "z", 0.3)

        self.last_screen = screen_name

    def _determine_transition(self, screen_name, camera_list, setting_children_list, 
                            gallery_children_list, roll_children_list, lutmanager_children_list):
        """确定过渡动画配置"""
        if screen_name in camera_list:
            if self.last_screen == "Gallery":
                return ("slide", "down", 0.3)
            elif self.last_screen == "Settings":
                return ("slide", "right", 0.3)
            else:
                return ("shared_axis", "z", 0.3)
        elif screen_name == "Settings":
            if self.last_screen in setting_children_list:
                return ("slide", "right", 0.3)
            else:
                return ("slide", "left", 0.3)
        elif screen_name == "Gallery":
            if self.last_screen in gallery_children_list:
                return ("slide", "right", 0.3)
            elif self.last_screen in roll_children_list:
                return ("shared_axis", "z", 0.3)
            else:
                return ("slide", "up", 0.3)
        elif screen_name in setting_children_list:
            if self.last_screen == "Settings":
                return ("slide", "left", 0.3)
            return ("slide", "right", 0.3)
        elif screen_name in gallery_children_list or screen_name in lutmanager_children_list:
            return ("slide", "left", 0.3)
        elif screen_name == "RollPlay":
            return ("shared_axis", "z", 0.3)
        
        return None

    def preload_screen(self, screen_name: str) -> None:
        """优化的预加载界面"""
        if screen_name not in self.screen_list:
            screen = self.create_screen(screen_name)
            if screen:
                self.add_screen(screen)
                # 添加到预加载集合中
                self._preloaded_screens.add(screen)

    def clear_screen_cache(self, screen_name: str = None) -> None:
        """清理屏幕缓存"""
        if screen_name:
            # 清理特定屏幕缓存
            self._screen_cache.pop(screen_name, None)
        else:
            # 清理所有缓存
            self._screen_cache.clear()

    def cleanup_unused_screens(self) -> None:
        """清理未使用的屏幕以释放内存"""
        # 移除不在当前显示和预加载集合中的屏幕
        current_screens = {screen.name for screen in self.screens}
        active_screens = set(self.screen_list) | {screen.name for screen in self._preloaded_screens}
        
        screens_to_remove = current_screens - active_screens
        for screen_name in screens_to_remove:
            screen = self._screen_cache.pop(screen_name, None)
            if screen and hasattr(screen, 'name'):
                # 从屏幕管理器中移除
                for s in self.screens:
                    if hasattr(s, 'name') and s.name == screen_name:
                        self.remove_widget(s)
                        break

    def on_screen_removed(self, screen) -> None:
        """当屏幕被移除时的回调"""
        if hasattr(screen, 'name'):
            # 从缓存中移除
            self._screen_cache.pop(screen.name, None)
            # 从屏幕列表中移除
            if screen.name in self.screen_list:
                self.screen_list.remove(screen.name)