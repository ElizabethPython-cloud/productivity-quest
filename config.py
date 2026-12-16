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

# Kunci rahasia untuk sesi login. Ganti dengan kalimat acak milikmu sendiri sebelum dionline-kan.
SECRET_KEY = "ganti-dengan-kalimat-rahasia-productivity-quest-2026"

# True  -> aplikasi bisa dibuka dari HP/laptop lain yang terhubung ke WiFi yang sama.
SHARE_ON_WIFI = True
