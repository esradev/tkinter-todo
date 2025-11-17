import customtkinter as ctk
import sqlite3
from tkinter import messagebox

# ============================================================
# DATABASE LAYER (Clean + Reusable)
# ============================================================

DB_FILE = "todo_items.db"

def db_execute(query, params=(), fetch=False):
    """Helper for all DB operations."""
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute(query, params)
    rows = c.fetchall() if fetch else None
    conn.commit()
    conn.close()
    return rows

def init_db():
    db_execute("""
        CREATE TABLE IF NOT EXISTS todos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item TEXT NOT NULL,
            priority TEXT DEFAULT 'Medium',
            completed INTEGER DEFAULT 0
        )
    """)

def load_items(search="", filter_status="All"):
    query = """
        SELECT id, item, priority, completed
        FROM todos
        WHERE item LIKE ?
    """
    params = [f"%{search}%"]

    if filter_status == "Active":
        query += " AND completed=0"
    elif filter_status == "Completed":
        query += " AND completed=1"

    # Minimal, predictable: active first, newest first within each section
    query += " ORDER BY completed ASC, id DESC"

    return db_execute(query, params, fetch=True)

def add_item_db(item, priority):
    db_execute("INSERT INTO todos (item, priority) VALUES (?, ?)", (item, priority))

def update_item_db(item_id, text):
    db_execute("UPDATE todos SET item=? WHERE id=?", (text, item_id))

def delete_item_db(item_id):
    db_execute("DELETE FROM todos WHERE id=?", (item_id,))

def mark_completed(item_id, value):
    db_execute("UPDATE todos SET completed=? WHERE id=?", (value, item_id))

def set_priority_db(item_id, priority):
    db_execute("UPDATE todos SET priority=? WHERE id=?", (priority, item_id))


# ============================================================
# UI SETUP
# ============================================================

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

app = ctk.CTk()
app.title("Modern ToDo App")
app.geometry("560x720")
app.minsize(520, 640)

# ============================================================
# HEADER (Minimal)
# ============================================================

header = ctk.CTkFrame(app, corner_radius=16)
header.pack(fill="x", padx=16, pady=(16, 8))

ctk.CTkLabel(header, text="📝 ToDo",
             font=("Segoe UI", 28, "bold")).grid(row=0, column=0, padx=8, pady=10, sticky="w")

header.grid_columnconfigure(1, weight=1)

# ============================================================
# SEARCH / FILTER (Minimal)
# ============================================================

search_row = ctk.CTkFrame(app, corner_radius=16)
search_row.pack(fill="x", padx=16, pady=(4, 8))

search_entry = ctk.CTkEntry(search_row, placeholder_text="Search", width=220)
search_entry.grid(row=0, column=0, padx=(10, 6), pady=10, sticky="w")

filter_var = ctk.StringVar(value="All")
ctk.CTkSegmentedButton(
    search_row, values=["All", "Active", "Completed"], variable=filter_var,
    command=lambda _: refresh_list()
).grid(row=0, column=1, padx=6, pady=10)

search_row.grid_columnconfigure(2, weight=1)
search_entry.bind("<KeyRelease>", lambda _: refresh_list())

# ============================================================
# INPUT AREA
# ============================================================

input_frame = ctk.CTkFrame(app, corner_radius=16)
input_frame.pack(fill="x", padx=16, pady=(4, 8))

task_entry = ctk.CTkEntry(input_frame, placeholder_text="Add a new task…", width=420)
task_entry.grid(row=0, column=0, padx=(10, 6), pady=10, sticky="we")

priority_var = ctk.StringVar(value="Medium")
priority_menu = ctk.CTkOptionMenu(input_frame, values=["Low", "Medium", "High"], variable=priority_var, width=110)
priority_menu.grid(row=0, column=1, padx=6, pady=10)

def add_item():
    text = task_entry.get().strip()
    if not text:
        return messagebox.showwarning("Warning", "Task cannot be empty.")
    add_item_db(text, priority_var.get())
    task_entry.delete(0, "end")
    refresh_list()

ctk.CTkButton(input_frame, text="Add", width=80,
             command=add_item).grid(row=0, column=2, padx=(6, 10), pady=10)

task_entry.bind("<Return>", lambda _: add_item())

# ============================================================
# STATS BAR
# ============================================================

stats_frame = ctk.CTkFrame(app, corner_radius=16)
stats_frame.pack(fill="x", padx=16, pady=(4, 8))

progress = ctk.CTkProgressBar(stats_frame)
progress.grid(row=0, column=0, padx=10, pady=10, sticky="we")
progress.set(0)
stats_frame.grid_columnconfigure(0, weight=1)

