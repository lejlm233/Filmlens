from kivy.uix.anchorlayout import AnchorLayout
from kivy.uix.label import Label
from kivy.graphics import Fbo, Color, Rectangle, Scale
from kivy.properties import ColorProperty, StringProperty, ObjectProperty
from kivy.utils import platform
from threading import Thread, Event
import time
import logging

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

if platform == 'android':
    from .preview_camerax import PreviewCameraX as CameraPreview
else:
    from .preview_kivycamera import PreviewKivyCamera as CameraPreview
    from .preview_kivycamera import KivyCameraProviderInfo
    
class CameraProviderInfo():
    def get_name(self):
        if platform == 'android':
            provider = 'android'
        else:
            provider = KivyCameraProviderInfo().get_name()
        return provider

class Preview(AnchorLayout):

    ##########################################
    # Layout Properties
    ##########################################

    aspect_ratio      = StringProperty()
    orientation       = StringProperty()
    letterbox_color   = ColorProperty('black')
    filepath_callback = ObjectProperty()
    inhibit_property = False
    preview = None

    ##########################################
    # Camera Events
    ##########################################

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.anchor_x = 'center'
        self.anchor_y = 'center'
        self.label = Label()
        self.preview = CameraPreview()
        self.add_widget(self.label)
        self.add_widget(self.preview)
        self.inhibit_property = False
        for key in ['letterbox_color', 'aspect_ratio',
                    'orientation']:
            if key in kwargs:
                setattr(self, key, kwargs[key])
                if key == 'aspect_ratio':
                    self.preview.set_aspect_ratio(kwargs[key])
                if key == 'orientation':
                    self.preview.set_orientation(kwargs[key])
        self._fbo = None
        self._busy = False
        self.camera_connected = False
        self._image_available = Event()
        self.analyze_resolution = 1024
        self.auto_analyze_resolution = []
        self._scheduler_running = False
        self._scheduler_thread = None
        self._connection_state = "disconnected"  # 添加连接状态跟踪
        
        # 初始化时强制清理可能的残留状态
        self._force_cleanup()
    
    def _force_cleanup(self):
        """强制清理可能的残留状态"""
        try:
            self._image_available.clear()
            if hasattr(self, '_fbo') and self._fbo:
                self._fbo.clear()
        except:
            pass
    
    def on_orientation(self, instance, orientation):
        if self.preview and not self.inhibit_property:
            self.preview.set_orientation(orientation)

    def on_aspect_ratio(self, instance, aspect_ratio):
        if self.preview and not self.inhibit_property:
            self.preview.set_aspect_ratio(aspect_ratio)

    def on_size(self, layout, size):
        self.label.canvas.clear()
        with self.label.canvas:
            Color(*self.letterbox_color) 
            Rectangle(pos=self.pos, size=self.size)

    ##########################################
    # User Events - All Platforms
    ##########################################

    def connect_camera(self, analyze_pixels_resolution=1024,
                       enable_analyze_pixels=False, **kwargs):
        """连接相机，包含错误恢复机制"""
        logger.info(f"尝试连接相机...当前状态: {self._connection_state}")
        
        # 如果当前正在连接或已连接，则先安全断开
        if self._connection_state in ["connecting", "connected"]:
            logger.info("检测到已有连接，先断开现有连接")
            self._safe_disconnect()
            time.sleep(0.1)  # 给予一些时间确保完全断开
        
        # 强制重置所有状态
        self._force_reset()
        
        try:
            self.analyze_resolution = analyze_pixels_resolution
            self.inhibit_property = True
            self._connection_state = "connecting"
            self._fbo = None
            
            # 重置事件状态
            self._image_available.clear()
            
            self.preview.connect_camera(
                analyze_callback=self.analyze_image_callback_schedule,
                analyze_proxy_callback=self.analyze_imageproxy_callback,
                canvas_callback=self.possible_canvas_callback,
                **kwargs
            )
            
            # 只有在连接成功后再设置为已连接
            self.camera_connected = True
            
            if enable_analyze_pixels:
                self._start_image_scheduler()
            
            self._connection_state = "connected"
            logger.info("相机连接成功")
            
        except Exception as e:
            logger.error(f"连接相机失败: {e}")
            self._connection_state = "error"
            self._safe_disconnect()
            raise

    def _force_reset(self):
        """强制重置所有状态"""
        self.camera_connected = False
        self._busy = False
        self._connection_state = "disconnected"
        self._image_available.clear()
        
        if self._fbo:
            try:
                self._fbo.clear()
                self._fbo = None
            except:
                pass
        
        try:
            if hasattr(self, 'pixels'):
                delattr(self, 'pixels')
        except:
            pass

    def _safe_disconnect(self):
        """安全断开连接，确保清理所有资源"""
        logger.info("执行安全断开连接...")
        
        # 设置断开状态，让调度器尽快退出
        self.camera_connected = False
        self._connection_state = "disconnecting"
        
        # 停止调度器
        self._stop_image_scheduler()
        
        # 清理事件
        try:
            self._image_available.set()  # 唤醒可能等待的线程
            time.sleep(0.01)  # 给线程一点时间处理
            self._image_available.clear()
        except:
            pass
        
        # 断开相机连接
        if hasattr(self, 'preview') and self.preview:
            try:
                self.preview.disconnect_camera()
            except Exception as e:
                logger.warning(f"断开相机连接时出错: {e}")
        
        # 清理FBO和其他资源
        self._cleanup_resources()
        
        # 重置状态
        self.inhibit_property = False
        self._busy = False
        self._connection_state = "disconnected"
        
        logger.info("安全断开连接完成")

    def _cleanup_resources(self):
        """清理所有相关资源"""
        try:
            if hasattr(self, '_fbo') and self._fbo:
                self._fbo.clear()
                self._fbo = None
        except:
            pass
        
        try:
            if hasattr(self, 'pixels'):
                delattr(self, 'pixels')
        except:
            pass

    def _start_image_scheduler(self):
        """启动图像调度器"""
        self._stop_image_scheduler()  # 确保之前的调度器已停止
        
        # 等待旧线程完全结束
        if self._scheduler_thread and self._scheduler_thread.is_alive():
            self._scheduler_thread.join(timeout=2.0)
        
        self._scheduler_running = True
        self._scheduler_thread = Thread(target=self.image_scheduler, daemon=True, name="ImageScheduler")
        self._scheduler_thread.start()
        logger.info("图像调度器已启动")

    def _stop_image_scheduler(self):
        """停止图像调度器"""
        if self._scheduler_thread and self._scheduler_thread.is_alive():
            self._scheduler_running = False
            self._image_available.set()  # 唤醒可能等待的线程
            # 等待线程结束（最多等待1秒）
            self._scheduler_thread.join(timeout=1.0)
        self._scheduler_thread = None
        logger.info("图像调度器已停止")

    def disconnect_camera(self):
        """断开相机连接"""
        logger.info("断开相机连接...")
        self._safe_disconnect()

    def capture_screenshot(self, **kwargs):
        if self.preview:
            self.preview.capture_screenshot(**kwargs)

    def select_camera(self, camera_id):
        if self.preview:
            return self.preview.select_camera(camera_id)
        return None

    ##########################################
    # User Events - some platforms
    ##########################################

    def capture_photo(self, **kwargs):
        if self.preview:
            self.preview.capture_photo(**kwargs)

    def capture_video(self, **kwargs):
        if self.preview:
            self.preview.capture_video(**kwargs)

    def stop_capture_video(self):
        if self.preview:
            self.preview.stop_capture_video()

    ##########################################
    # User Events - Android Only
    ##########################################

    def flash(self, state=None):
        if self.preview:
            return self.preview.flash(state)
        return "off"

    def torch(self, state):
        if self.preview:
            return self.preview.torch(state)
        return "off"

    def focus(self, x, y):
        if self.preview:
            self.preview.focus(x, y)

    def zoom(self, delta_scale):
        if self.preview:
            self.preview.zoom(delta_scale)
        
    def get_exposure_state(self):
        """
        返回参数：
        compensationIndex（当前设置的曝光补偿）
        minCompensation（最小值）
        maxCompensation（最大值）
        compensationStep（步长）
        isSupported（是否支持曝光补偿）
        
        """
        if self.preview:
            return self.preview.get_exposure_state()
        return ""
        
    def exposure(self, compensation):
        if self.preview:
            self.preview.exposure(compensation)

    ##########################################
    # Data Analysis, Image Size and Schedule
    ##########################################

    def analyze_image_callback_schedule(self, texture, tpos, tscale, mirror):
        # texture : Kivy Texture with same orientation as the Preview
        # tpos   : location of texture in Preview
        # tscale : scale from oriented Texture resolution to Preview resolution
        # mirror : true if preview is mirrored
        if not self._busy and self.camera_connected:
            try:
                self._busy = True
                # Create a texture with lower resolution
                if self.auto_analyze_resolution:
                    # resolution set by the analyzer [w,h] regardless of
                    # Preview orientation or aspect ratio.
                    # If the aspect ratio is not the same the Fbo is distorted.
                    # self.scale is a two element array
                    fbo_size = self.auto_analyze_resolution
                    scale = [tscale * texture.width / fbo_size[0],
                             tscale * texture.height / fbo_size[1]]
                else:
                    # resolution is 'self.analyze_resolution' along the long edge
                    # default value is 1024
                    # Optionally set as a connect option.
                    # Value is never greater that the sensor resolution.
                    # The aspect ratio is always the same as the Preview
                    # self.scale is a scalar
                    fbo_scale = max(max(texture.size) / self.analyze_resolution, 1)
                    fbo_size = (round(texture.size[0]/fbo_scale),
                                round(texture.size[1]/fbo_scale))
                    scale = tscale * fbo_scale
                origin = (round(fbo_size[0]/2), round(fbo_size[1]/2))
                # new or resized texture
                if not self._fbo or self._fbo.size[0] != fbo_size[0] or\
                   self._fbo.size[1] != fbo_size[1]:
                    if self._fbo:
                        self._fbo.clear()
                    self._fbo = Fbo(size=fbo_size)
                self._fbo.clear()
                with self._fbo:
                    Color(1, 1, 1, 1)
                    Scale(1, -1, 1, origin=origin)
                    Rectangle(texture=texture, size=fbo_size)
                self._fbo.draw()

                # save these for self.analyze_pixels_callback()
                self.pixels = self._fbo.texture.pixels
                self.im_size = self._fbo.texture.size
                self.scale = scale  # 2 ele list , or scalar
                self.tpos = tpos
                self.mirror = mirror
                # ready
                self._image_available.set()
            except Exception as e:
                logger.error(f"分析图像调度错误: {e}")
                self._busy = False

    def image_scheduler(self):
        """
        改进的图像调度器，解决wait()可能的永久阻塞问题
        包含连接状态检查和错误恢复
        """
        logger.info("图像调度器线程启动")
        consecutive_errors = 0
        max_consecutive_errors = 10
        
        while self._scheduler_running:
            try:
                # 检查相机连接状态
                if not self.camera_connected:
                    time.sleep(0.01)
                    continue
                    
                # 使用超时等待，避免永久阻塞
                if self._image_available.wait(timeout=1.0):
                    self._image_available.clear()
                    
                    # 双重检查连接状态
                    if not self.camera_connected or not self._scheduler_running:
                        break
                    
                    # 必须传递像素而不是纹理，因为我们处于不同的线程中
                    self.analyze_pixels_callback(self.pixels, self.im_size, self.tpos,
                                               self.scale, self.mirror)
                    self._busy = False
                    consecutive_errors = 0  # 重置错误计数
                # 如果超时，继续循环检查状态
                
            except Exception as e:
                consecutive_errors += 1
                logger.error(f"图像调度器错误 ({consecutive_errors}/{max_consecutive_errors}): {e}")
                
                # 如果连续错误过多，可能需要重启调度器
                if consecutive_errors >= max_consecutive_errors:
                    logger.error("连续错误过多，停止调度器")
                    break
                    
                # 发生异常时短暂休眠，避免忙等待
                time.sleep(0.05)
                continue
        
        # 确保退出前清理事件状态
        try:
            self._image_available.clear()
        except:
            pass
            
        logger.info("图像调度器线程结束")

    def possible_canvas_callback(self, texture, tex_size, tex_pos):
        if self.camera_connected and hasattr(self, 'canvas_instructions_callback'):
            self.canvas_instructions_callback(texture, tex_size, tex_pos)

    ##########################################
    # Data Analysis Callbacks 
    ##########################################
    
    # analyze_pixels_callback()
    #
    # pixels        : Kivy Texture pixels, always RGBA
    # image_size    : size of pixels
    # image_pos     : Bottom left corner of analysis Texture inside the
    #    Preview. AKA the letterbox size plus modified aspect ratio adjustment.
    # image_scale   : Ratio between the analyzed Texture resolution and
    #    screen image resolution.
    # mirror        : True if Preview is mirrored
    
    def analyze_pixels_callback(self, pixels, image_size, image_pos,
                                image_scale, mirror):
        pass

    # canvas_instructions_callback()
    #
    # texture  : the default texture to be displayed in the Priview
    # tex_size : texture size with mirror information
    # tex_pos  : texture pos with mirror information
    def canvas_instructions_callback(self, texture, tex_size, tex_pos):
        pass

    # analyze_imageproxy_callback()
    # Android only
    #
    # image_proxy :
    #   https://developer.android.com/reference/androidx/camera/core/ImageProxy
    # image_pos   : Bottom left corner of screen image insie the Preview, the
    #    letterbox size.
    # image_scale : Scale image_proxy size to screen image size.
    # mirror      : True if Preview is mirrored
    # degrees     : clockwise rotation required to make image_proxy the same
    #    orientation as the screen.
    def analyze_imageproxy_callback(self, image_proxy, image_pos, image_scale,
                                    mirror, degrees):
        pass

    def __del__(self):
        """析构函数确保资源被正确释放"""
        try:
            self._safe_disconnect()
        except:
            pass