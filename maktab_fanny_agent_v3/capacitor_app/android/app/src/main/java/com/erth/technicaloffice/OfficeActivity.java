package com.erth.technicaloffice;

import android.app.Activity;
import android.app.DownloadManager;
import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;
import android.webkit.CookieManager;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Toast;
import java.net.URLEncoder;
import static java.nio.charset.StandardCharsets.UTF_8;

/** Remote content must never inherit the Capacitor bridge. */
public class OfficeActivity extends Activity {
    private ValueCallback<Uri[]> picker;
    @Override protected void onActivityResult(int code, int result, Intent data) {
        super.onActivityResult(code,result,data);
        if(code==71 && picker!=null) {
            Uri uri=data==null ? null : data.getData();
            picker.onReceiveValue(result==RESULT_OK && uri!=null && "content".equals(uri.getScheme()) ? new Uri[]{uri} : null);
            picker=null;
        }
    }

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        WebView page=new WebView(this);
        page.getSettings().setJavaScriptEnabled(true);
        page.getSettings().setDomStorageEnabled(true);
        page.getSettings().setAllowFileAccess(false);
        page.setWebViewClient(new WebViewClient());
        setContentView(page);
        String url=getIntent().getStringExtra("origin")+"/";
        String token=getIntent().getStringExtra("token");
        getIntent().removeExtra("token");
        page.setWebChromeClient(new WebChromeClient(){
            @Override public boolean onShowFileChooser(WebView web,ValueCallback<Uri[]> cb,FileChooserParams params){
                if(!web.getUrl().startsWith(url)) return false;
                if(picker!=null)picker.onReceiveValue(null);
                picker=cb;
                Intent pick=new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("*/*");
                startActivityForResult(pick,71);
                return true;
            }
        });
        page.setDownloadListener((src,agent,disposition,mime,size)->{
            if(!src.startsWith(url+"download/") || !page.getUrl().startsWith(url))return;
            try {
                DownloadManager.Request request=new DownloadManager.Request(Uri.parse(src));
                String cookie=CookieManager.getInstance().getCookie(src);
                if(cookie!=null)request.addRequestHeader("Cookie",cookie);
                request.setNotificationVisibility(DownloadManager.Request.VISIBILITY_VISIBLE_NOTIFY_COMPLETED);
                String name=Uri.parse(src).getLastPathSegment();
                if(disposition!=null && disposition.contains("UTF-8''"))
                    name=Uri.decode(disposition.substring(disposition.indexOf("UTF-8''")+7));
                name=name.replaceAll("[^a-zA-Z0-9._-]","_");
                request.setTitle(name);
                if(android.os.Build.VERSION.SDK_INT>=29)
                    request.setDestinationInExternalPublicDir(android.os.Environment.DIRECTORY_DOWNLOADS,System.currentTimeMillis()+"-"+name);
                ((DownloadManager)getSystemService(DOWNLOAD_SERVICE)).enqueue(request);
            }catch(Exception e){Toast.makeText(this,"تعذر بدء التنزيل",Toast.LENGTH_LONG).show();}
        });
        if(token==null || token.isEmpty()) page.loadUrl(url);
        else try {
            page.postUrl(url,("token="+URLEncoder.encode(token,"UTF-8")).getBytes(UTF_8));
        } catch(Exception e) { finish(); }
    }
}
