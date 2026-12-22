package ru.ritm.todo;

import android.app.*;

import android.content.res.ColorStateList;
import android.graphics.*;
import android.graphics.drawable.GradientDrawable;
import android.os.*;
import android.text.*;
import android.view.*;
import android.widget.*;
import java.time.*;
import java.time.format.DateTimeFormatter;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.TreeSet;

public final class MainActivity extends Activity {
    static final int GREEN = 0xff087967, INK = 0xff16343b, MUTED = 0xff546b72;
    static final int BG = 0xfff5f8f9, MINT = 0xffdbf4eb, RED = 0xffb44039;
    static final int FULL = -1, AUTO = -2;
    static final Locale RU = new Locale("ru", "RU");
    static final DateTimeFormatter DATE = DateTimeFormatter.ofPattern("d MMM yyyy", RU);
    static final DateTimeFormatter TIME = DateTimeFormatter.ofPattern("d MMM yyyy, HH:mm", RU);
    Store db;
    int tab, priority = -1, order;
    String category;
    EditText search;
    TextView summary, count, filterButton, day;
    ProgressBar progress;
    LinearLayout tabs;
    ListView list;
    List<Task> rows = new ArrayList<>(), shown = new ArrayList<>();
    LocalDate today;
    TaskAdapter adapter;
    AlertDialog editor;
    final Runnable midnight = new Runnable() {
        public void run() {
            if (!LocalDate.now().equals(today)) reload();
            list.postDelayed(this, 30000);
        }
    };

