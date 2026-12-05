package com.mishmar.hours;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;

import java.util.Calendar;

public class ReminderReceiver extends BroadcastReceiver {
    @Override
    public void onReceive(Context c, Intent i) {
        String a = i.getAction() == null ? "" : i.getAction();
        SharedPreferences p = Reminders.prefs(c);
        if (a.endsWith(".START")) {
            int dow = Calendar.getInstance().get(Calendar.DAY_OF_WEEK) - 1; // 0 = Sunday
            if (p.getLong("activeStart", 0) == 0 && p.getString("days", "").contains("," + dow + ",")) {
                Reminders.notify(c, 1, p.getString("startTitle", ""), p.getString("startText", ""));
            }
            Reminders.schedule(c); // next day
        } else if (a.endsWith(".NOTE")) {
            Reminders.notify(c, 300 + i.getIntExtra("nid", 0), i.getStringExtra("title"), i.getStringExtra("text"));
        } else if (a.endsWith(".END")) {
            long act = p.getLong("activeStart", 0);
            if (act != 0 && act == i.getLongExtra("act", -1)) {
                Reminders.notify(c, 2, p.getString("endTitle", ""), p.getString("endText", ""));
            }
        } else {
            Reminders.schedule(c); // BOOT_COMPLETED, app update, time change
        }
    }
}
