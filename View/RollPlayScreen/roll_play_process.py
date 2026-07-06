import os
import time
import concurrent.futures
from kivy.graphics.texture import Texture
from PIL import Image, ImageDraw, ImageFont
import cv2
import numpy as np
import Logic.filmkey as Filmkey
from Logic.ioprocess.data_json_process import load_local_data
from Logic.ioprocess.create_driectory import create_directories
from Logic.ioprocess.hardware_process import media_scan



async def split_image_out_texture(image):
    # 顺时针旋转图像90度
    image = image.rotate(-90, expand=True)
    # 分割图像后生成纹理
    segments_textures = []
    # 获取图片的实际尺寸
    original_width, original_height = image.width, image.height
    
    # 设定最大宽度为10000
    max_segment_height = 10000
    # 计算分割的段数
    segments_count = (original_height + max_segment_height - 1) // max_segment_height
    
    for i in range(segments_count):
        start = i * max_segment_height
        # 计算当前段的实际高度，确保不超过原图高度
        end = min(start + max_segment_height, original_height)
        
        # 裁剪图像
        segment_pil_image = image.crop((0, start, original_width, end))
        
        # 将Pillow图片转换回Kivy的Texture
        segment_texture = Texture.create(size=(segment_pil_image.width, segment_pil_image.height), colorfmt='rgba')
        segment_texture.blit_buffer(segment_pil_image.tobytes(), colorfmt='rgba', bufferfmt='ubyte')
        # 翻转纹理的Y轴坐标
        segment_texture.flip_vertical()
        # segments_textures列表来存储分割后的纹理
        segments_textures.append(segment_texture)
    
    return segments_textures

async def load_photo_roll(roll_top_path, image_cache_list):
    # 输入验证
    if not isinstance(roll_top_path, str) or not roll_top_path:
        raise ValueError("roll_top_path must be a non-empty string")
    if not isinstance(image_cache_list, list) or not image_cache_list:
        raise ValueError("image_cache_list must be a non-empty list")

    try:
        # 打开图片，添加异常处理
        roll_top = Image.open(roll_top_path)
    except IOError as e:
        print(f"Error opening image: {e}")
        return None

    total_body_width = 0
    # 初始化累计宽度为roll_top的宽度
    cumulative_width = roll_top.width

    for roll_body in image_cache_list:
        # 验证是否为Image对象
        if not isinstance(roll_body, Image.Image):
            raise TypeError("All elements in image_cache_list must be PIL Image objects")
        
        body_width = roll_body.width
        total_body_width += body_width

    # 初始化一个空的组合图片，大小为roll_top加上所有roll_body的宽度
    combined_image = Image.new('RGBA', (roll_top.width + total_body_width, roll_top.height))

    # 将roll_top粘贴到新图片的左边
    combined_image.paste(roll_top, (0, 0))

    # 拼接roll_body
    for roll_body in image_cache_list:
        # 在roll_top右侧依次粘贴roll_body
        body_width = roll_body.width

        # 在累计宽度基础上粘贴当前roll_body
        combined_image.paste(roll_body, (cumulative_width, 0))
        # 更新累计宽度以备下次循环使用
        cumulative_width += body_width

    return combined_image