    int dp(int size) { return Math.round(size * getResources().getDisplayMetrics().density); }
    LinearLayout box(boolean vertical) {
        LinearLayout l = new LinearLayout(this);
        l.setOrientation(vertical ? LinearLayout.VERTICAL : LinearLayout.HORIZONTAL);
        l.setGravity(Gravity.CENTER_VERTICAL);
        return l;
    }
    void pad(View v, int x, int y) { v.setPadding(dp(x), dp(y), dp(x), dp(y)); }
    void grow(LinearLayout l, View v) {
        l.addView(v, new LinearLayout.LayoutParams(0, AUTO, 1));
    }
    GradientDrawable rounded(int color, int radius) {
        GradientDrawable d = new GradientDrawable();
        d.setCornerRadius(dp(radius));
        d.setColor(color);
        return d;
    }
    TextView text(String value, int size, int color, boolean bold) {
        TextView t = new TextView(this);
        t.setText(value);
        t.setTextSize(size);
        t.setTextColor(color);
        if (bold) t.setTypeface(Typeface.DEFAULT_BOLD);
        return t;
    }
    TextView action(String value, View.OnClickListener tap) {
        TextView t = text(value, 14, GREEN, true);
        t.setGravity(Gravity.CENTER);
        t.setMinHeight(dp(46));
        pad(t, 12, 6);
        t.setOnClickListener(tap);
        t.setFocusable(true);
        return t;
    }
    EditText field(String hint, String value, int max) {
        EditText e = new EditText(this);
        e.setSingleLine(true);
        e.setTextSize(16);
        e.setTextColor(INK);
        e.setHintTextColor(MUTED);
        e.setHint(hint);
        e.setFilters(new InputFilter[]{new InputFilter.LengthFilter(max)});
        e.setText(value);
        e.setMinHeight(dp(48));
        return e;
    }
    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        db = new Store(this);
        getSystemService(NotificationManager.class).createNotificationChannel(
                new NotificationChannel(Reminder.CHANNEL, "Напоминания", NotificationManager.IMPORTANCE_DEFAULT));
        if (state != null) {
            tab = state.getInt("tab");
            order = state.getInt("sort");
            priority = state.getInt("priority", -1);
            category = state.getString("category");
        }
        LinearLayout root = box(true);
        root.setBackgroundColor(BG);
        if (Build.VERSION.SDK_INT >= 30) getWindow().setDecorFitsSystemWindows(false);
        root.setOnApplyWindowInsetsListener((v, in) -> {
            if (Build.VERSION.SDK_INT >= 30) {
                Insets safe = in.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout()
                        | WindowInsets.Type.ime());
                v.setPadding(safe.left, safe.top, safe.right, safe.bottom);
            }
            return Build.VERSION.SDK_INT >= 30 ? WindowInsets.CONSUMED : v.onApplyWindowInsets(in);
        });
        LinearLayout top = box(false);
        pad(top, 18, 4);
        ImageView logo = new ImageView(this);
        logo.setImageResource(R.drawable.ritm);
        top.addView(logo, dp(32), dp(32));
        grow(top, text("  Ритм", 24, INK, true));
        top.addView(action("Статистика", v -> stats()));
        root.addView(top, FULL, AUTO);
        list = new ListView(this);
        list.setDivider(null);
        list.setSelector(android.R.color.transparent);
        list.setPadding(dp(16), 0, dp(16), dp(12));
        list.setClipToPadding(false);
        list.setDescendantFocusability(ViewGroup.FOCUS_AFTER_DESCENDANTS);
        LinearLayout header = box(true);
        LinearLayout hero = box(true);
        hero.setBackground(rounded(MINT, 18));
        pad(hero, 18, 14);
        day = text("", 14, GREEN, true);
        hero.addView(day);
        summary = text("", 21, INK, true);
        pad(summary, 0, 5);
        hero.addView(summary);
        progress = new ProgressBar(this, null, android.R.attr.progressBarStyleHorizontal);
        progress.setProgressTintList(ColorStateList.valueOf(GREEN));
        hero.addView(progress, FULL, dp(12));
        header.addView(hero, FULL, AUTO);
        HorizontalScrollView bar = new HorizontalScrollView(this);
        bar.setHorizontalScrollBarEnabled(false);
        tabs = box(false);
        pad(tabs, 0, 10);
        for (int i = 0; i < Task.VIEWS.length; i++) {
            final int index = i;
            tabs.addView(action(Task.VIEWS[i], v -> { tab = index; render(); }));
        }
        bar.addView(tabs);
        header.addView(bar);
        LinearLayout controls = box(false);
        search = field("Поиск задач", state == null ? "" : state.getString("query"), 200);
        search.setBackground(rounded(Color.WHITE, 13));
        pad(search, 14, 6);
        search.setImeOptions(android.view.inputmethod.EditorInfo.IME_ACTION_SEARCH);
        grow(controls, search);
        filterButton = action("Фильтры", v -> filters());
        controls.addView(filterButton);
        header.addView(controls, FULL, AUTO);
        count = text("", 13, MUTED, true);
        pad(count, 3, 10);
        header.addView(count);
        list.addHeaderView(header, null, false);
        adapter = new TaskAdapter();
        list.setAdapter(adapter);
        root.addView(list, new LinearLayout.LayoutParams(FULL, 0, 1));
        TextView add = action("＋   Новая задача", v -> edit(new Task()));
        add.setBackground(rounded(GREEN, 16));
        add.setTextColor(Color.WHITE);
        add.setTextSize(17);
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(FULL, AUTO);
        lp.setMargins(dp(16), dp(6), dp(16), dp(12));
        root.addView(add, lp);
        root.setFocusableInTouchMode(true);
        setContentView(root);
        root.requestFocus();
        search.addTextChangedListener(new TextWatcher() {
            public void beforeTextChanged(CharSequence s, int start, int count, int after) {}
            public void onTextChanged(CharSequence s, int start, int before, int count) {}
            public void afterTextChanged(Editable s) { render(); }
        });
    }

    @Override protected void onSaveInstanceState(Bundle b) {
        super.onSaveInstanceState(b);
        b.putInt("tab", tab);
        b.putInt("sort", order);
        b.putInt("priority", priority);
        b.putString("category", category);
        b.putString("query", search.getText().toString());
    }
    @Override protected void onResume() {
        super.onResume();
        list.postDelayed(midnight, 30000);
        reload();
        for (Task t : rows) if (t.alarm > 0 && !t.done) Reminder.schedule(this, t);
    }
    @Override protected void onPause() {
        list.removeCallbacks(midnight);
        super.onPause();
    }
    @Override protected void onDestroy() {
        if (editor != null) editor.dismiss();
        db.close();
        super.onDestroy();
    }
    void reload() {
        rows = db.read(0);
        if (category != null && !categories().contains(category)) category = null;
        render();
    }
    void render() {
        today = LocalDate.now();
        int done = 0;
        for (Task t : rows) if (t.done) done++;
        String date = today.format(DateTimeFormatter.ofPattern("EEEE, d MMMM", RU));
        day.setText(date.substring(0, 1).toUpperCase(RU) + date.substring(1));
        summary.setText(rows.isEmpty() ? "Планы на день" : "Выполнено " + done + " из " + rows.size());
        progress.setMax(Math.max(1, rows.size()));
        progress.setProgress(done);
        for (int i = 0; i < tabs.getChildCount(); i++) {
            TextView t = (TextView) tabs.getChildAt(i);
            t.setBackground(rounded(i == tab ? GREEN : BG, 20));
            t.setTextColor(i == tab ? Color.WHITE : MUTED);
            t.setSelected(i == tab);
        }
        filterButton.setText(priority >= 0 || category != null || order != 0 ? "Фильтры •" : "Фильтры");
        shown = Task.select(rows, today, tab, search.getText().toString(), priority, category, order);
        count.setText(rows.isEmpty() ? "Начните с кнопки «Новая задача»" :
                shown.isEmpty() ? "Задач по этим условиям нет" :
                Task.VIEWS[tab] + "  ·  " + shown.size() + "     " + Task.SORTS[order]);
        adapter.notifyDataSetChanged();
    }

    final class TaskAdapter extends BaseAdapter {
        public int getCount() { return shown.size(); }
        public Task getItem(int i) { return shown.get(i); }
        public long getItemId(int i) { return getItem(i).id; }
        public View getView(int i, View old, ViewGroup parent) {
            Task t = getItem(i);
            LinearLayout frame = box(true);
            frame.setPadding(0, 0, 0, dp(10));
            LinearLayout card = box(false);
            card.setBackground(rounded(Color.WHITE, 16));
            pad(card, 6, 12);
            CheckBox check = new CheckBox(MainActivity.this);
            check.setButtonTintList(ColorStateList.valueOf(GREEN));
            check.setChecked(t.done);
            check.setMinHeight(dp(48));
            check.setContentDescription((t.done ? "Вернуть в работу " : "Завершить ") + t.title);
            check.setOnClickListener(v -> {
                t.done = check.isChecked();
                if (t.done) t.alarm = 0;
                persist(t);
            });
            card.addView(check, dp(44), AUTO);
            LinearLayout body = box(true);
            TextView name = text(t.title, 17, t.done ? MUTED : INK, true);
            name.setMaxLines(3);
            name.setEllipsize(TextUtils.TruncateAt.END);
            if (t.done) name.setPaintFlags(name.getPaintFlags() | Paint.STRIKE_THRU_TEXT_FLAG);
            body.addView(name);
            boolean late = !t.done && t.due != null && t.due.isBefore(today);
            String date = t.due == null ? "Без срока" : t.due.equals(today) ? "Сегодня" :
                    t.due.equals(today.plusDays(1)) ? "Завтра" : t.due.format(DATE);
            TextView details = text((t.category.isEmpty() ? "" : t.category + "  ·  ") + date, 13, late ? RED : MUTED, false);
            pad(details, 0, 5);
            body.addView(details);
            int[] fg = {RED, 0xff8a5808, 0xff31669a};
            int[] bg = {0xffffeae7, 0xfffff1d5, 0xffe6f1ff};
            TextView badge = text(Task.PRIORITIES[t.priority], 12, fg[t.priority], true);
            badge.setBackground(rounded(bg[t.priority], 10));
            pad(badge, 9, 3);
            body.addView(badge, AUTO, AUTO);
            if (t.alarm > 0) body.addView(text("Напомнить " + format(t.alarm), 12, GREEN, false));
            body.setOnClickListener(v -> edit(t));
            grow(card, body);
            TextView menu = action("⋮", v -> options(t, v));
            menu.setContentDescription("Действия с задачей " + t.title);
            menu.setTextSize(23);
            card.addView(menu, dp(44), AUTO);
            frame.addView(card, FULL, AUTO);
            return frame;
        }
    }

    void options(Task t, View anchor) {
        PopupMenu menu = new PopupMenu(this, anchor);
        menu.getMenu().add(0, 1, 0, "Изменить");
        menu.getMenu().add(0, 2, 1, "Удалить");
        menu.setOnMenuItemClickListener(item -> {
            if (item.getItemId() == 1) edit(t);
            else new AlertDialog.Builder(this).setTitle("Удалить задачу?").setMessage(t.title)
                    .setNegativeButton("Отмена", null).setPositiveButton("Удалить", (d, w) -> {
                        db.delete(t);
                        t.alarm = 0;
                        Reminder.schedule(this, t);
                        getSystemService(NotificationManager.class).cancel((int)t.id);
                        reload();
                    }).show();
            return true;
        });
        menu.show();
    }

    void persist(Task t) {
        db.save(t);
        Reminder.schedule(this, t);
        getSystemService(NotificationManager.class).cancel((int)t.id);
        reload();
    }
    List<String> categories() {
        TreeSet<String> names = new TreeSet<>();
        for (Task t : rows) if (!t.category.isEmpty()) names.add(t.category);
        return new ArrayList<>(names);
    }
    Spinner spinner(LinearLayout form, String title, String[] choices, int current) {
        form.addView(text(title, 13, MUTED, true));
        Spinner s = new Spinner(this);
        ArrayAdapter<String> a = new ArrayAdapter<>(this, android.R.layout.simple_spinner_item, choices);
        a.setDropDownViewResource(android.R.layout.simple_spinner_dropdown_item);
        s.setAdapter(a);
        s.setSelection(current);
        form.addView(s, FULL, dp(50));
        return s;
    }
    ScrollView scroll(LinearLayout form) {
        ScrollView s = new ScrollView(this);
        pad(form, 20, 12);
        s.addView(form);
        return s;
    }
    void filters() {
        LinearLayout form = box(true);
        List<String> cats = categories();
        cats.add(0, "Все категории");
        Spinner c = spinner(form, "Категория", cats.toArray(new String[0]), Math.max(0, cats.indexOf(category)));
        Spinner p = spinner(form, "Приоритет", new String[]{"Любой", "Высокий", "Средний", "Низкий"}, priority + 1);
        Spinner s = spinner(form, "Сортировка", Task.SORTS, order);
        new AlertDialog.Builder(this).setTitle("Фильтры и порядок").setView(scroll(form))
                .setNegativeButton("Отмена", null).setNeutralButton("Сбросить", (d,w) -> reset())
                .setPositiveButton("Применить", (d,w) -> {
                    priority = p.getSelectedItemPosition() - 1;
                    category = c.getSelectedItemPosition() == 0 ? null : (String)c.getSelectedItem();
                    order = s.getSelectedItemPosition();
                    render();
                }).show();
    }
    void reset() {
        category = null;
        order = tab = 0;
        priority = -1;
        search.setText("");
        ((HorizontalScrollView)tabs.getParent()).scrollTo(0,0);
        render();
    }
    void stats() {
        StringBuilder msg = new StringBuilder();
        for (int i = 0; i < Task.VIEWS.length; i++) {
            int n = 0;
            for (Task t : rows) if (t.matches(i, LocalDate.now())) n++;
            msg.append(Task.VIEWS[i]).append("   ").append(n).append("\n\n");
        }
        new AlertDialog.Builder(this).setTitle("Статистика").setMessage(msg.toString().trim())
                .setPositiveButton("Закрыть", null).show();
    }
    static String format(long time) {
        return Instant.ofEpochMilli(time).atZone(ZoneId.systemDefault()).format(TIME);
    }
    interface Pick { void selected(LocalDate date); }
    void pick(LocalDate initial, Pick callback) {
        LocalDate d = initial == null ? LocalDate.now() : initial;
        new DatePickerDialog(this, (v,y,m,day) -> callback.selected(LocalDate.of(y,m+1,day)),
                d.getYear(), d.getMonthValue()-1, d.getDayOfMonth()).show();
    }
    void edit(Task t) {
        boolean fresh = t.id == 0;
        LinearLayout form = box(true);
        EditText name = field("Название задачи", t.title, 300);
        form.addView(name);
        EditText notes = field("Заметки", t.notes, 4000);
        notes.setSingleLine(false);
        notes.setMaxLines(5);
        notes.setText(t.notes);
        form.addView(notes);
        AutoCompleteTextView cat = new AutoCompleteTextView(this);
        cat.setSingleLine(true);
        cat.setHint("Категория");
        cat.setFilters(new InputFilter[]{new InputFilter.LengthFilter(40)});
        cat.setText(fresh && category != null ? category : t.category);
        List<String> choices = categories();
        for (String x : new String[]{"Учёба","Работа","Личное","Дом"}) if (!choices.contains(x)) choices.add(x);
        cat.setAdapter(new ArrayAdapter<>(this, android.R.layout.simple_dropdown_item_1line, choices));
        cat.setOnClickListener(v -> cat.showDropDown());
        form.addView(cat);
        Spinner pr = spinner(form, "Приоритет", Task.PRIORITIES, fresh && priority >= 0 ? priority : t.priority);
        LocalDate[] due = {fresh && (tab == 1 || tab == 2) ? LocalDate.now().plusDays(tab-1) : t.due};
        long[] alarm = {t.alarm};
        LinearLayout dates = box(false);
        TextView date = action(due[0] == null ? "Указать срок" : due[0].format(DATE), null);
        date.setOnClickListener(v -> pick(due[0], d -> {
            due[0] = d;
            date.setText(d.format(DATE));
        }));
        grow(dates, date);
        dates.addView(action("Убрать", v -> { due[0] = null; date.setText("Указать срок"); }));
        form.addView(dates, FULL, AUTO);
        if (!t.done) {
            LinearLayout times = box(false);
            TextView time = action(alarm[0] == 0 ? "Напомнить" : format(alarm[0]), null);
            time.setOnClickListener(v -> {
                ZonedDateTime initial = alarm[0] > 0 ? Instant.ofEpochMilli(alarm[0]).atZone(ZoneId.systemDefault())
                        : ZonedDateTime.now().plusHours(1);
                pick(alarm[0] == 0 && due[0] != null ? due[0] : initial.toLocalDate(), d ->
                        new TimePickerDialog(this, (clock,h,m) -> {
                            alarm[0] = d.atTime(h,m).atZone(ZoneId.systemDefault()).toInstant().toEpochMilli();
                            time.setText(format(alarm[0]));
                            if (Build.VERSION.SDK_INT >= 33 && !getSystemService(NotificationManager.class).areNotificationsEnabled())
                                requestPermissions(new String[]{android.Manifest.permission.POST_NOTIFICATIONS}, 1);
                        }, initial.getHour(), initial.getMinute(), true).show());
            });
            grow(times, time);
            times.addView(action("Убрать", v -> { alarm[0] = 0; time.setText("Напомнить"); }));
            form.addView(times, FULL, AUTO);
        }
        TextView warning = text("", 13, RED, false);
        form.addView(warning);
        editor = new AlertDialog.Builder(this).setTitle(fresh ? "Новая задача" : "Изменить задачу")
                .setView(scroll(form)).setNegativeButton("Отмена", null).setPositiveButton("Сохранить", null).show();
        editor.getButton(AlertDialog.BUTTON_POSITIVE).setOnClickListener(v -> {
            if (name.getText().toString().trim().isEmpty()) { name.setError("Введите название"); return; }
            if (alarm[0] > 0 && alarm[0] <= System.currentTimeMillis()) {
                warning.setText("Выберите будущее время или уберите напоминание.");
                return;
            }
            if (alarm[0] > 0 && !getSystemService(NotificationManager.class).areNotificationsEnabled()) {
                warning.setText("Разрешите уведомления в настройках Android или уберите напоминание.");
                return;
            }
            t.title = name.getText().toString().trim();
            t.notes = notes.getText().toString().trim();
            t.category = cat.getText().toString().trim();
            t.priority = pr.getSelectedItemPosition();
            t.due = due[0];
            t.alarm = alarm[0];
            persist(t);
            editor.dismiss();
            if (fresh) {
                boolean visible = false;
                for (Task r : shown) if (r.id == t.id) visible = true;
                if (!visible) reset();
                list.setSelection(0);
                Toast.makeText(this, "Задача добавлена", Toast.LENGTH_SHORT).show();
            }
        });
    }
}
