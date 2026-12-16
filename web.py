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

from flask import Flask, render_template, request, redirect, url_for, jsonify, session, g

import config
from auth import AuthService
from database import open_database
from models import STAT_NAMES, TASK_TYPES, RACE_TYPES, FocusSession, TitleSystem

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

STAT_STYLE = {                      # ikon, warna, keterangan
    "Power": ("⚔️", "#ff7a8f", "Naik dari quest olahraga"),
    "Intelligence": ("📘", "#6cc8ff", "Naik dari quest belajar"),
    "Willpower": ("🔥", "#ffc35c", "Naik dari kebiasaan & sesi fokus"),
}
TASK_INFO = {kind: {"label": cls("").label(), "xp": cls.DEFAULT_XP, "stat": cls("").stat_name()}
             for kind, cls in TASK_TYPES.items()}

app = Flask(__name__)
app.secret_key = config.SECRET_KEY

db = open_database(BASE_DIR)
auth = AuthService(db)
titles = TitleSystem()


# ---------- bantuan ----------
def dots(number):
    """1250 -> '1.250'"""
    return f"{number:,}".replace(",", ".")


app.add_template_filter(dots, "dots")


def say(message):
    session["message"] = message


def page(template, **context):
    return render_template(template, message=session.pop("message", ""), **context)


def save():
    """Simpan objek Player milik akun yang sedang masuk ke database."""
    db.save(session["user_id"], g.player)


PUBLIC_PAGES = ("masuk", "daftar", "cek_username", "static")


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
    }


# ---------- akun ----------
def login_page(mode, error="", username=""):
    return render_template("login.html", mode=mode, error=error, username=username)


@app.route("/masuk", methods=["GET", "POST"])
def masuk():
    if request.method == "POST":
        user, message = auth.login(request.form.get("username"), request.form.get("password"))
        if user:
            session.clear()
            session.update(user_id=user.id, username=user.username, welcome=True)
            return redirect(url_for("home"))
        return login_page("masuk", message, request.form.get("username", ""))
    if "user_id" in session:
        return redirect(url_for("home"))
    return login_page("masuk")


@app.route("/daftar", methods=["GET", "POST"])
def daftar():
    if request.method == "POST":
        user, message = auth.register(request.form.get("username"), request.form.get("password"),
                                      request.form.get("password2"))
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
        return redirect(url_for("home"))
    session["welcome"] = True
    return render_template("race.html", player=g.player, races=[cls() for cls in RACE_TYPES.values()])


# ---------- home: profil + quest ----------
@app.route("/")
def home():
    tasks = list(enumerate(g.player.tasks))
    tasks.reverse()                                  # quest terbaru di atas
    return page("home.html", tasks=tasks, task_info=TASK_INFO, welcome=session.pop("welcome", False))


@app.post("/quest/tambah")
def tambah_quest():
    title = request.form.get("title", "").strip()[:60]
    kind = request.form.get("kind", "study")
    if not title:
        say("Tulis nama quest-nya dulu.")
    elif kind in TASK_TYPES:
        g.player.add_task(TASK_TYPES[kind](title))
        save()
        say(f"Quest baru: {title}")
    return redirect(url_for("home"))


@app.post("/quest/<int:i>/selesai")
def selesai_quest(i):
    if 0 <= i < len(g.player.tasks):
        say(g.player.tasks[i].complete(g.player))
        save()
    return redirect(url_for("home"))


@app.post("/quest/<int:i>/hapus")
def hapus_quest(i):
    if 0 <= i < len(g.player.tasks):
        g.player.remove_task(g.player.tasks[i])
        save()
    return redirect(url_for("home"))


@app.post("/quest/bersihkan")
def bersihkan_quest():
    removed = g.player.clear_done_tasks()
    save()
    say(f"{removed} quest selesai dibersihkan." if removed else "Belum ada quest yang selesai.")
    return redirect(url_for("home"))


# ---------- statistik ----------
@app.route("/statistik")
def statistik():
    p = g.player
    days = p.activity_by_day(30)
    return page("stats.html", days=days, busiest=max(c for _, c in days) or 1,
                streak=p.streak(), ranks=TitleSystem.RANK_LIMITS[::-1], stat_names=STAT_NAMES)


# ---------- fokus (pomodoro) ----------
@app.route("/fokus")
def fokus():
    demo = request.args.get("demo") == "1"
    sample = FocusSession(g.player.focus_minutes)
    return page("fokus.html", demo=demo, reward_xp=sample.xp(), reward_gold=sample.gold())


@app.post("/fokus/atur")
def atur_fokus():
    p = g.player
    p.set_timer(p.focus_minutes + int(request.form.get("focus", 0)),
                p.break_minutes + int(request.form.get("rest", 0)))
    save()
    return redirect(url_for("fokus", demo=1) if request.form.get("demo") == "1" else url_for("fokus"))


@app.post("/api/pomodoro")
def pomodoro_selesai():
    p = g.player
    message = FocusSession(p.focus_minutes).finish(p)
    save()
    return jsonify({"message": message, "level": p.level, "gold": dots(p.gold),
                    "progress": round(p.level_progress() * 100, 1), "pomodoros": p.pomodoros})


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
