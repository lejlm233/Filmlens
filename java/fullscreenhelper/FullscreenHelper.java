package fullscreenhelper;

import android.app.Activity;
import android.os.Bundle;
import android.view.View;
import android.view.Window;
import android.view.WindowManager;

/**
 * FullscreenHelper类提供了一种简便的方法来使Activity进入全屏模式.
 * 它通过隐藏状态栏和导航栏,以及调整布局参数以适应挖孔屏,实现了真正的全屏体验.
 */
public class FullscreenHelper {

    // 持有Activity引用以便操作Activity的窗口和布局
    private Activity activity;

    /**
     * 构造方法,初始化FullscreenHelper实例.
     *
     * @param activity 使用FullscreenHelper的Activity实例.
     */
    public FullscreenHelper(Activity activity) {
        this.activity = activity;
    }

    /**
     * 设置Activity为全屏模式.
     * 该方法首先获取Activity的窗口,然后设置全屏标志.
     * 接着,它获取窗口的视图,并设置系统UI选项以隐藏导航栏和状态栏.
     * 最后,它调整布局参数以适应挖孔屏.
     */
    public void setFullscreen() {
        // 获取窗口
        Window window = activity.getWindow();

        // 设置全屏标志
        window.addFlags(WindowManager.LayoutParams.FLAG_FULLSCREEN);
        window.clearFlags(WindowManager.LayoutParams.FLAG_FORCE_NOT_FULLSCREEN);

        // 获取视图
        View view = window.getDecorView();

        // 设置系统UI选项
        int uiOptions = View.SYSTEM_UI_FLAG_LAYOUT_STABLE
                | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION
                | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN
                | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
                | View.SYSTEM_UI_FLAG_FULLSCREEN
                | View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY;
        view.setSystemUiVisibility(uiOptions);

        // 设置布局参数以适应挖孔屏
        WindowManager.LayoutParams layoutParams = window.getAttributes();
        layoutParams.layoutInDisplayCutoutMode = WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_SHORT_EDGES;
        window.setAttributes(layoutParams);
    }
}