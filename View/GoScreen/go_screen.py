from kivymd.uix.screen import MDScreen

# 空白页面，当前主要用来开启app跳转相册使用

class GoScreenView(MDScreen):
    # 进入界面前执行
    def on_pre_enter(self):
        self.switch_sc("Gallery")
        
    # 切换页面,目前切换相册和菜单
    def switch_sc(self,screen):
        self.manager.switch_screen(screen)

