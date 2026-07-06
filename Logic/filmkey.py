import os
from android.storage import primary_external_storage_path, app_storage_path
from android import mActivity
from jnius import autoclass
from android import api_version

################################
# -----------设备参数-----------#
################################
# 获取设备唯一标识、型号、厂商
uuid = "Unkown"
model = "Unkown"
brand = "Unkown"
jihuo = False  # 激活参数
start_time = 0  # 激活开始时间
end_time = 0  # 激活结束时间

username = ""  # 用户名
pro_activate = False  # 是否为PRO会员，级别比jihuo高
login_status = False  # 登录状态，True为已登录，False为未登录
login_timestamp = 0  # 登录时间戳（毫秒），用于离线验证

app_version = "1.0.0"

################################
# ---------统一 PRO 检查----------#
################################
def is_pro():
    """
    统一的 PRO 会员检查函数
    
    返回 True 如果满足以下任一条件：
    1. 激活码模式 (jihuo == True)
    2. 登录会员模式 (pro_activate == True)
    
    Returns:
        bool: 是否为 PRO 会员
    """
    return jihuo or pro_activate



################################
# -----------路径参数-----------#
################################
context = mActivity.getApplicationContext()
result = context.getExternalCacheDir()
if result:
    app_cache_directory_path = str(result.toString())

# 缓存的键值、文件目录定义、设置项、和读写配置文件以及各种公共关键值定义都放在这个里面
Environment = autoclass("android.os.Environment")
# 本地文件路径
DCIM_path = os.path.join(
    primary_external_storage_path(), Environment.DIRECTORY_DCIM
)  # DCIM相册目录

DCIM_path_lower = os.path.join(
    primary_external_storage_path(), Environment.DIRECTORY_DCIM
).lower()  # DCIM相册目录（小写，预防有时是获取到小写的路径）

photo_out_path = os.path.join(
    DCIM_path, "懒相机/Filmlens_Original"
)  # 照片源文件保存位置
if api_version <= 29:
    roll_out_path = DCIM_path
    photo_path = DCIM_path
    photo_path_lower = DCIM_path_lower
else:
    roll_out_path = os.path.join(
        DCIM_path, "懒相机/Filmlens_Rolls"
    )  # 胶卷导出的保存位置
    photo_path = os.path.join(DCIM_path, "懒相机/Filmlens")  # 照片所在位置
    photo_path_lower = os.path.join(
        DCIM_path_lower, "懒相机/Filmlens"
    )  # 照片所在位置（小写，预防有时是获取到小写的路径）


# data/data/app里的路径
data_path = os.path.join(app_storage_path(), "data")  # 存配置文件等路径
custom_lut_path = os.path.join(
    app_storage_path(), "data/lut"
)  # 用户导入颜色查找表位置位置
custom_lut_icon_path = os.path.join(
    app_storage_path(), "data/custom_lut_icon"
)  # 用户导入lut小图标位置
custom_lut_roll_path = os.path.join(
    app_storage_path(), "data/custom_lut_roll"
)  # 用户导入lut胶卷图标位置
custom_lut_roll_grey_path = os.path.join(
    app_storage_path(), "data/custom_lut_roll_grey"
)  # 用户导入lut灰色胶卷图标位置
thum_path = os.path.join(app_storage_path(), "data/thumbnails")  # 缩略图所在位置
lowphoto_path = os.path.join(app_storage_path(), "data/lowphotos")  # 低清图所在位置
photo_cache_path = app_cache_directory_path  # 导入照片时缓存图片所在位置

