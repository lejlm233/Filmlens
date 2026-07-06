package openapp;


import android.content.Intent;
import android.net.Uri;
import java.net.URLEncoder;

public class OpenAlipay {

    public void openAlipayPaymentPage(android.app.Activity activity, String payLink) {
        try {
            String encodedPayLink = URLEncoder.encode(payLink, "UTF-8");
            String url = "alipays://platformapi/startapp?appId=20000067&url=" + encodedPayLink;
            Intent intent = new Intent(Intent.ACTION_VIEW, Uri.parse(url));
            intent.setPackage("com.eg.android.AlipayGphone");
            activity.startActivity(intent);
        } catch (Exception e) {
            e.printStackTrace();
        }
    }
}