# 配置颜色


def get_theme_color(*args):
    # 获取主题颜色列表
    # 如果存在第二个数输入，那么第二个数就是透明度，那就是要输出rgba形式，否则直接输出16进制的rgb
    selected_color = args[0]  # 获取的颜色
    value = 1
    if value == 1:

        color_dect = {
            "bg_color": "181818",
            "first_color": "212121",
            "second_color": "2f2f2f",
            "third_color": "333333",
            "active_color": "1b813e",
            "inactive_color": "0f2540",
            "active_bg_color": "fccd11",
            "white_color": "dadada",
            "icon_color": "1b813e",
            "text_color": "fffcca",
            "shadow_color": "111111",
            "warning_color": "e83015",
            "white": "ffffff",
            "black":"000000",
            "simple_black":"2f2f2f",
            "simple_white":"f7f7f7",
            "日落黄":"fe6000",
            "冷色调":"3387fb",
            "冰霜白":"05e2fc",
            "嫩肤色":"febfd0",
            "水光肌":"fee205",
            "丁香紫":"fd35f8",
            "罗兰紫":"8120fb",
        }
    if selected_color in color_dect:
        color = color_dect[selected_color]
        if len(args) > 1:
            alpha = float(args[1])
            hex_value = color_dect[selected_color]
            rgb_ints = [int(hex_value[i : i + 2], 16) for i in (0, 2, 4)]
            rgb = tuple(round(channel / 255.0, 3) for channel in rgb_ints)
            color = (*rgb, alpha)
        return color