# app资源里的路径
local_data_path = "data"  # app json 文件路径
assets_path = "assets"  # 资源路径
sound_path = "assets/sound"  # 快门声路径
camera_path = "assets/style"  # 相机样式缩略图路径
fonts_path = "assets/fonts"  # 字体路径
rollplay_style_path = "assets/rollplay_style"  # 胶卷样式路径
frame_style_path = "assets/frame_style"
camera_layout_path = "view_layout/camera_layout"  # 相机样式布局路径
view_layout_path = "view_layout/page_layout"  # 其它界面部件路径
custom_icon_path = "assets/custom_icon"  # 自定义lut图标底图路径
custom_roll_path = "assets/custom_roll"  # 自定义lut胶卷底图路径
normal_lut_path = "assets/lut"  # 默认颜色查找表位置
normal_lut_icon_path = "assets/lut_icon"  # 默认lut小图标位置
normal_lut_roll_path = "assets/lut_roll"  # 默认lut胶卷图标位置
normal_lut_roll_grey_path = "assets/lut_roll_grey"  # 默认lut灰色胶卷图标位置

################################
# ----------共享参数项-----------#
################################
# 默认自带的lut列表
normal_lut_list = [
    "Standard",
    "LightBlue",
    "CLASSIC Neg",
    "ClassicChrome",
    "Kodak5207",
    "Kodak2395",
    "RichX",
    "B&W",
    "lnstax",
    "GR2",
    "Optima",
    "XPS160",
    "Charmera(B)",
    "Charmera(R)",
    "Charmera(Y)",
    "ETERNA",
    "Gold 200",
    "VISION",
    "Timeless",
    "ColdSkin",
    "Velvia",
    "Spring",
    "TealOrange",
    "Red",
    "BlackGold",
    "AeroChrome",
    "Ektachrome"
]

#PRO+会员专属LUT列表
pro_lut_list = [
    "ClassicChrome",
    "Red",
    "Optima",
    "Charmera(R)",
    "Charmera(Y)",
    "XPS160"
]


# 相机界面列表
camera_screen = ["Simple", "Classic","Metal"]


# 配置参数设置项
set_camera = "Classic"
set_grid_line = "0"
set_rollplay = "0"
set_save_original_image = "0"
set_feedback = "1"
set_live = "1"
set_live_quality = "1"
set_homepage = "0"
set_flash_light_color = (1, 1, 1, 1)

set_privacy = "0"  # "隐私政策"
set_agreements = "0"  # "用户协议"

# 是否为首次打开，如果首次打开，则为0 ，否则为1
first_open_key = {}


##########################
# ------拍照参数---------#
# 拍照自定义参数项
set_lut = "Standard"
highlights_limit = 255  # "亮部极限"
shadow_limit = 0  # "暗部极限"
brightness = 1  # "亮度"
highlight = 1  # "高光"
shadow = 1  # "阴影"
saturation = 1  # "色彩强度"
particle = 0  # "颗粒"

# 记录上一次的拍照参数
last_brightness = None  # "亮度"
last_highlight = None  # "高光
last_shadow = None  # 阴影

# 保存表参数 缓存
gamma_brightness_table = None  # 亮度表
gamma_adjustment_table = None  # 高光阴影表


# 记录切换前的相机样式
set_camera_last = ""


# 这个lut_change的作用是检测滤镜有没有发生改变， =0时没有改变，=1时发生改变，previewbox、potoscreen1界面使用
lut_change_key = 0

# 这个是用于存所选择的照片列表的，gallery、rollplay界面使用
roll_photo = []


# 记录上一张缩略图路径
last_photo = ""

# 相机画幅
frame = "4:3"


# 暂时保存导入LUT的名称和路径
lut_create_name = ""
lut_create_path = ""


# 创建lut后给lut_manager返回指令成功添加
lut_build_pass_for_camera = 0  # 给主页更新lut添加的指令
lut_build_pass_for_lutmanager = 0  # 给lut管理更新lut添加的指令
lut_build_pass_for_gallery = 0  # 给gallery更新lut添加的指令
lut_build_pass_for_photo = 0  # 给导入照片页面更新lut添加的指令


# 有创建了照片则为1
capture_key = 1


# 导入照片时记录的照片路径
import_photo_path = ""

# 编辑边框时，导入的图片路径
edit_frame_photo_path = ""


# 记录在胶卷页面点击的卷的对应照片列表
roll_photo_list_gallery = []
roll_source_gallery = None
roll_name_gallery = None
