import os
import requests
from datetime import datetime, timezone
import time
from jnius import autoclass, cast
import Logic.filmkey as Filmkey  # 临时存放
from Logic.webprocess.encryption_utils import (
    save_credentials_locally,
    load_saved_credentials,
    clear_saved_credentials
)
import Logic.config as AppConfig

def get_timestamp():
    # 获取13位时间戳
    current_timestamp = time.time()
    # 转换成毫秒级时间戳
    timestamp_milliseconds = int(current_timestamp * 1000)
    return timestamp_milliseconds


def calculate_days_difference(start_timestamp, end_timestamp):
    # 转换为datetime对象
    if start_timestamp == 0 or end_timestamp == 0:
        return 0
    timestamp1 = int(start_timestamp) / 1000
    timestamp2 = int(end_timestamp) / 1000
    utc_datetime1 = datetime.fromtimestamp(timestamp1, tz=timezone.utc)
    utc_datetime2 = datetime.fromtimestamp(timestamp2, tz=timezone.utc)
    # 计算时间差
    time_difference = utc_datetime2 - utc_datetime1
    # 提取相差的天数
    days_difference = time_difference.days
    return days_difference


def timestamp_to_date(timestamp):
    """12位毫秒级时间戳转换为日期字符串，只保留到天"""
    try:
        # 将12位毫秒级时间戳转换为秒级时间戳
        seconds = timestamp / 1000
        # 使用datetime模块获取日期
        date_obj = datetime.fromtimestamp(seconds)
        # 格式化日期，只保留到天
    except:
        return 0
    return date_obj.date().isoformat()


def get_pro_requests(uuid, model):
    """
    会返回激活状态，开始时间，结束时间/status,start_time,end_time
    """
    # 定义URL
    url = AppConfig.API_PRO_STATUS + "?uuid=" + uuid + "&model=" + model

    try:
        # 发送GET请求
        response = requests.get(url)
        # 检查请求是否成功（HTTP状态码200表示成功）
        if response.status_code == 200:
            content = response.json()
            # 检查 "result" 和 "data" 是否存在且 "data" 不为空
            if (
                "result" in content
                and "data" in content["result"]
                and content["result"]["data"]
            ):
                data = content["result"]["data"][0]
                status = data.get("activate", None)
                start_time = data.get("start_time", None)
                end_time = data.get("end_time", None)
                return status, start_time, end_time
            else:
                return False, 0, 0

        else:
            return False, 0, 0
    except requests.exceptions.RequestException:
        return False, 0, 0


async def up_pro_uuid(uuid, model, out_trade_no):
    # 更新uuid
    # 定义URL
    url = AppConfig.API_PRO_UUID_UPDATE + "?uuid=" + uuid + "&model=" + model + "&out_trade_no=" + out_trade_no

    try:
        # 发送GET请求
        response = requests.get(url)
        # 检查请求是否成功（HTTP状态码200表示成功）
        if response.status_code == 200:
            content = response.json()
            if "result" in content:
                return True
            return False
        else:
            return False
    except requests.exceptions.RequestException:
        return False


def check_local_pro(file_path, uuid, model):
    status = False
    start_time = 0
    end_time = 0
    check_time = 0
    current_timestamp = get_timestamp()
    
    # 使用哈希后的文件名，避免泄露UUID
    import hashlib
    safe_name = hashlib.sha256(uuid.encode()).hexdigest()[:16]
    check_file = os.path.join(file_path, f".pro_status_{safe_name}")
    # 检查文件是否存在

    if not os.path.exists(check_file):
        status, start_time, end_time = get_pro_requests(uuid, model)
        # 如果文件不存在，创建并写入内容
        with open(check_file, "w") as file:
            string = (
                str(status)
                + "."
                + str(start_time)
                + "."
                + str(end_time)
                + "."
                + str(current_timestamp)
            )
            file.write(string)
        return status, start_time, end_time

    with open(check_file, "r") as file:
        content = file.read()
        
    if len(content) < 2:
        start_time = 0
        end_time = 0
        check_time = 0
        return False, start_time, end_time
    

    list = content.split(".")
    status = list[0]
    start_time = int(list[1])
    end_time = int(list[2])
    check_time = int(list[3])

    if status == "True":
        check_day = calculate_days_difference(check_time, current_timestamp)
        status = True
        
        if check_day > 1:
            status, start_time, end_time = get_pro_requests(uuid, model)
            with open(check_file, "w") as file:
                string = (
                    str(status)
                    + "."
                    + str(start_time)
                    + "."
                    + str(end_time)
                    + "."
                    + str(current_timestamp)
                )
                file.write(string)
    else:
        status = False
    return status, start_time, end_time


