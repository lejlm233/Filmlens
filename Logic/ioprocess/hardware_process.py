from plyer import vibrator
import Logic.filmkey as Filmkey
from jnius import autoclass, cast
from android.runnable import run_on_ui_thread

from kvdroid.jclass.android import Intent
from kvdroid import activity

# 调用硬件设备,或者打开外部链接
# 获取Context类
PythonActivity = autoclass("org.kivy.android.PythonActivity")
currentActivity = cast("android.app.Activity", PythonActivity.mActivity)
MediaScannerConnection = autoclass("android.media.MediaScannerConnection")

# 按键震动
def feedback(time):
    if Filmkey.set_feedback == "1":
        vibrator.vibrate(time)


# 获取BrightnessController类，设置屏幕亮度，-1恢复默认，1最亮，目前只设置两个值
@run_on_ui_thread
def set_brightness(value):
    try:
        BrightnessController = autoclass("fullscreenhelper.BrightnessController")
        BrightnessController.setAppScreenBrightness(currentActivity, value)
        return True
    except Exception as e:
        print(e)
        return False


def open_app(url):
    #  打开app，如支付宝
    # 获取当前活动
    # 调用Java方法
    OpenAlipay = autoclass("openapp.OpenAlipay")
    alipay_open = OpenAlipay()
    alipay_open.openAlipayPaymentPage(currentActivity, url)

def open_xhs(url):
    #  打开小红书
    # 获取当前活动
    # 调用Java方法
    OpenXHS = autoclass("openapp.OpenXHS")
    xhs_open = OpenXHS()
    xhs_open.openXiaoHongShuHomePage(currentActivity, url)


@run_on_ui_thread    
def set_fullscreen_on_ui_thread(fullscreenHelper):
    # 调用setFullscreen方法
    fullscreenHelper.setFullscreen()


# 设置全屏
def set_fullscreen(*args):
    # 创建FullscreenHelper实例
    FullscreenHelper = autoclass("fullscreenhelper.FullscreenHelper")
    fullscreenHelper = FullscreenHelper(currentActivity)
    set_fullscreen_on_ui_thread(fullscreenHelper)



def media_scan(filepath):
    # 告诉系统更新相册
     MediaScannerConnection.scanFile(
            PythonActivity.mActivity, [filepath], None, None
        )
     
     

def share_image(path, title='分享照片', chooser=True):
    from kvdroid.jclass.java import String
    path = str(path)
    from kvdroid.jclass.android import VERSION
    if VERSION().SDK_INT >= 24:
        from kvdroid.jclass.android import StrictMode
        StrictMode().disableDeathOnFileUriExposure()
    shareIntent = Intent(Intent().ACTION_SEND)
    # 动态获取 MIME 类型
    import mimetypes
    mime_type, _ = mimetypes.guess_type(path)
    if mime_type is None:
        mime_type = "image/*"
    shareIntent.setType(mime_type)
    
    from kvdroid.jclass.java import File
    imageFile = File(path)
    from kvdroid.jclass.android import Uri
    uri = Uri().fromFile(imageFile)
    from kvdroid.cast import cast_object
    parcelable = cast_object('parcelable', uri)
    shareIntent.putExtra(Intent().EXTRA_STREAM, parcelable)
    chooser = Intent().createChooser(shareIntent, String(title))
    activity.startActivity(chooser)


