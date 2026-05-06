import sqlite3
import hashlib
import ttkbootstrap as tb
from ttkbootstrap.dialogs import DatePickerDialog
from tkinter import ttk, messagebox, simpledialog
from datetime import date, datetime
import csv
import os

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

DB_NAME = "tripnest.db"

# ================= HELPERS =================
def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def connect():
    return sqlite3.connect(DB_NAME)

def pick_date(parent, title="তারিখ বেছে নাও", initialdate=None):
    """ttkbootstrap DatePickerDialog — returns 'YYYY-MM-DD' string or None"""
    from ttkbootstrap.dialogs import Querybox
    chosen = Querybox.get_date(parent=parent, title=title, firstweekday=6,
                               startdate=initialdate or date.today())
    if chosen:
        return chosen.strftime("%Y-%m-%d")
    return None

# ================= DATABASE =================
def create_tables():
    with connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users(
                username TEXT PRIMARY KEY,
                password TEXT,
                role TEXT,
                email TEXT,
                mobile TEXT
            )
        """)
        for col in ["email", "mobile"]:
            try:
                conn.execute(f"ALTER TABLE users ADD COLUMN {col} TEXT DEFAULT ''")
            except Exception:
                pass
        conn.execute("""
            CREATE TABLE IF NOT EXISTS tours(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                place_name TEXT,
                destination TEXT,
                duration TEXT,
                price REAL,
                food_cost REAL,
                hotel_cost REAL,
                total_cost REAL,
                total_seats INTEGER,
                available_seats INTEGER,
                tour_start_date TEXT,
                tour_end_date TEXT,
                description TEXT
            )
        """)
        for col_def in [
            ("total_seats", "INTEGER DEFAULT 0"),
            ("tour_start_date", "TEXT DEFAULT ''"),
            ("tour_end_date",   "TEXT DEFAULT ''"),
        ]:
            try:
                conn.execute(f"ALTER TABLE tours ADD COLUMN {col_def[0]} {col_def[1]}")
            except Exception:
                pass
        conn.execute("UPDATE tours SET total_seats = available_seats WHERE total_seats = 0 OR total_seats IS NULL")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS staff(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT,
                phone TEXT,
                tour_place TEXT,
                experience INTEGER,
                status TEXT
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS bookings(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_name TEXT,
                phone TEXT,
                tour_id INTEGER,
                tour_place TEXT,
                total_price REAL,
                booking_date TEXT,
                status TEXT,
                assigned_staff TEXT,
                payment_status TEXT DEFAULT 'Unpaid'
            )
        """)
        try:
            conn.execute("ALTER TABLE bookings ADD COLUMN payment_status TEXT DEFAULT 'Unpaid'")
        except Exception:
            pass

        conn.execute("""
            CREATE TABLE IF NOT EXISTS custom_requests(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_name TEXT,
                phone TEXT,
                destination TEXT,
                num_people INTEGER,
                notes TEXT,
                status TEXT DEFAULT 'Pending',
                proposed_price REAL,
                proposed_start_date TEXT,
                proposed_end_date TEXT
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS reviews(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tour_id INTEGER,
                tour_place TEXT,
                customer_name TEXT,
                rating INTEGER,
                comment TEXT,
                created_at TEXT
            )
        """)

        tours_check = conn.execute("SELECT COUNT(*) FROM tours").fetchone()[0]
        if tours_check == 0:
            sample_tours = [
                ("Cox's Bazar",  "Cox's Bazar", "3 Days 2 Nights", 5500, 1500, 2000, 9000, 20, 20, "2025-06-01", "2025-06-03", "World's longest sea beach"),
                ("Sylhet",       "Sylhet",       "2 Days 1 Night",  4500, 1000, 1500, 7000, 15, 15, "2025-06-10", "2025-06-11", "Tea gardens, Jaflong"),
                ("Sundarbans",   "Khulna",       "4 Days 3 Nights", 8500, 2000, 3000,13500, 10, 10, "2025-06-15", "2025-06-18", "Royal Bengal Tiger, mangrove forest"),
                ("Bandarban",    "Bandarban",    "3 Days 2 Nights", 6500, 1500, 2000,10000, 12, 12, "2025-06-20", "2025-06-22", "Nilgiri, hill tracks"),
                ("Saint Martin", "Saint Martin", "2 Days 1 Night",  7500, 1500, 2000,11000,  8,  8, "2025-07-01", "2025-07-02", "Coral island, blue water"),
            ]
            conn.executemany("""
                INSERT INTO tours(place_name, destination, duration, price, food_cost, hotel_cost,
                total_cost, total_seats, available_seats, tour_start_date, tour_end_date, description)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, sample_tours)

        staff_check = conn.execute("SELECT COUNT(*) FROM staff").fetchone()[0]
        if staff_check == 0:
            sample_staff = [
                ("Rakib Hasan", "01711XXXXXX", "Cox's Bazar", 5, "Available"),
                ("Sumon Ahmed", "01722XXXXXX", "Sylhet", 3, "Available"),
                ("Lipu Mia",    "01733XXXXXX", "Sundarbans", 7, "Available"),
                ("Tanvir Khan", "01744XXXXXX", "Bandarban", 4, "Available"),
                ("Shahin Alam", "01755XXXXXX", "Saint Martin", 6, "Available"),
            ]
            conn.executemany(
                "INSERT INTO staff(name, phone, tour_place, experience, status) VALUES (?, ?, ?, ?, ?)",
                sample_staff)

# ================= REGISTER =================
def open_register():
    reg = tb.Toplevel(app)
    reg.title("Create Account")
    reg.geometry("500x780")
    reg.resizable(False, False)

    main_f = tb.Frame(reg, padding=30)
    main_f.pack(fill="both", expand=True)

    tb.Label(main_f, text="✈ Join TripNest", font=("Helvetica", 26, "bold"), bootstyle="success").pack(pady=(5, 5))
    tb.Label(main_f, text="Create a new account", font=("Helvetica", 12), foreground="gray").pack()
    tb.Separator(main_f).pack(fill="x", pady=15)

    tb.Label(main_f, text="Username *", font=("Helvetica", 11, "bold")).pack(anchor="w")
    username_entry = tb.Entry(main_f, font=("Helvetica", 11)); username_entry.pack(fill="x", pady=5)

    tb.Label(main_f, text="Email Address *", font=("Helvetica", 11, "bold")).pack(anchor="w")
    email_entry = tb.Entry(main_f, font=("Helvetica", 11)); email_entry.pack(fill="x", pady=5)

    tb.Label(main_f, text="Mobile Number *", font=("Helvetica", 11, "bold")).pack(anchor="w")
    mobile_entry = tb.Entry(main_f, font=("Helvetica", 11)); mobile_entry.pack(fill="x", pady=5)

    tb.Label(main_f, text="Password *", font=("Helvetica", 11, "bold")).pack(anchor="w")
    password_entry = tb.Entry(main_f, show="*", font=("Helvetica", 11)); password_entry.pack(fill="x", pady=5)

    strength_label = tb.Label(main_f, text="", font=("Helvetica", 10))
    strength_label.pack(anchor="w")

    tb.Label(main_f, text="Confirm Password *", font=("Helvetica", 11, "bold")).pack(anchor="w")
    confirm_entry = tb.Entry(main_f, show="*", font=("Helvetica", 11)); confirm_entry.pack(fill="x", pady=5)

    role_var = tb.StringVar(value="customer")
    tb.Label(main_f, text="Role *", font=("Arial", 10, "bold")).pack(anchor="w", pady=(10, 2))
    role_frame = tb.Frame(main_f); role_frame.pack(fill="x")

    admin_key_frame = tb.Frame(main_f)
    tb.Label(admin_key_frame, text="Admin Secret Key *").pack(anchor="w")
    admin_key_entry = tb.Entry(admin_key_frame, show="*"); admin_key_entry.pack(fill="x", pady=3)
    tb.Label(admin_key_frame, text="Key: TRIPNEST@ADMIN", font=("Arial", 8), foreground="orange").pack(anchor="w")

    def on_role_change(*args):
        if role_var.get() == "admin":
            admin_key_frame.pack(fill="x", pady=4)
        else:
            admin_key_frame.pack_forget()

    role_var.trace_add("write", on_role_change)
    for r, label in [("customer","👤 Customer"),("staff","🧳 Staff"),("admin","🛡 Admin")]:
        tb.Radiobutton(role_frame, text=label, variable=role_var, value=r).pack(side="left", padx=10)

    ADMIN_SECRET = "TRIPNEST@ADMIN"

    def check_strength(*args):
        pw = password_entry.get()
        if not pw: strength_label.config(text="")
        elif len(pw) < 6: strength_label.config(text="🔴 Weak", foreground="red")
        elif len(pw) < 10: strength_label.config(text="🟡 Medium", foreground="orange")
        else: strength_label.config(text="🟢 Strong", foreground="green")

    password_entry.bind("<KeyRelease>", check_strength)

    def save_user():
        username = username_entry.get().strip()
        email    = email_entry.get().strip()
        mobile   = mobile_entry.get().strip()
        password = password_entry.get().strip()
        confirm  = confirm_entry.get().strip()
        role     = role_var.get()

        if not username or not email or not mobile or not password:
            messagebox.showerror("Error", "All * fields are required.", parent=reg); return
        if "@" not in email or "." not in email.split("@")[-1]:
            messagebox.showerror("Error", "Valid email দাও।", parent=reg); return
        if not mobile.isdigit() or not (11 <= len(mobile) <= 13):
            messagebox.showerror("Error", "Mobile ১১-১৩ সংখ্যার হতে হবে।", parent=reg); return
        if len(password) < 6:
            messagebox.showerror("Error", "Password কমপক্ষে ৬ অক্ষর।", parent=reg); return
        if password != confirm:
            messagebox.showerror("Error", "Password মিলছে না।", parent=reg); return
        if role == "admin" and admin_key_entry.get().strip() != ADMIN_SECRET:
            messagebox.showerror("Error", f"Admin Secret Key ভুল!\nKey: {ADMIN_SECRET}", parent=reg); return

        try:
            with connect() as conn:
                conn.execute(
                    "INSERT INTO users(username, password, role, email, mobile) VALUES (?, ?, ?, ?, ?)",
                    (username, hash_password(password), role, email, mobile))
            messagebox.showinfo("✅ Success", f"Account created!\nUsername: {username}\nRole: {role}\n\nPlease login.", parent=reg)
            reg.destroy()
        except sqlite3.IntegrityError:
            messagebox.showerror("Error", "Username already exists.", parent=reg)

    tb.Button(main_f, text="✅ Register", bootstyle="success", command=save_user).pack(pady=15, fill="x")
    tb.Label(main_f, text="* Required fields", font=("Arial", 9), foreground="gray").pack()

# ================= LOGIN =================
def open_login():
    log = tb.Toplevel(app)
    log.title("Login to TripNest")
    log.geometry("450x440")
    log.resizable(False, False)

    main_f = tb.Frame(log, padding=30)
    main_f.pack(fill="both", expand=True)

    tb.Label(main_f, text="🔐 Welcome Back", font=("Helvetica", 24, "bold"), bootstyle="info").pack(pady=(10, 5))
    tb.Label(main_f, text="Please enter your credentials", font=("Helvetica", 11), foreground="gray").pack(pady=(0, 15))
    tb.Separator(main_f).pack(fill="x", pady=10)

    tb.Label(main_f, text="Username", font=("Helvetica", 11, "bold")).pack(anchor="w", pady=(10, 2))
    user_entry = tb.Entry(main_f, font=("Helvetica", 12)); user_entry.pack(fill="x", pady=5)

    tb.Label(main_f, text="Password", font=("Helvetica", 11, "bold")).pack(anchor="w", pady=(10, 2))
    pass_entry = tb.Entry(main_f, show="*", font=("Helvetica", 12)); pass_entry.pack(fill="x", pady=5)

    attempts = [0]

    def check_login(event=None):
        if attempts[0] >= 5:
            messagebox.showerror("Locked", "Too many failed attempts. Restart the app.", parent=log); return
        username = user_entry.get().strip()
        password = pass_entry.get().strip()
        if not username or not password:
            messagebox.showerror("Error", "Username ও Password দাও।", parent=log); return
        with connect() as conn:
            row = conn.execute(
                "SELECT role FROM users WHERE username=? AND password=?",
                (username, hash_password(password))).fetchone()
        if not row:
            attempts[0] += 1
            messagebox.showerror("Error", f"ভুল credentials। {5-attempts[0]} বার বাকি।", parent=log); return
        log.destroy()
        if row[0] == "admin": admin_dashboard(username)
        elif row[0] == "staff": staff_dashboard(username)
        else: customer_dashboard(username)

    pass_entry.bind("<Return>", check_login)
    tb.Button(main_f, text="Login", bootstyle="primary", command=check_login).pack(pady=20, fill="x")

def add_profile_tab(notebook, username, dash_window):
    tab = tb.Frame(notebook)
    notebook.add(tab, text="⚙️ Profile & Settings")
    
    main_f = tb.Frame(tab, padding=30)
    main_f.pack(fill="both", expand=True)
    tb.Label(main_f, text="👤 User Profile", font=("Helvetica", 20, "bold"), bootstyle="info").pack(pady=(0, 10))
    
    with connect() as conn:
        user_info = conn.execute("SELECT email, mobile FROM users WHERE username=?", (username,)).fetchone()
    
    tb.Label(main_f, text="Email Address:").pack(anchor="w", pady=(10, 2))
    email_ent = tb.Entry(main_f, font=("Helvetica", 11)); email_ent.pack(fill="x", pady=2)
    email_ent.insert(0, user_info[0] if user_info[0] else "")
    
    tb.Label(main_f, text="Mobile Number:").pack(anchor="w", pady=(10, 2))
    mobile_ent = tb.Entry(main_f, font=("Helvetica", 11)); mobile_ent.pack(fill="x", pady=2)
    mobile_ent.insert(0, user_info[1] if user_info[1] else "")
    
    tb.Label(main_f, text="New Password (Optional):").pack(anchor="w", pady=(10, 2))
    pass_ent = tb.Entry(main_f, show="*", font=("Helvetica", 11)); pass_ent.pack(fill="x", pady=2)
    
    def save_profile():
        email = email_ent.get().strip()
        mobile = mobile_ent.get().strip()
        pw = pass_ent.get().strip()
        with connect() as conn:
            conn.execute("UPDATE users SET email=?, mobile=? WHERE username=?", (email, mobile, username))
            if pw:
                if len(pw) < 6:
                    messagebox.showerror("Error", "Password must be at least 6 characters.", parent=dash_window)
                    return
                conn.execute("UPDATE users SET password=? WHERE username=?", (hash_password(pw), username))
        messagebox.showinfo("Success", "Profile updated successfully!", parent=dash_window)
        pass_ent.delete(0, 'end')

    tb.Button(main_f, text="💾 Save Changes", bootstyle="success", command=save_profile).pack(pady=20)

# ================= CUSTOMER DASHBOARD =================
def customer_dashboard(username):
    dash = tb.Toplevel(app)
    dash.title(f"TripNest — {username}")
    dash.geometry("1150x700")

    header = tb.Frame(dash, bootstyle="primary", padding=(15, 10))
    header.pack(fill="x")
    tb.Label(header, text=f"✈ TripNest Pro  |  Welcome, {username}",
             font=("Arial", 16, "bold"), bootstyle="inverse-primary").pack(side="left")
    tb.Button(header, text="🚪 Logout", bootstyle="danger-outline", command=dash.destroy).pack(side="right")

    notebook = tb.Notebook(dash, bootstyle="info")
    notebook.pack(fill="both", expand=True, padx=15, pady=10)

    # =========================================================
    # TAB 1: ক্যালেন্ডার দিয়ে তারিখ বেছে ট্যুর খোঁজো
    # =========================================================
    tab_search = tb.Frame(notebook)
    notebook.add(tab_search, text="📅 তারিখ দিয়ে খোঁজো")

    tb.Label(tab_search, text="📅 ক্যালেন্ডার থেকে তারিখ বেছে ট্যুর খোঁজো",
             font=("Arial", 13, "bold")).pack(pady=10)

    date_filter_frame = tb.Labelframe(tab_search, text="তারিখ সিলেক্ট করো", padding=12)
    date_filter_frame.pack(fill="x", padx=10, pady=5)

    df_row = tb.Frame(date_filter_frame)
    df_row.pack(fill="x")

    date_search_var = tb.StringVar(value=date.today().strftime("%Y-%m-%d"))

    tb.Label(df_row, text="বেছে নেওয়া তারিখ:", font=("Arial", 10)).pack(side="left", padx=5)
    date_display = tb.Label(df_row, textvariable=date_search_var,
                            font=("Arial", 12, "bold"), foreground="cyan", width=14)
    date_display.pack(side="left", padx=5)

    def open_calendar():
        chosen = pick_date(dash, title="ট্যুরের তারিখ বেছে নাও")
        if chosen:
            date_search_var.set(chosen)
            do_date_search()

    tb.Button(df_row, text="📅 ক্যালেন্ডার খোলো", bootstyle="primary",
              command=open_calendar).pack(side="left", padx=8)
    tb.Button(df_row, text="🔍 খোঁজো", bootstyle="info",
              command=lambda: do_date_search()).pack(side="left", padx=4)
    tb.Button(df_row, text="🔄 সব দেখো", bootstyle="secondary-outline",
              command=lambda: [date_search_var.set(""), do_date_search()]).pack(side="left", padx=4)

    result_info = tb.Label(tab_search, text="", font=("Arial", 10), foreground="cyan")
    result_info.pack(pady=3)

    ds_cols = ("id","place","dest","start","end","duration","total_seats","booked","available","total_cost")
    ds_tree = ttk.Treeview(tab_search, columns=ds_cols, show="headings", selectmode="browse", height=10)
    for col, title, width in [
        ("id","ID",45),("place","ট্যুর নাম",140),("dest","গন্তব্য",120),
        ("start","শুরু তারিখ",105),("end","শেষ তারিখ",105),
        ("duration","মেয়াদ",120),("total_seats","মোট সিট",80),
        ("booked","বুক হয়েছে",85),("available","ফাঁকা আছে",85),
        ("total_cost","মোট খরচ (৳)",110)
    ]:
        ds_tree.heading(col, text=title)
        ds_tree.column(col, width=width, anchor="center")

    ds_sb = tb.Scrollbar(tab_search, orient="vertical", command=ds_tree.yview)
    ds_tree.configure(yscrollcommand=ds_sb.set)
    ds_tree.pack(side="left", fill="both", expand=True, padx=(8,0), pady=5)
    ds_sb.pack(side="right", fill="y", pady=5)

    ds_detail_frame = tb.Labelframe(tab_search, text="বিস্তারিত", padding=8)
    ds_detail_frame.pack(fill="x", padx=8, pady=4)
    ds_detail_lbl = tb.Label(ds_detail_frame,
                             text="👆 উপর থেকে একটা ট্যুর সিলেক্ট করো।",
                             wraplength=1050, justify="left")
    ds_detail_lbl.pack()

    def do_date_search():
        ds_tree.delete(*ds_tree.get_children())
        chosen = date_search_var.get().strip()
        with connect() as conn:
            if chosen:
                rows = conn.execute("""
                    SELECT t.id, t.place_name, t.destination,
                           t.tour_start_date, t.tour_end_date, t.duration,
                           t.total_seats, t.available_seats, t.total_cost, t.description,
                           (SELECT COUNT(*) FROM bookings b
                            WHERE b.tour_id=t.id AND b.status!='Cancelled') as booked
                    FROM tours t
                    WHERE t.tour_start_date <= ? AND t.tour_end_date >= ?
                    ORDER BY t.tour_start_date
                """, (chosen, chosen)).fetchall()
                result_info.config(
                    text=f"📅 '{chosen}' তারিখে {len(rows)} টা ট্যুর পাওয়া গেছে।"
                    if rows else f"❌ '{chosen}' তারিখে কোনো ট্যুর নেই।")
            else:
                rows = conn.execute("""
                    SELECT t.id, t.place_name, t.destination,
                           t.tour_start_date, t.tour_end_date, t.duration,
                           t.total_seats, t.available_seats, t.total_cost, t.description,
                           (SELECT COUNT(*) FROM bookings b
                            WHERE b.tour_id=t.id AND b.status!='Cancelled') as booked
                    FROM tours t ORDER BY t.tour_start_date
                """).fetchall()
                result_info.config(text=f"সব ট্যুর দেখাচ্ছে — মোট {len(rows)} টা।")

        for r in rows:
            tid, place, dest, start, end, dur, total_s, avail_s, cost, desc, booked = r
            tag = "full" if avail_s <= 0 else ("low" if avail_s <= 3 else "ok")
            ds_tree.insert("", "end",
                values=(tid, place, dest, start, end, dur, total_s, booked, avail_s, f"৳{cost:,.0f}"),
                tags=(tag,))
        ds_tree.tag_configure("full", foreground="red")
        ds_tree.tag_configure("low",  foreground="orange")
        ds_tree.tag_configure("ok",   foreground="lightgreen")

    def ds_on_select(event):
        sel = ds_tree.selection()
        if not sel: return
        v = ds_tree.item(sel[0])['values']
        avail = int(v[8])
        seat_color = ("🔴 সিট নেই!" if avail <= 0
                      else f"🟡 মাত্র {avail}টা ফাঁকা" if avail <= 3
                      else f"🟢 {avail}টা সিট ফাঁকা")
        ds_detail_lbl.config(
            text=f"📍 {v[1]} ({v[2]})   📅 {v[3]} থেকে {v[4]}   ⏱ {v[5]}   "
                 f"💰 {v[9]}   💺 মোট: {v[6]}  |  বুক: {v[7]}  |  {seat_color}")

    ds_tree.bind("<<TreeviewSelect>>", ds_on_select)

    def ds_book_tour():
        sel = ds_tree.selection()
        if not sel:
            messagebox.showerror("Error", "একটা ট্যুর সিলেক্ট করো!"); return
        v = ds_tree.item(sel[0])['values']
        tour_id, place, avail = v[0], v[1], int(v[8])
        if avail <= 0:
            messagebox.showerror("Error", f"'{place}' ট্যুরে কোনো সিট নেই!"); return
        phone = simpledialog.askstring("📞 ফোন নম্বর",
            f"বুকিংয়ের জন্য ফোন নম্বর দাও:\n{place}  ({v[3]} → {v[4]})", parent=dash)
        if not phone: return
        if not phone.strip().isdigit() or len(phone.strip()) < 10:
            messagebox.showerror("Error", "সঠিক ফোন নম্বর দাও।"); return
        cost = float(str(v[9]).replace("৳","").replace(",","").strip())
        if messagebox.askyesno("✅ বুকিং নিশ্চিত করো",
            f"ট্যুর: {place}\nতারিখ: {v[3]} → {v[4]}\nমোট খরচ: {v[9]}\nফোন: {phone}\n\nনিশ্চিত করবে?"):
            with connect() as conn:
                conn.execute(
                    "INSERT INTO bookings(customer_name,phone,tour_id,tour_place,total_price,"
                    "booking_date,status,assigned_staff,payment_status) "
                    "VALUES (?,?,?,?,?,?,'Pending','Unassigned','Unpaid')",
                    (username, phone.strip(), tour_id, place, cost, date.today().strftime("%Y-%m-%d")))
                conn.execute("UPDATE tours SET available_seats=available_seats-1 WHERE id=?", (tour_id,))
            messagebox.showinfo("✅ বুকিং হয়েছে!", "ট্যুর বুক হয়েছে! Admin confirm করলে জানাবে।")
            do_date_search()
            load_my_bookings()

    ds_btn_f = tb.Frame(tab_search)
    ds_btn_f.pack(pady=5)
    tb.Button(ds_btn_f, text="✅ এই ট্যুর বুক করো", bootstyle="success",
              command=ds_book_tour).pack(side="left", padx=5)

    do_date_search()

    # =========================================================
    # TAB 2: সব ট্যুর
    # =========================================================
    tab1 = tb.Frame(notebook)
    notebook.add(tab1, text="🌎 সব ট্যুর")

    search_frame = tb.Frame(tab1); search_frame.pack(fill="x", pady=8)
    tb.Label(search_frame, text="🔍 Search:", font=("Arial", 10)).pack(side="left", padx=5)
    search_var = tb.StringVar()
    tb.Entry(search_frame, textvariable=search_var, width=30).pack(side="left", padx=5)

    columns = ("id","place","destination","start","end","duration","total_s","avail","total","desc")
    tree = ttk.Treeview(tab1, columns=columns, show="headings", selectmode="browse", height=12)
    for col, title, width in [
        ("id","ID",45),("place","ট্যুর",130),("destination","গন্তব্য",110),
        ("start","শুরু",100),("end","শেষ",100),("duration","মেয়াদ",110),
        ("total_s","মোট সিট",75),("avail","ফাঁকা",65),
        ("total","মোট খরচ",95),("desc","বিবরণ",180)
    ]:
        tree.heading(col, text=title); tree.column(col, width=width, anchor="center")

    sb2 = tb.Scrollbar(tab1, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=sb2.set)
    tree.pack(side="left", fill="both", expand=True)
    sb2.pack(side="right", fill="y")

    all_tours = []

    def load_tours():
        nonlocal all_tours
        with connect() as conn:
            all_tours = conn.execute(
                "SELECT id,place_name,destination,tour_start_date,tour_end_date,duration,"
                "total_seats,available_seats,total_cost,description FROM tours ORDER BY tour_start_date"
            ).fetchall()
        filter_tours()

    def filter_tours(*args):
        q = search_var.get().lower()
        tree.delete(*tree.get_children())
        for row in all_tours:
            if q in str(row).lower():
                avail = row[7]
                tag = "full" if avail<=0 else ("low" if avail<=3 else "good")
                tree.insert("", "end", values=row, tags=(tag,))
        tree.tag_configure("full", foreground="red")
        tree.tag_configure("low",  foreground="orange")
        tree.tag_configure("good", foreground="lightgreen")

    search_var.trace_add("write", filter_tours)

    detail_frame = tb.Labelframe(tab1, text="Tour Details", padding=10)
    detail_frame.pack(fill="x", padx=5, pady=5)
    detail_label = tb.Label(detail_frame, text="Select a tour to see details.", wraplength=900, justify="left")
    detail_label.pack()

    def on_select(event):
        sel = tree.selection()
        if not sel: return
        v = tree.item(sel[0])['values']
        avail = int(v[7])
        seat_info = ("🔴 No seats!" if avail<=0 else f"🟡 Only {avail} left" if avail<=3 else f"🟢 {avail} available")
        detail_label.config(text=(
            f"📍 {v[1]} ({v[2]})   📅 {v[3]} → {v[4]}   ⏱ {v[5]}   "
            f"💺 Total: {v[6]} | {seat_info}   💰 ৳{float(v[8]):,.0f}   📝 {v[9]}"))

    tree.bind("<<TreeviewSelect>>", on_select)

    def book_tour():
        selected = tree.selection()
        if not selected:
            messagebox.showerror("Error", "Please select a tour!"); return
        item = tree.item(selected[0])['values']
        if int(item[7]) <= 0:
            messagebox.showerror("Error", "No seats available!"); return
        phone = simpledialog.askstring("📞 Phone",
            f"Enter your phone:\n{item[1]} — ৳{float(item[8]):,.0f}", parent=dash)
        if not phone: return
        if not phone.strip().isdigit() or len(phone.strip()) < 10:
            messagebox.showerror("Error", "Valid phone number দাও।"); return
        if messagebox.askyesno("Confirm Booking",
            f"Tour: {item[1]}\nDate: {item[3]} → {item[4]}\nCost: ৳{float(item[8]):,.0f}\nPhone: {phone}"):
            with connect() as conn:
                conn.execute(
                    "INSERT INTO bookings(customer_name,phone,tour_id,tour_place,total_price,"
                    "booking_date,status,assigned_staff,payment_status) "
                    "VALUES (?,?,?,?,?,?,'Pending','Unassigned','Unpaid')",
                    (username, phone.strip(), item[0], item[1], item[8], date.today().strftime("%Y-%m-%d")))
                conn.execute("UPDATE tours SET available_seats=available_seats-1 WHERE id=?", (item[0],))
            messagebox.showinfo("✅ Booked!", "Tour booked!\nWait for admin confirmation.")
            load_tours(); load_my_bookings()

    btn_frame = tb.Frame(tab1); btn_frame.pack(pady=5)
    tb.Button(btn_frame, text="✅ Book Selected Tour", bootstyle="success", command=book_tour).pack(side="left", padx=5)
    tb.Button(btn_frame, text="🔄 Refresh", bootstyle="info-outline", command=load_tours).pack(side="left", padx=5)
    load_tours()

    # =========================================================
    # TAB 3: My Bookings
    # =========================================================
    tab2 = tb.Frame(notebook)
    notebook.add(tab2, text="🎒 My Bookings")

    my_cols = ("id","place","date","price","status","payment","staff")
    my_tree = ttk.Treeview(tab2, columns=my_cols, show="headings", selectmode="browse", height=15)
    for col, title, width in [
        ("id","Booking ID",80),("place","Tour Place",150),("date","Date",100),
        ("price","Cost (৳)",90),("status","Status",100),("payment","Payment",100),("staff","Guide",130)
    ]:
        my_tree.heading(col, text=title); my_tree.column(col, width=width, anchor="center")

    my_sb = tb.Scrollbar(tab2, orient="vertical", command=my_tree.yview)
    my_tree.configure(yscrollcommand=my_sb.set)
    my_tree.pack(side="left", fill="both", expand=True, padx=(5,0), pady=5)
    my_sb.pack(side="right", fill="y", pady=5)

    def load_my_bookings():
        my_tree.delete(*my_tree.get_children())
        with connect() as conn:
            rows = conn.execute(
                "SELECT id,tour_place,booking_date,total_price,status,payment_status,assigned_staff "
                "FROM bookings WHERE customer_name=? ORDER BY id DESC", (username,)).fetchall()
        for row in rows:
            my_tree.insert("", "end", values=row, tags=(row[4].lower(),))
        my_tree.tag_configure("confirmed", foreground="green")
        my_tree.tag_configure("pending",   foreground="orange")
        my_tree.tag_configure("cancelled", foreground="red")

    def cancel_booking():
        sel = my_tree.selection()
        if not sel:
            messagebox.showerror("Error", "একটা booking সিলেক্ট করো।"); return
        vals = my_tree.item(sel[0])['values']
        b_id, status = vals[0], vals[4]
        if status == "Cancelled":
            messagebox.showinfo("Info", "Already cancelled."); return
        if status == "Confirmed":
            messagebox.showwarning("Warning", "Confirmed bookings cancel করতে Admin-কে জানাও।"); return
        if messagebox.askyesno("Cancel", f"Booking #{b_id} cancel করবে?"):
            with connect() as conn:
                tour_id = conn.execute("SELECT tour_id FROM bookings WHERE id=?", (b_id,)).fetchone()[0]
                conn.execute("UPDATE bookings SET status='Cancelled' WHERE id=?", (b_id,))
                conn.execute("UPDATE tours SET available_seats=available_seats+1 WHERE id=?", (tour_id,))
            messagebox.showinfo("Done", "Booking cancelled.")
            load_my_bookings(); load_tours()

    def mark_paid():
        sel = my_tree.selection()
        if not sel: return
        vals = my_tree.item(sel[0])['values']
        b_id, status, payment = vals[0], vals[4], vals[5]
        if status != "Confirmed":
            messagebox.showwarning("Wait", "Confirmed হলে payment করা যাবে।"); return
        if payment == "Paid":
            messagebox.showinfo("Info", "Already paid!"); return
        if messagebox.askyesno("💳 Payment", f"৳{float(vals[3]):,.0f} payment confirm করবে?"):
            with connect() as conn:
                conn.execute("UPDATE bookings SET payment_status='Paid' WHERE id=?", (b_id,))
            messagebox.showinfo("✅ Done", "Payment recorded!")
            load_my_bookings()

    def leave_review():
        sel = my_tree.selection()
        if not sel: return
        vals = my_tree.item(sel[0])['values']
        if vals[4] != "Confirmed":
            messagebox.showwarning("Wait", "You can only review Confirmed tours.")
            return
        
        rev_win = tb.Toplevel(dash)
        rev_win.title("Leave a Review")
        rev_win.geometry("400x300")
        
        tb.Label(rev_win, text=f"Review for {vals[1]}", font=("Helvetica", 14, "bold")).pack(pady=10)
        
        f1 = tb.Frame(rev_win); f1.pack(pady=5)
        tb.Label(f1, text="Rating (1-5):").pack(side="left")
        rating_var = tb.StringVar(value="5")
        tb.Combobox(f1, textvariable=rating_var, values=["1", "2", "3", "4", "5"], width=5, state="readonly").pack(side="left", padx=5)
        
        tb.Label(rev_win, text="Comment:").pack(anchor="w", padx=20, pady=(10,0))
        comment_txt = tb.Text(rev_win, height=4, width=40)
        comment_txt.pack(padx=20, pady=5)
        
        def save_rev():
            r = int(rating_var.get())
            c = comment_txt.get("1.0", "end").strip()
            with connect() as conn:
                conn.execute("INSERT INTO reviews(tour_id, tour_place, customer_name, rating, comment, created_at) VALUES (?,?,?,?,?,?)",
                             (vals[0], vals[1], username, r, c, date.today().strftime("%Y-%m-%d")))
            messagebox.showinfo("Success", "Review submitted! Thank you.", parent=rev_win)
            rev_win.destroy()
            
        tb.Button(rev_win, text="Submit Review", bootstyle="success", command=save_rev).pack(pady=10)

    btn2_frame = tb.Frame(tab2); btn2_frame.pack(pady=8)
    tb.Button(btn2_frame, text="❌ Cancel Booking", bootstyle="danger",      command=cancel_booking).pack(side="left", padx=5)
    tb.Button(btn2_frame, text="💳 Mark as Paid",   bootstyle="success",     command=mark_paid).pack(side="left", padx=5)
    tb.Button(btn2_frame, text="⭐ Leave Review",    bootstyle="warning",     command=leave_review).pack(side="left", padx=5)
    tb.Button(btn2_frame, text="🔄 Refresh",         bootstyle="info-outline",command=load_my_bookings).pack(side="left", padx=5)
    load_my_bookings()

    # =========================================================
    # TAB 4: Custom Tour Request
    # =========================================================
    tab_custom = tb.Frame(notebook)
    notebook.add(tab_custom, text="📝 Request Custom Tour")

    c_form_f = tb.Labelframe(tab_custom, text="নতুন Request দাও", padding=15)
    c_form_f.pack(fill="x", padx=15, pady=10)

    tb.Label(c_form_f, text="Destination (কোথায় যেতে চাও):").grid(row=0, column=0, padx=5, pady=5, sticky="e")
    c_dest_ent = tb.Entry(c_form_f, width=30)
    c_dest_ent.grid(row=0, column=1, padx=5, pady=5)

    tb.Label(c_form_f, text="Number of People:").grid(row=0, column=2, padx=5, pady=5, sticky="e")
    c_people_ent = tb.Entry(c_form_f, width=10)
    c_people_ent.grid(row=0, column=3, padx=5, pady=5)

    tb.Label(c_form_f, text="Phone Number:").grid(row=1, column=0, padx=5, pady=5, sticky="e")
    c_phone_ent = tb.Entry(c_form_f, width=30)
    c_phone_ent.grid(row=1, column=1, padx=5, pady=5)

    tb.Label(c_form_f, text="Notes (Optional):").grid(row=1, column=2, padx=5, pady=5, sticky="e")
    c_notes_ent = tb.Entry(c_form_f, width=30)
    c_notes_ent.grid(row=1, column=3, padx=5, pady=5)

    def submit_custom_request():
        dest = c_dest_ent.get().strip()
        people = c_people_ent.get().strip()
        phone = c_phone_ent.get().strip()
        notes = c_notes_ent.get().strip()
        if not dest or not people or not phone:
            messagebox.showerror("Error", "Destination, People এবং Phone দিতে হবে।")
            return
        if not people.isdigit():
            messagebox.showerror("Error", "People সংখ্যা হতে হবে।")
            return
        with connect() as conn:
            conn.execute("INSERT INTO custom_requests(customer_name, phone, destination, num_people, notes) VALUES (?,?,?,?,?)",
                         (username, phone, dest, int(people), notes))
        messagebox.showinfo("Success", "Request পাঠানো হয়েছে! Admin cost ও date ঠিক করলে এখানে দেখতে পাবে।")
        c_dest_ent.delete(0, 'end'); c_people_ent.delete(0, 'end'); c_phone_ent.delete(0, 'end'); c_notes_ent.delete(0, 'end')
        load_custom_requests()

    tb.Button(c_form_f, text="📤 Submit Request", bootstyle="primary", command=submit_custom_request).grid(row=2, column=0, columnspan=4, pady=10)

    cr_cols = ("id", "dest", "people", "status", "price", "start", "end")
    cr_tree = ttk.Treeview(tab_custom, columns=cr_cols, show="headings", height=8)
    for col, title, width in [("id","ID",40), ("dest","Destination",150), ("people","People",60),
                              ("status","Status",100), ("price","Proposed Price",120),
                              ("start","Start Date",100), ("end","End Date",100)]:
        cr_tree.heading(col, text=title); cr_tree.column(col, width=width, anchor="center")
    
    cr_sb = tb.Scrollbar(tab_custom, orient="vertical", command=cr_tree.yview)
    cr_tree.configure(yscrollcommand=cr_sb.set)
    cr_tree.pack(side="left", fill="both", expand=True, padx=(15,0), pady=10)
    cr_sb.pack(side="right", fill="y", pady=10)

    def load_custom_requests():
        cr_tree.delete(*cr_tree.get_children())
        with connect() as conn:
            rows = conn.execute("SELECT id, destination, num_people, status, proposed_price, proposed_start_date, proposed_end_date FROM custom_requests WHERE customer_name=? ORDER BY id DESC", (username,)).fetchall()
        for r in rows:
            tag = "pending" if r[3] == "Pending" else ("proposed" if r[3] == "Proposed" else "accepted")
            cr_tree.insert("", "end", values=(r[0], r[1], r[2], r[3], f"৳{r[4]:,.0f}" if r[4] else "-", r[5] or "-", r[6] or "-"), tags=(tag,))
        cr_tree.tag_configure("pending", foreground="orange")
        cr_tree.tag_configure("proposed", foreground="cyan")
        cr_tree.tag_configure("accepted", foreground="green")

    def accept_custom_proposal():
        sel = cr_tree.selection()
        if not sel: return
        vals = cr_tree.item(sel[0])['values']
        if vals[3] != "Proposed":
            messagebox.showwarning("Warning", "Admin এখনও propose করেনি বা এটা already accepted!")
            return
        if messagebox.askyesno("Confirm", f"{vals[1]} ট্যুরটি {vals[4]} খরচে confirm করবে?"):
            with connect() as conn:
                req = conn.execute("SELECT phone, num_people, proposed_price, proposed_start_date, proposed_end_date FROM custom_requests WHERE id=?", (vals[0],)).fetchone()
                
                # Create a specific custom tour for them in tours
                conn.execute("INSERT INTO tours(place_name, destination, duration, price, food_cost, hotel_cost, total_cost, total_seats, available_seats, tour_start_date, tour_end_date, description) VALUES (?,?, 'Custom', ?, 0, 0, ?, ?, 0, ?, ?, 'Custom Tour Request')",
                             (f"Custom: {vals[1]}", vals[1], req[2], req[2], req[1], req[3], req[4]))
                new_tour_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
                
                # Book it
                conn.execute("INSERT INTO bookings(customer_name, phone, tour_id, tour_place, total_price, booking_date, status, assigned_staff, payment_status) VALUES (?,?,?,?,?,?,'Pending','Unassigned','Unpaid')",
                             (username, req[0], new_tour_id, f"Custom: {vals[1]}", req[2], date.today().strftime("%Y-%m-%d")))
                
                # Update status
                conn.execute("UPDATE custom_requests SET status='Accepted' WHERE id=?", (vals[0],))
            messagebox.showinfo("✅ Success", "Custom Tour booked! Admin will assign staff soon.")
            load_custom_requests()
            load_my_bookings()

    c_btn_f = tb.Frame(tab_custom); c_btn_f.pack(pady=5)
    tb.Button(c_btn_f, text="✅ Accept Proposal & Book", bootstyle="success", command=accept_custom_proposal).pack(side="left", padx=5)
    tb.Button(c_btn_f, text="🔄 Refresh", bootstyle="info-outline", command=load_custom_requests).pack(side="left", padx=5)

    load_custom_requests()
    add_profile_tab(notebook, username, dash)

# ================= STAFF DASHBOARD =================
def staff_dashboard(username):
    dash = tb.Toplevel(app)
    dash.title(f"Staff — {username}")
    dash.geometry("950x550")

    header = tb.Frame(dash, bootstyle="success", padding=(15,10)); header.pack(fill="x")
    tb.Label(header, text=f"🧳 Staff Panel  |  {username}",
             font=("Arial",16,"bold"), bootstyle="inverse-success").pack(side="left")
    tb.Button(header, text="🚪 Logout", bootstyle="danger-outline", command=dash.destroy).pack(side="right")

    notebook = tb.Notebook(dash, bootstyle="success")
    notebook.pack(fill="both", expand=True, padx=15, pady=10)

    tab1 = tb.Frame(notebook)
    notebook.add(tab1, text="📋 My Assigned Tours")
    tree = ttk.Treeview(tab1, columns=("id","cust","phone","place","date","payment"), show="headings", height=14)
    for col, title, width in [("id","Booking ID",80),("cust","Customer",130),("phone","Phone",120),
                               ("place","Destination",150),("date","Booking Date",110),("payment","Payment",90)]:
        tree.heading(col, text=title); tree.column(col, width=width, anchor="center")
    tree.pack(fill="both", expand=True, padx=5, pady=5)

    def load_assignments():
        tree.delete(*tree.get_children())
        with connect() as conn:
            rows = conn.execute(
                "SELECT id,customer_name,phone,tour_place,booking_date,payment_status "
                "FROM bookings WHERE assigned_staff=? AND status='Confirmed' ORDER BY id DESC",
                (username,)).fetchall()
        for row in rows:
            tree.insert("", "end", values=row, tags=("paid" if row[5]=="Paid" else "unpaid",))
        tree.tag_configure("paid", foreground="green")
        tree.tag_configure("unpaid", foreground="orange")

    tb.Button(tab1, text="🔄 Refresh", bootstyle="info-outline", command=load_assignments).pack(pady=8)
    load_assignments()

    tab2 = tb.Frame(notebook)
    notebook.add(tab2, text="📊 My Stats")
    with connect() as conn:
        total = conn.execute("SELECT COUNT(*) FROM bookings WHERE assigned_staff=? AND status='Confirmed'", (username,)).fetchone()[0]
        paid  = conn.execute("SELECT COUNT(*) FROM bookings WHERE assigned_staff=? AND status='Confirmed' AND payment_status='Paid'", (username,)).fetchone()[0]
    sf = tb.Frame(tab2, padding=30); sf.pack(fill="both", expand=True)
    tb.Label(sf, text="📊 Your Statistics", font=("Arial",16,"bold")).pack(pady=10)
    for label, val in [("Total Confirmed Tours:",total),("Paid Bookings:",paid),("Pending Payments:",total-paid)]:
        r = tb.Frame(sf); r.pack(fill="x", pady=4)
        tb.Label(r, text=label, font=("Arial",12), width=25, anchor="w").pack(side="left")
        tb.Label(r, text=str(val), font=("Arial",12,"bold"), bootstyle="primary").pack(side="left")
    add_profile_tab(notebook, username, dash)

# ================= ADMIN DASHBOARD =================
def admin_dashboard(username):
    dash = tb.Toplevel(app)
    dash.title("Admin Panel — TripNest Pro")
    dash.geometry("1250x750")

    header = tb.Frame(dash, bootstyle="dark", padding=(15,10)); header.pack(fill="x")
    tb.Label(header, text="🛡 Administrator Dashboard",
             font=("Arial",17,"bold"), bootstyle="inverse-dark").pack(side="left")
    tb.Button(header, text="🚪 Logout", bootstyle="danger-outline", command=dash.destroy).pack(side="right")

    notebook = tb.Notebook(dash, bootstyle="dark")
    notebook.pack(fill="both", expand=True, padx=15, pady=10)

    # ====== TAB 1: Manage Bookings ======
    tab_bookings = tb.Frame(notebook)
    notebook.add(tab_bookings, text="📋 Manage Bookings")

    filter_frame = tb.Frame(tab_bookings); filter_frame.pack(fill="x", pady=5)
    tb.Label(filter_frame, text="Filter:").pack(side="left", padx=5)
    status_var = tb.StringVar(value="All")
    for s in ["All","Pending","Confirmed","Cancelled"]:
        tb.Radiobutton(filter_frame, text=s, variable=status_var, value=s,
                       command=lambda: load_all_bookings()).pack(side="left", padx=4)
    tb.Label(filter_frame, text="  🔍 Search:").pack(side="left", padx=5)
    b_search_var = tb.StringVar()
    tb.Entry(filter_frame, textvariable=b_search_var, width=20).pack(side="left")

    b_cols = ("id","cust","phone","tour","price","date","status","payment","staff")
    b_tree = ttk.Treeview(tab_bookings, columns=b_cols, show="headings", height=15)
    for col, title, width in [
        ("id","ID",50),("cust","Customer",120),("phone","Phone",110),
        ("tour","Tour Place",130),("price","Cost (৳)",90),("date","Date",100),
        ("status","Status",90),("payment","Payment",90),("staff","Staff",120)
    ]:
        b_tree.heading(col, text=title); b_tree.column(col, width=width, anchor="center")
    b_sb = tb.Scrollbar(tab_bookings, orient="vertical", command=b_tree.yview)
    b_tree.configure(yscrollcommand=b_sb.set)
    b_tree.pack(side="left", fill="both", expand=True)
    b_sb.pack(side="right", fill="y")

    all_bookings_cache = []

    def load_all_bookings():
        nonlocal all_bookings_cache
        with connect() as conn:
            all_bookings_cache = conn.execute(
                "SELECT id,customer_name,phone,tour_place,total_price,booking_date,"
                "status,payment_status,assigned_staff FROM bookings ORDER BY id DESC").fetchall()
        apply_booking_filter()

    def apply_booking_filter(*args):
        b_tree.delete(*b_tree.get_children())
        sf = status_var.get(); q = b_search_var.get().lower()
        for row in all_bookings_cache:
            if sf != "All" and row[6] != sf: continue
            if q and q not in str(row).lower(): continue
            b_tree.insert("", "end", values=row, tags=(row[6].lower(),))
        b_tree.tag_configure("confirmed", foreground="green")
        b_tree.tag_configure("pending",   foreground="orange")
        b_tree.tag_configure("cancelled", foreground="red")

    b_search_var.trace_add("write", apply_booking_filter)

    def approve_and_assign():
        sel = b_tree.selection()
        if not sel: messagebox.showerror("Error", "একটা booking সিলেক্ট করো।"); return
        vals = b_tree.item(sel[0])['values']
        b_id, status = vals[0], vals[6]
        if status == "Cancelled": messagebox.showwarning("Warning", "Cancelled booking-এ assign হবে না।"); return
        if status == "Confirmed":
            if not messagebox.askyesno("Re-assign", "Already confirmed। Re-assign করবে?"): return
        with connect() as conn:
            staff_list = [r[0] for r in conn.execute("SELECT name FROM staff ORDER BY name").fetchall()]
        if not staff_list: messagebox.showerror("Error", "কোনো staff নেই!"); return
        win = tb.Toplevel(dash); win.title("Assign Staff"); win.geometry("320x200")
        tb.Label(win, text=f"Booking #{b_id} — {vals[3]}", font=("Arial",11,"bold")).pack(pady=12)
        combo = tb.Combobox(win, values=staff_list, state="readonly", width=25)
        combo.pack(pady=8); combo.current(0)
        def save_assign():
            with connect() as conn:
                conn.execute("UPDATE bookings SET status='Confirmed',assigned_staff=? WHERE id=?", (combo.get(), b_id))
            messagebox.showinfo("✅ Done", f"Confirmed! Staff: {combo.get()}")
            win.destroy(); load_all_bookings()
        tb.Button(win, text="✅ Confirm", bootstyle="success", command=save_assign).pack(pady=5)

    def cancel_booking_admin():
        sel = b_tree.selection()
        if not sel: return
        vals = b_tree.item(sel[0])['values']
        b_id, status = vals[0], vals[6]
        if status == "Cancelled": messagebox.showinfo("Info", "Already cancelled."); return
        if messagebox.askyesno("Cancel", f"Booking #{b_id} cancel করবে?"):
            with connect() as conn:
                tour_id = conn.execute("SELECT tour_id FROM bookings WHERE id=?", (b_id,)).fetchone()[0]
                conn.execute("UPDATE bookings SET status='Cancelled' WHERE id=?", (b_id,))
                conn.execute("UPDATE tours SET available_seats=available_seats+1 WHERE id=?", (tour_id,))
            messagebox.showinfo("Done", "Cancelled, seat restored.")
            load_all_bookings()

    def export_bookings():
        fname = f"bookings_export_{date.today()}.csv"
        with connect() as conn:
            rows = conn.execute("SELECT id,customer_name,phone,tour_place,total_price,booking_date,status,payment_status,assigned_staff FROM bookings ORDER BY id DESC").fetchall()
        with open(fname, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["ID","Customer","Phone","Tour","Price","Date","Status","Payment","Staff"])
            w.writerows(rows)
        messagebox.showinfo("✅ Exported", f"Saved: {os.path.abspath(fname)}")

    b_btn = tb.Frame(tab_bookings); b_btn.pack(pady=8)
    tb.Button(b_btn, text="👤 Assign & Confirm", bootstyle="success",          command=approve_and_assign).pack(side="left", padx=5)
    tb.Button(b_btn, text="❌ Cancel Booking",   bootstyle="danger",            command=cancel_booking_admin).pack(side="left", padx=5)
    tb.Button(b_btn, text="📤 Export CSV",        bootstyle="info",             command=export_bookings).pack(side="left", padx=5)
    tb.Button(b_btn, text="🔄 Refresh",           bootstyle="secondary-outline", command=load_all_bookings).pack(side="left", padx=5)
    load_all_bookings()

    # ====== TAB 2: Manage Tours ======
    tab_tours = tb.Frame(notebook)
    notebook.add(tab_tours, text="🏝 Manage Tours")

    tour_cols = ("id","place","dest","start","end","dur","total_s","avail","total","desc")
    t_tree = ttk.Treeview(tab_tours, columns=tour_cols, show="headings", height=10)
    for col, title, width in [
        ("id","ID",40),("place","Place",130),("dest","Destination",120),
        ("start","Start Date",100),("end","End Date",100),("dur","Duration",110),
        ("total_s","Total Seats",85),("avail","Available",80),
        ("total","Total Cost",100),("desc","Description",160)
    ]:
        t_tree.heading(col, text=title); t_tree.column(col, width=width, anchor="center")
    t_tree.pack(fill="both", expand=True, padx=5, pady=5)

    def load_tours_admin():
        t_tree.delete(*t_tree.get_children())
        with connect() as conn:
            rows = conn.execute(
                "SELECT id,place_name,destination,tour_start_date,tour_end_date,duration,"
                "total_seats,available_seats,total_cost,description FROM tours ORDER BY tour_start_date").fetchall()
        for row in rows:
            avail = row[7]
            tag = "full" if avail<=0 else ("low" if avail<=3 else "ok")
            t_tree.insert("", "end", values=row, tags=(tag,))
        t_tree.tag_configure("full", foreground="red")
        t_tree.tag_configure("low",  foreground="orange")
        t_tree.tag_configure("ok",   foreground="lightgreen")

    # =====================================================
    # TOUR ADD / EDIT FORM — যেকোনো জায়গা add করা যাবে
    # =====================================================
    def open_tour_form(edit_data=None):
        form = tb.Toplevel(dash)
        form.title("➕ নতুন Tour Add করো" if not edit_data else "✏ Tour Edit করো")
        form.geometry("560x750")
        form.resizable(False, False)

        tb.Label(form,
                 text="➕ নতুন Tour Add করো" if not edit_data else "✏ Tour Edit করো",
                 font=("Arial", 15, "bold")).pack(pady=10)
        tb.Label(form, text="যেকোনো দেশ বা জায়গার tour add করতে পারবে।",
                 font=("Arial", 9), foreground="gray").pack()
        tb.Separator(form).pack(fill="x", pady=6)

        # Scrollable inner frame
        canvas = tb.Canvas(form)
        scrollbar = tb.Scrollbar(form, orient="vertical", command=canvas.yview)
        scroll_frame = tb.Frame(canvas)
        scroll_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0,0), window=scroll_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side="left", fill="both", expand=True, padx=10)
        scrollbar.pack(side="right", fill="y")

        fields = {}

        def make_field(label_text, key, hint="", required=False):
            color = "cyan" if required else "white"
            tb.Label(scroll_frame, text=("★ " if required else "  ") + label_text,
                     foreground=color, font=("Arial", 10, "bold" if required else "normal")).pack(anchor="w", pady=(8,1))
            if hint:
                tb.Label(scroll_frame, text="  💡 " + hint, font=("Arial",8), foreground="#888").pack(anchor="w", padx=8)
            e = tb.Entry(scroll_frame, font=("Arial", 11))
            e.pack(fill="x", pady=2, padx=8)
            fields[key] = e

        make_field("ট্যুরের নাম (Place Name)", "place_name",
                   "যেমন: Cox's Bazar, Paris, Maldives, Darjeeling, Thailand", required=True)

        make_field("গন্তব্য / Destination", "destination",
                   "যেমন: Chittagong BD, France, Thailand, India", required=True)

        make_field("মেয়াদ (Duration)", "duration",
                   "যেমন: 3 Days 2 Nights, 5 Days 4 Nights, 1 Week")

        # ---- Start Date ----
        tb.Label(scroll_frame, text="★ ট্যুর শুরুর তারিখ",
                 foreground="cyan", font=("Arial",10,"bold")).pack(anchor="w", pady=(8,1))
        tb.Label(scroll_frame, text="  💡 ক্যালেন্ডার থেকে বেছে নাও",
                 font=("Arial",8), foreground="#888").pack(anchor="w", padx=8)
        start_date_var = tb.StringVar(value="")
        start_row = tb.Frame(scroll_frame); start_row.pack(fill="x", padx=8, pady=2)
        tb.Label(start_row, textvariable=start_date_var,
                 font=("Arial",12,"bold"), foreground="cyan", width=14, anchor="w").pack(side="left")
        def pick_start():
            d = pick_date(form, "ট্যুর শুরুর তারিখ বেছে নাও")
            if d: start_date_var.set(d)
        tb.Button(start_row, text="📅 ক্যালেন্ডার", bootstyle="primary-outline",
                  command=pick_start).pack(side="left", padx=6)
        fields["tour_start_date"] = start_date_var

        # ---- End Date ----
        tb.Label(scroll_frame, text="★ ট্যুর শেষের তারিখ",
                 foreground="cyan", font=("Arial",10,"bold")).pack(anchor="w", pady=(8,1))
        tb.Label(scroll_frame, text="  💡 ক্যালেন্ডার থেকে বেছে নাও",
                 font=("Arial",8), foreground="#888").pack(anchor="w", padx=8)
        end_date_var = tb.StringVar(value="")
        end_row = tb.Frame(scroll_frame); end_row.pack(fill="x", padx=8, pady=2)
        tb.Label(end_row, textvariable=end_date_var,
                 font=("Arial",12,"bold"), foreground="cyan", width=14, anchor="w").pack(side="left")
        def pick_end():
            d = pick_date(form, "ট্যুর শেষের তারিখ বেছে নাও")
            if d: end_date_var.set(d)
        tb.Button(end_row, text="📅 ক্যালেন্ডার", bootstyle="primary-outline",
                  command=pick_end).pack(side="left", padx=6)
        fields["tour_end_date"] = end_date_var

        make_field("Base Price (৳)", "price",
                   "শুধু ট্যুর ফি — 0 দিও না", required=True)
        make_field("Food Cost (৳)", "food_cost",
                   "খাবার খরচ — না থাকলে 0")
        make_field("Hotel Cost (৳)", "hotel_cost",
                   "হোটেল খরচ — না থাকলে 0")

        # Auto total label
        cost_lbl = tb.Label(scroll_frame, text="💰 মোট = হিসাব হবে",
                            foreground="yellow", font=("Arial",11,"bold"))
        cost_lbl.pack(anchor="w", padx=8, pady=4)

        def recalc(*a):
            try:
                p = float(fields["price"].get() or 0)
                f = float(fields["food_cost"].get() or 0)
                h = float(fields["hotel_cost"].get() or 0)
                cost_lbl.config(
                    text=f"💰 মোট = ৳{p+f+h:,.0f}  (Base ৳{p:,.0f} + Food ৳{f:,.0f} + Hotel ৳{h:,.0f})")
            except ValueError:
                cost_lbl.config(text="💰 মোট: সংখ্যা দাও")

        for k in ["price","food_cost","hotel_cost"]:
            fields[k].bind("<KeyRelease>", recalc)

        make_field("মোট Seat সংখ্যা", "total_seats",
                   "কতজন যেতে পারবে", required=True)
        make_field("বিবরণ (Description)", "description",
                   "ট্যুর সম্পর্কে সংক্ষিপ্ত তথ্য")

        tb.Label(scroll_frame, text="★ চিহ্নিত field অবশ্যই পূরণ করতে হবে",
                 font=("Arial",9), foreground="cyan").pack(anchor="w", padx=8, pady=6)

        # Pre-fill for edit
        if edit_data:
            with connect() as conn:
                row = conn.execute(
                    "SELECT id,place_name,destination,tour_start_date,tour_end_date,duration,"
                    "price,food_cost,hotel_cost,total_seats,available_seats,description "
                    "FROM tours WHERE id=?", (edit_data[0],)).fetchone()
            if row:
                for key, val in {
                    "place_name": row[1], "destination": row[2], "duration": row[5],
                    "price": row[6], "food_cost": row[7], "hotel_cost": row[8],
                    "total_seats": row[9], "description": row[11]
                }.items():
                    fields[key].insert(0, str(val) if val else "")
                start_date_var.set(row[3] or "")
                end_date_var.set(row[4] or "")
                recalc()

        def save_tour():
            place  = fields["place_name"].get().strip()
            dest   = fields["destination"].get().strip()
            dur    = fields["duration"].get().strip()
            s_date = fields["tour_start_date"].get().strip()
            e_date = fields["tour_end_date"].get().strip()
            desc   = fields["description"].get().strip()

            if not place or not dest:
                messagebox.showerror("Error", "ট্যুরের নাম ও গন্তব্য দাও!", parent=form); return
            if not s_date or not e_date:
                messagebox.showerror("Error", "📅 শুরু ও শেষ তারিখ ক্যালেন্ডার থেকে বেছে নাও!", parent=form); return
            if s_date > e_date:
                messagebox.showerror("Error", "শুরু তারিখ শেষ তারিখের আগে হতে হবে!", parent=form); return
            try:
                price   = float(fields["price"].get() or 0)
                food    = float(fields["food_cost"].get() or 0)
                hotel   = float(fields["hotel_cost"].get() or 0)
                t_seats = int(fields["total_seats"].get())
                total   = price + food + hotel
            except ValueError:
                messagebox.showerror("Error", "Price, Cost ও Seat অবশ্যই সংখ্যা হতে হবে।", parent=form); return
            if price <= 0:
                messagebox.showerror("Error", "Base Price দিতে হবে!", parent=form); return
            if t_seats <= 0:
                messagebox.showerror("Error", "Seat সংখ্যা দিতে হবে!", parent=form); return

            with connect() as conn:
                if edit_data:
                    old = conn.execute("SELECT total_seats,available_seats FROM tours WHERE id=?", (edit_data[0],)).fetchone()
                    booked = (old[0]-old[1]) if old else 0
                    new_avail = max(0, t_seats - booked)
                    conn.execute("""UPDATE tours SET place_name=?,destination=?,duration=?,
                        tour_start_date=?,tour_end_date=?,price=?,food_cost=?,hotel_cost=?,
                        total_cost=?,total_seats=?,available_seats=?,description=? WHERE id=?""",
                        (place,dest,dur,s_date,e_date,price,food,hotel,total,t_seats,new_avail,desc,edit_data[0]))
                    messagebox.showinfo("✅ Updated", f"'{place}' আপডেট হয়েছে!", parent=form)
                else:
                    conn.execute("""INSERT INTO tours(place_name,destination,duration,
                        tour_start_date,tour_end_date,price,food_cost,hotel_cost,
                        total_cost,total_seats,available_seats,description)
                        VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
                        (place,dest,dur,s_date,e_date,price,food,hotel,total,t_seats,t_seats,desc))
                    messagebox.showinfo("✅ Tour Added!",
                        f"নতুন Tour add হয়েছে!\n\n"
                        f"📍 {place}\n🗺  {dest}\n📅 {s_date} → {e_date}\n"
                        f"💰 ৳{total:,.0f}\n💺 {t_seats} seats\n📝 {desc}", parent=form)
            form.destroy()
            load_tours_admin()

        tb.Button(scroll_frame, text="💾 Tour Save করো", bootstyle="success",
                  command=save_tour).pack(pady=15, fill="x", padx=8)

    def add_tour():  open_tour_form()
    def edit_tour():
        sel = t_tree.selection()
        if not sel: messagebox.showerror("Error", "একটা tour সিলেক্ট করো।"); return
        open_tour_form(t_tree.item(sel[0])['values'])
    def delete_tour():
        sel = t_tree.selection()
        if not sel: messagebox.showerror("Error", "একটা tour সিলেক্ট করো।"); return
        vals = t_tree.item(sel[0])['values']
        if messagebox.askyesno("Delete", f"'{vals[1]}' delete করবে?"):
            with connect() as conn:
                conn.execute("DELETE FROM tours WHERE id=?", (vals[0],))
            load_tours_admin()

    t_btn = tb.Frame(tab_tours); t_btn.pack(pady=8)
    tb.Button(t_btn, text="➕ Add Tour",    bootstyle="success",          command=add_tour).pack(side="left", padx=5)
    tb.Button(t_btn, text="✏ Edit Tour",   bootstyle="warning",           command=edit_tour).pack(side="left", padx=5)
    tb.Button(t_btn, text="🗑 Delete Tour", bootstyle="danger",            command=delete_tour).pack(side="left", padx=5)
    tb.Button(t_btn, text="🔄 Refresh",    bootstyle="secondary-outline", command=load_tours_admin).pack(side="left", padx=5)
    load_tours_admin()

    # ====== TAB 3: Manage Staff ======
    tab_staff = tb.Frame(notebook)
    notebook.add(tab_staff, text="👥 Manage Staff")
    s_cols = ("id","name","phone","tour_place","exp","status")
    s_tree = ttk.Treeview(tab_staff, columns=s_cols, show="headings", height=12)
    for col, title, width in [("id","ID",50),("name","Name",150),("phone","Phone",120),
                               ("tour_place","Tour Place",150),("exp","Experience (yrs)",120),("status","Status",100)]:
        s_tree.heading(col, text=title); s_tree.column(col, width=width, anchor="center")
    s_tree.pack(fill="both", expand=True, padx=5, pady=5)

    def load_staff():
        s_tree.delete(*s_tree.get_children())
        with connect() as conn:
            rows = conn.execute("SELECT id,name,phone,tour_place,experience,status FROM staff ORDER BY id").fetchall()
        for row in rows: s_tree.insert("", "end", values=row)

    def open_staff_form(edit_data=None):
        form = tb.Toplevel(dash)
        form.title("Add Staff" if not edit_data else "Edit Staff")
        form.geometry("400x420")
        tb.Label(form, text="👤 Staff Details", font=("Arial",14,"bold")).pack(pady=10)
        frame = tb.Frame(form, padding=15); frame.pack(fill="both", expand=True)
        fields = {}
        for label, key in [("Full Name","name"),("Phone","phone"),("Tour Place","tour_place"),("Experience (years)","experience")]:
            tb.Label(frame, text=label).pack(anchor="w")
            e = tb.Entry(frame); e.pack(fill="x", pady=3); fields[key] = e
        tb.Label(frame, text="Status").pack(anchor="w")
        status_cb = tb.Combobox(frame, values=["Available","On Tour","On Leave"], state="readonly")
        status_cb.pack(fill="x", pady=3); status_cb.current(0)
        if edit_data:
            for key, val in zip(["name","phone","tour_place","experience"],
                                [edit_data[1],edit_data[2],edit_data[3],str(edit_data[4])]):
                fields[key].insert(0, val)
            status_cb.set(edit_data[5])
        def save_staff():
            try:
                name=fields["name"].get().strip(); phone=fields["phone"].get().strip()
                tp=fields["tour_place"].get().strip(); exp=int(fields["experience"].get()); status=status_cb.get()
                if not name or not phone: messagebox.showerror("Error","Name ও phone required.",parent=form); return
                with connect() as conn:
                    if edit_data:
                        conn.execute("UPDATE staff SET name=?,phone=?,tour_place=?,experience=?,status=? WHERE id=?",
                                     (name,phone,tp,exp,status,edit_data[0]))
                    else:
                        conn.execute("INSERT INTO staff(name,phone,tour_place,experience,status) VALUES (?,?,?,?,?)",
                                     (name,phone,tp,exp,status))
                messagebox.showinfo("✅ Saved","Staff saved!"); form.destroy(); load_staff()
            except ValueError:
                messagebox.showerror("Error","Experience সংখ্যা হতে হবে।",parent=form)
        tb.Button(frame, text="💾 Save Staff", bootstyle="success", command=save_staff).pack(pady=15, fill="x")

    def delete_staff():
        sel = s_tree.selection()
        if not sel: return
        vals = s_tree.item(sel[0])['values']
        if messagebox.askyesno("Delete", f"'{vals[1]}' delete করবে?"):
            with connect() as conn:
                conn.execute("DELETE FROM staff WHERE id=?", (vals[0],))
            load_staff()

    s_btn = tb.Frame(tab_staff); s_btn.pack(pady=8)
    tb.Button(s_btn, text="➕ Add Staff",    bootstyle="success", command=lambda: open_staff_form()).pack(side="left", padx=5)
    tb.Button(s_btn, text="✏ Edit Staff",   bootstyle="warning",
              command=lambda: open_staff_form(s_tree.item(s_tree.selection()[0])['values']) if s_tree.selection() else None).pack(side="left", padx=5)
    tb.Button(s_btn, text="🗑 Delete Staff", bootstyle="danger",  command=delete_staff).pack(side="left", padx=5)
    tb.Button(s_btn, text="🔄 Refresh",      bootstyle="secondary-outline", command=load_staff).pack(side="left", padx=5)
    load_staff()

    # ====== TAB: Custom Requests ======
    tab_custom_req = tb.Frame(notebook)
    notebook.add(tab_custom_req, text="📩 Custom Requests")

    crq_cols = ("id", "cust", "phone", "dest", "people", "notes", "status", "price", "start")
    crq_tree = ttk.Treeview(tab_custom_req, columns=crq_cols, show="headings", height=10)
    for col, title, width in [("id","ID",40), ("cust","Customer",100), ("phone","Phone",100), ("dest","Destination",120),
                              ("people","People",60), ("notes","Notes",150), ("status","Status",80),
                              ("price","Price",80), ("start","Start Date",100)]:
        crq_tree.heading(col, text=title); crq_tree.column(col, width=width, anchor="center")
    
    crq_tree.pack(fill="both", expand=True, padx=5, pady=5)

    def load_all_custom_requests():
        crq_tree.delete(*crq_tree.get_children())
        with connect() as conn:
            rows = conn.execute("SELECT id, customer_name, phone, destination, num_people, notes, status, proposed_price, proposed_start_date FROM custom_requests ORDER BY id DESC").fetchall()
        for r in rows:
            tag = "pending" if r[6] == "Pending" else "other"
            crq_tree.insert("", "end", values=(r[0], r[1], r[2], r[3], r[4], r[5], r[6], f"৳{r[7]:,.0f}" if r[7] else "-", r[8] or "-"), tags=(tag,))
        crq_tree.tag_configure("pending", foreground="orange")

    def propose_cost_date():
        sel = crq_tree.selection()
        if not sel: return
        vals = crq_tree.item(sel[0])['values']
        if vals[6] != "Pending":
            messagebox.showwarning("Warning", "Only Pending requests can be proposed!")
            return
        
        req_id = vals[0]
        prop_win = tb.Toplevel(dash); prop_win.title("Propose Custom Tour")
        prop_win.geometry("380x300")

        tb.Label(prop_win, text=f"Propose for: {vals[3]} ({vals[4]} people)", font=("Arial", 12, "bold")).pack(pady=10)
        
        f = tb.Frame(prop_win); f.pack(fill="x", padx=20, pady=5)
        tb.Label(f, text="Total Cost (৳):").pack(anchor="w")
        cost_ent = tb.Entry(f); cost_ent.pack(fill="x", pady=3)

        start_var = tb.StringVar(); end_var = tb.StringVar()
        
        sf = tb.Frame(prop_win); sf.pack(fill="x", padx=20, pady=5)
        tb.Button(sf, text="Start Date", bootstyle="info-outline", command=lambda: start_var.set(pick_date(prop_win) or "")).pack(side="left")
        tb.Label(sf, textvariable=start_var, foreground="cyan").pack(side="left", padx=10)

        ef = tb.Frame(prop_win); ef.pack(fill="x", padx=20, pady=5)
        tb.Button(ef, text="End Date", bootstyle="info-outline", command=lambda: end_var.set(pick_date(prop_win) or "")).pack(side="left")
        tb.Label(ef, textvariable=end_var, foreground="cyan").pack(side="left", padx=10)

        def save_proposal():
            try:
                price = float(cost_ent.get())
                sd = start_var.get(); ed = end_var.get()
                if not sd or not ed: messagebox.showerror("Error", "Dates required", parent=prop_win); return
                with connect() as conn:
                    conn.execute("UPDATE custom_requests SET proposed_price=?, proposed_start_date=?, proposed_end_date=?, status='Proposed' WHERE id=?",
                                 (price, sd, ed, req_id))
                messagebox.showinfo("Done", "Proposal sent to customer!", parent=prop_win)
                prop_win.destroy(); load_all_custom_requests()
            except ValueError:
                messagebox.showerror("Error", "Cost must be a number", parent=prop_win)

        tb.Button(prop_win, text="✅ Send Proposal", bootstyle="success", command=save_proposal).pack(pady=15)

    crq_btn = tb.Frame(tab_custom_req); crq_btn.pack(pady=5)
    tb.Button(crq_btn, text="💡 Propose Cost & Date", bootstyle="success", command=propose_cost_date).pack(side="left", padx=5)
    tb.Button(crq_btn, text="🔄 Refresh", bootstyle="info-outline", command=load_all_custom_requests).pack(side="left", padx=5)
    load_all_custom_requests()

    # ====== TAB 4: Reports ======
    tab_report = tb.Frame(notebook)
    notebook.add(tab_report, text="📊 Reports")

    def load_report():
        for w in tab_report.winfo_children(): w.destroy()
        with connect() as conn:
            total_b   = conn.execute("SELECT COUNT(*) FROM bookings").fetchone()[0]
            confirmed = conn.execute("SELECT COUNT(*) FROM bookings WHERE status='Confirmed'").fetchone()[0]
            cancelled = conn.execute("SELECT COUNT(*) FROM bookings WHERE status='Cancelled'").fetchone()[0]
            pending   = conn.execute("SELECT COUNT(*) FROM bookings WHERE status='Pending'").fetchone()[0]
            revenue   = conn.execute("SELECT SUM(total_price) FROM bookings WHERE status='Confirmed' AND payment_status='Paid'").fetchone()[0] or 0
            total_t   = conn.execute("SELECT COUNT(*) FROM tours").fetchone()[0]
            total_s   = conn.execute("SELECT COUNT(*) FROM staff").fetchone()[0]
            top_tours = conn.execute("SELECT tour_place,COUNT(*) cnt FROM bookings WHERE status='Confirmed' GROUP BY tour_place ORDER BY cnt DESC LIMIT 5").fetchall()
        tb.Label(tab_report, text="📊 System Overview", font=("Arial",16,"bold")).pack(pady=15)
        cf = tb.Frame(tab_report); cf.pack(pady=10)
        for i,(label,val,style) in enumerate([
            ("Total Bookings",total_b,"primary"),("Confirmed",confirmed,"success"),
            ("Cancelled",cancelled,"danger"),("Pending",pending,"warning"),
            ("Revenue",f"৳{revenue:,.0f}","info"),("Tours",total_t,"secondary"),("Staff",total_s,"dark")
        ]):
            card = tb.Frame(cf, bootstyle=style, padding=12)
            card.grid(row=0, column=i, padx=6, pady=5)
            tb.Label(card, text=str(val), font=("Arial",18,"bold"), bootstyle=f"inverse-{style}").pack()
            tb.Label(card, text=label, font=("Arial",9), bootstyle=f"inverse-{style}").pack()
        chart_frame = tb.Frame(tab_report)
        chart_frame.pack(fill="both", expand=True, pady=10)
        
        if top_tours:
            fig = Figure(figsize=(6, 3), dpi=100)
            fig.patch.set_facecolor('#222')
            ax = fig.add_subplot(111)
            ax.set_facecolor('#222')
            
            places = [t[0] for t in top_tours]
            counts = [t[1] for t in top_tours]
            
            ax.bar(places, counts, color='#2ECC71')
            ax.set_title('Top 5 Destinations (Confirmed Bookings)', color='white')
            ax.tick_params(axis='x', colors='white')
            ax.tick_params(axis='y', colors='white')
            
            canvas = FigureCanvasTkAgg(fig, master=chart_frame)
            canvas.draw()
            canvas.get_tk_widget().pack(fill="both", expand=True)
        else:
            tb.Label(chart_frame, text="Not enough data for charts.", font=("Helvetica", 12)).pack()
            
        tb.Button(tab_report, text="🔄 Refresh", bootstyle="info-outline", command=load_report).pack(pady=10)

    load_report()

    # ====== TAB 5: Users ======
    tab_users = tb.Frame(notebook)
    notebook.add(tab_users, text="🔑 Users")
    u_cols = ("username","role","email","mobile")
    u_tree = ttk.Treeview(tab_users, columns=u_cols, show="headings", height=14)
    for col, title, width in [("username","Username",150),("role","Role",100),("email","Email",200),("mobile","Mobile",120)]:
        u_tree.heading(col, text=title); u_tree.column(col, width=width, anchor="center")
    u_tree.pack(fill="both", expand=True, padx=5, pady=5)

    def load_users():
        u_tree.delete(*u_tree.get_children())
        with connect() as conn:
            rows = conn.execute("SELECT username,role,COALESCE(email,'—'),COALESCE(mobile,'—') FROM users ORDER BY role").fetchall()
        for row in rows: u_tree.insert("", "end", values=row)

    def reset_password():
        sel = u_tree.selection()
        if not sel: return
        target = u_tree.item(sel[0])['values'][0]
        if target == username: messagebox.showwarning("Warning","নিজের password এখানে reset করা যাবে না।"); return
        new_pw = simpledialog.askstring("Reset Password", f"'{target}'-এর নতুন password:", show="*", parent=dash)
        if new_pw and len(new_pw) >= 6:
            with connect() as conn:
                conn.execute("UPDATE users SET password=? WHERE username=?", (hash_password(new_pw), target))
            messagebox.showinfo("Done", f"Password reset for {target}.")
        elif new_pw:
            messagebox.showerror("Error","Password কমপক্ষে ৬ অক্ষর।")

    def delete_user():
        sel = u_tree.selection()
        if not sel: return
        vals = u_tree.item(sel[0])['values']
        if vals[0] == username: messagebox.showwarning("Warning","নিজেকে delete করা যাবে না!"); return
        if messagebox.askyesno("Delete", f"'{vals[0]}' delete করবে?"):
            with connect() as conn:
                conn.execute("DELETE FROM users WHERE username=?", (vals[0],))
            load_users()

    u_btn = tb.Frame(tab_users); u_btn.pack(pady=8)
    tb.Button(u_btn, text="🔑 Reset Password", bootstyle="warning",          command=reset_password).pack(side="left", padx=5)
    tb.Button(u_btn, text="🗑 Delete User",     bootstyle="danger",           command=delete_user).pack(side="left", padx=5)
    tb.Button(u_btn, text="🔄 Refresh",         bootstyle="secondary-outline",command=load_users).pack(side="left", padx=5)
    load_users()
    add_profile_tab(notebook, username, dash)

