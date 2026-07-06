import cv2


# 生成缩略图
def create_thumbnail(image):
    """
    Create a thumbnail of the given image.

    Args:
        image: The input image.

    Returns:
        The generated thumbnail.
    """
    height, width = image.shape[:2]
    # 优化：使用 INTER_AREA 替代 INTER_CUBIC，性能更好
    if height > width:
        thumbnail = cv2.resize(
            image,
            (100, int(height / (width / 100))),
            interpolation=cv2.INTER_AREA,
        )
        h, w = thumbnail.shape[:2]
        thumbnail = thumbnail[int((h - w) / 2) : int((h - w) / 2 + w), 0 : int(w)]
    else:
        thumbnail = cv2.resize(
            image,
            (int(width / (height / 100)), 100),
            interpolation=cv2.INTER_AREA,
        )
        h, w = thumbnail.shape[:2]
        thumbnail = thumbnail[0 : int(h), int((w - h) / 2) : int((w - h) / 2 + h)]
    return thumbnail

#给主界面的拍照预览生成小预览图
def create_thumbnail_preview(image):
    """
    Create a thumbnail of the given image.

    Args:
        image: The input image.

    Returns:
        The generated thumbnail.
    """
    height, width = image.shape[:2]
    # 优化：使用 INTER_AREA 替代 INTER_CUBIC，性能更好
    if height > width:
        thumbnail = cv2.resize(
            image,
            (260, int(height / (width / 260))),
            interpolation=cv2.INTER_AREA,
        )
        h, w = thumbnail.shape[:2]
        thumbnail_preview = thumbnail[int((h - w) / 2) : int((h - w) / 2 + w), 0 : int(w)]
    else:
        thumbnail = cv2.resize(
            image,
            (int(width / (height / 260)), 260),
            interpolation=cv2.INTER_AREA,
        )
        h, w = thumbnail.shape[:2]
        thumbnail_preview = thumbnail[0 : int(h), int((w - h) / 2) : int((w - h) / 2 + h)]
    return thumbnail_preview

# 生成缓存图
def create_low_photo(image):
    height, width = image.shape[:2]

    # 确定目标尺寸中的较小边为1080
    if height < width:
        # 高度较小，将高度设置为1080，计算宽度
        scale_factor = 1080 / height
        new_height = 1080
        new_width = int(width * scale_factor)
    else:
        # 宽度较小，将宽度设置为1080，计算高度
        scale_factor = 1080 / width
        new_width = 1080
        new_height = int(height * scale_factor)

    # 优化：使用 INTER_LINEAR 替代 INTER_CUBIC，速度更快且质量足够
    cache_photo = cv2.resize(
        image,
        (new_width, new_height),
        interpolation=cv2.INTER_LINEAR,
    )
    return cache_photo


