/**
 * BrightnessController 类用于控制应用程序的屏幕亮度。
 */
package fullscreenhelper;

import android.app.Activity;
import android.view.Window;
import android.view.WindowManager;

/**
 * BrightnessController 类提供了一个静态方法来设置应用程序的屏幕亮度。
 */
public class BrightnessController {
    /**
     * 设置应用程序的屏幕亮度。
     *
     * @param activity Activity 对象，用于访问窗口属性。
     * @param brightnessValue 亮度值，-1 表示使用系统默认亮度，其他值当前无效。
     */
    public static void setAppScreenBrightness(Activity activity, int brightnessValue) {
        // 获取当前活动的窗口对象
        Window window = activity.getWindow();
        // 获取当前窗口的属性
        WindowManager.LayoutParams lp = window.getAttributes();

        // 如果亮度值为 -1，使用系统默认亮度
        if (brightnessValue == -1) {
            lp.screenBrightness = WindowManager.LayoutParams.BRIGHTNESS_OVERRIDE_NONE;
        } else {
            // 当前其他亮度值设置为 100% 亮度
            lp.screenBrightness = 1f;
        }
        // 应用修改后的窗口属性
        window.setAttributes(lp);
    }
}