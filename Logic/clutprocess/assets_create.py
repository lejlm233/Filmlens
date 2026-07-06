from PIL import Image, ImageDraw, ImageFont
import Logic.filmkey as Filmkey


# 字体路径
fonts_path = Filmkey.fonts_path + "/"
OPPOSans_Bold = fonts_path + "OPPOSans-B.ttf"
SmileySans_Oblique = fonts_path + "SmileySans-Oblique.ttf"
Pacifico_Regular = fonts_path + "Pacifico-Regular.ttf"


def icon_create(text, type):
    """
    根据类型生成图标

    参数：
    text：图标上的文本
    type：图标类型

    返回：
    生成的图标
    """
    type = int(type)
    icon_path = Filmkey.custom_icon_path + "/" + str(type) + ".png"
    image = Image.open(icon_path)
    draw = ImageDraw.Draw(image)
    h, w = image.size

    if type == 0:
        # 蓝白
        text_size = 60
        font = ImageFont.truetype(OPPOSans_Bold, size=text_size)
        text_width = draw.textlength(text, font=font)
        past_x = int((w - text_width) / 2)
        past_y = int((h - text_size - text_size / 2) / 2)
        draw.text(xy=(past_x, past_y), text=text, fill=(243, 228, 238, 255), font=font)
    elif type == 1:
        # 黄白
        text_size = 70
        font = ImageFont.truetype(Pacifico_Regular, size=text_size)
        text_width = draw.textlength(text, font=font)
        past_x = int((w - text_width) / 2)
        past_y = int((h - text_size - text_size / 2) / 2)
        draw.text(xy=(past_x, past_y), text=text, fill=(195, 189, 119, 255), font=font)
    elif type == 2:
        # 深绿白
        text_size = 55
        font = ImageFont.truetype(SmileySans_Oblique, size=text_size)
        text_width = draw.textlength(text, font=font)
        past_x = int((w - text_width) / 2)
        past_y = int((h - text_size - text_size / 5) / 2)
        draw.text(xy=(past_x, past_y), text=text, fill=(14, 81, 83, 255), font=font)
    elif type == 3:
        # 黄黑白
        text_size = 60
        font = ImageFont.truetype(OPPOSans_Bold, size=text_size)
        text_width = draw.textlength(text, font=font)
        past_x = int((w - text_width) / 2)
        past_y = int((h - text_size - text_size / 2 - text_size / 2) / 2)
        draw.text(xy=(past_x, past_y), text=text, fill=(88, 101, 145, 255), font=font)
    elif type == 4:
        # 斜黑白
        text_size = 60
        font = ImageFont.truetype(SmileySans_Oblique, size=text_size)
        text_width = draw.textlength(text, font=font)
        past_x = int((w - text_width) / 2)
        past_y = int((h - text_size - text_size / 2) / 2)
        draw.text(xy=(past_x, past_y), text=text, fill=(46, 46, 46, 255), font=font)
    elif type == 5:
        # EVA1号机
        text_size = 100
        font = ImageFont.truetype(OPPOSans_Bold, size=text_size)
        text_width = draw.textlength(text, font=font)
        past_x = int((w - text_width) / 2)
        past_y = int((h - text_size - text_size / 2) / 2)
        draw.text(xy=(past_x, past_y), text=text, fill=(220, 220, 220, 255), font=font)
    elif type == 6:
        # 悬浮
        text_size = 70
        font = ImageFont.truetype(OPPOSans_Bold, size=text_size)
        text_width = draw.textlength(text, font=font)
        past_x = int((w - text_width) / 2)
        past_y = int((h - text_size - text_size) / 2)
        draw.text(xy=(past_x, past_y), text=text, fill=(250, 250, 250, 230), font=font)
    elif type == 7 or type == 8:
        # 白和黑
        text_size = 80
        font = ImageFont.truetype(OPPOSans_Bold, size=text_size)
        text_width = draw.textlength(text, font=font)
        past_x = int((w - text_width) / 2)
        past_y = int((h - text_size - text_size / 2) / 2)
        draw.text(xy=(past_x, past_y), text=text, fill=(160, 160, 160, 255), font=font)
    elif type == 9:
        # 间隔光谱
        text_size = 80
        font = ImageFont.truetype(SmileySans_Oblique, size=text_size)
        text_width = draw.textlength(text, font=font)
        past_x = int((w - text_width) / 2)
        past_y = int((h - text_size - text_size / 2) / 2)
        draw.text(xy=(past_x, past_y), text=text, fill=(40, 40, 40, 150), font=font)
    elif type == 10:
        # 光谱渐变
        text_size = 80
        font = ImageFont.truetype(SmileySans_Oblique, size=text_size)
        text_width = draw.textlength(text, font=font)
        past_x = int((w - text_width) / 2)
        past_y = int((h - text_size - text_size / 2) / 2)
        draw.text(xy=(past_x, past_y), text=text, fill=(250, 250, 250, 250), font=font)
    elif type == 11:
        # EVA2号机
        text_size = 80
        font = ImageFont.truetype(SmileySans_Oblique, size=text_size)
        text_width = draw.textlength(text, font=font)
        past_x = int((w - text_width) / 2)
        past_y = int((h - text_size - text_size / 2) / 2)
        draw.text(xy=(past_x, past_y), text=text, fill=(250, 250, 250, 250), font=font)
    elif type == 12:
        # 间隔蓝白
        text_size = 60
        font = ImageFont.truetype(SmileySans_Oblique, size=text_size)
        text_width = draw.textlength(text, font=font)
        past_x = int((w - text_width) / 2)
        past_y = int((h - text_size * 4) / 2)
        draw.text(xy=(past_x, past_y), text=text, fill=(250, 250, 250, 250), font=font)
    elif type == 13:
        # 间隔棕黑
        text_size = 60
        font = ImageFont.truetype(SmileySans_Oblique, size=text_size)
        text_width = draw.textlength(text, font=font)
        past_x = int((w - text_width) / 2)
        past_y = int((h - text_size * 4) / 2)
        draw.text(xy=(past_x, past_y), text=text, fill=(250, 250, 250, 250), font=font)
    elif type == 14:
        # 黄
        text_size = 65
        font = ImageFont.truetype(SmileySans_Oblique, size=text_size)
        text_width = draw.textlength(text, font=font)
        past_x = int((w - text_width) / 2)
        past_y = int((h - text_size) / 2)
        draw.text(xy=(past_x, past_y), text=text, fill=(10, 10, 10, 250), font=font)

    image.save(Filmkey.photo_cache_path+"/icon" + str(type) + ".png")
    return image


