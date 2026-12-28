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
    private static final String APP_HOST = "appassets.androidplatform.net";
    private static final String HOME = "https://appassets.androidplatform.net/assets/www/index.html";
    private static final int REQ_LOC = 1, REQ_FILE = 2, REQ_NOTIF = 3, REQ_CAM = 4;
    private PermissionRequest pendingCam;
    private WebView web;
    private GeolocationPermissions.Callback geoCallback;
    private String geoOrigin;
    private ValueCallback<Uri[]> fileCallback;
    private volatile String pendingAction;
    private android.speech.tts.TextToSpeech tts;
    private android.nfc.NfcAdapter nfc;
    /* what the next tapped tag/card is for: "card" | "read" | "write"; null = not listening */
    private volatile String nfcMode, nfcUri, nfcText;
    private volatile String pendingTag, pendingLink;

    private void takeIntent(Intent i) {
        if (i == null || i.getAction() == null) return;
        String a = i.getAction();
        if (a.startsWith("com.mishmar.hours.")) pendingAction = a.substring("com.mishmar.hours.".length()).toLowerCase();
        else if (Intent.ACTION_VIEW.equals(a) && i.getData() != null && "mishmar".equals(i.getData().getScheme()) && "open".equals(i.getData().getHost())) {
            String path = i.getData().getPath();
            pendingLink = path == null ? null : path.replaceFirst("^/", "");
            pendingAction = "lnk";
        }
        else if (android.nfc.NfcAdapter.ACTION_NDEF_DISCOVERED.equals(a)) {
            try {
                android.os.Parcelable[] raw = i.getParcelableArrayExtra(android.nfc.NfcAdapter.EXTRA_NDEF_MESSAGES);
                org.json.JSONObject o = raw != null && raw.length > 0 ? NfcKit.parse((android.nfc.NdefMessage) raw[0]) : new org.json.JSONObject();
                if (!o.has("uri") && i.getData() != null) o.put("uri", i.getData().toString());
                pendingTag = o.toString();
                pendingAction = "tag";
            } catch (Exception ignored) { }
        }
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
        nfc = android.nfc.NfcAdapter.getDefaultAdapter(this);
        takeIntent(getIntent());
        getWindow().setStatusBarColor(0xFF0B0B0B);
        /* v80: no system splash animation – drop it the moment the first frame is ready; the page's own intro takes over */
        if (Build.VERSION.SDK_INT >= 31) {
            try { getSplashScreen().setOnExitAnimationListener(v -> v.remove()); } catch (Throwable ignored) {}
        }
        web = new WebView(this);
        web.setBackgroundColor(0xFF070908);
        /* Android 15+ (targetSdk 35+) draws apps edge-to-edge. The WebView sits inside a frame that takes the
           status bar, navigation bar, display cutout and keyboard as padding, so the page never goes under them. */
        android.widget.FrameLayout root = new android.widget.FrameLayout(this);
        root.setBackgroundColor(0xFF0B0B0B);
        root.addView(web, new android.widget.FrameLayout.LayoutParams(-1, -1));
        setContentView(root);
        getWindow().getDecorView().setBackgroundColor(0xFF0B0B0B);
        if (Build.VERSION.SDK_INT >= 30) {
            root.setOnApplyWindowInsetsListener((v, insets) -> {
                android.graphics.Insets b = insets.getInsets(android.view.WindowInsets.Type.systemBars() | android.view.WindowInsets.Type.displayCutout());
                android.graphics.Insets k = insets.getInsets(android.view.WindowInsets.Type.ime());
                v.setPadding(b.left, b.top, b.right, Math.max(b.bottom, k.bottom));
                return android.view.WindowInsets.CONSUMED;
            });
            root.requestApplyInsets();
        } else {
            root.setFitsSystemWindows(true);
        }

        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setDatabaseEnabled(true);
        s.setGeolocationEnabled(true);
        s.setMediaPlaybackRequiresUserGesture(false);
        // v89: the app is served from https://appassets.androidplatform.net only; it never needs file:// pages
        s.setAllowFileAccess(false);
        s.setAllowFileAccessFromFileURLs(false);
        s.setAllowUniversalAccessFromFileURLs(false);
        s.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);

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
                if ("https".equals(u.getScheme()) && APP_HOST.equals(u.getHost())) return false;
                // v89: only ordinary kinds of link leave the app (web, phone, mail, SMS, maps, WhatsApp, store);
                // anything else (intent:, file:, content:, javascript: …) is ignored
                String sc = u.getScheme() == null ? "" : u.getScheme().toLowerCase(java.util.Locale.ROOT);
                if (java.util.Arrays.asList("http", "https", "tel", "mailto", "sms", "smsto", "geo", "whatsapp", "market", "waze").contains(sc)) {
                    try {
                        Intent i = new Intent(Intent.ACTION_VIEW, u);
                        i.setComponent(null);
                        i.setSelector(null);
                        startActivity(i);
                    } catch (Exception ignored) { }
                }
                return true; // maps / external links open outside the app
            }
        });

        web.setWebChromeClient(new WebChromeClient() {
            @Override
            public void onGeolocationPermissionsShowPrompt(String origin, GeolocationPermissions.Callback cb) {
                // v89: location only for the app's own pages
                if (origin == null || !APP_HOST.equals(Uri.parse(origin).getHost())) { cb.invoke(origin, false, false); return; }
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
                    // v89: the camera only for the app's own pages
                    if (req.getOrigin() == null || !APP_HOST.equals(req.getOrigin().getHost())) { req.deny(); return; }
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
        if (nfcMode != null) startReader();
    }

    @Override
    protected void onPause() {
        super.onPause();
        try { if (nfc != null) nfc.disableReaderMode(this); } catch (Exception ignored) { }
    }

    private void startReader() {
        if (nfc == null) return;
        int flags = android.nfc.NfcAdapter.FLAG_READER_NFC_A | android.nfc.NfcAdapter.FLAG_READER_NFC_B
                | android.nfc.NfcAdapter.FLAG_READER_NFC_F | android.nfc.NfcAdapter.FLAG_READER_NFC_V;
        if ("card".equals(nfcMode)) flags = android.nfc.NfcAdapter.FLAG_READER_NFC_A | android.nfc.NfcAdapter.FLAG_READER_NFC_B
                | android.nfc.NfcAdapter.FLAG_READER_SKIP_NDEF_CHECK;
        android.os.Bundle opts = new android.os.Bundle();
        opts.putInt(android.nfc.NfcAdapter.EXTRA_READER_PRESENCE_CHECK_DELAY, 400);
        try {
            nfc.enableReaderMode(this, tag -> {
                String m = nfcMode;
                if (m == null) return;
                js("window.__nfcSt&&window.__nfcSt('busy')");
                org.json.JSONObject r;
                if ("card".equals(m)) r = NfcKit.readCard(tag);
                else if ("write".equals(m)) r = NfcKit.writeTag(tag, nfcUri, nfcText);
                else r = NfcKit.readTag(tag);
                try { r.put("k", m); } catch (Exception ignored) { }
                if (!"lost".equals(r.optString("err"))) {
                    nfcMode = null;
                    runOnUiThread(() -> { try { nfc.disableReaderMode(MainActivity.this); } catch (Exception ignored) { } });
                }
                js("window.__nfc&&window.__nfc(" + org.json.JSONObject.quote(r.toString()) + ")");
            }, flags, opts);
        } catch (Exception e) {
            js("window.__nfc&&window.__nfc(" + org.json.JSONObject.quote("{\"err\":\"other\"}") + ")");
        }
    }

    private void js(final String code) {
        runOnUiThread(() -> web.evaluateJavascript(code, null));
    }

    private void bioResult(boolean ok) {
        runOnUiThread(() -> web.evaluateJavascript("window.__bio&&window.__bio(" + ok + ")", null));
    }

    /** Called from JavaScript: writes a file and opens the Android share sheet (WhatsApp etc.). */
    class Bridge {
        /* ---------- NFC ---------- */
        /** Time since the phone was turned on, and which start it was: shows whether the clock was moved during a shift. */
        @JavascriptInterface
        public String mono() {
            int b = 0;
            try { b = android.provider.Settings.Global.getInt(getContentResolver(), android.provider.Settings.Global.BOOT_COUNT); } catch (Exception ignored) { }
            return android.os.SystemClock.elapsedRealtime() + "|" + b;
        }

        @JavascriptInterface
        public boolean hasNfc() { return nfc != null; }

        @JavascriptInterface
        public boolean nfcOn() { return nfc != null && nfc.isEnabled(); }

        @JavascriptInterface
        public void nfcSettings() {
            try { startActivity(new Intent(android.provider.Settings.ACTION_NFC_SETTINGS)); } catch (Exception ignored) { }
        }

        /** mode: "card" (bank card – last 4 digits, expiry, network only), "read" (sticker/card), "write" (uri + text). Result → window.__nfc(json) */
        @JavascriptInterface
        public void nfcStart(String mode, String uri, String text) {
            nfcMode = mode; nfcUri = uri; nfcText = text;
            runOnUiThread(MainActivity.this::startReader);
        }

        @JavascriptInterface
        public void nfcStop() {
            nfcMode = null;
            runOnUiThread(() -> { try { if (nfc != null) nfc.disableReaderMode(MainActivity.this); } catch (Exception ignored) { } });
        }

        /** a tag that opened the app (or reached it while open) */
        @JavascriptInterface
        public String takeLink() { String x = pendingLink; pendingLink = null; return x == null ? "" : x; }

        /** asks Android to include the latest data in the next automatic Google backup */
        @JavascriptInterface
        public void backupHint() { try { new android.app.backup.BackupManager(MainActivity.this).dataChanged(); } catch (Exception ignored) { } }

        @JavascriptInterface
        public String takeTag() { String x = pendingTag; pendingTag = null; return x; }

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