# ============================================================
# TASKS LIST FRAME
# ============================================================

tasks_frame = ctk.CTkScrollableFrame(app, width=520, height=520, corner_radius=16)
tasks_frame.pack(fill="both", expand=True, padx=12, pady=(4, 12))

task_widgets = {}

# ============================================================
# RENDERING / REFRESH
# ============================================================

def refresh_list():
    for w in tasks_frame.winfo_children():
        w.destroy()

    rows = load_items(
        search_entry.get().strip(),
        filter_var.get()
    )

    total = len(rows)
    completed_total = sum(1 for _, _, _, c in rows if c == 1)

    progress.set(0 if total == 0 else completed_total / total)

    for item_id, item, priority, completed in rows:
        render_task_row(item_id, item, priority, completed)

# ------------------------------------------------------------
# Subtle animation utility
# ------------------------------------------------------------
def animate_height(widget, start, end, duration=160, steps=8, on_done=None):
    if steps <= 0:
        if on_done:
            on_done()
        return
    delta = (end - start) / steps
    h = {"v": start, "i": 0}

    def step():
        h["v"] += delta
        h["i"] += 1
        try:
            widget.configure(height=max(0, int(h["v"])) )
        except Exception:
            return
        if h["i"] < steps:
            app.after(max(10, int(duration / steps)), step)
        else:
            try:
                widget.configure(height=end)
            except Exception:
                pass
            if on_done:
                on_done()

def render_task_row(item_id, item, priority, completed):
    row = ctk.CTkFrame(tasks_frame, corner_radius=12)
    row.pack(fill="x", pady=6, padx=8)
    row.pack_propagate(False)
    row.configure(height=0)

    var = ctk.BooleanVar(value=bool(completed))

    def toggle():
        mark_completed(item_id, int(var.get()))
        refresh_list()

    ctk.CTkCheckBox(row, text="", variable=var, command=toggle
                    ).grid(row=0, column=0, padx=8)

    # Priority dot (click to cycle Low -> Medium -> High)
    dot_colors = {
        "Low": ("#10b981", "#34d399"),
        "Medium": ("#f59e0b", "#fbbf24"),
        "High": ("#ef4444", "#f87171"),
    }

    def cycle_priority(cur):
        order = ["Low", "Medium", "High"]
        idx = order.index(cur)
        return order[(idx + 1) % len(order)]

    pr_label = ctk.CTkLabel(row, text="●", font=("Segoe UI", 18),
                            text_color=dot_colors.get(priority, ("#6b7280", "#9ca3af")))
    pr_label.grid(row=0, column=1, padx=(0, 6))

    def on_cycle(_=None):
        newp = cycle_priority(priority)
        set_priority_db(item_id, newp)
        refresh_list()

    pr_label.bind("<Button-1>", on_cycle)

    prefix = "✓ " if completed else ""
    style = ("Segoe UI", 14, "normal" if completed else "bold")
    lbl = ctk.CTkLabel(row, text=f"{prefix}{item}", font=style)
    lbl.grid(row=0, column=2, sticky="w", padx=6)

    lbl.bind("<Double-Button-1>", lambda _=None: edit_inline(row, item_id, item))

    # Minimal delete: small ghost button
    del_btn = ctk.CTkButton(row, text="✕", width=32, height=28,
                            fg_color="transparent", hover_color=("#e5e7eb", "#111827"),
                            command=lambda: delete_item(item_id))
    del_btn.grid(row=0, column=3, padx=6)

    task_widgets[item_id] = row
    animate_height(row, 0, 44, duration=160, steps=8)

def edit_inline(row, item_id, old_text):
    entry = ctk.CTkEntry(row, width=320)
    entry.insert(0, old_text)
    entry.grid(row=0, column=2, padx=6)
    entry.focus()

    def commit():
        text = entry.get().strip()
        if text:
            update_item_db(item_id, text)
        refresh_list()

    entry.bind("<Return>", lambda _: commit())
    entry.bind("<Escape>", lambda _: refresh_list())

def edit_item_popup(item_id, old):
    new = ctk.CTkInputDialog(
        text="Edit your task:", title="Edit Task",
        default_value=old
    ).get_input()
    if new:
        update_item_db(item_id, new)
    refresh_list()

def delete_item(item_id):
    if not messagebox.askyesno("Confirm", "Delete this task?"):
        return
    delete_item_db(item_id)
    refresh_list()

# ============================================================
# INIT
# ============================================================

init_db()
refresh_list()
app.mainloop()