def up_local_pro(file_path, uuid, status, start_time, end_time):
    import hashlib
    safe_name = hashlib.sha256(uuid.encode()).hexdigest()[:16]
    chacke_file = os.path.join(file_path, f".pro_status_{safe_name}")
    current_timestamp = get_timestamp()
    with open(chacke_file, "w") as file:
        string = (
            str(status)
            + "."
            + str(start_time)
            + "."
            + str(end_time)
            + "."
            + str(current_timestamp)
        )
        file.write(string)


def get_pro_plan():
    #获取订阅计划的价格
    url = AppConfig.API_PRO_PLAN
    try:
        # 发送GET请求
        response = requests.get(url)
        # 检查请求是否成功（HTTP状态码200表示成功）
        if response.status_code == 200:
            content = response.json()
            month_price = content.get("monthPrices")
            year_price = content.get("yearPrices")
            month_price = month_price / 100
            year_price = year_price / 100
            return month_price, year_price
        else:
            return None, None
    except requests.exceptions.RequestException:
        return None, None
    
    
    
def get_version(version):
    # 获取最新版本检查
    url = AppConfig.API_VERSION_CHECK
    try:
        response = requests.get(url)
        if response.status_code == 200:
            content = response.json()
            latest_version = content.get("version", None)
            latest_url = content.get("url", None)
            log_text = content.get("log_text", None)
    except requests.exceptions.RequestException:
        return False, None, None

    if not latest_version:
        return False, None, None

    # 手动拆分版本号进行比较，例如 "1.2.3" -> [1, 2, 3]
    def parse_version(v):
        return list(map(int, v.split('.')))

    try:
        current = parse_version(version)
        latest = parse_version(latest_version)
    except ValueError:
        return False, None, None

    if latest <= current:
        return False, None, None

    return True, latest_url, log_text




"""登录和注册相关代码"""

def login(username, password, uuid):
    """
    用户登录功能
    
    Args:
        username (str): 用户名
        password (str): 密码
        uuid (str): 设备UUID
        
    Returns:
        dict: 包含登录结果的字典
    """
    url = AppConfig.API_LOGIN
    json_data = {
        'username': username,
        'password': password,
        'uuid': uuid
    }
    
    headers = {'Content-Type': 'application/json'}
    
    try:
        # 发送POST请求
        response = requests.post(url, json=json_data, headers=headers)
        
        # 检查请求是否成功
        if response.status_code == 200:
            # 解析JSON响应
            content = response.json()
            
            # 根据云函数返回结构解析
            code = content.get('code', -1)
            message = content.get('message', '')
            
            # 根据不同的状态码处理不同情况
            if code == 0:  # 登录成功
                data = content.get('data', {})
                username_returned = data.get('username')
                activate = data.get('activate')
                uuid_returned = data.get('uuid')
                uuid_list = data.get('uuid_list', [])
                
                Filmkey.login_status = True # 设置登录状态为已登录
                Filmkey.username = username_returned
                Filmkey.pro_activate = activate 
                
                # 基于UUID加密保存账号密码到本地文件
                current_timestamp = get_timestamp()
                Filmkey.login_timestamp = current_timestamp  # 保存到 filmkey
                save_credentials_locally(username, password, uuid, Filmkey.app_cache_directory_path, current_timestamp, Filmkey.pro_activate)
                
                return {
                    'success': True,
                    'code': code,
                    'message': message,
                    'data': {
                        'username': username_returned,
                        'activate': activate,
                        'uuid': uuid_returned,
                        'uuid_list': uuid_list
                    }
                }
                
            elif code == 400:  # 参数校验失败
                return {
                    'success': False,
                    'code': code,
                    'message': message,
                    'error_type': 'validation_error'
                }
                
            elif code == 401:  # 用户不存在或密码错误
                return {
                    'success': False,
                    'code': code,
                    'message': message,
                    'error_type': 'authentication_error'
                }
                
            elif code == 403:  # 设备数量超限
                return {
                    'success': False,
                    'code': code,
                    'message': message,
                    'error_type': 'device_limit_error'
                }
                
            elif code == 500:  # 服务器内部错误
                return {
                    'success': False,
                    'code': code,
                    'message': message,
                    'error_type': 'server_error'
                }
                
            else:  # 其他未知错误
                return {
                    'success': False,
                    'code': code,
                    'message': message,
                    'error_type': 'unknown_error'
                }
                
        else:
            return {
                'success': False,
                'code': response.status_code,
                'message': f'HTTP错误: {response.status_code}',
                'error_type': 'http_error'
            }
            
    except requests.exceptions.RequestException:
        return {
            'success': False,
            'code': -1,
            'message': '网络请求错误',
            'error_type': 'network_error'
        }
    except Exception:
        return {
            'success': False,
            'code': -1,
            'message': '解析错误',
            'error_type': 'parse_error'
        }
    
    
