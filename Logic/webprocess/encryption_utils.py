# 本地账号密码加密使用
# 使用 PBKDF2 + AES-256-GCM 加密，安全性远高于简单XOR

import os
import json
import base64
import hashlib
import secrets
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes


# PBKDF2 迭代次数，越高越安全但越慢，100000是推荐值
PBKDF2_ITERATIONS = 100000
# AES-256 密钥长度（32字节 = 256位）
KEY_LENGTH = 32
# 盐值长度
SALT_LENGTH = 16
# nonce长度（GCM模式推荐12字节）
NONCE_LENGTH = 12


def generate_key(uuid: str, salt: bytes) -> bytes:
    """
    使用PBKDF2从UUID生成加密密钥
    
    Args:
        uuid (str): 设备UUID
        salt (bytes): 盐值
        
    Returns:
        bytes: 32字节密钥
    """
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=KEY_LENGTH,
        salt=salt,
        iterations=PBKDF2_ITERATIONS,
    )
    return kdf.derive(uuid.encode("utf-8"))


def encrypt_data(data: str, key: bytes) -> str:
    """
    使用AES-256-GCM加密数据
    
    Args:
        data (str): 要加密的数据
        key (bytes): 32字节加密密钥
        
    Returns:
        str: base64编码的加密数据（包含nonce和tag）
    """
    # 生成随机nonce
    nonce = secrets.token_bytes(NONCE_LENGTH)
    
    # 创建AESGCM加密器
    aesgcm = AESGCM(key)
    
    # 加密数据（GCM模式自动附加认证标签）
    encrypted = aesgcm.encrypt(nonce, data.encode("utf-8"), None)
    
    # 组合nonce和加密数据，然后base64编码
    result = base64.b64encode(nonce + encrypted).decode("utf-8")
    return result


def decrypt_data(encrypted_data: str, key: bytes) -> str:
    """
    使用AES-256-GCM解密数据
    
    Args:
        encrypted_data (str): base64编码的加密数据
        key (bytes): 32字节解密密钥
        
    Returns:
        str: 解密后的数据
        
    Raises:
        Exception: 解密失败时抛出异常
    """
    # 解码base64
    encrypted_bytes = base64.b64decode(encrypted_data.encode("utf-8"))
    
    # 提取nonce（前12字节）
    nonce = encrypted_bytes[:NONCE_LENGTH]
    ciphertext = encrypted_bytes[NONCE_LENGTH:]
    
    # 创建AESGCM解密器
    aesgcm = AESGCM(key)
    
    # 解密数据
    decrypted = aesgcm.decrypt(nonce, ciphertext, None)
    
    return decrypted.decode("utf-8")


def save_credentials_locally(username: str, password: str, uuid: str, app_cache_directory_path: str, login_timestamp: int = 0, pro_activate: bool = False) -> bool:
    """
    将账号密码基于UUID加密保存到本地文件
    
    Args:
        username (str): 用户名
        password (str): 密码
        uuid (str): 设备UUID
        app_cache_directory_path (str): 应用缓存目录路径
        login_timestamp (int): 登录时间戳（毫秒）
        pro_activate (bool): PRO 会员是否激活
        
    Returns:
        bool: 保存是否成功
    """
    try:
        # 构建保存路径（使用更安全的文件名）
        credentials_file = os.path.join(app_cache_directory_path, ".user_credentials.dat")
        
        # 准备要保存的数据
        credentials = {
            "username": username,
            "password": password,
            "login_timestamp": login_timestamp,
            "pro_activate": pro_activate
        }
        credentials_json = json.dumps(credentials)
        
        # 生成随机盐值
        salt = secrets.token_bytes(SALT_LENGTH)
        
        # 生成密钥
        key = generate_key(uuid, salt)
        
        # 加密凭据
        encrypted_data = encrypt_data(credentials_json, key)
        
        # 组合盐值和加密数据
        stored_data = base64.b64encode(salt).decode("utf-8") + ":" + encrypted_data
        
        # 写入文件
        with open(credentials_file, 'w') as f:
            f.write(stored_data)
            
        # 不再输出敏感信息到日志
        return True
        
    except Exception as e:
        # 错误信息不包含敏感数据
        print(f"保存凭据失败")
        return False


def load_saved_credentials(uuid: str, app_cache_directory_path: str) -> tuple:
    """
    从本地文件加载并解密已保存的账号密码
    
    Args:
        uuid (str): 设备UUID
        app_cache_directory_path (str): 应用缓存目录路径
        
    Returns:
        tuple: (username, password, login_timestamp, pro_activate) 或 (None, None, None, None) 如果没有找到或出错
    """
    try:
        credentials_file = os.path.join(app_cache_directory_path, ".user_credentials.dat")
        
        if not os.path.exists(credentials_file):
            return None, None, None, None
            
        # 读取加密的凭据
        with open(credentials_file, 'r') as f:
            stored_data = f.read()
            
        # 分离盐值和加密数据
        parts = stored_data.split(":", 1)
        if len(parts) != 2:
            return None, None, None, None
            
        salt = base64.b64decode(parts[0].encode("utf-8"))
        encrypted_data = parts[1]
        
        # 生成密钥
        key = generate_key(uuid, salt)
        
        # 解密凭据
        credentials_json = decrypt_data(encrypted_data, key)
        
        # 解析JSON
        credentials = json.loads(credentials_json)
        
        username = credentials.get("username")
        password = credentials.get("password")
        login_timestamp = credentials.get("login_timestamp", 0)
        pro_activate = credentials.get("pro_activate", False)
        return username, password, login_timestamp, pro_activate
        
    except Exception as e:
        # 错误信息不包含敏感数据
        print(f"加载凭据失败")
        return None, None, None, None


def clear_saved_credentials(app_cache_directory_path: str) -> bool:
    """
    清除本地保存的账号密码
    
    Args:
        app_cache_directory_path (str): 应用缓存目录路径
        
    Returns:
        bool: 清除是否成功
    """
    try:
        credentials_file = os.path.join(app_cache_directory_path, ".user_credentials.dat")
        
        if os.path.exists(credentials_file):
            # 安全删除：先覆写再删除
            file_size = os.path.getsize(credentials_file)
            with open(credentials_file, 'wb') as f:
                f.write(os.urandom(file_size))
            os.remove(credentials_file)
            return True
        else:
            return True
            
    except Exception as e:
        print(f"清除凭据失败")
        return False
