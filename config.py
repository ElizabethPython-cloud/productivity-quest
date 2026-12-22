"""
config.py - pengaturan aplikasi.

DB_ENGINE:
  "mysql"  -> pakai MySQL (XAMPP / Laragon). Nyalakan MySQL dulu sebelum menjalankan web.py.
  "sqlite" -> pakai SQLite (file quest_system.db), tanpa server.
"""
DB_ENGINE = "mysql"

# Pengaturan bawaan XAMPP dan Laragon: user "root" tanpa password.
MYSQL = {
    "host": "localhost",
    "port": 3306,
    "user": "root",
    "password": "",
    "database": "quest_system",
}

# Nama dunia yang tampil di halaman masuk dan pojok kiri atas. Ganti di sini saja kalau berubah.
WORLD_NAME = "Elysiora"

# Kunci rahasia untuk sesi login. Ganti dengan kalimat acak milikmu sendiri sebelum dionline-kan.
SECRET_KEY = "ganti-dengan-kalimat-rahasia-productivity-quest-2026"

# True  -> aplikasi bisa dibuka dari HP/laptop lain yang terhubung ke WiFi yang sama.
SHARE_ON_WIFI = True

# True  -> cookie login hanya dikirim lewat HTTPS. Nyalakan di server, jangan di laptop (http biasa).
HTTPS_ONLY = False

# ---------------------------------------------------------------------
# Pengaturan rahasia untuk server (password database, SECRET_KEY) ditaruh di
# file config_local.py. File itu TIDAK ikut ke GitHub (lihat .gitignore).
# Isinya cukup menimpa nilai di atas, contoh:
#   MYSQL = {"host": "localhost", "port": 3306, "user": "...", "password": "...", "database": "..."}
#   SECRET_KEY = "kalimat-acak-panjang-buatanmu"
#   SHARE_ON_WIFI = False
try:
    from config_local import *  # noqa: F401,F403
except ImportError:
    pass