# ... existing code ...
def auto_login(uuid, app_cache_directory_path):
    """
    自动登录功能（支持离线登录，一天内无需重新登录）
    
    Args:
        uuid (str): 设备 UUID
        app_cache_directory_path (str): 应用缓存目录路径
        
    Returns:
        dict: 登录结果字典，如果没有保存的凭据则返回 None
    """
    import socket
    
    # 尝试加载保存的凭据
    username, password, saved_timestamp, saved_pro_activate = load_saved_credentials(uuid, app_cache_directory_path)
    
    # 如果没有保存的凭据，返回 None
    if username is None or password is None:
        return None

    # 先检查网络连接
    try:
        socket.setdefaulttimeout(2)
        socket.socket(socket.AF_INET, socket.SOCK_STREAM).connect((AppConfig.API_CONNECTIVITY_HOST, AppConfig.API_CONNECTIVITY_PORT))
        has_network = True
    except:
        has_network = False

    if has_network:
        # 有网络连接，直接尝试在线登录
        return login(username, password, uuid)
    else:
        # 没有网络连接，根据上次登录时间决定如何处理
        current_time = get_timestamp()
        one_day_ms = 24 * 60 * 60 * 1000  # 一天的毫秒数
        
        if saved_timestamp and (current_time - saved_timestamp) < one_day_ms:
            # 上次登录未超过一天，保持现状
            # 恢复登录状态和 PRO 会员状态（使用上次保存的状态）
            Filmkey.username = username
            Filmkey.login_status = True
            Filmkey.login_timestamp = saved_timestamp
            Filmkey.pro_activate = saved_pro_activate if saved_pro_activate is not None else False
            
            return {
                'success': True,
                'code': 0,
                'message': '离线登录成功（使用上次登录状态）',
                'data': {
                    'username': username,
                    'activate': Filmkey.pro_activate,
                    'uuid': uuid,
                    'uuid_list': []
                }
            }
        else:
            # 没有网络且上次登录已超过一天，恢复基础状态（PRO会员失效）
            # 只恢复基础登录状态，PRO 会员失效
            Filmkey.username = username
            Filmkey.login_status = True
            Filmkey.login_timestamp = saved_timestamp
            Filmkey.pro_activate = False  # 超时后禁用 PRO
            
            return {
                'success': True,
                'code': 0,
                'message': '离线模式（PRO 会员已过期）',
                'data': {
                    'username': username,
                    'activate': False,  # PRO 不可用
                    'uuid': uuid,
                    'uuid_list': []
                }
            }
# ... existing code ...


