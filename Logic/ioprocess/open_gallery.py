import Logic.filmkey as Filmkey
from jnius import autoclass, cast

Intent = autoclass("android.content.Intent")
PythonActivity = autoclass("org.kivy.android.PythonActivity")
brand = Filmkey.brand
if brand == "nubia" or brand == "zte":
    # 努比亚/中兴
    intent = Intent(Intent.ACTION_MAIN)
    intent.addCategory(Intent.CATEGORY_APP_GALLERY)
    currentActivity = cast("android.app.Activity", PythonActivity.mActivity)
else:
    # 目前oneplus、vivo、meizu、HUAWEI、OPPO、realme,Xiaomi不确定
    intent = Intent()
    intent.setAction(Intent.ACTION_VIEW)
    intent.setType("vnd.android.cursor.dir/image")
    currentActivity = PythonActivity.mActivity


def open_gallery():
    try:
        currentActivity.startActivity(intent)
        return True
    except:
        return False


"""
#启用相册的第一种方法
activity.startActivity(intent)
Intent = autoclass('android.content.Intent')
Uri = autoclass('android.net.Uri')
intent = Intent(Intent.ACTION_VIEW, Uri.parse("content://media/internal/images/media"))
activity = autoclass('org.kivy.android.PythonActivity').mActivity

#启用相册的第二种方法
Intent = autoclass('android.content.Intent')
PythonActivity = autoclass('org.kivy.android.PythonActivity')
intent = Intent(Intent.ACTION_MAIN)
intent.addCategory(Intent.CATEGORY_APP_GALLERY)
currentActivity = cast('android.app.Activity', PythonActivity.mActivity)
currentActivity.startActivity(intent)

#启用相册的第三种方法
Intent = autoclass('android.content.Intent')
intent = Intent()
intent.setAction(Intent.ACTION_VIEW)
intent.setType('vnd.android.cursor.dir/image')
Activity = autoclass('org.kivy.android.PythonActivity')
current_activity = Activity.mActivity
current_activity.startActivity(intent)
"""