def roll_create(text, type):
    # 创建画布路径
    type = int(type)
    roll_path = Filmkey.custom_roll_path + "/" + str(type) + ".png"
    # 打开画布
    image = Image.open(roll_path)
    draw = ImageDraw.Draw(image)
    w, h = image.size

    # 创建文字画布
    text_image = Image.new("RGBA", (w, h), (255, 255, 255, 0))
    # 创建画笔旋转文字用
    text_draw = ImageDraw.Draw(text_image)

    if type == 0:
        # 蓝白
        text_size = 60
        font = ImageFont.truetype(OPPOSans_Bold, size=text_size)
        text_width = draw.textlength(text, font=font)
        past_x = int((w - text_width - text_width / 4) / 2)
        past_y = int((h - text_size - text_size - text_size / 1.5) / 2)
        text_draw.text(
            xy=(past_x, past_y), text=text, fill=(243, 228, 238, 255), font=font
        )
        # 旋转文字
        text_image = text_image.rotate(90)

    elif type == 1:
        # 黄白
        text_size = 60
        font = ImageFont.truetype(Pacifico_Regular, size=text_size)
        text_width = draw.textlength(text, font=font)
        past_x = int((w - text_width - text_width / 4) / 2)
        past_y = int((h - text_size * 3) / 2)
        text_draw.text(
            xy=(past_x, past_y), text=text, fill=(195, 189, 119, 255), font=font
        )
        # 旋转文字
        text_image = text_image.rotate(90)

    elif type == 2:
        # 深绿白
        text_size = 60
        font = ImageFont.truetype(SmileySans_Oblique, size=text_size)
        text_width = draw.textlength(text, font=font)
        past_x = int(w / 3)
        past_y = int(h / 1.85)
        text_draw.text(
            xy=(past_x, past_y), text=text, fill=(14, 81, 83, 255), font=font
        )
        # 旋转文字
        text_image = text_image.rotate(-90)

    elif type == 3:
        # 黄黑白
        text_size = 60
        font = ImageFont.truetype(OPPOSans_Bold, size=text_size)
        text_width = draw.textlength(text, font=font)
        past_x = int((w - text_width) / 2)
        past_y = int((h - text_size - text_size / 2 - text_size / 2) / 2)
        text_draw.text(
            xy=(past_x, past_y), text=text, fill=(88, 101, 145, 255), font=font
        )
        # 旋转文字
        text_image = text_image.rotate(90)

    elif type == 4:
        # 斜黑白
        text_size = 60
        font = ImageFont.truetype(SmileySans_Oblique, size=text_size)
        text_width = draw.textlength(text, font=font)
        past_x = int((w - text_width - text_width / 4) / 2)
        past_y = int((h - text_size - text_size) / 2)
        text_draw.text(
            xy=(past_x, past_y), text=text, fill=(46, 46, 46, 255), font=font
        )
        # 旋转文字
        text_image = text_image.rotate(68)

    elif type == 5:
        # EVA1号机
        text_size = 60
        font = ImageFont.truetype(OPPOSans_Bold, size=text_size)
        text_width = draw.textlength(text, font=font)
        past_x = int((w - text_width - text_width / 4) / 2)
        past_y = int((h - text_size - text_size - text_size / 1.5) / 2)
        text_draw.text(
            xy=(past_x, past_y), text=text, fill=(220, 220, 220, 255), font=font
        )
        # 旋转文字
        text_image = text_image.rotate(90)

    elif type == 6:
        # 悬浮
        text_size = 60
        font = ImageFont.truetype(OPPOSans_Bold, size=text_size)
        text_width = draw.textlength(text, font=font)
        past_x = int(w / 6)
        past_y = int(h / 2.2)
        text_draw.text(
            xy=(past_x, past_y), text=text, fill=(250, 250, 250, 230), font=font
        )
        # 旋转文字
        text_image = text_image.rotate(-90)

    elif type == 7 or type == 8:
        # 白和黑
        text_size = 80
        font = ImageFont.truetype(OPPOSans_Bold, size=text_size)
        text_width = draw.textlength(text, font=font)
        past_x = int((w - text_width - text_width / 4) / 2)
        past_y = int((h - text_size - text_size - text_size / 1.5) / 2)
        text_draw.text(
            xy=(past_x, past_y), text=text, fill=(160, 160, 160, 255), font=font
        )
        # 旋转文字
        text_image = text_image.rotate(90)

    elif type == 9:
        # 间隔光谱
        text_size = 45
        font = ImageFont.truetype(SmileySans_Oblique, size=text_size)
        text_width = draw.textlength(text, font=font)
        past_x = int((w - text_width) / 2)
        past_y = int((h - text_size - text_size / 2) / 2)
        text_draw.text(
            xy=(past_x, past_y), text=text, fill=(200, 200, 200, 250), font=font
        )
        # 旋转文字
        text_image = text_image.rotate(90)

    elif type == 10:
        # 光谱渐变
        text_size = 80
        font = ImageFont.truetype(SmileySans_Oblique, size=text_size)
        text_width = draw.textlength(text, font=font)
        past_x = int((w - text_width) / 2)
        past_y = int((h - text_size - text_size / 2) / 2)
        text_draw.text(
            xy=(past_x, past_y), text=text, fill=(250, 250, 250, 250), font=font
        )
        # 旋转文字
        text_image = text_image.rotate(90)

    elif type == 11:
        # EVA2号机
        text_size = 70
        font = ImageFont.truetype(SmileySans_Oblique, size=text_size)
        text_width = draw.textlength(text, font=font)
        past_x = int((w - text_width) / 2)
        past_y = int((h) / 2)
        text_draw.text(
            xy=(past_x, past_y), text=text, fill=(250, 250, 250, 250), font=font
        )
        text_image = text_image.rotate(300, Image.NEAREST)


    elif type == 12:
        # 间隔蓝白
        text_size = 70
        font = ImageFont.truetype(SmileySans_Oblique, size=text_size)
        text_width = draw.textlength(text, font=font)
        past_x = int(w / 4)
        past_y = int(h / 2.7)
        text_draw.text(
            xy=(past_x, past_y), text=text, fill=(250, 250, 250, 250), font=font
        )
        text_image = text_image.rotate(-90)


    elif type == 13:
        # 间隔棕黑
        text_size = 70
        font = ImageFont.truetype(SmileySans_Oblique, size=text_size)
        text_width = draw.textlength(text, font=font)
        past_x = int(w / 4)
        past_y = int(h / 2.8)
        text_draw.text(
            xy=(past_x, past_y), text=text, fill=(40, 40, 40, 250), font=font
        )
        text_image = text_image.rotate(-90)


    elif type == 14:
        # 黄
        text_size = 80
        font = ImageFont.truetype(SmileySans_Oblique, size=text_size)
        text_width = draw.textlength(text, font=font)
        past_x = int((w - text_width - text_width / 4) / 2)
        past_y = int((h - text_size - text_size - text_size / 1.5) / 2)
        text_draw.text(
            xy=(past_x, past_y), text=text, fill=(10, 10, 10, 255), font=font
        )
        # 旋转文字
        text_image = text_image.rotate(90)
        
    # 将画布添加到照片上
    image.paste(text_image, (0, 0), text_image)
    image.save(Filmkey.photo_cache_path+"/roll" + str(type) + ".png")
    roll_grey_create(image,type)
    return image


def roll_grey_create(image,type):
    # 将彩色图像转换为灰度图像
    gray_img = image.convert('LA')
    gray_img.save(Filmkey.photo_cache_path+"/grey" + str(type) + ".png")  