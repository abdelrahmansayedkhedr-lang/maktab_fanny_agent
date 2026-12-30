package com.erth.technicaloffice;

import android.content.Intent;
import android.content.SharedPreferences;
import android.security.keystore.KeyGenParameterSpec;
import android.security.keystore.KeyProperties;
import android.util.Base64;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.CapacitorPlugin;
import java.net.URI;
import java.security.KeyStore;
import javax.crypto.Cipher;
import javax.crypto.KeyGenerator;
import javax.crypto.SecretKey;
import javax.crypto.spec.GCMParameterSpec;
import static java.nio.charset.StandardCharsets.UTF_8;

@CapacitorPlugin(name="Office")
public class OfficePlugin extends Plugin {
    private static final String ALIAS="erth.office";
    private SecretKey key() throws Exception {
        KeyStore store=KeyStore.getInstance("AndroidKeyStore");
        store.load(null);
        if(store.containsAlias(ALIAS)) return (SecretKey)store.getKey(ALIAS,null);
        KeyGenerator gen=KeyGenerator.getInstance("AES","AndroidKeyStore");
        gen.init(new KeyGenParameterSpec.Builder(ALIAS,KeyProperties.PURPOSE_ENCRYPT|KeyProperties.PURPOSE_DECRYPT)
            .setBlockModes("GCM").setEncryptionPaddings("NoPadding").build());
        return gen.generateKey();
    }

    @PluginMethod public void clear(PluginCall call) {
        getContext().getSharedPreferences(ALIAS,0).edit().clear().apply();
        android.webkit.CookieManager.getInstance().removeAllCookies(null);
        call.resolve();
    }

    @PluginMethod public void launch(PluginCall call) {
        try {
            String origin=call.getString("origin","");
            URI uri=URI.create(origin);
            if(uri.getHost()==null || uri.getUserInfo()!=null || uri.getQuery()!=null ||
               uri.getFragment()!=null || !uri.getPath().isEmpty() ||
               !("https".equals(uri.getScheme()) || ("http".equals(uri.getScheme()) &&
               uri.getHost().matches("(127[.]|10[.]|192[.]168[.]|172[.](1[6-9]|2[0-9]|3[01])[.])[0-9.]+"))))
                throw new IllegalArgumentException();
            SharedPreferences prefs=getContext().getSharedPreferences(ALIAS,0);
            String token=call.getString("token","");
            Cipher cipher=Cipher.getInstance("AES/GCM/NoPadding");
            if(!token.isEmpty()) {
                cipher.init(Cipher.ENCRYPT_MODE,key());
                cipher.updateAAD(origin.getBytes(UTF_8));
                prefs.edit().putString("origin",origin)
                    .putString("iv",Base64.encodeToString(cipher.getIV(),Base64.NO_WRAP))
                    .putString("data",Base64.encodeToString(cipher.doFinal(token.getBytes(UTF_8)),Base64.NO_WRAP)).apply();
            } else if(origin.equals(prefs.getString("origin",null))) {
                byte[] iv=Base64.decode(prefs.getString("iv",""),Base64.DEFAULT);
                cipher.init(Cipher.DECRYPT_MODE,key(),new GCMParameterSpec(128,iv));
                cipher.updateAAD(origin.getBytes(UTF_8));
                token=new String(cipher.doFinal(Base64.decode(prefs.getString("data",""),Base64.DEFAULT)),UTF_8);
            }
            getActivity().startActivity(new Intent(getActivity(),OfficeActivity.class)
                .putExtra("origin",origin).putExtra("token",token));
            call.resolve();
        } catch(Exception e) { call.reject("تعذر فتح المكتب. امسح الإعدادات وتحقق من العنوان والرمز."); }
    }
}
