import os
import concurrent.futures
from kivy.clock import mainthread, Clock
from kivy.graphics import Color, Rectangle
from kivy.graphics.texture import Texture
from camera4kivy import Preview
import Logic.filmkey as Filmkey
from Logic.photoprocess.lut_parameter_process import lut_preview, lut_process_out
from Logic.photoprocess.basic_parameter_process import (
    gamma_brightness,
    gamma_adjustment,
    cut_brightness_and_saturation,
)
import numpy as np

# 预览框显示 - 优化版本
def process_sub_array_optimized(args):
    """优化的处理函数，接受打包参数以减少传递开销"""
    rgb_string, lut, params = args
    brightness, shadow, highlight, shadow_limit, highlights_limit, saturation = params
    
    # 使用整数除法替代floor_divide（更快）
    rgb_string = rgb_string // 6
    rgb_string = lut_process_out(rgb_string, lut)
    rgb_string = gamma_brightness(rgb_string, brightness)
    rgb_string = gamma_adjustment(rgb_string, shadow, highlight)
    rgb_string = cut_brightness_and_saturation(rgb_string, shadow_limit, highlights_limit, saturation)
    return rgb_string



class CameraPreview(Preview):
    preview_live = False  # 是否已经出现画面
    set_live = False      # 是否开启预览
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.analyzed_texture = None
        self.lut = lut_preview(Filmkey.set_lut)
        self.enable_analyze_frame = True
        
        # 60帧优化设置
        self.frame_counter = 0
        self.process_every_n_frames = 1  # 每帧都处理以达到60fps
        self.last_process_time = 0
        self.min_frame_interval = 0.016  # 最小间隔16.67ms (约60fps)
        
        # 预分配缓冲区
        self.processing_buffer = None
        self.result_buffer = None
        
        # 线程池状态管理
        self.thread_pool = None
        self.thread_pool_shutdown = False
        self._initialize_thread_pool()
        
        # 使用60fps定时器频率
        Clock.schedule_interval(self.analyze_filter, 0.016)  # 约60fps

    def _initialize_thread_pool(self):
        """初始化或重新初始化线程池"""
        try:
            if self.thread_pool:
                self.thread_pool.shutdown(wait=False)
        except:
            pass
        
        try:
            # 为60fps预览增加线程数
            thread_count = max(2, os.cpu_count() * 2)  # 增加线程数以处理更高帧率
            self.thread_pool = concurrent.futures.ThreadPoolExecutor(max_workers=thread_count)
            self.thread_pool_shutdown = False
        except Exception as e:
            print(f"线程池初始化失败: {e}")
            self.thread_pool = None
            self.thread_pool_shutdown = True

    def _ensure_thread_pool(self):
        """确保线程池可用"""
        if not self.thread_pool or self.thread_pool_shutdown:
            try:
                # 检查线程池是否真的关闭了
                if self.thread_pool:
                    # 尝试提交一个简单的任务来测试线程池状态
                    future = self.thread_pool.submit(lambda: None)
                    future.result(timeout=0.1)
                    # 如果没有异常，线程池仍在工作
                    self.thread_pool_shutdown = False
            except:
                # 线程池确实关闭了，需要重新初始化
                self._initialize_thread_pool()
        return self.thread_pool and not self.thread_pool_shutdown

    ####################################
    # Analyze a Frame - NOT on UI Thread
    ####################################

    def update_lut(self):
        self.lut = lut_preview(Filmkey.set_lut)

    def zoom2(self, delta_scale):
        self.preview.zoom_delta(delta_scale)

    def analyze_filter(self, dt):
        self.enable_analyze_frame = True

    def analyze_pixels_callback(self, pixels, image_size, image_pos, scale, mirror):
        """优化的像素分析回调 - 为60fps优化"""
        current_time = Clock.get_time()
        
        # 检查是否需要更新LUT
        if Filmkey.lut_change_key == 1:
            # 同步更新LUT，避免线程竞争
            self.lut = lut_preview(Filmkey.set_lut)
            Filmkey.lut_change_key = 0

        # 帧率控制和时间间隔检查 - 为60fps优化
        self.frame_counter += 1
        if (self.frame_counter % self.process_every_n_frames != 0 or 
            current_time - self.last_process_time < self.min_frame_interval):
            return

        if self.enable_analyze_frame:
            self.enable_analyze_frame = False
            self.last_process_time = current_time
            
            try:
                # 确保线程池可用
                if not self._ensure_thread_pool():
                    print("线程池不可用，跳过此帧处理")
                    self.enable_analyze_frame = True  # 允许下一帧处理
                    return
                
                # 使用预分配的缓冲区（如果尺寸匹配）
                if (self.processing_buffer is None or 
                    self.processing_buffer.shape[0] != image_size[1] or 
                    self.processing_buffer.shape[1] != image_size[0]):
                    self.processing_buffer = np.empty((image_size[1], image_size[0], 3), dtype=np.uint8)
                
                # 更高效的像素数据处理
                rgb_string = np.frombuffer(pixels, np.uint8).reshape(image_size[1], image_size[0], 4)
                self.processing_buffer[:, :, :] = rgb_string[:, :, :3]  # 避免复制
                
                # 为60fps优化：减少分割数量以降低处理延迟
                # 根据CPU核心数和图像大小动态调整分割数量
                num_splits = min(max(1, os.cpu_count()), image_size[1] // 200)  # 减少分割以提高速度
                
                # 对于较小的图像或较低的分割数，直接处理而不分割
                if num_splits <= 1:
                    # 直接处理整个图像以减少开销
                    params = (
                        Filmkey.brightness, 
                        Filmkey.shadow, 
                        Filmkey.highlight,
                        Filmkey.shadow_limit,
                        Filmkey.highlights_limit,
                        Filmkey.saturation
                    )
                    
                    # 处理整个图像
                    processed_array = self.processing_buffer // 6
                    processed_array = lut_process_out(processed_array, self.lut)
                    processed_array = gamma_brightness(processed_array, params[0])
                    processed_array = gamma_adjustment(processed_array, params[1], params[2])
                    processed_array = cut_brightness_and_saturation(
                        processed_array, params[3], params[4], params[5]
                    )
                    pixels = processed_array.tobytes()
                else:
                    # 多线程处理大图像
                    sub_arrays = np.array_split(self.processing_buffer, num_splits, axis=1)
                        
                    # 打包参数以减少传递开销
                    params = (
                            Filmkey.brightness, 
                            Filmkey.shadow, 
                            Filmkey.highlight,
                            Filmkey.shadow_limit,
                            Filmkey.highlights_limit,
                            Filmkey.saturation
                    )
                        
                    # 准备参数列表
                    process_args = [(sub_array, self.lut, params) for sub_array in sub_arrays]
                        
                    # 使用进程池映射
                    results = list(self.thread_pool.map(process_sub_array_optimized, process_args))
                    merged_array = np.concatenate(results, axis=1)
                    pixels = merged_array.tobytes()

                self.make_thread_safe(pixels, image_size)
                
            except RuntimeError as e:
                if "cannot schedule new futures after shutdown" in str(e):
                    print("检测到线程池关闭，正在重新初始化...")
                    self._initialize_thread_pool()
                    self.enable_analyze_frame = True  # 允许下一帧处理
                else:
                    print(f"运行时错误: {e}")
                    self.enable_analyze_frame = True  # 允许下一帧处理
            except Exception as e:
                print(f"帧处理错误: {e}")
                self.enable_analyze_frame = True  # 出错时允许下一帧处理

    @mainthread
    def make_thread_safe(self, pixels, size):
        """优化的线程安全纹理处理"""
        try:
            # 检查纹理是否需要重新创建
            texture_needs_update = (
                not self.analyzed_texture or
                self.analyzed_texture.size[0] != size[0] or
                self.analyzed_texture.size[1] != size[1]
            )
            
            if texture_needs_update:
                # 批量创建纹理以减少OpenGL调用
                self.analyzed_texture = Texture.create(size=size, colorfmt="rgb")
                self.analyzed_texture.flip_vertical()
            
            # 只有在相机连接时才更新纹理
            if self.camera_connected and self.analyzed_texture:
                self.analyzed_texture.blit_buffer(pixels, colorfmt="rgb")
            elif not self.camera_connected:
                self.analyzed_texture = None
                
        except Exception as e:
            print(f"纹理更新错误: {e}")
            self.analyzed_texture = None

    ################################
    # Annotate Screen - on UI Thread
    ################################
    def canvas_instructions_callback(self, texture, tex_size, tex_pos):
        """应用预览界面"""
        # texture : preview Texture
        # size    : preview Texture size (w,h)
        # pos     : location of Texture in Preview Widget (letterbox)
        # Add the analyzed image
        self.preview_live = True

        if self.set_live:
            if self.analyzed_texture:
                Color(1, 1, 1, 1)
                Rectangle(texture=self.analyzed_texture, size=tex_size, pos=tex_pos)

    def on_leave(self):
        """在页面离开时调用，确保资源被正确释放"""
        self.analyzed_texture = None
        self.preview_live = False
        self.set_live = False
        
        # 安全关闭线程池
        try:
            if self.thread_pool:
                self.thread_pool.shutdown(wait=False)
                self.thread_pool_shutdown = True
        except:
            pass
        
        # 清理缓冲区
        self.processing_buffer = None
        self.result_buffer = None

    def __del__(self):
        """析构函数确保资源释放"""
        self.on_leave()