async def place_image_on_top(roll_body, image_a,num,filmname):
    style_list = load_local_data("rollplay_data")
    for item in style_list:
        name = item.get("name")
        if name == Filmkey.set_rollplay:
            font_name = item.get("font")
            rgba = tuple(item.get("rgba"))
            text_size = item.get("text_size")
            text_top = item.get("text_top")
            text_left = item.get("text_left")
            num_top = item.get("num_top")
            num_left = item.get("num_left")
     
    fonts_path =os.path.join(Filmkey.fonts_path,font_name+".ttf")
    font = ImageFont.truetype(fonts_path, text_size)  # 设置字体
    icon_fonts_path =os.path.join(Filmkey.fonts_path,"SourceHanSans-Regular.ttf")
    icon_font = ImageFont.truetype(icon_fonts_path, text_size) 

    # 获取图片B的尺寸
    b_width, b_height = roll_body.size
    
    # 调整图片A的高度并保持宽高比
    a_width, a_height = image_a.size
    scale_ratio = 870.0 / a_height
    new_a_width = int(a_width * scale_ratio)
    image_a_resized = image_a.resize((new_a_width, 870))
    
    top = (b_height - 870) // 2   
    if text_left ==0:
        text_left = 180
    else:
        text_left = (roll_body.width-text_left)//2
    if num_left ==0:
        text_num_left = 130
    else:
        text_num_left  = (roll_body.width-num_left)//2
    
    # 计算图片A的高宽比
    ratio = a_height / a_width
    # 判断高宽比是否为6:18
    if ratio <= 0.34:
        image_c = Image.new(roll_body.mode,(2 * b_width, b_height), roll_body.getpixel((0,0)))
        # 计算图片A应该放置的位置，以使其在图片B上居中
        left = (image_c.width - new_a_width) // 2 
        for i in range(2):
            image_c.paste(roll_body, (i * b_width, 0))
            
            draw_text = ImageDraw.Draw(image_c)
            width_2 = 1361  #第二张的位置
            draw_text.text((100+i*width_2, text_top), "▶", font=icon_font, fill=rgba)  # 文字内容、字体、颜色
            
            draw_text = ImageDraw.Draw(image_c)
            width_2 = 1361  #第二张的位置
            draw_text.text((text_left+i*width_2, text_top), filmname, font=font, fill=rgba)  # 文字内容、字体、颜色
            
            text_num = str(num)
            draw_num = ImageDraw.Draw(image_c)
            width_2 = 1361  #第二张的位置
            draw_num.text((text_num_left +i*width_2, num_top), text_num, font=font, fill=rgba)  # 文字内容、字体、颜色
            num +=1
        num -=1
    else:
        # 创建一个新的图片C，其尺寸与图片B相同
        image_c = Image.new(roll_body.mode, roll_body.size, roll_body.getpixel((0,0)))
        # 计算图片A应该放置的位置，以使其在图片B上居中
        left = (b_width - new_a_width) // 2
        # 在图片C上粘贴图片B
        image_c.paste(roll_body, (0, 0))
        
        draw_text = ImageDraw.Draw(image_c)
        draw_text.text((100, text_top), "▶", font=icon_font, fill=rgba)  # 文字内容、字体、颜色
        
        draw_text = ImageDraw.Draw(image_c)
        draw_text.text((text_left, text_top), filmname, font=font, fill=rgba)  # 文字内容、字体、颜色
        
        text_num = str(num)
        draw_num = ImageDraw.Draw(image_c)
        draw_num.text((text_num_left , num_top), text_num, font=font, fill=rgba)  # 文字内容、字体、颜色

        # 在图片C上粘贴已调整大小且居中的图片A
    image_c.paste(image_a_resized, (left, top))

    return image_c,num



def open_and_append_image(idx, image_path):
    iamge_open = Image.open(image_path)
    a_width, a_height = iamge_open.size
    if a_width < a_height:
        # 将PIL图像转换为NumPy数组
        image_a_np = np.array(iamge_open)
        image_a_rotated  = cv2.flip(cv2.transpose(image_a_np), 0)
        iamge_open = Image.fromarray(image_a_rotated)
    return idx, iamge_open

async def create_roll_list_process(save,files_list,filmname,roll_name):
    roll_body_path = os.path.join(Filmkey.rollplay_style_path,"body_"+ Filmkey.set_rollplay + ".png")
    roll_body = Image.open(roll_body_path)
    
    image_open_list = []
    image_cache_list = []
    # 创建一个队列来存储已打开图片的对象及其对应的索引
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
        future_to_index = {executor.submit(open_and_append_image, idx, os.path.join(Filmkey.lowphoto_path, image)): idx for idx, image in enumerate(files_list)}

        # 按照原始顺序添加到 image_open_list
        image_open_list = [None] * len(files_list)
        for future in concurrent.futures.as_completed(future_to_index):
            idx = future_to_index[future]
            try:
                image_open = future.result()
                image_open_list[idx] = image_open[1]
            except Exception as exc:
                print(f"Failed to open image at index {idx}: {exc}")
    
    num = 1
    for image_open in image_open_list:
        image,num = await place_image_on_top(roll_body, image_open,num,filmname)
        image_cache_list.append(image)
        num += 1
    roll_top_path = os.path.join(Filmkey.rollplay_style_path,"top_"+ Filmkey.set_rollplay + ".png")
    combined_image = await load_photo_roll(roll_top_path,image_cache_list)

    if save:
        # 保存最终拼接后的图片
        timestr = time.strftime("%Y%m%d_%H%M%S")  # 获取当前时间
        save_name = "{}_{}_{}.png".format(
        timestr, filmname, roll_name
        )  # 实际保存照片的名字
        create_directories(Filmkey.roll_out_path)
        photo_path = os.path.join(Filmkey.roll_out_path, save_name)  
        combined_image.save(photo_path)
        # 告诉系统更新相册
        media_scan(photo_path)
        return True
    else:
        segments_textures = await split_image_out_texture(combined_image)
        return segments_textures

