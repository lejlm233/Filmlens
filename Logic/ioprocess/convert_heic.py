from jnius import autoclass
import Logic.filmkey as Filmkey

# 定义所需的 Java 类
File = autoclass('java.io.File')
FileOutputStream = autoclass('java.io.FileOutputStream')
BitmapFactory = autoclass('android.graphics.BitmapFactory')
Bitmap = autoclass('android.graphics.Bitmap')
BitmapCompressFormat = autoclass('android.graphics.Bitmap$CompressFormat')



# 将 HEIC 文件转换为 JPG
def convert_heic_to_jpg(heic_file_path, name):
    # 创建 File 对象
    heic_file = File(heic_file_path)
    jpg_file = File(Filmkey.photo_cache_path + '/' + name + '_heic.jpg')

    # 检查输出文件是否存在，如果存在则删除
    if jpg_file.exists():
        jpg_file.delete()

    # 使用 BitmapFactory 解码 HEIC 文件
    bitmap = BitmapFactory.decodeFile(heic_file.getAbsolutePath())

    # 如果解码成功，将 Bitmap 压缩为 JPG 格式并保存到文件
    if bitmap is not None:
        try:
            fos = FileOutputStream(jpg_file)
            bitmap.compress(BitmapCompressFormat.JPEG, 90, fos)
            fos.flush()
            fos.close()
            print(f"HEIC 文件已成功转换为 {jpg_file.getAbsolutePath()}")
            return jpg_file.getAbsolutePath()  # 返回文件路径字符串
        except Exception as e:
            print(f"转换失败: {e}")
            return None
    else:
        print("无法解码 HEIC 文件")
        return None