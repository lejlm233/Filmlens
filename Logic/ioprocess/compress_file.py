import os
import zipfile

def compress_to_zip(archive_name, *paths):
    """
    压缩文件
    """
    with zipfile.ZipFile(archive_name, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for path in paths:
            if os.path.isdir(path):
                # 如果是目录，则递归添加该目录下的所有文件
                for root, dirs, files in os.walk(path):
                    for file in files:
                        file_path = os.path.join(root, file)
                        # 在压缩文件中的相对路径
                        arcname = os.path.relpath(file_path, os.path.dirname(path))
                        zipf.write(file_path, arcname=arcname)
            elif os.path.isfile(path):
                # 如果是文件，则直接添加
                zipf.write(path, os.path.basename(path))
            else:
                pass



def unzip_file(zip_file_path, extract_to):
    """
    解压文件
    """
    with zipfile.ZipFile(zip_file_path, 'r') as zip_ref:
        zip_ref.extractall(extract_to)