# ================= MAIN APP =================
app = tb.Window(themename="darkly")
app.title("TripNest Pro - Premium Tour Manager")
app.geometry("600x500")
app.resizable(False, False)

style = tb.Style()
style.configure('TButton', font=('Helvetica', 12, 'bold'), padding=10)
style.configure('Treeview', font=('Helvetica', 11), rowheight=30)
style.configure('Treeview.Heading', font=('Helvetica', 12, 'bold'))

main_f = tb.Frame(app, padding=40); main_f.pack(fill="both", expand=True)
tb.Label(main_f, text="🌍 TripNest Pro", font=("Helvetica", 36, "bold"), bootstyle="primary").pack(pady=(10, 5))
tb.Label(main_f, text="Premium Tour Management System", font=("Helvetica", 14), foreground="gray").pack(pady=(0, 20))

tb.Separator(main_f).pack(fill="x", pady=15)

tb.Button(main_f, text="🔐 Login to Dashboard", bootstyle="primary", command=open_login).pack(pady=10, fill="x")
tb.Button(main_f, text="📝 Create New Account", bootstyle="success-outline", command=open_register).pack(pady=10, fill="x")

create_tables()

with connect() as _c:
    _has_admin = _c.execute("SELECT COUNT(*) FROM users WHERE role='admin'").fetchone()[0] > 0

if not _has_admin:
    tb.Label(main_f,
        text="⚠ No Admin Found! Please register an Admin account.\n(Secret Key: TRIPNEST@ADMIN)",
        font=("Helvetica", 10), foreground="orange", justify="center").pack(pady=15)
else:
    tb.Label(main_f, text="Please login to continue.",
             font=("Helvetica", 11), foreground="gray").pack(pady=15)

tb.Label(main_f, text="v3.0 — Premium UI + Custom Tours", font=("Helvetica", 9), foreground="#666").pack(side="bottom", pady=10)

def fix_plain_passwords():
    with connect() as conn:
        for uname, pw in conn.execute("SELECT username,password FROM users").fetchall():
            if len(pw) != 64:
                conn.execute("UPDATE users SET password=? WHERE username=?", (hash_password(pw), uname))

fix_plain_passwords()
app.mainloop()
