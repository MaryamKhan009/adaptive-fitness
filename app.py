import hashlib
import re
import sqlite3
import tkinter as tk
from pathlib import Path
from tkinter import messagebox

DATABASE_PATH = Path(__file__).with_name("fitness.db")


def password_hash(password):
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def initialize_database():
    with sqlite3.connect(DATABASE_PATH) as connection:
        connection.execute("""CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL,
            password_hash TEXT, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)""")
        columns = {row[1] for row in connection.execute("PRAGMA table_info(users)")}
        if "password_hash" not in columns:
            connection.execute("ALTER TABLE users ADD COLUMN password_hash TEXT")
        connection.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_users_unique_name ON users(name)")
        connection.execute("""CREATE TABLE IF NOT EXISTS profiles (
            user_id INTEGER PRIMARY KEY,
            full_name TEXT NOT NULL,
            age INTEGER NOT NULL,
            height REAL NOT NULL,
            weight REAL NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )""")
        connection.execute("""CREATE TABLE IF NOT EXISTS fitness_preferences (
            user_id INTEGER PRIMARY KEY,
            goal TEXT NOT NULL,
            fitness_level TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )""")


def password_is_valid(password):
    return (
        len(password) >= 8
        and re.search(r"[A-Z]", password)
        and re.search(r"[a-z]", password)
        and re.search(r"[0-9]", password)
        and re.search(r"[^A-Za-z0-9]", password)
    )


def create_account(username, password):
    with sqlite3.connect(DATABASE_PATH) as connection:
        try:
            connection.execute("INSERT INTO users (name, password_hash) VALUES (?, ?)", (username, password_hash(password)))
        except sqlite3.IntegrityError:
            return False
    return True


def authenticate(username, password):
    with sqlite3.connect(DATABASE_PATH) as connection:
        user = connection.execute("SELECT id, name, password_hash FROM users WHERE name = ?", (username,)).fetchone()
    if user is None:
        return "username_not_found"
    if user[2] != password_hash(password):
        return "password_incorrect"
    return user[0], user[1]


def get_profile(user_id):
    with sqlite3.connect(DATABASE_PATH) as connection:
        return connection.execute("SELECT full_name, age, height, weight FROM profiles WHERE user_id = ?", (user_id,)).fetchone()


def save_profile(user_id, full_name, age, height, weight):
    with sqlite3.connect(DATABASE_PATH) as connection:
        connection.execute(
            "INSERT INTO profiles (user_id, full_name, age, height, weight) VALUES (?, ?, ?, ?, ?) "
            "ON CONFLICT(user_id) DO UPDATE SET full_name = excluded.full_name, age = excluded.age, height = excluded.height, weight = excluded.weight",
            (user_id, full_name, age, height, weight),
        )


def get_preferences(user_id):
    with sqlite3.connect(DATABASE_PATH) as connection:
        return connection.execute("SELECT goal, fitness_level FROM fitness_preferences WHERE user_id = ?", (user_id,)).fetchone()


def save_preferences(user_id, goal, fitness_level):
    with sqlite3.connect(DATABASE_PATH) as connection:
        connection.execute(
            "INSERT INTO fitness_preferences (user_id, goal, fitness_level) VALUES (?, ?, ?) "
            "ON CONFLICT(user_id) DO UPDATE SET goal = excluded.goal, fitness_level = excluded.fitness_level",
            (user_id, goal, fitness_level),
        )


def get_dashboard_stats(user_id):
    with sqlite3.connect(DATABASE_PATH) as connection:
        workouts = connection.execute("SELECT COUNT(*) FROM workouts WHERE user_id = ?", (user_id,)).fetchone()[0] if connection.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='workouts'").fetchone() else 0
    preferences = get_preferences(user_id)
    return workouts, preferences


