package ru.ritm.todo;

import java.time.LocalDate;
import java.util.*;

final class Task {
    static final String[] VIEWS = {"Все", "Сегодня", "Предстоящие", "Просроченные", "Выполненные"};
    static final String[] PRIORITIES = {"Высокий", "Средний", "Низкий"};
    static final String[] SORTS = {"По сроку", "По приоритету", "Сначала новые", "По названию"};
    long id, alarm;
    String title = "", category = "", notes = "";
    int priority = 1;
    LocalDate due;
    boolean done;

    boolean matches(int tab, LocalDate today) {
        if (tab == 0) return true;
        if (done || tab == 4) return done && tab == 4;
        if (due == null) return false;
        if (tab == 1) return due.equals(today);
        return tab == 2 ? due.isAfter(today) : due.isBefore(today);
    }

    static List<Task> select(List<Task> all, LocalDate today, int tab, String query,
                             int priority, String category, int order) {
        List<Task> result = new ArrayList<>();
        String search = query.trim().toLowerCase(Locale.ROOT);
        for (Task t : all) {
            if (!t.matches(tab, today) || (priority >= 0 && t.priority != priority)) continue;
            if (category != null && !category.equals(t.category)) continue;
            String words = t.title + " " + t.category + " " + t.notes;
            if (words.toLowerCase(Locale.ROOT).contains(search)) result.add(t);
        }
        Comparator<Task> dates = Comparator.comparing(t -> t.due == null ? LocalDate.MAX : t.due);
        Comparator<Task> key = dates;
        if (order == 1) key = Comparator.comparingInt(t -> t.priority);
        if (order == 2) key = Comparator.comparingLong(t -> -t.id);
        if (order == 3) key = Comparator.comparing(t -> t.title, String.CASE_INSENSITIVE_ORDER);
        result.sort(Comparator.comparing((Task t) -> t.done).thenComparing(key)
                .thenComparing(dates).thenComparingInt(t -> t.priority).thenComparingLong(t -> -t.id));
        return result;
    }
}
