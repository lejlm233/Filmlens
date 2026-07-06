import os
import cv2
import time
import shutil
import concurrent.futures
from concurrent.futures import ThreadPoolExecutor
import Logic.filmkey as Filmkey
from Logic.ioprocess.log_out import bug_log_out
from .photo_create import create_thumbnail, create_low_photo
from Logic.ioprocess.photo_alteration_detection import add_photo_revision_time
from Logic.ioprocess.create_driectory import create_directories
from Logic.ioprocess.hardware_process import media_scan

# 创建缩略图和缓存文件


def process_photo(photo):
    # 处理照片的逻辑
    photo_path = os.path.join(Filmkey.photo_path, photo)  # 获取照片路径
    path_lowphoto = os.path.join(Filmkey.lowphoto_path, photo)  # 低清图路径
    path_thumbnails = os.path.join(Filmkey.thum_path, photo)  # 缩略图路径
    image = cv2.imread(photo_path)  # 读取照片
    image_out = create_low_photo(image)  # 创建缓存
    thum_out = create_thumbnail(image)  # 创建缩略图
    cv2.imwrite(
        path_lowphoto, image_out, [int(cv2.IMWRITE_JPEG_QUALITY), 85]
    )  # 保存低清图

    # 生成缩略图
    cv2.imwrite(
        path_thumbnails, thum_out, [int(cv2.IMWRITE_JPEG_QUALITY), 70]
    )  # 导出缩略图


def create_photo_cache(changed_files):

    create_directories(Filmkey.thum_path,Filmkey.photo_path,Filmkey.lowphoto_path,Filmkey.photo_cache_path)

    # 获取相册里的所有照片
    # 存储所有提交的任务 future
    futures = []
    # 设置最大并发线程数
    max_workers = 2
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        for photo in changed_files:
            # 提交任务到线程池
            future = executor.submit(process_photo, photo)
            # 将 future 添加到列表中
            futures.append(future)

    # 遍历 future 列表检查每个任务是否完成
    for future in concurrent.futures.as_completed(futures):
        try:
            future.result()
        except Exception as e:
            bug_log_out(e)
        else:
            # 处理成功后的逻辑，例如更新thum_list等操作
            pass

    # return photo_list  # 返回照片文件名列表


# 清除照片缓存
def clear_photo_cache():
    """
    清除照片缓存的函数

    该函数用于清除照片缓存，包括删除指定路径下的文件夹和重新创建文件夹。

    参数:
        无

    返回:
        无
    """
    try:
        shutil.rmtree(Filmkey.thum_path)
    except Exception as e:
        print(e)
    try:
        shutil.rmtree(Filmkey.lowphoto_path)
    except Exception as e:
        print(e)
    try:
        os.makedirs(Filmkey.thum_path)
    except Exception as e:
        print(e)
    try:
        os.makedirs(Filmkey.lowphoto_path)
    except Exception as e:
        print(e)


# 导入照片时用到
def process_photo_cache(photo_path, lut_name, cache):
    """
    Process a photo by caching it or processing it for a lookup table (LUT).

    Args:
        photo_path (str): The path to the photo.
        lut_name (str): The name of the lookup table.
        cache (bool): Whether to cache the photo or process it for the LUT.
    """
    dir_name, file_name = os.path.split(photo_path)
    name, extension = os.path.splitext(file_name)
    image = cv2.imread(photo_path)

    if cache:
        photo_cache_path = os.path.join(
            Filmkey.photo_cache_path, name + ".jpg"
        )  # 缩略图路径

        height, width = image.shape[:2]
        resized_image = cv2.resize(
            image,
            (1080, int(height / (width / 1080))),
            interpolation=cv2.INTER_CUBIC,
        )

        cv2.imwrite(
            photo_cache_path, resized_image, [int(cv2.IMWRITE_JPEG_QUALITY), 70]
        )


def save_photo_for_photo_create(rgb_string, lut_name):
    """
    保存照片并生成缩略图

    """

    image_out = cv2.cvtColor(rgb_string, cv2.COLOR_RGB2BGR)

    if lut_name is None:
        lut_name = "Standard"

    timestr = time.strftime("%Y%m%d_%H%M%S")  # 获取当前时间
    # photo_path = Filmkey.import_photo_path   #太久了忘记，暂时不知道是什么，保留
    save_name = "{}_{}_{}.jpg".format(
        timestr, Filmkey.set_camera, lut_name
    )  # 实际保存照片的名字

    photo_path = os.path.join(Filmkey.photo_path, save_name)  # 保存的路径和文件名
    # 确保 DCIM 总是大写
    photo_path = photo_path.replace("dcim", "DCIM")
    cv2.imwrite(photo_path, image_out, [int(cv2.IMWRITE_JPEG_QUALITY), 85])

    # 生成缩略图
    create_directories(Filmkey.thum_path,Filmkey.photo_path,Filmkey.lowphoto_path,Filmkey.photo_cache_path)
    thumbnail_photo = create_thumbnail(image_out)
    lowphoto_out = create_low_photo(image_out)  # 创建缓存
    thum_path = os.path.join(Filmkey.thum_path, save_name)  # 缩略图路径
    path_lowphoto = os.path.join(Filmkey.lowphoto_path, save_name)  # 低清图路径

    cv2.imwrite(path_lowphoto, lowphoto_out, [int(cv2.IMWRITE_JPEG_QUALITY), 85])
    cv2.imwrite(
        thum_path, thumbnail_photo, [int(cv2.IMWRITE_JPEG_QUALITY), 70]
    )  # 导出缩略图

    photo_list = [save_name]
    add_photo_revision_time(photo_list)

    # 告诉系统更新相册
    media_scan(photo_path)
    return True