def build_app():
    root = tk.Tk()
    root.title("Adaptive Fitness")
    root.geometry("620x460")
    root.minsize(520, 400)
    root.configure(bg="#f4f7f5")
    header = tk.Frame(root, bg="#163a32", height=110)
    header.pack(fill="x")
    header.pack_propagate(False)
    tk.Label(header, text="ADAPTIVE FITNESS", bg="#163a32", fg="#d7f9e9", font=("Segoe UI", 11, "bold")).pack(anchor="w", padx=36, pady=(20, 0))
    tk.Label(header, text="Small steps. Stronger habits.", bg="#163a32", fg="white", font=("Segoe UI", 20, "bold")).pack(anchor="w", padx=36)
    content = tk.Frame(root, bg="#f4f7f5")
    content.pack(fill="both", expand=True, padx=36, pady=30)

    def show_profile(user_id, username):
        for widget in content.winfo_children():
            widget.destroy()
        tk.Label(content, text="Your personal information", bg="#f4f7f5", fg="#163a32", font=("Segoe UI", 18, "bold")).pack(anchor="w")
        tk.Label(content, text="Keep your details up to date for personalised fitness features.", bg="#f4f7f5", fg="#52645e", font=("Segoe UI", 11)).pack(anchor="w", pady=(6, 18))
        card = tk.Frame(content, bg="white", padx=22, pady=16)
        card.pack(fill="x")
        saved = get_profile(user_id) or ("", "", "", "")
        fields = [("Full name", saved[0]), ("Age", saved[1]), ("Height (cm)", saved[2]), ("Weight (kg)", saved[3])]
        entries = []
        for label_text, value in fields:
            tk.Label(card, text=label_text, bg="white", fg="#163a32", font=("Segoe UI", 10, "bold")).pack(anchor="w")
            entry = tk.Entry(card, font=("Segoe UI", 11), relief="solid", borderwidth=1)
            entry.insert(0, str(value))
            entry.pack(fill="x", pady=(4, 10), ipady=4)
            entries.append(entry)

        def save():
            full_name = entries[0].get().strip()
            if not full_name:
                messagebox.showwarning("Missing name", "Enter your full name.")
                return
            try:
                age = int(entries[1].get())
                height = float(entries[2].get())
                weight = float(entries[3].get())
            except ValueError:
                messagebox.showwarning("Invalid details", "Age, height and weight must be numbers.")
                return
            if not 13 <= age <= 120 or not 50 <= height <= 250 or not 20 <= weight <= 500:
                messagebox.showwarning("Invalid details", "Use age 13–120, height 50–250 cm and weight 20–500 kg.")
                return
            save_profile(user_id, full_name, age, height, weight)
            messagebox.showinfo("Saved", "Your personal information has been saved.")

        buttons = tk.Frame(card, bg="white")
        buttons.pack(fill="x")
        tk.Button(buttons, text="Continue to preferences", command=lambda: show_preferences(user_id, username), bg="#35a66f", fg="white", relief="flat", cursor="hand2", font=("Segoe UI", 11, "bold"), padx=18, pady=8).pack(side="right")
        tk.Button(buttons, text="Save information", command=save, bg="white", fg="#35a66f", relief="flat", cursor="hand2", font=("Segoe UI", 10, "bold"), padx=12, pady=8).pack(side="right", padx=(0, 10))

    def show_preferences(user_id, username):
        for widget in content.winfo_children():
            widget.destroy()
        tk.Label(content, text="Fitness preferences", bg="#f4f7f5", fg="#163a32", font=("Segoe UI", 18, "bold")).pack(anchor="w")
        tk.Label(content, text="These choices help personalise future workouts.", bg="#f4f7f5", fg="#52645e", font=("Segoe UI", 11)).pack(anchor="w", pady=(6, 18))
        card = tk.Frame(content, bg="white", padx=22, pady=20)
        card.pack(fill="x")
        saved = get_preferences(user_id) or ("", "")
        goal = tk.StringVar(value=saved[0])
        level = tk.StringVar(value=saved[1])
        tk.Label(card, text="Fitness goal", bg="white", fg="#163a32", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        tk.OptionMenu(card, goal, "Build strength", "Lose weight", "Improve fitness", "Increase flexibility").pack(anchor="w", pady=(5, 16))
        tk.Label(card, text="Fitness level", bg="white", fg="#163a32", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        tk.OptionMenu(card, level, "Beginner", "Intermediate", "Advanced").pack(anchor="w", pady=(5, 20))

        def save():
            if not goal.get() or not level.get():
                messagebox.showwarning("Missing preferences", "Select a fitness goal and fitness level.")
                return
            save_preferences(user_id, goal.get(), level.get())
            show_dashboard(user_id, username)

        tk.Button(card, text="Save preferences", command=save, bg="#35a66f", fg="white", relief="flat", cursor="hand2", font=("Segoe UI", 11, "bold"), padx=18, pady=8).pack(anchor="e")

    def show_dashboard(user_id, username):
        for widget in root.winfo_children():
            widget.destroy()
        root.geometry("820x560")
        root.configure(bg="#e7f5fc")
        header = tk.Frame(root, bg="#202644", height=112)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(header, text=f"Welcome back, {username}!", bg="#202644", fg="white", font=("Segoe UI", 14)).pack(anchor="w", padx=30, pady=(20, 0))
        tk.Label(header, text="Your fitness dashboard", bg="#202644", fg="white", font=("Segoe UI", 22, "bold")).pack(anchor="w", padx=30)
        body = tk.Frame(root, bg="#e7f5fc", padx=18, pady=18)
        body.pack(fill="both", expand=True)
        stats_frame = tk.Frame(body, bg="#e7f5fc")
        stats_frame.pack(side="left", fill="both", expand=True, padx=(0, 16))
        actions_frame = tk.Frame(body, bg="#e7f5fc", highlightbackground="#c5dce8", highlightthickness=1)
        actions_frame.pack(side="right", fill="both", expand=True)
        tk.Label(actions_frame, text="Quick actions", bg="#e7f5fc", fg="#71818a", font=("Segoe UI", 11)).grid(row=0, column=0, columnspan=2, sticky="w", padx=12, pady=(0, 8))
        workouts, preferences = get_dashboard_stats(user_id)
        goal = preferences[0] if preferences else "Not set"
        stat_cards = [(str(workouts), "Workouts completed", "🏋"), ("0 days", "Current streak", "🔥"), ("0", "Active goals", "🎯"), ("30 min", "Available workout time", "🗓")]
        for index, (value, label, icon) in enumerate(stat_cards):
            row, column = divmod(index, 2)
            card = tk.Frame(stats_frame, bg="white", width=170, height=125)
            card.grid(row=row, column=column, padx=8, pady=8, sticky="nsew")
            card.grid_propagate(False)
            tk.Label(card, text=icon, bg="white", fg="#78aa9b", font=("Segoe UI", 20)).pack(pady=(10, 0))
            tk.Label(card, text=value, bg="white", fg="#111111", font=("Segoe UI", 20, "bold")).pack()
            tk.Label(card, text=label, bg="white", fg="#292929", font=("Segoe UI", 10)).pack()
        for column in range(2):
            stats_frame.columnconfigure(column, weight=1)
        action_cards = [("✨", "Get workout"), ("☑", "Log workout"), ("🍴", "Log nutrition"), ("▥", "View progress")]
        for index, (icon, label) in enumerate(action_cards):
            row, column = divmod(index, 2)
            action = tk.Button(actions_frame, text=f"{icon}\n\n{label}", bg="white", fg="#222222", activebackground="#f4fbff", relief="flat", cursor="hand2", font=("Segoe UI", 12), width=13, height=5)
            action.grid(row=row + 1, column=column, padx=8, pady=8, sticky="nsew")
        for column in range(2):
            actions_frame.columnconfigure(column, weight=1)
        for row in range(1, 3):
            actions_frame.rowconfigure(row, weight=1)

    def show_login():
        for widget in content.winfo_children():
            widget.destroy()
        tk.Label(content, text="Welcome back", bg="#f4f7f5", fg="#163a32", font=("Segoe UI", 18, "bold")).pack(anchor="w")
        tk.Label(content, text="Log in to continue your fitness journey.", bg="#f4f7f5", fg="#52645e", font=("Segoe UI", 11)).pack(anchor="w", pady=(6, 20))
        card = tk.Frame(content, bg="white", padx=22, pady=18)
        card.pack(fill="x")
        tk.Label(card, text="Username", bg="white", fg="#163a32", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        username_entry = tk.Entry(card, font=("Segoe UI", 12), relief="solid", borderwidth=1)
        username_entry.pack(fill="x", pady=(6, 12), ipady=6)
        tk.Label(card, text="Password", bg="white", fg="#163a32", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        password_entry = tk.Entry(card, show="*", font=("Segoe UI", 12), relief="solid", borderwidth=1)
        password_entry.pack(fill="x", pady=(6, 16), ipady=6)

        def login():
            username, password = username_entry.get().strip(), password_entry.get()
            if not username or not password:
                messagebox.showwarning("Missing details", "Enter both your username and password.")
                return
            user = authenticate(username, password)
            if user not in {"username_not_found", "password_incorrect"}:
                show_profile(user[0], user[1])
            elif user == "username_not_found":
                messagebox.showerror("Login failed", "That username does not exist.")
            else:
                messagebox.showerror("Login failed", "The password is incorrect.")

        def register():
            username, password = username_entry.get().strip(), password_entry.get()
            if not username:
                messagebox.showwarning("Missing username", "Enter a username.")
                return
            if not password_is_valid(password):
                messagebox.showwarning("Invalid password", "Use at least 8 characters with an uppercase letter, lowercase letter, number and special character.")
                return
            if create_account(username, password):
                messagebox.showinfo("Account created", "Your account is ready. You can now log in.")
            else:
                messagebox.showerror("Account exists", "That username is already registered.")

        buttons = tk.Frame(card, bg="white")
        buttons.pack(fill="x")
        tk.Button(buttons, text="Log in", command=login, bg="#35a66f", fg="white", relief="flat", cursor="hand2", font=("Segoe UI", 11, "bold"), padx=18, pady=8).pack(side="left")
        tk.Button(buttons, text="Create account", command=register, bg="white", fg="#35a66f", relief="flat", cursor="hand2", font=("Segoe UI", 10, "bold"), padx=12, pady=8).pack(side="right")
        username_entry.focus_set()
        root.bind("<Return>", lambda _event: login())

    show_login()
    return root


if __name__ == "__main__":
    initialize_database()
    build_app().mainloop()
