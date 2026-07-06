package openapp;


import android.content.Intent;
import android.net.Uri;
import java.net.URLEncoder;

public class OpenXHS {

    public void openXiaoHongShuHomePage(android.app.Activity activity,String url) {
    try {
        Intent intent = new Intent(Intent.ACTION_VIEW, Uri.parse(url));
        intent.setPackage("com.xingin.xhs"); // 小红书包名
        activity.startActivity(intent);
    } catch (Exception e) {
        e.printStackTrace();
    }
}
}