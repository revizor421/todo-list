package ru.ritm.todo;

import android.content.*;
import android.database.Cursor;
import android.database.sqlite.*;
import java.util.*;
import java.time.LocalDate;

final class Store extends SQLiteOpenHelper {
    Store(Context context) { super(context, "ritm.db", null, 1); }
    @Override public void onCreate(SQLiteDatabase db) {
        db.execSQL("CREATE TABLE tasks(id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL," +
                "category TEXT, notes TEXT, priority INTEGER, due TEXT, alarm INTEGER, done INTEGER)");
    }
    @Override public void onUpgrade(SQLiteDatabase db, int oldVersion, int newVersion) {
        throw new IllegalStateException("Нет миграции для версии " + newVersion);
    }
    List<Task> read(long id) {
        List<Task> rows = new ArrayList<>();
        try (Cursor c = getReadableDatabase().rawQuery(
                "SELECT id,title,category,notes,priority,due,alarm,done FROM tasks" +
                (id == 0 ? "" : " WHERE id=?"), id == 0 ? null : new String[]{Long.toString(id)})) {
            while (c.moveToNext()) {
                Task t = new Task();
                t.id = c.getLong(0);
                t.title = c.getString(1);
                t.category = c.getString(2);
                t.notes = c.getString(3);
                t.priority = c.getInt(4);
                if (!c.isNull(5)) t.due = LocalDate.parse(c.getString(5));
                t.alarm = c.getLong(6);
                t.done = c.getInt(7) != 0;
                rows.add(t);
            }
        }
        return rows;
    }
    void save(Task t) {
        ContentValues v = new ContentValues();
        v.put("title", t.title);
        v.put("category", t.category);
        v.put("notes", t.notes);
        v.put("priority", t.priority);
        v.put("due", t.due == null ? null : t.due.toString());
        v.put("alarm", t.alarm);
        v.put("done", t.done);
        SQLiteDatabase db = getWritableDatabase();
        if (t.id == 0) t.id = db.insertOrThrow("tasks", null, v);
        else db.update("tasks", v, "id=?", new String[]{Long.toString(t.id)});
    }
    void delete(Task t) {
        getWritableDatabase().delete("tasks", "id=?", new String[]{Long.toString(t.id)});
    }
}
