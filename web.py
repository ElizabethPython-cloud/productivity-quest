"""
web.py - tampilan Productivity Quest berbasis web (Flask + HTML + CSS).

Semua logika OOP ada di models.py, akun di auth.py, penyimpanan di database.py.
File ini hanya:
  1) menerima klik/isian dari halaman web,
  2) memanggil method milik objek Player yang sedang masuk,
  3) menyimpan ke database dan menampilkan hasilnya lewat template HTML.

Jalankan:  python web.py   (browser akan terbuka otomatis)
"""
import os
import threading
import webbrowser
from datetime import date, timedelta
from urllib.parse import urlsplit

from flask import Flask, render_template, request, redirect, url_for, jsonify, session, g, abort

import config
from auth import AuthService
from database import open_database
from models import STAT_NAMES, TASK_TYPES, RACE_TYPES, FocusSession, TitleSystem

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

STAT_STYLE = {                      # warna di style.css, dan kegiatan yang menaikkannya
    "Power": {"css": "power", "activity": "olahraga"},
    "Intelligence": {"css": "intelligence", "activity": "belajar"},
    "Willpower": {"css": "willpower", "activity": "menjaga kebiasaan dan fokus"},
}
TASK_INFO = {kind: {"label": cls("").label(), "xp": cls.DEFAULT_XP, "stat": cls("").stat_name()}
             for kind, cls in TASK_TYPES.items()}

app = Flask(__name__)
app.secret_key = config.SECRET_KEY
app.permanent_session_lifetime = timedelta(days=30)      # dipakai kalau "Ingat aku" dicentang
app.config.update(
    SESSION_COOKIE_SAMESITE="Lax",                       # cookie tidak ikut pada kiriman dari situs lain
    SESSION_COOKIE_SECURE=config.HTTPS_ONLY,
    MAX_CONTENT_LENGTH=16 * 1024,                        # isian form tidak pernah sebesar ini
)

db = open_database(BASE_DIR)
auth = AuthService(db)
titles = TitleSystem()


# ---------- bantuan ----------
def dots(number):
    """1250 -> '1.250'"""
    return f"{number:,}".replace(",", ".")


app.add_template_filter(dots, "dots")


@app.url_defaults
def add_file_version(endpoint, values):
    """Tambahkan ?v=waktu-ubah pada CSS dan JS supaya browser langsung memuat versi terbaru."""
    if endpoint == "static" and "filename" in values:
        path = os.path.join(app.static_folder, values["filename"])
        if os.path.exists(path):
            values["v"] = int(os.path.getmtime(path))


def say(title, text, gain=""):
    """Siapkan notifikasi System untuk halaman berikutnya."""
    session["notice"] = {"title": title, "text": text, "gain": gain}


def page(template, **context):
    return render_template(template, notice=session.pop("notice", None),
                           level_up=session.pop("level_up", None), **context)


def exp_today(player):
    """EXP yang didapat tiap atribut hari ini, contoh {"Power": 30, ...}."""
    totals = {name: 0 for name in STAT_NAMES}
    for entry in player.activity:
        if entry.when.date() == date.today():
            totals[entry.stat_name] += entry.xp
    return totals


def radar_path(player):
    """Titik-titik segitiga pada grafik Status (atas, kanan, kiri)."""
    scale = max(5, max(stat.level for stat in player.stats.values()) + 1)
    points = []
    for name, (dx, dy) in zip(STAT_NAMES, ((0, -100), (86.6, 50), (-86.6, 50))):
        stat = player.stats[name]
        far = (stat.level + stat.progress()) / scale
        points.append(f"{150 + dx * far:.1f} {140 + dy * far:.1f}")
    return "M" + "L".join(points) + "Z"


def save():
    """Simpan objek Player milik akun yang sedang masuk ke database."""
    db.save(session["user_id"], g.player)


PUBLIC_PAGES = ("masuk", "daftar", "cek_username", "static")


@app.before_request
def reject_other_sites():
    """Tolak kiriman form yang berasal dari situs lain (CSRF)."""
    origin = request.headers.get("Origin")
    if request.method == "POST" and origin and urlsplit(origin).netloc != request.host:
        abort(403)


@app.after_request
def add_security_headers(response):
    response.headers["X-Frame-Options"] = "DENY"         # halaman tidak bisa ditempel di situs lain
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "same-origin"
    if config.HTTPS_ONLY:
        response.headers["Strict-Transport-Security"] = "max-age=2592000"
    return response


@app.before_request
def load_player():
    g.player = None
    if request.endpoint in PUBLIC_PAGES:
        return None
    if "user_id" not in session:
        return redirect(url_for("masuk"))
    g.player = db.load(session["user_id"])
    if g.player is None:
        session.clear()
        return redirect(url_for("masuk"))
    return None


@app.context_processor
def shared_context():
    p = g.player
    return {
        "player": p,
        "title": titles.evaluate(p) if p else None,
        "view": request.endpoint,
        "stat_style": STAT_STYLE,
        "world": config.WORLD_NAME,
    }


# ---------- akun ----------
def login_page(mode, error="", username=""):
    return render_template("login.html", mode=mode, error=error, username=username)


@app.route("/masuk", methods=["GET", "POST"])
def masuk():
    if request.method == "POST":
        user, message = auth.login(request.form.get("username"), request.form.get("password"),
                                   request.remote_addr)
        if user:
            session.clear()
            session.permanent = request.form.get("remember") == "1"
            session.update(user_id=user.id, username=user.username, welcome=True)
            return redirect(url_for("status"))
        return login_page("masuk", message, request.form.get("username", ""))
    if "user_id" in session:
        return redirect(url_for("status"))
    return login_page("masuk")


