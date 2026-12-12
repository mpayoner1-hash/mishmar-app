package com.mishmar.hours;

import android.Manifest;
import android.app.Activity;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.util.Base64;
import android.webkit.GeolocationPermissions;
import android.webkit.JavascriptInterface;
import android.webkit.PermissionRequest;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Toast;

import androidx.core.content.FileProvider;
import androidx.webkit.WebViewAssetLoader;

import java.io.File;
import java.io.FileOutputStream;

public class MainActivity extends Activity {
    private static final String HOME = "https://appassets.androidplatform.net/assets/www/index.html";
    private static final int REQ_LOC = 1, REQ_FILE = 2, REQ_NOTIF = 3, REQ_CAM = 4;
    private PermissionRequest pendingCam;
    private WebView web;
    private GeolocationPermissions.Callback geoCallback;
    private String geoOrigin;
    private ValueCallback<Uri[]> fileCallback;
    private android.nfc.NfcAdapter nfc;
    private volatile String[] chipKey;
    private volatile String pendingAction;
    private android.speech.tts.TextToSpeech tts;

    private void takeIntent(Intent i) {
        if (i == null || i.getAction() == null) return;
        String a = i.getAction();
        if (a.startsWith("com.mishmar.hours.")) pendingAction = a.substring("com.mishmar.hours.".length()).toLowerCase();
    }

    @Override
    protected void onNewIntent(Intent i) {
        super.onNewIntent(i);
        setIntent(i);
        takeIntent(i);
        if (web != null) js("window.__nativeAction&&window.__nativeAction()");
    }

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        try {
            java.security.Security.removeProvider("BC");
            java.security.Security.insertProviderAt(new org.bouncycastle.jce.provider.BouncyCastleProvider(), 1);
        } catch (Throwable ignored) { }
        nfc = android.nfc.NfcAdapter.getDefaultAdapter(this);
        takeIntent(getIntent());
        getWindow().setStatusBarColor(0xFF0B0B0B);
        web = new WebView(this);
        setContentView(web);

        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setDatabaseEnabled(true);
        s.setGeolocationEnabled(true);
        s.setMediaPlaybackRequiresUserGesture(false);

        final WebViewAssetLoader loader = new WebViewAssetLoader.Builder()
                .addPathHandler("/assets/", new WebViewAssetLoader.AssetsPathHandler(this))
                .build();

