package com.mishmar.hours;

import android.app.PendingIntent;
import android.appwidget.AppWidgetManager;
import android.appwidget.AppWidgetProvider;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.os.SystemClock;
import android.view.View;
import android.widget.RemoteViews;

import org.json.JSONObject;

/** Home-screen widget: live shift timer + start/stop and wallet shortcuts. State is pushed from the web app. */
public class ShiftWidget extends AppWidgetProvider {
    static final String PREF = "widget";

    @Override
    public void onUpdate(Context ctx, AppWidgetManager mgr, int[] ids) {
        for (int id : ids) mgr.updateAppWidget(id, build(ctx));
    }

    static void refresh(Context ctx) {
        try {
            AppWidgetManager m = AppWidgetManager.getInstance(ctx);
            int[] ids = m.getAppWidgetIds(new ComponentName(ctx, ShiftWidget.class));
            for (int id : ids) m.updateAppWidget(id, build(ctx));
        } catch (Exception ignored) { }
    }

    private static PendingIntent open(Context ctx, String action, int req) {
        Intent i = new Intent(ctx, MainActivity.class);
        i.setAction(action);
        i.setFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_SINGLE_TOP);
        return PendingIntent.getActivity(ctx, req, i, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
    }

    static RemoteViews build(Context ctx) {
        RemoteViews v = new RemoteViews(ctx.getPackageName(), R.layout.widget_shift);
        SharedPreferences p = ctx.getSharedPreferences(PREF, Context.MODE_PRIVATE);
        String raw = p.getString("state", "{}");
        try {
            JSONObject o = new JSONObject(raw);
            boolean on = o.optBoolean("on", false);
            long start = o.optLong("start", 0);
            v.setTextViewText(R.id.w_title, o.optString("title", "משמר הבטחון"));
            v.setTextViewText(R.id.w_status, o.optString("status", ""));
            v.setTextViewText(R.id.w_btn, o.optString(on ? "lblEnd" : "lblStart", on ? "■" : "▶"));
            v.setTextViewText(R.id.w_sub, o.optString("sub", ""));
            v.setInt(R.id.w_btn, "setBackgroundResource", on ? R.drawable.widget_btn_red : R.drawable.widget_btn_green);
            if (on && start > 0) {
                long base = SystemClock.elapsedRealtime() - (System.currentTimeMillis() - start);
                v.setChronometer(R.id.w_timer, base, null, true);
                v.setViewVisibility(R.id.w_timer, View.VISIBLE);
            } else {
                v.setChronometer(R.id.w_timer, SystemClock.elapsedRealtime(), null, false);
                v.setViewVisibility(R.id.w_timer, View.GONE);
            }
        } catch (Exception ignored) { }
        v.setOnClickPendingIntent(R.id.w_btn, open(ctx, "com.mishmar.hours.TOGGLE", 11));
        v.setOnClickPendingIntent(R.id.w_wallet, open(ctx, "com.mishmar.hours.WALLET", 12));
        v.setOnClickPendingIntent(R.id.w_root, open(ctx, "com.mishmar.hours.HOME", 13));
        return v;
    }
}