def signup(username, password, uuid):
    """
    用户注册功能
    
    Args:
        username (str): 用户名
        password (str): 密码
        uuid (str): 设备UUID
        
    Returns:
        dict: 包含登录结果的字典
    """
    url = AppConfig.API_SIGNUP
    json_data = {
        'username': username,
        'password': password,
        'uuid': uuid
    }
    
    headers = {'Content-Type': 'application/json'}
    
    try:
        # 明确指定JSON格式
        response = requests.post(url, json=json_data, headers=headers)
        
        # 检查请求是否成功
        if response.status_code == 200:
            # 解析JSON响应
            content = response.json()
            
            # 根据云函数返回结构解析
            code = content.get('code', -1)
            message = content.get('message', '')
            
            # 根据不同的状态码处理不同情况
            if code == 0:  # 注册成功
                data = content.get('data', {})
                username_returned = data.get('username')
                uuid_list = data.get('uuid_list', [])
                signup_time = data.get('signup_time')
                
                return {
                    'success': True,
                    'code': code,
                    'message': message,
                    'data': {
                        'username': username_returned,
                        'uuid_list': uuid_list,
                        'signup_time': signup_time
                    }
                }
                
            elif code == 400:  # 参数校验失败
                return {
                    'success': False,
                    'code': code,
                    'message': message,
                    'error_type': 'validation_error'
                }
                
            elif code == 409:  # 用户名已存在
                return {
                    'success': False,
                    'code': code,
                    'message': message,
                    'error_type': 'user_exists'
                }
                
            elif code == 500:  # 服务器内部错误
                return {
                    'success': False,
                    'code': code,
                    'message': message,
                    'error_type': 'server_error'
                }
                
            else:  # 其他未知错误
                return {
                    'success': False,
                    'code': code,
                    'message': message,
                    'error_type': 'unknown_error'
                }
                
        else:
            return {
                'success': False,
                'code': response.status_code,
                'message': f'HTTP错误: {response.status_code}',
                'error_type': 'http_error'
            }
            
    except requests.exceptions.RequestException:
        return {
            'success': False,
            'code': -1,
            'message': '网络请求错误',
            'error_type': 'network_error'
        }
    except Exception:
        return {
            'success': False,
            'code': -1,
            'message': '解析错误',
            'error_type': 'parse_error'
        }
        
        
def delete_account(username, password, remarks):
    """
    删除用户账户功能
    
    Args:
        username (str): 用户名
        password (str): 密码
        remarks (str): 注销原因
        
    Returns:
        dict: 包含删除结果的字典
    """
    url = AppConfig.API_DELETE_ACCOUNT
    json_data = {
        'username': username,
        'password': password,
        'remarks': remarks
    }
    
    headers = {'Content-Type': 'application/json'}
    
    try:
        # 发送POST请求
        response = requests.post(url, json=json_data, headers=headers)
        
        # 检查请求是否成功
        if response.status_code == 200:
            # 解析JSON响应
            content = response.json()
            
            # 根据云函数返回结构解析
            code = content.get('code', -1)
            message = content.get('message', '')
            
            # 根据不同的状态码处理不同情况
            if code == 0:  # 注销成功
                return {
                    'success': True,
                    'code': code,
                    'message': message
                }
                
            elif code == 400:  # 参数校验失败
                return {
                    'success': False,
                    'code': code,
                    'message': message,
                    'error_type': 'validation_error'
                }
                
            elif code == 401:  # 用户不存在或密码错误
                return {
                    'success': False,
                    'code': code,
                    'message': message,
                    'error_type': 'authentication_error'
                }
                
            elif code == 500:  # 服务器内部错误
                return {
                    'success': False,
                    'code': code,
                    'message': message,
                    'error_type': 'server_error'
                }
                
            else:  # 其他未知错误
                return {
                    'success': False,
                    'code': code,
                    'message': message,
                    'error_type': 'unknown_error'
                }
                
        else:
            return {
                'success': False,
                'code': response.status_code,
                'message': f'HTTP错误: {response.status_code}',
                'error_type': 'http_error'
            }
            
    except requests.exceptions.RequestException:
        return {
            'success': False,
            'code': -1,
            'message': '网络请求错误',
            'error_type': 'network_error'
        }
    except Exception:
        return {
            'success': False,
            'code': -1,
            'message': '解析错误',
            'error_type': 'parse_error'
        }