        web.setWebViewClient(new WebViewClient() {
            @Override
            public WebResourceResponse shouldInterceptRequest(WebView v, WebResourceRequest r) {
                return loader.shouldInterceptRequest(r.getUrl());
            }

            @Override
            public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
                Uri u = r.getUrl();
                if ("appassets.androidplatform.net".equals(u.getHost())) return false;
                try { startActivity(new Intent(Intent.ACTION_VIEW, u)); } catch (Exception ignored) { }
                return true; // maps / external links open outside the app
            }
        });

        web.setWebChromeClient(new WebChromeClient() {
            @Override
            public void onGeolocationPermissionsShowPrompt(String origin, GeolocationPermissions.Callback cb) {
                if (hasLocation()) {
                    cb.invoke(origin, true, false);
                } else {
                    geoCallback = cb;
                    geoOrigin = origin;
                    requestPermissions(new String[]{Manifest.permission.ACCESS_FINE_LOCATION,
                            Manifest.permission.ACCESS_COARSE_LOCATION}, REQ_LOC);
                }
            }

            @Override
            public void onPermissionRequest(final PermissionRequest req) {
                runOnUiThread(() -> {
                    boolean cam = false;
                    for (String r : req.getResources()) if (PermissionRequest.RESOURCE_VIDEO_CAPTURE.equals(r)) cam = true;
                    if (!cam) { req.deny(); return; }
                    if (checkSelfPermission(Manifest.permission.CAMERA) == PackageManager.PERMISSION_GRANTED) {
                        req.grant(new String[]{PermissionRequest.RESOURCE_VIDEO_CAPTURE});
                    } else {
                        pendingCam = req;
                        requestPermissions(new String[]{Manifest.permission.CAMERA}, REQ_CAM);
                    }
                });
            }

            @Override
            public boolean onShowFileChooser(WebView v, ValueCallback<Uri[]> cb, FileChooserParams params) {
                if (fileCallback != null) fileCallback.onReceiveValue(null);
                fileCallback = cb;
                try {
                    startActivityForResult(params.createIntent(), REQ_FILE);
                } catch (Exception e) {
                    fileCallback = null;
                    return false;
                }
                return true;
            }
        });

        web.addJavascriptInterface(new Bridge(), "AndroidApp");
        if (state != null) web.restoreState(state); else web.loadUrl(HOME);
    }

    private boolean hasLocation() {
        return checkSelfPermission(Manifest.permission.ACCESS_FINE_LOCATION) == PackageManager.PERMISSION_GRANTED
                || checkSelfPermission(Manifest.permission.ACCESS_COARSE_LOCATION) == PackageManager.PERMISSION_GRANTED;
    }

    @Override
    public void onRequestPermissionsResult(int code, String[] perms, int[] res) {
        if (code == REQ_CAM && pendingCam != null) {
            if (checkSelfPermission(Manifest.permission.CAMERA) == PackageManager.PERMISSION_GRANTED)
                pendingCam.grant(new String[]{PermissionRequest.RESOURCE_VIDEO_CAPTURE});
            else pendingCam.deny();
            pendingCam = null;
        }
        if (code == REQ_LOC && geoCallback != null) {
            geoCallback.invoke(geoOrigin, hasLocation(), false);
            geoCallback = null;
        }
    }

    @Override
    protected void onActivityResult(int code, int result, Intent data) {
        if (code == REQ_FILE && fileCallback != null) {
            fileCallback.onReceiveValue(WebChromeClient.FileChooserParams.parseResult(result, data));
            fileCallback = null;
        }
        super.onActivityResult(code, result, data);
    }

    @Override
    protected void onSaveInstanceState(Bundle out) {
        super.onSaveInstanceState(out);
        web.saveState(out);
    }

    @Override
    public void onBackPressed() {
        if (web.canGoBack()) web.goBack(); else super.onBackPressed();
    }

    @Override
    protected void onResume() {
        super.onResume();
        Reminders.schedule(this);
    }

    private void js(final String code) {
        runOnUiThread(() -> web.evaluateJavascript(code, null));
    }

    private void stopChip() {
        chipKey = null;
        try { if (nfc != null) nfc.disableReaderMode(this); } catch (Exception ignored) { }
    }

    @Override
    protected void onPause() {
        super.onPause();
        stopChip();
    }

    private void bioResult(boolean ok) {
        runOnUiThread(() -> web.evaluateJavascript("window.__bio&&window.__bio(" + ok + ")", null));
    }

    /** Called from JavaScript: writes a file and opens the Android share sheet (WhatsApp etc.). */
    class Bridge {
        @JavascriptInterface
        public void shareFile(String base64, String name, String mime, String text) {
            try {
                File dir = new File(getCacheDir(), "shared");
                dir.mkdirs();
                String safe = name.replaceAll("[\\\\/:*?\"<>|]", "_");
                File f = new File(dir, safe);
                FileOutputStream out = new FileOutputStream(f);
                out.write(Base64.decode(base64, Base64.DEFAULT));
                out.close();
                Uri uri = FileProvider.getUriForFile(MainActivity.this, "com.mishmar.hours.fileprovider", f);
                Intent i = new Intent(Intent.ACTION_SEND);
                i.setType(mime);
                i.putExtra(Intent.EXTRA_STREAM, uri);
                if (text != null && !text.isEmpty()) i.putExtra(Intent.EXTRA_TEXT, text);
                i.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
                startActivity(Intent.createChooser(i, safe));
            } catch (Exception e) {
                runOnUiThread(() -> Toast.makeText(MainActivity.this, "Error: " + e.getMessage(), Toast.LENGTH_LONG).show());
            }
        }

        /** Share several files at once (e.g. both sides of the ID card). JSON: [{b64, name}, ...] */
        @JavascriptInterface
        public void shareFiles(String json, String mime, String text) {
            try {
                org.json.JSONArray arr = new org.json.JSONArray(json);
                java.util.ArrayList<Uri> uris = new java.util.ArrayList<>();
                File dir = new File(getCacheDir(), "shared");
                dir.mkdirs();
                for (int k = 0; k < arr.length(); k++) {
                    org.json.JSONObject o = arr.getJSONObject(k);
                    String safe = o.getString("name").replaceAll("[\\\\/:*?\"<>|]", "_");
                    File f = new File(dir, safe);
                    FileOutputStream out = new FileOutputStream(f);
                    out.write(Base64.decode(o.getString("b64"), Base64.DEFAULT));
                    out.close();
                    uris.add(FileProvider.getUriForFile(MainActivity.this, "com.mishmar.hours.fileprovider", f));
                }
                Intent i = new Intent(uris.size() > 1 ? Intent.ACTION_SEND_MULTIPLE : Intent.ACTION_SEND);
                i.setType(mime);
                if (uris.size() > 1) i.putParcelableArrayListExtra(Intent.EXTRA_STREAM, uris);
                else i.putExtra(Intent.EXTRA_STREAM, uris.get(0));
                if (text != null && !text.isEmpty()) i.putExtra(Intent.EXTRA_TEXT, text);
                i.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
                startActivity(Intent.createChooser(i, text == null ? "" : text));
            } catch (Exception e) {
                runOnUiThread(() -> Toast.makeText(MainActivity.this, "Error: " + e.getMessage(), Toast.LENGTH_LONG).show());
            }
        }

        /** Called from JavaScript with the reminder settings and the open shift (if any). */
        @JavascriptInterface
        public void setReminders(String json) {
            Reminders.save(MainActivity.this, json);
            if (Build.VERSION.SDK_INT >= 33 && Reminders.wantsNotifications(MainActivity.this)
                    && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) {
                SharedPreferences p = Reminders.prefs(MainActivity.this);
                if (!p.getBoolean("askedNotif", false)) {
                    p.edit().putBoolean("askedNotif", true).apply();
                    runOnUiThread(() -> requestPermissions(new String[]{Manifest.permission.POST_NOTIFICATIONS}, REQ_NOTIF));
                }
            }
        }

        /** open another installed app (e.g. Bit for support transfers); falls back to its store page */
        @JavascriptInterface
        public boolean openApp(String pkg) {
            try {
                Intent i = getPackageManager().getLaunchIntentForPackage(pkg);
                if (i != null) { i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK); startActivity(i); return true; }
                Intent m = new Intent(Intent.ACTION_VIEW, Uri.parse("market://details?id=" + pkg));
                m.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                try { startActivity(m); } catch (Exception e) {
                    startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse("https://play.google.com/store/apps/details?id=" + pkg)).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
                }
                return true;
            } catch (Exception e) { return false; }
        }

        /** open the phone's "default payment app" (tap & pay) settings */
        @JavascriptInterface
        public void openNfcPay() {
            runOnUiThread(() -> {
                try { startActivity(new Intent(android.provider.Settings.ACTION_NFC_PAYMENT_SETTINGS).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)); }
                catch (Exception e) {
                    try { startActivity(new Intent(android.provider.Settings.ACTION_NFC_SETTINGS).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)); } catch (Exception ignored) { }
                }
            });
        }

        /** read a short summary aloud with the phone's text-to-speech */
        @JavascriptInterface
        public void speak(final String text, final String lang) {
            runOnUiThread(() -> {
                try {
                    if (tts == null) {
                        tts = new android.speech.tts.TextToSpeech(MainActivity.this, st -> {
                            if (st == android.speech.tts.TextToSpeech.SUCCESS && tts != null) {
                                tts.setLanguage(java.util.Locale.forLanguageTag(lang));
                                tts.speak(text, android.speech.tts.TextToSpeech.QUEUE_FLUSH, null, "mh");
                            }
                        });
                    } else {
                        tts.setLanguage(java.util.Locale.forLanguageTag(lang));
                        tts.speak(text, android.speech.tts.TextToSpeech.QUEUE_FLUSH, null, "mh");
                    }
                } catch (Exception ignored) { }
            });
        }

        /** home-screen widget state (JSON from the web app) */
        @JavascriptInterface
        public void setWidget(String json) {
            getSharedPreferences(ShiftWidget.PREF, MODE_PRIVATE).edit().putString("state", json).apply();
            ShiftWidget.refresh(MainActivity.this);
        }

        /** action that opened the app from the widget (toggle / wallet / home), read once */
        @JavascriptInterface
        public String takeAction() {
            String a = pendingAction;
            pendingAction = null;
            return a == null ? "" : a;
        }

        /** full screen brightness while a ticket / QR code is shown, back to the system level after */
        @JavascriptInterface
        public void setBright(final boolean on) {
            runOnUiThread(() -> {
                android.view.WindowManager.LayoutParams lp = getWindow().getAttributes();
                lp.screenBrightness = on ? 1f : android.view.WindowManager.LayoutParams.BRIGHTNESS_OVERRIDE_NONE;
                getWindow().setAttributes(lp);
            });
        }

        @JavascriptInterface
        public boolean hasNfc() { return nfc != null; }

        @JavascriptInterface
        public boolean nfcOn() { return nfc != null && nfc.isEnabled(); }

        @JavascriptInterface
        public void nfcSettings() {
            try { startActivity(new Intent(android.provider.Settings.ACTION_NFC_SETTINGS)); } catch (Exception ignored) { }
        }

        @JavascriptInterface
        public void nfcStop() { runOnUiThread(MainActivity.this::stopChip); }

        /** Waits for an ID card on the back of the phone and reads it with the printed key. Result → window.__nfc(json). */
        @JavascriptInterface
        public void nfcRead(String docNo, String dob, String exp) {
            if (nfc == null) { js("window.__nfc&&window.__nfc({err:'other'})"); return; }
            chipKey = new String[]{docNo, dob, exp};
            runOnUiThread(() -> {
                android.os.Bundle opts = new android.os.Bundle();
                opts.putInt(android.nfc.NfcAdapter.EXTRA_READER_PRESENCE_CHECK_DELAY, 500);
                nfc.enableReaderMode(MainActivity.this, tag -> {
                    String[] k = chipKey;
                    if (k == null) return;
                    js("window.__nfcSt&&window.__nfcSt('reading')");
                    org.json.JSONObject r = ChipReader.read(tag, k[0], k[1], k[2]);
                    if (!"lost".equals(r.optString("err"))) runOnUiThread(MainActivity.this::stopChip);
                    js("window.__nfc&&window.__nfc(" + org.json.JSONObject.quote(r.toString()) + ")");
                }, android.nfc.NfcAdapter.FLAG_READER_NFC_A | android.nfc.NfcAdapter.FLAG_READER_NFC_B
                        | android.nfc.NfcAdapter.FLAG_READER_SKIP_NDEF_CHECK | android.nfc.NfcAdapter.FLAG_READER_NO_PLATFORM_SOUNDS, opts);
            });
        }

        @JavascriptInterface
        public boolean canBio() {
            if (Build.VERSION.SDK_INT < 29) return false;
            try {
                android.hardware.biometrics.BiometricManager bm = getSystemService(android.hardware.biometrics.BiometricManager.class);
                return bm != null && bm.canAuthenticate() == android.hardware.biometrics.BiometricManager.BIOMETRIC_SUCCESS;
            } catch (Exception e) { return false; }
        }

        @JavascriptInterface
        public void bioAuth(final String title, final String cancel) {
            if (Build.VERSION.SDK_INT < 29) { bioResult(false); return; }
            runOnUiThread(() -> {
                try {
                    android.hardware.biometrics.BiometricPrompt bp = new android.hardware.biometrics.BiometricPrompt.Builder(MainActivity.this)
                            .setTitle(title)
                            .setNegativeButton(cancel, getMainExecutor(), (d, w) -> bioResult(false))
                            .build();
                    bp.authenticate(new android.os.CancellationSignal(), getMainExecutor(),
                            new android.hardware.biometrics.BiometricPrompt.AuthenticationCallback() {
                                @Override public void onAuthenticationSucceeded(android.hardware.biometrics.BiometricPrompt.AuthenticationResult r) { bioResult(true); }
                                @Override public void onAuthenticationError(int code, CharSequence msg) { bioResult(false); }
                            });
                } catch (Exception e) { bioResult(false); }
            });
        }

        @JavascriptInterface
        public void vibrate(int ms) {
            try {
                android.os.Vibrator v = (android.os.Vibrator) getSystemService(VIBRATOR_SERVICE);
                if (v != null) v.vibrate(android.os.VibrationEffect.createOneShot(Math.max(10, Math.min(ms, 1000)), android.os.VibrationEffect.DEFAULT_AMPLITUDE));
            } catch (Exception ignored) { }
        }
    }
}