@app.route("/daftar", methods=["GET", "POST"])
def daftar():
    if request.method == "POST":
        user, message = auth.register(request.form.get("username"), request.form.get("password"),
                                      request.form.get("password2"), request.remote_addr)
        if user:
            session.clear()
            session.update(user_id=user.id, username=user.username, reveal_race=True)
            return redirect(url_for("ras"))
        return login_page("daftar", message, request.form.get("username", ""))
    return login_page("daftar")


@app.get("/api/cek-username")
def cek_username():
    error = auth.check_username(request.args.get("u", ""))
    return jsonify({"ok": error is None, "message": error or "Username tersedia ✓"})


@app.route("/keluar")
def keluar():
    session.clear()
    return redirect(url_for("masuk"))


# ---------- gacha ras (sekali, setelah daftar) ----------
@app.route("/ras")
def ras():
    if not session.pop("reveal_race", False):
        return redirect(url_for("status"))
    return render_template("race.html", player=g.player, races=[cls() for cls in RACE_TYPES.values()])


# ---------- status: profil, atribut, gelar, riwayat ----------
@app.route("/")
def status():
    p = g.player
    days = p.activity_by_day(30)
    return page("status.html", welcome=session.pop("welcome", False),
                quests_left=sum(1 for t in p.tasks if not t.done),
                today=exp_today(p), radar=radar_path(p),
                days=days, busiest=max(c for _, c in days) or 1, streak=p.streak(),
                ranks=TitleSystem.RANK_LIMITS[::-1])


# ---------- quest ----------
@app.route("/quest")
def quest():
    tasks = list(enumerate(g.player.tasks))
    tasks.reverse()                                  # quest terbaru di atas
    return page("quest.html", tasks=tasks, task_info=TASK_INFO,
                quests_left=sum(1 for _, t in tasks if not t.done))


@app.post("/quest/tambah")
def tambah_quest():
    title = request.form.get("title", "").strip()[:60]
    kind = request.form.get("kind", "study")
    if not title:
        say("PERINGATAN", "Tulis nama quest-nya dulu.")
    elif kind in TASK_TYPES:
        task = TASK_TYPES[kind](title)
        g.player.add_task(task)
        save()
        say("QUEST BARU", title, f"+{task.xp} EXP {task.stat_name()} kalau tuntas")
    return redirect(url_for("quest"))


@app.post("/quest/<int:i>/selesai")
def selesai_quest(i):
    if 0 <= i < len(g.player.tasks) and not g.player.tasks[i].done:
        task = g.player.tasks[i]
        stat = g.player.stats[task.stat_name()]
        level_before = stat.level
        task.complete(g.player)
        save()
        gain = f"+{task.xp} EXP {stat.name}, +{task.gold} coin"
        if stat.level > level_before:
            session["level_up"] = {"name": stat.name, "from": level_before, "to": stat.level,
                                   "source": f"{task.title} tuntas", "gain": gain}
        else:
            say("QUEST SELESAI", task.title, gain)
    return redirect(url_for("quest"))


@app.post("/quest/<int:i>/hapus")
def hapus_quest(i):
    if 0 <= i < len(g.player.tasks):
        g.player.remove_task(g.player.tasks[i])
        save()
    return redirect(url_for("quest"))


@app.post("/quest/bersihkan")
def bersihkan_quest():
    removed = g.player.clear_done_tasks()
    save()
    say("QUEST", f"{removed} quest selesai dibersihkan." if removed else "Belum ada quest yang selesai.")
    return redirect(url_for("quest"))


# ---------- fokus (pomodoro) ----------
@app.route("/fokus")
def fokus():
    demo = request.args.get("demo") == "1"
    sample = FocusSession(g.player.focus_minutes)
    return page("fokus.html", demo=demo, reward_xp=sample.xp(), reward_gold=sample.gold())


@app.post("/fokus/atur")
def atur_fokus():
    p = g.player
    p.set_timer(p.focus_minutes + request.form.get("focus", 0, type=int),
                p.break_minutes + request.form.get("rest", 0, type=int))
    save()
    return redirect(url_for("fokus", demo=1) if request.form.get("demo") == "1" else url_for("fokus"))


@app.post("/api/pomodoro")
def pomodoro_selesai():
    p = g.player
    session_done = FocusSession(p.focus_minutes)
    stat = p.stats["Willpower"]
    level_before = stat.level
    session_done.finish(p)
    save()
    return jsonify({"minutes": p.focus_minutes, "xp": session_done.xp(), "gold": session_done.gold(),
                    "pomodoros": p.pomodoros, "stat": stat.name,
                    "level_before": level_before, "level": stat.level})


def local_ip():
    """Alamat laptop ini di jaringan WiFi (untuk dibuka dari HP/laptop lain)."""
    import socket
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


if __name__ == "__main__":
    url = "http://127.0.0.1:5000"
    print(f"Productivity Quest berjalan di {url}  (tekan Ctrl+C untuk berhenti)")
    if config.SHARE_ON_WIFI:
        print(f"Dari HP/laptop lain di WiFi yang sama, buka:  http://{local_ip()}:5000")
    threading.Timer(1.2, lambda: webbrowser.open(url)).start()
    app.run(host="0.0.0.0" if config.SHARE_ON_WIFI else "127.0.0.1", port=5000, debug=False)
