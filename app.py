import functools
import os
import re
import secrets
import sqlite3
from datetime import date, datetime, timedelta

from flask import (Flask, abort, flash, g, redirect, render_template, request,
                   session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)


app.secret_key = os.environ.get("SECRET_KEY")
if not app.secret_key:
    raise RuntimeError("SECRET_KEY belum diatur. Isi lewat environment variable / file .env")

app.config.update(
    SESSION_COOKIE_HTTPONLY=True,       # cookie tidak bisa dibaca JavaScript
    SESSION_COOKIE_SAMESITE="Lax",      # cookie tidak ikut dikirim dari situs lain
    SESSION_COOKIE_SECURE=os.environ.get("COOKIE_SECURE", "0") == "1",
    PERMANENT_SESSION_LIFETIME=timedelta(minutes=30),
)
DATABASE = os.environ.get("DATABASE_PATH", "pawcare.db")

MAX_FAILED = 5        # batas percobaan login gagal
LOCK_MINUTES = 10     # lama penguncian

STATUSES = ["Dititipkan", "Sedang Dirawat", "Siap Dijemput", "Selesai"]
SPECIES = ["Kucing", "Anjing", "Kelinci", "Burung", "Lainnya"]
ICONS = ["☀️", "🏠", "🛁", "💉", "⭐", "🚗", "✂️", "🦴", "🎾", "🍖", "🧴", "🐾"]
SPECIES_ICON = {"Kucing": "🐱", "Anjing": "🐶", "Kelinci": "🐰", "Burung": "🐦"}
STATUS_COLOR = {
    "Dititipkan": "#3b82f6", "Sedang Dirawat": "#f59e0b",
    "Siap Dijemput": "#10b981", "Selesai": "#9ca3af",
}
BULAN = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]
USERNAME_RE = re.compile(r"^[A-Za-z0-9_.-]{3,30}$")

DEFAULT_SERVICES = [
    ("Daycare", "Dititip pagi, dijemput sore di hari yang sama. Hewan bermain dan diawasi staf.", 50000, "☀️"),
    ("Boarding", "Penitipan menginap dengan kandang bersih, makan teratur, dan pantauan harian.", 80000, "🏠"),
    ("Grooming", "Mandi, potong bulu, potong kuku, dan pembersihan telinga.", 100000, "🛁"),
    ("Perawatan Kesehatan", "Cek kesehatan dasar, vaksin, dan obat cacing oleh tenaga berpengalaman.", 150000, "💉"),
    ("Paket Lengkap", "Boarding ditambah grooming dalam satu paket hemat.", 160000, "⭐"),
]


