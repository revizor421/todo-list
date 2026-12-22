package ru.ritm.todo;

import org.junit.Test;
import java.time.LocalDate;
import java.util.*;
import static org.junit.Assert.*;

public class TaskTest {
    private final LocalDate today = LocalDate.of(2026, 12, 22);
    private final Task a = new Task(), b = new Task(), c = new Task();
    private final List<Task> all = Arrays.asList(a, b, c);

    public TaskTest() {
        a.id = 1; a.title = "Отчёт"; a.category = "Учёба"; a.notes = "Практика";
        a.due = today; a.priority = 2;
        b.id = 2; b.title = "Билеты"; b.due = today.plusDays(2); b.priority = 0;
        c.id = 3; c.title = "Врач";
    }
    private List<Task> sorted(int order) {
        return Task.select(all, today, 0, "", -1, null, order);
    }
    @Test public void dateTabs() {
        assertTrue(a.matches(1, today));
        assertTrue(b.matches(2, today));
        assertTrue(a.matches(3, today.plusDays(1)));
        assertFalse(c.matches(3, today));
        assertFalse(a.matches(3, today));
    }
    @Test public void completedOnly() {
        a.done = true;
        assertFalse(a.matches(1, today));
        assertTrue(a.matches(4, today));
        assertFalse(b.matches(4, today));
        assertEquals(Arrays.asList(b, c, a), sorted(0));
    }
    @Test public void searchInNotes() {
        assertEquals(Collections.singletonList(a),
                Task.select(all, today, 1, " ПРАКт ", 2, "Учёба", 0));
    }
    @Test public void filtersCombine() {
        assertTrue(Task.select(all, today, 0, "отч", 0, "Учёба", 0).isEmpty());
        assertTrue(Task.select(all, today, 0, "", 2, "Дом", 0).isEmpty());
    }
    @Test public void dueAndPriority() {
        assertEquals(Arrays.asList(a,b,c), sorted(0));
        assertEquals(Arrays.asList(b,c,a), sorted(1));
    }
    @Test public void newestAndAlphabetical() {
        assertEquals(Arrays.asList(c,b,a), sorted(2));
        assertEquals(Arrays.asList(b,c,a), sorted(3));
    }
}
