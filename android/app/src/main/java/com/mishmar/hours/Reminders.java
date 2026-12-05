package com.mishmar.hours;

import android.app.AlarmManager;
import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.os.Build;

import org.json.JSONArray;
import org.json.JSONObject;

import java.util.Calendar;

/** Local reminders: "start work" at a set time on chosen days, and "forgot to end?" after N minutes. */
public final class Reminders {
    static final String CH = "reminders";
    private Reminders() { }

    static SharedPreferences prefs(Context c) { return c.getSharedPreferences("rem", Context.MODE_PRIVATE); }

    static void save(Context c, String json) {
        try {
            JSONObject o = new JSONObject(json);
            StringBuilder days = new StringBuilder(",");
            JSONArray d = o.optJSONArray("days");
            if (d != null) for (int i = 0; i < d.length(); i++) days.append(d.getInt(i)).append(',');
            prefs(c).edit()
                    .putString("start", o.optString("start", ""))
                    .putString("days", days.toString())
                    .putLong("endAfter", o.optLong("endAfter", 0))
                    .putLong("activeStart", o.optLong("activeStart", 0))
                    .putString("startTitle", o.optString("startTitle", ""))
                    .putString("startText", o.optString("startText", ""))
                    .putString("endTitle", o.optString("endTitle", ""))
                    .putString("endText", o.optString("endText", ""))
                    .putString("notes", o.has("notes") ? o.getJSONArray("notes").toString() : "[]")
                    .apply();
        } catch (Exception ignored) { }
        schedule(c);
    }

    static boolean wantsNotifications(Context c) {
        SharedPreferences p = prefs(c);
        return !p.getString("start", "").isEmpty() || p.getLong("endAfter", 0) > 0 || p.getString("notes", "[]").length() > 2;
    }

    static PendingIntent pi(Context c, String kind, int req, long act) {
        Intent i = new Intent(c, ReminderReceiver.class);
        i.setAction("com.mishmar.hours." + kind);
        i.putExtra("act", act);
        return PendingIntent.getBroadcast(c, req, i, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
    }

    static void schedule(Context c) {
        AlarmManager am = (AlarmManager) c.getSystemService(Context.ALARM_SERVICE);
        if (am == null) return;
        SharedPreferences p = prefs(c);
        long now = System.currentTimeMillis();

        PendingIntent ps = pi(c, "START", 100, 0);
        am.cancel(ps);
        String st = p.getString("start", "");
        if (st.matches("\\d{1,2}:\\d{2}")) {
            String[] hm = st.split(":");
            Calendar cal = Calendar.getInstance();
            cal.set(Calendar.HOUR_OF_DAY, Integer.parseInt(hm[0]));
            cal.set(Calendar.MINUTE, Integer.parseInt(hm[1]));
            cal.set(Calendar.SECOND, 0);
            cal.set(Calendar.MILLISECOND, 0);
            if (cal.getTimeInMillis() <= now + 1000) cal.add(Calendar.DAY_OF_MONTH, 1);
            am.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, cal.getTimeInMillis(), ps);
        }

        long act = p.getLong("activeStart", 0), endAfter = p.getLong("endAfter", 0);
        PendingIntent pe = pi(c, "END", 101, act);
        am.cancel(pe);
        if (act > 0 && endAfter > 0) {
            long at = act + endAfter * 60000L;
            if (at < now) at = now + 60000L;
            am.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, at, pe);
        }
        scheduleNotes(c, am, p, now);
    }

    /** one-shot notes (expiry alerts, weekly summary) given by the web app with absolute times */
    static void scheduleNotes(Context c, AlarmManager am, SharedPreferences p, long now) {
        int prev = p.getInt("noteCount", 0);
        for (int k = 0; k < prev; k++) {
            Intent i = new Intent(c, ReminderReceiver.class).setAction("com.mishmar.hours.NOTE");
            am.cancel(PendingIntent.getBroadcast(c, 200 + k, i, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE));
        }
        int n = 0;
        try {
            JSONArray a = new JSONArray(p.getString("notes", "[]"));
            for (int k = 0; k < a.length() && k < 60; k++) {
                JSONObject o = a.getJSONObject(k);
                long at = o.optLong("at", 0);
                if (at <= now) continue;
                Intent i = new Intent(c, ReminderReceiver.class).setAction("com.mishmar.hours.NOTE");
                i.putExtra("nid", o.optInt("id", 50));
                i.putExtra("title", o.optString("title", ""));
                i.putExtra("text", o.optString("text", ""));
                PendingIntent pi = PendingIntent.getBroadcast(c, 200 + n, i, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
                am.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, at, pi);
                n++;
            }
        } catch (Exception ignored) { }
        p.edit().putInt("noteCount", n).apply();
    }

    static void notify(Context c, int id, String title, String text) {
        NotificationManager nm = (NotificationManager) c.getSystemService(Context.NOTIFICATION_SERVICE);
        if (nm == null) return;
        if (Build.VERSION.SDK_INT >= 26) {
            nm.createNotificationChannel(new NotificationChannel(CH, "Reminders", NotificationManager.IMPORTANCE_HIGH));
        }
        Intent open = new Intent(c, MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TOP);
        PendingIntent po = PendingIntent.getActivity(c, id, open, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
        Notification.Builder b = Build.VERSION.SDK_INT >= 26 ? new Notification.Builder(c, CH) : new Notification.Builder(c);
        b.setSmallIcon(R.drawable.ic_stat)
                .setContentTitle(title)
                .setContentText(text)
                .setStyle(new Notification.BigTextStyle().bigText(text))
                .setAutoCancel(true)
                .setContentIntent(po);
        try { nm.notify(id, b.build()); } catch (SecurityException ignored) { }
    }
}