# =========================== Database ===========================
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = sqlite3.connect(DATABASE)
    db.executescript("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL UNIQUE,
        password_hash TEXT NOT NULL,
        role TEXT NOT NULL CHECK (role IN ('admin', 'user')),
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS pets (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        species TEXT NOT NULL,
        breed TEXT,
        owner_name TEXT NOT NULL,
        owner_contact TEXT,
        notes TEXT,
        user_id INTEGER
    );
    CREATE TABLE IF NOT EXISTS services (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE,
        description TEXT,
        price INTEGER NOT NULL DEFAULT 0,
        icon TEXT DEFAULT '🐾',
        active INTEGER NOT NULL DEFAULT 1
    );
    CREATE TABLE IF NOT EXISTS boardings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        pet_id INTEGER NOT NULL,
        service TEXT NOT NULL,
        check_in TEXT NOT NULL,
        check_out TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'Dititipkan',
        FOREIGN KEY (pet_id) REFERENCES pets (id)
    );
    CREATE TABLE IF NOT EXISTS audit_log (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        time TEXT NOT NULL,
        username TEXT,
        action TEXT NOT NULL,
        detail TEXT,
        ip TEXT
    );
    """)
    # migrasi: database lama belum punya kolom pets.user_id
    cols = [r[1] for r in db.execute("PRAGMA table_info(pets)").fetchall()]
    if "user_id" not in cols:
        db.execute("ALTER TABLE pets ADD COLUMN user_id INTEGER")

    if db.execute("SELECT COUNT(*) FROM services").fetchone()[0] == 0:
        db.executemany(
            "INSERT INTO services (name, description, price, icon) VALUES (?, ?, ?, ?)",
            DEFAULT_SERVICES,
        )
    seed_users(db)
    db.commit()
    db.close()


def seed_users(db):
    """Akun awal dibuat dari environment variable (bukan ditulis di kode)."""
    if db.execute("SELECT COUNT(*) FROM users").fetchone()[0] > 0:
        return
    admin_pass = os.environ.get("ADMIN_PASSWORD")
    if not admin_pass:
        raise RuntimeError("ADMIN_PASSWORD belum diatur. Isi lewat environment variable / file .env")
    db.execute(
        "INSERT OR IGNORE INTO users (username, password_hash, role) VALUES (?, ?, 'admin')",
        (os.environ.get("ADMIN_USERNAME", "admin"), generate_password_hash(admin_pass)),
    )
    user_pass = os.environ.get("USER_PASSWORD")
    if user_pass:
        db.execute(
            "INSERT OR IGNORE INTO users (username, password_hash, role) VALUES (?, ?, 'user')",
            (os.environ.get("USER_USERNAME", "pemilik"), generate_password_hash(user_pass)),
        )


init_db()


# =================== Autentikasi, CSRF, Logging ===================
def current_user():
    """Identitas diverifikasi ulang ke database di setiap request (Zero Trust)."""
    uid = session.get("uid")
    if uid is None:
        return None
    if "user" not in g:
        g.user = get_db().execute(
            "SELECT id, username, role FROM users WHERE id = ?", (uid,)
        ).fetchone()
    return g.user


def csrf_token():
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_hex(16)
    return session["csrf_token"]


def log(action, detail="", username=None):
    """Audit log: mencatat kejadian penting untuk monitoring."""
    if username is None:
        u = current_user()
        username = u["username"] if u else "-"
    db = get_db()
    db.execute(
        "INSERT INTO audit_log (time, username, action, detail, ip) VALUES (?, ?, ?, ?, ?)",
        (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), username, action,
         str(detail)[:200], request.remote_addr),
    )
    db.commit()


def admin_required(f):
    """Authorization: hanya role ADMIN yang boleh lewat."""
    @functools.wraps(f)
    def wrapper(*args, **kwargs):
        u = current_user()
        if u is None or u["role"] != "admin":
            log("access_denied", f"{request.method} {request.path}")
            abort(403)
        return f(*args, **kwargs)
    return wrapper


def safe_back(default_endpoint):
    ref = request.referrer or ""
    if ref.startswith(request.host_url):
        return ref
    return url_for(default_endpoint)


@app.before_request
def guard():
    if request.endpoint in (None, "static"):
        return
    # 1) Authentication: semua halaman selain /login wajib login
    if request.endpoint != "login" and current_user() is None:
        return redirect(url_for("login"))
    # 2) CSRF: semua request POST wajib membawa token yang valid
    if request.method == "POST":
        sent = request.form.get("csrf_token", "").encode()
        real = session.get("csrf_token", "").encode()
        if not real or not secrets.compare_digest(real, sent):
            log("csrf_blocked", request.path)
            abort(400)


@app.after_request
def security_headers(resp):
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "DENY"
    resp.headers["Referrer-Policy"] = "same-origin"
    if request.endpoint != "static":
        resp.headers["Cache-Control"] = "no-store"
    return resp


@app.context_processor
def inject_globals():
    return dict(me=current_user(), csrf_token=csrf_token)


def _error(code, title, msg):
    return render_template("error.html", code=code, title=title, msg=msg), code


@app.errorhandler(400)
def e400(e):
    return _error(400, "PERMINTAAN DITOLAK", "Token keamanan tidak valid atau sesi sudah berakhir. Silakan ulangi dari halaman sebelumnya.")


@app.errorhandler(403)
def e403(e):
    return _error(403, "ACCESS DENIED", "Anda tidak memiliki izin untuk membuka halaman atau melakukan aksi ini.")


@app.errorhandler(404)
def e404(e):
    return _error(404, "HALAMAN TIDAK DITEMUKAN", "Halaman yang Anda cari tidak ada.")


# ======================= Login / Logout =======================
@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user():
        return redirect(url_for("index"))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        db = get_db()
        since = (datetime.now() - timedelta(minutes=LOCK_MINUTES)).strftime("%Y-%m-%d %H:%M:%S")
        failed = db.execute(
            "SELECT COUNT(*) FROM audit_log WHERE action = 'login_failed' "
            "AND username = ? AND time >= ?", (username, since),
        ).fetchone()[0]
        if failed >= MAX_FAILED:
            log("login_locked", "terlalu banyak percobaan gagal", username)
            flash(f"Terlalu banyak percobaan gagal. Coba lagi setelah {LOCK_MINUTES} menit.", "error")
            return render_template("login.html"), 429
        row = db.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        if row and check_password_hash(row["password_hash"], password):
            session.clear()                 # cegah session fixation
            session["uid"] = row["id"]
            session.permanent = True
            log("login_success", "", username)
            return redirect(url_for("index"))
        log("login_failed", "username atau password salah", username)
        flash("Username atau password salah.", "error")
        return render_template("login.html"), 401
    return render_template("login.html")


@app.route("/logout", methods=["POST"])
def logout():
    log("logout")
    session.clear()
    flash("Anda sudah keluar.", "success")
    return redirect(url_for("login"))


# ======================= Helper tampilan =======================
def service_meta():
    if "svc" not in g:
        rows = get_db().execute("SELECT * FROM services").fetchall()
        g.svc = {r["name"]: dict(r) for r in rows}
    return g.svc


def hitung_hari(masuk, keluar):
    try:
        return max(1, (date.fromisoformat(keluar) - date.fromisoformat(masuk)).days)
    except ValueError:
        return 1


def with_biaya(rows):
    meta = service_meta()
    data = []
    for r in rows:
        item = dict(r)
        harga = meta.get(r["service"], {}).get("price", 0)
        item["hari"] = hitung_hari(r["check_in"], r["check_out"])
        item["harga"] = harga
        item["biaya"] = harga * item["hari"]
        data.append(item)
    return data


@app.template_filter("rupiah")
def rupiah(n):
    return "Rp " + f"{n:,}".replace(",", ".")


@app.template_filter("species_icon")
def species_icon(s):
    return SPECIES_ICON.get(s, "🐾")


@app.template_filter("service_icon")
def service_icon(s):
    return service_meta().get(s, {}).get("icon", "🐾")


@app.template_filter("status_class")
def status_class(s):
    return s.lower().replace(" ", "-")


@app.template_filter("log_class")
def log_class(a):
    if a in ("login_failed", "login_locked", "access_denied", "csrf_blocked"):
        return "danger-badge"
    if a == "login_success":
        return "siap-dijemput"
    return "dititipkan"


def pet_scope():
    """Least privilege: USER hanya boleh melihat hewan miliknya sendiri."""
    u = current_user()
    if u["role"] == "admin":
        return "", []
    return " AND p.user_id = ?", [u["id"]]


def owned_or_403(user_id):
    u = current_user()
    if u["role"] != "admin" and user_id != u["id"]:
        log("access_denied", f"akses data milik user lain: {request.path}")
        abort(403)


# ============================ Dashboard ============================
@app.route("/")
def index():
    u = current_user()
    if u["role"] == "admin":
        return admin_dashboard()
    return user_dashboard(u)


def user_dashboard(u):
    db = get_db()
    pets = db.execute("SELECT * FROM pets WHERE user_id = ? ORDER BY name", (u["id"],)).fetchall()
    rows = db.execute(
        "SELECT b.*, p.name AS pet_name, p.species, p.owner_name FROM boardings b "
        "JOIN pets p ON p.id = b.pet_id WHERE p.user_id = ? ORDER BY b.id DESC", (u["id"],)
    ).fetchall()
    items = with_biaya(rows)
    return render_template(
        "user_home.html", pets=pets, items=items,
        aktif=sum(1 for i in items if i["status"] != "Selesai"),
        siap=sum(1 for i in items if i["status"] == "Siap Dijemput"),
    )


def admin_dashboard():
    db = get_db()
    total_pets = db.execute("SELECT COUNT(*) FROM pets").fetchone()[0]
    svc_rows = db.execute("SELECT * FROM services ORDER BY id").fetchall()
    rows = db.execute(
        "SELECT b.*, p.name AS pet_name, p.species, p.owner_name "
        "FROM boardings b JOIN pets p ON p.id = b.pet_id ORDER BY b.id DESC"
    ).fetchall()
    items = with_biaya(rows)

    total_b = len(items)
    aktif = sum(1 for i in items if i["status"] != "Selesai")
    siap = sum(1 for i in items if i["status"] == "Siap Dijemput")
    revenue = sum(i["biaya"] for i in items)
    rata2 = round(revenue / total_b) if total_b else 0

    by_service = {s["name"]: {"count": 0, "revenue": 0, "icon": s["icon"]} for s in svc_rows}
    by_status = {s: 0 for s in STATUSES}
    for i in items:
        e = by_service.setdefault(i["service"], {"count": 0, "revenue": 0, "icon": "🐾"})
        e["count"] += 1
        e["revenue"] += i["biaya"]
        by_status[i["status"]] = by_status.get(i["status"], 0) + 1
    max_c = max([e["count"] for e in by_service.values()] or [0]) or 1
    service_bars = [
        {"name": n, "icon": e["icon"], "count": e["count"], "revenue": e["revenue"],
         "pct": round(e["count"] / max_c * 100)}
        for n, e in by_service.items()
    ]
    terpopuler = None
    if items:
        terpopuler = max(by_service.items(), key=lambda kv: kv[1]["count"])[0]

    parts, legend, start = [], [], 0.0
    for s in STATUSES:
        c = by_status[s]
        if total_b and c:
            end = start + c / total_b * 100
            parts.append(f"{STATUS_COLOR[s]} {start:.2f}% {end:.2f}%")
            start = end
        legend.append({"name": s, "count": c, "color": STATUS_COLOR[s]})
    donut = ("conic-gradient(" + ", ".join(parts) + ")") if parts else "conic-gradient(#e5e7eb 0% 100%)"

    today = date.today()
    keys = []
    for k in range(5, -1, -1):
        mm, yy = today.month - k, today.year
        while mm <= 0:
            mm += 12
            yy -= 1
        keys.append((f"{yy}-{mm:02d}", BULAN[mm - 1]))
    trend = []
    for key, label in keys:
        sel = [i for i in items if i["check_in"].startswith(key)]
        trend.append({"label": label, "count": len(sel), "revenue": sum(i["biaya"] for i in sel)})
    max_t = max([t["revenue"] for t in trend] or [0]) or 1
    for t in trend:
        t["pct"] = round(t["revenue"] / max_t * 100)

    today_s = today.isoformat()
    masuk_hari_ini = [i for i in items if i["check_in"] == today_s]
    jemput_hari_ini = [i for i in items if i["check_out"] == today_s and i["status"] != "Selesai"]
    species_counts = db.execute(
        "SELECT species, COUNT(*) AS n FROM pets GROUP BY species ORDER BY n DESC"
    ).fetchall()

    return render_template(
        "index.html",
        total_pets=total_pets, aktif=aktif, siap=siap, revenue=revenue, rata2=rata2,
        layanan_aktif=sum(1 for s in svc_rows if s["active"]), terpopuler=terpopuler,
        service_bars=service_bars, legend=legend, donut=donut, total_b=total_b,
        trend=trend, masuk_hari_ini=masuk_hari_ini, jemput_hari_ini=jemput_hari_ini,
        recent=items[:5], species_counts=species_counts,
    )


# ============================ Panel Admin ============================
@app.route("/admin")
@admin_required
def admin():
    db = get_db()
    users = db.execute(
        "SELECT u.*, (SELECT COUNT(*) FROM pets p WHERE p.user_id = u.id) AS jumlah_hewan "
        "FROM users u ORDER BY u.id"
    ).fetchall()
    logs = db.execute("SELECT * FROM audit_log ORDER BY id DESC LIMIT 40").fetchall()

    def count(action):
        return db.execute("SELECT COUNT(*) FROM audit_log WHERE action = ?", (action,)).fetchone()[0]

    stats = {
        "users": len(users), "logins": count("login_success"),
        "failed": count("login_failed"), "denied": count("access_denied"),
    }
    return render_template("admin.html", users=users, logs=logs, stats=stats)


def password_ok(pw):
    return len(pw) >= 8 and any(c.isalpha() for c in pw) and any(c.isdigit() for c in pw)


@app.route("/admin/users/add", methods=["POST"])
@admin_required
def user_add():
    username = request.form.get("username", "").strip()
    password = request.form.get("password", "")
    role = request.form.get("role", "user")
    if not USERNAME_RE.match(username):
        flash("Username 3-30 karakter (huruf, angka, titik, strip, garis bawah).", "error")
    elif role not in ("admin", "user"):
        flash("Role tidak valid.", "error")
    elif not password_ok(password):
        flash("Password minimal 8 karakter dan mengandung huruf serta angka.", "error")
    else:
        db = get_db()
        try:
            db.execute(
                "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
                (username, generate_password_hash(password), role),
            )
            db.commit()
            log("user_add", f"{username} ({role})")
            flash(f"Akun '{username}' berhasil dibuat.", "success")
        except sqlite3.IntegrityError:
            flash("Username sudah dipakai.", "error")
    return redirect(url_for("admin"))


@app.route("/admin/users/<int:uid>/delete", methods=["POST"])
@admin_required
def user_delete(uid):
    me = current_user()
    db = get_db()
    target = db.execute("SELECT * FROM users WHERE id = ?", (uid,)).fetchone()
    if target is None:
        abort(404)
    if target["id"] == me["id"]:
        flash("Anda tidak bisa menghapus akun Anda sendiri.", "error")
    else:
        db.execute("UPDATE pets SET user_id = NULL WHERE user_id = ?", (uid,))
        db.execute("DELETE FROM users WHERE id = ?", (uid,))
        db.commit()
        log("user_delete", target["username"])
        flash("Akun dihapus.", "success")
    return redirect(url_for("admin"))


# ============================ Layanan ============================
@app.route("/services")
def services():
    db = get_db()
    rows = db.execute("SELECT * FROM services ORDER BY active DESC, id").fetchall()
    usage = {}
    if current_user()["role"] == "admin":
        for b in with_biaya(db.execute("SELECT * FROM boardings").fetchall()):
            u = usage.setdefault(b["service"], {"count": 0, "revenue": 0})
            u["count"] += 1
            u["revenue"] += b["biaya"]
    data = []
    for r in rows:
        d = dict(r)
        d.update(usage.get(r["name"], {"count": 0, "revenue": 0}))
        data.append(d)
    return render_template("services.html", services=data)


def _service_values():
    name = request.form.get("name", "").strip()
    desc = request.form.get("description", "").strip()
    icon = request.form.get("icon", "").strip()
    if icon not in ICONS:
        icon = "🐾"
    try:
        price = max(0, int(request.form.get("price", "0")))
    except ValueError:
        price = None
    return name, desc, price, icon


@app.route("/services/add", methods=["GET", "POST"])
@admin_required
def service_add():
    if request.method == "POST":
        name, desc, price, icon = _service_values()
        if not name or price is None:
            flash("Nama dan harga layanan wajib diisi dengan benar.", "error")
            return redirect(url_for("service_add"))
        db = get_db()
        try:
            db.execute(
                "INSERT INTO services (name, description, price, icon) VALUES (?, ?, ?, ?)",
                (name, desc, price, icon),
            )
            db.commit()
        except sqlite3.IntegrityError:
            flash("Nama layanan sudah ada.", "error")
            return redirect(url_for("service_add"))
        log("service_add", name)
        flash(f"Layanan '{name}' berhasil ditambahkan.", "success")
        return redirect(url_for("services"))
    return render_template("service_form.html", svc=None, icons=ICONS)


@app.route("/services/<int:sid>/edit", methods=["GET", "POST"])
@admin_required
def service_edit(sid):
    db = get_db()
    svc = db.execute("SELECT * FROM services WHERE id = ?", (sid,)).fetchone()
    if svc is None:
        abort(404)
    if request.method == "POST":
        name, desc, price, icon = _service_values()
        if not name or price is None:
            flash("Nama dan harga layanan wajib diisi dengan benar.", "error")
            return redirect(url_for("service_edit", sid=sid))
        try:
            db.execute(
                "UPDATE services SET name=?, description=?, price=?, icon=? WHERE id=?",
                (name, desc, price, icon, sid),
            )
            if name != svc["name"]:
                db.execute("UPDATE boardings SET service=? WHERE service=?", (name, svc["name"]))
            db.commit()
        except sqlite3.IntegrityError:
            flash("Nama layanan sudah dipakai layanan lain.", "error")
            return redirect(url_for("service_edit", sid=sid))
        log("service_edit", name)
        flash("Layanan berhasil diperbarui.", "success")
        return redirect(url_for("services"))
    return render_template("service_form.html", svc=svc, icons=ICONS)


@app.route("/services/<int:sid>/toggle", methods=["POST"])
@admin_required
def service_toggle(sid):
    db = get_db()
    db.execute("UPDATE services SET active = 1 - active WHERE id = ?", (sid,))
    db.commit()
    log("service_toggle", sid)
    return redirect(url_for("services"))


@app.route("/services/<int:sid>/delete", methods=["POST"])
@admin_required
def service_delete(sid):
    db = get_db()
    svc = db.execute("SELECT * FROM services WHERE id = ?", (sid,)).fetchone()
    if svc is None:
        abort(404)
    used = db.execute("SELECT COUNT(*) FROM boardings WHERE service = ?", (svc["name"],)).fetchone()[0]
    if used:
        flash("Layanan sudah dipakai di data penitipan, jadi tidak bisa dihapus. Nonaktifkan saja.", "error")
    else:
        db.execute("DELETE FROM services WHERE id = ?", (sid,))
        db.commit()
        log("service_delete", svc["name"])
        flash("Layanan dihapus.", "success")
    return redirect(url_for("services"))


# ============================== Hewan ==============================
@app.route("/pets")
def pets():
    q = request.args.get("q", "").strip()
    sp = request.args.get("species", "")
    clause, params = pet_scope()
    sql = (
        "SELECT p.*, (SELECT COUNT(*) FROM boardings b WHERE b.pet_id = p.id) AS jumlah, "
        "(SELECT username FROM users WHERE id = p.user_id) AS akun "
        "FROM pets p WHERE 1=1" + clause
    )
    if q:
        sql += " AND (p.name LIKE ? OR p.owner_name LIKE ?)"
        params += [f"%{q}%", f"%{q}%"]
    if sp:
        sql += " AND p.species = ?"
        params.append(sp)
    sql += " ORDER BY p.id DESC"
    rows = get_db().execute(sql, params).fetchall()
    return render_template("pets.html", pets=rows, q=q, sp=sp, species=SPECIES)


def _owner_accounts():
    return get_db().execute("SELECT id, username FROM users WHERE role = 'user' ORDER BY username").fetchall()


def _pet_values():
    vals = [request.form.get(k, "").strip() for k in
            ("name", "species", "breed", "owner_name", "owner_contact", "notes")]
    if vals[1] not in SPECIES:
        vals[1] = "Lainnya"
    owner_id = None
    uid = request.form.get("user_id", "").strip()
    if uid.isdigit():
        row = get_db().execute("SELECT id FROM users WHERE id = ? AND role = 'user'", (int(uid),)).fetchone()
        owner_id = row["id"] if row else None
    return tuple(vals) + (owner_id,)


@app.route("/pets/add", methods=["GET", "POST"])
@admin_required
def pet_add():
    if request.method == "POST":
        vals = _pet_values()
        if not vals[0] or not vals[3]:
            flash("Nama hewan dan nama pemilik wajib diisi.", "error")
            return redirect(url_for("pet_add"))
        db = get_db()
        db.execute(
            "INSERT INTO pets (name, species, breed, owner_name, owner_contact, notes, user_id) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)", vals,
        )
        db.commit()
        log("pet_add", vals[0])
        flash("Data hewan berhasil ditambahkan.", "success")
        return redirect(url_for("pets"))
    return render_template("pet_form.html", pet=None, species=SPECIES, accounts=_owner_accounts())


@app.route("/pets/<int:pet_id>")
def pet_detail(pet_id):
    db = get_db()
    pet = db.execute("SELECT * FROM pets WHERE id = ?", (pet_id,)).fetchone()
    if pet is None:
        abort(404)
    owned_or_403(pet["user_id"])
    rows = db.execute("SELECT * FROM boardings WHERE pet_id = ? ORDER BY id DESC", (pet_id,)).fetchall()
    history = with_biaya(rows)
    total = sum(h["biaya"] for h in history)
    return render_template("pet_detail.html", pet=pet, history=history, total=total)


@app.route("/pets/<int:pet_id>/edit", methods=["GET", "POST"])
@admin_required
def pet_edit(pet_id):
    db = get_db()
    pet = db.execute("SELECT * FROM pets WHERE id = ?", (pet_id,)).fetchone()
    if pet is None:
        abort(404)
    if request.method == "POST":
        vals = _pet_values()
        if not vals[0] or not vals[3]:
            flash("Nama hewan dan nama pemilik wajib diisi.", "error")
            return redirect(url_for("pet_edit", pet_id=pet_id))
        db.execute(
            "UPDATE pets SET name=?, species=?, breed=?, owner_name=?, "
            "owner_contact=?, notes=?, user_id=? WHERE id=?", vals + (pet_id,),
        )
        db.commit()
        log("pet_edit", vals[0])
        flash("Data hewan diperbarui.", "success")
        return redirect(url_for("pet_detail", pet_id=pet_id))
    return render_template("pet_form.html", pet=pet, species=SPECIES, accounts=_owner_accounts())


@app.route("/pets/<int:pet_id>/delete", methods=["POST"])
@admin_required
def pet_delete(pet_id):
    db = get_db()
    db.execute("DELETE FROM boardings WHERE pet_id = ?", (pet_id,))
    db.execute("DELETE FROM pets WHERE id = ?", (pet_id,))
    db.commit()
    log("pet_delete", pet_id)
    flash("Data hewan dihapus.", "success")
    return redirect(url_for("pets"))


# ============================ Penitipan ============================
@app.route("/boardings")
def boardings():
    q = request.args.get("q", "").strip()
    st = request.args.get("status", "")
    clause, params = pet_scope()
    sql = (
        "SELECT b.*, p.name AS pet_name, p.species, p.owner_name "
        "FROM boardings b JOIN pets p ON p.id = b.pet_id WHERE 1=1" + clause
    )
    if q:
        sql += " AND (p.name LIKE ? OR p.owner_name LIKE ?)"
        params += [f"%{q}%", f"%{q}%"]
    if st:
        sql += " AND b.status = ?"
        params.append(st)
    sql += " ORDER BY b.id DESC"
    rows = get_db().execute(sql, params).fetchall()
    return render_template("boardings.html", boardings=with_biaya(rows), statuses=STATUSES, q=q, st=st)


@app.route("/boardings/add", methods=["GET", "POST"])
@admin_required
def boarding_add():
    db = get_db()
    if request.method == "POST":
        try:
            masuk = date.fromisoformat(request.form.get("check_in", "")).isoformat()
            keluar = date.fromisoformat(request.form.get("check_out", "")).isoformat()
        except ValueError:
            flash("Format tanggal tidak valid.", "error")
            return redirect(url_for("boarding_add"))
        if keluar < masuk:
            keluar = masuk
        pet = db.execute("SELECT id FROM pets WHERE id = ?", (request.form.get("pet_id", ""),)).fetchone()
        svc = db.execute("SELECT name FROM services WHERE name = ? AND active = 1",
                         (request.form.get("service", ""),)).fetchone()
        if pet is None or svc is None:
            flash("Hewan atau layanan tidak valid.", "error")
            return redirect(url_for("boarding_add"))
        db.execute(
            "INSERT INTO boardings (pet_id, service, check_in, check_out) VALUES (?, ?, ?, ?)",
            (pet["id"], svc["name"], masuk, keluar),
        )
        db.commit()
        log("boarding_add", f"pet {pet['id']} - {svc['name']}")
        flash("Penitipan berhasil dibuat.", "success")
        return redirect(url_for("boardings"))
    pets_ = db.execute("SELECT id, name, species, owner_name FROM pets ORDER BY name").fetchall()
    svcs = db.execute("SELECT * FROM services WHERE active = 1 ORDER BY id").fetchall()
    return render_template(
        "boarding_form.html", pets=pets_, services=svcs,
        today=date.today().isoformat(), selected=request.args.get("pet_id", type=int),
    )


@app.route("/boardings/<int:bid>/status", methods=["POST"])
@admin_required
def boarding_status(bid):
    status = request.form.get("status", "")
    if status in STATUSES:
        db = get_db()
        db.execute("UPDATE boardings SET status = ? WHERE id = ?", (status, bid))
        db.commit()
        log("boarding_status", f"#{bid} -> {status}")
    return redirect(safe_back("boardings"))


@app.route("/boardings/<int:bid>/delete", methods=["POST"])
@admin_required
def boarding_delete(bid):
    db = get_db()
    db.execute("DELETE FROM boardings WHERE id = ?", (bid,))
    db.commit()
    log("boarding_delete", bid)
    flash("Data penitipan dihapus.", "success")
    return redirect(safe_back("boardings"))


@app.route("/boardings/<int:bid>/invoice")
def invoice(bid):
    row = get_db().execute(
        "SELECT b.*, p.name AS pet_name, p.species, p.breed, p.owner_name, "
        "p.owner_contact, p.user_id FROM boardings b JOIN pets p ON p.id = b.pet_id "
        "WHERE b.id = ?", (bid,),
    ).fetchone()
    if row is None:
        abort(404)
    owned_or_403(row["user_id"])
    item = with_biaya([row])[0]
    return render_template("invoice.html", b=item, nomor=f"PC-{bid:04d}", tanggal=date.today().isoformat())


if __name__ == "__main__":
    # Hanya untuk pengembangan lokal. Di Docker dipakai gunicorn (lihat Dockerfile).
    app.run(host="127.0.0.1", port=5000, debug=False)
