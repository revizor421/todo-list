package ru.ritm.todo;

import android.app.*;
import android.content.*;
import android.net.Uri;
import java.util.List;

public final class Reminder extends BroadcastReceiver {
    static final String CHANNEL = "tasks";
    static final int FLAGS = PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT;

    static void schedule(Context c, Task t) {
        Intent i = new Intent(c, Reminder.class).setData(Uri.parse("ritm://task/" + t.id))
                .putExtra("id", t.id);
        PendingIntent operation = PendingIntent.getBroadcast(c, 0, i, FLAGS);
        AlarmManager alarms = c.getSystemService(AlarmManager.class);
        alarms.cancel(operation);
        if (!t.done && t.alarm > 0) {
            alarms.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, t.alarm, operation);
        }
    }

    @Override public void onReceive(Context c, Intent i) {
        try (Store db = new Store(c)) {
            long id = i.getLongExtra("id", 0);
            List<Task> rows = db.read(id);
            for (Task t : rows) {
                if (t.done || t.alarm == 0) continue;
                if (t.alarm > System.currentTimeMillis()) {
                    schedule(c, t);
                    continue;
                }
                NotificationManager manager = c.getSystemService(NotificationManager.class);
                if (!manager.areNotificationsEnabled()) continue;
                PendingIntent open = PendingIntent.getActivity(c, 0,
                        new Intent(c, MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_CLEAR_TOP), FLAGS);
                Notification n = new Notification.Builder(c, CHANNEL).setSmallIcon(R.drawable.tick)
                        .setContentTitle("Ритм • Напоминание").setContentText(t.title)
                        .setContentIntent(open).setAutoCancel(true).build();
                manager.notify((int)t.id, n);
                t.alarm = 0;
                db.save(t);
            }
        }
    }
}
