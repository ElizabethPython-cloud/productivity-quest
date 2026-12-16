"""
database.py - penyimpanan data Productivity Quest.

Database (ABC)            : cetakan, wajib punya fungsi akun + load/save pemain
 └─ SQLDatabase (ABC)     : logika SQL yang sama untuk semua database
     ├─ MySQLDatabase     : server MySQL (XAMPP / Laragon)  <- dipakai
     └─ SQLiteDatabase    : file quest_system.db (cadangan tanpa server)

Tabel (semua terhubung ke users lewat user_id):
  users          : akun (username + password yang sudah diacak)
  players        : data pemain (nama, ras, coin, pengaturan pomodoro)
  player_stats   : Power, Intelligence, Willpower (level, XP, total XP)
  quests         : daftar quest
  activity_logs  : riwayat quest/sesi fokus yang selesai (untuk statistik & gelar)
"""
import os
import sqlite3
from abc import ABC, abstractmethod
from datetime import datetime, timedelta

from models import Player, ActivityEntry

HISTORY_DAYS = 60      # riwayat yang dimuat (gelar butuh 30 hari)


class Database(ABC):
    @abstractmethod
    def create_user(self, username, password_hash):
        pass

    @abstractmethod
    def find_user(self, username):
        pass

    @abstractmethod
    def username_taken(self, username):
        pass

    @abstractmethod
    def load(self, user_id):
        """Kembalikan objek Player milik user, atau None."""
        pass

    @abstractmethod
    def save(self, user_id, player):
        pass


class SQLDatabase(Database):
    """Logika SQL bersama. Anak class cukup mengisi cara konek, skema, dan placeholder."""
    PH = "?"
    UPSERT = "INSERT OR REPLACE"

    @abstractmethod
    def connect(self):
        pass

    @abstractmethod
    def schema(self):
        pass

    def create_tables(self):
        con = self.connect()
        try:
            cur = con.cursor()
            for statement in self.schema():
                cur.execute(statement)
            con.commit()
        finally:
            con.close()

    def _query(self, cur, sql, params=()):
        cur.execute(sql, params)
        return cur.fetchall()

    # ---------- akun ----------
    def create_user(self, username, password_hash):
        con = self.connect()
        try:
            cur = con.cursor()
            cur.execute(f"INSERT INTO users (username, password_hash) VALUES ({self.PH}, {self.PH})",
                        (username, password_hash))
            con.commit()
            return cur.lastrowid
        finally:
            con.close()

    def find_user(self, username):
        con = self.connect()
        try:
            rows = self._query(con.cursor(), f"SELECT id, password_hash FROM users WHERE username = {self.PH}",
                               (username,))
            return {"id": rows[0]["id"], "password_hash": rows[0]["password_hash"]} if rows else None
        finally:
            con.close()

    def username_taken(self, username):
        return self.find_user(username) is not None

    # ---------- data pemain ----------
    def load(self, user_id):
        p = self.PH
        con = self.connect()
        try:
            cur = con.cursor()
            rows = self._query(cur, f"SELECT * FROM players WHERE user_id = {p}", (user_id,))
            if not rows:
                return None
            row = rows[0]
            data = {
                "name": row["name"], "race": row["race"], "gold": row["gold"],
                "pomodoros": row["pomodoros"], "timer": [row["focus_minutes"], row["break_minutes"]],
                "stats": {r["name"]: [r["level"], r["xp"], r["total_xp"]]
                          for r in self._query(cur, f"SELECT * FROM player_stats WHERE user_id = {p}", (user_id,))},
                "tasks": [{"kind": r["kind"], "title": r["title"], "xp": r["xp"], "gold": r["gold"],
                           "done": bool(r["done"])}
                          for r in self._query(cur, f"SELECT * FROM quests WHERE user_id = {p} ORDER BY position",
                                               (user_id,))],
            }
            since = (datetime.now() - timedelta(days=HISTORY_DAYS)).strftime("%Y-%m-%d %H:%M:%S")
            activity = [
                ActivityEntry(r["kind"], r["stat_name"], r["xp"], self._to_datetime(r["completed_at"]), r["id"])
                for r in self._query(cur, f"SELECT * FROM activity_logs WHERE user_id = {p} "
                                          f"AND completed_at >= {p} ORDER BY completed_at", (user_id, since))
            ]
            return Player.from_dict(data, activity)
        finally:
            con.close()

    @staticmethod
    def _to_datetime(value):
        return value if isinstance(value, datetime) else datetime.fromisoformat(str(value))

    def save(self, user_id, player):
        d = player.to_dict()
        p = self.PH
        uid = user_id
        con = self.connect()
        try:
            cur = con.cursor()
            cur.execute(
                f"{self.UPSERT} INTO players (user_id, name, race, gold, pomodoros, focus_minutes, break_minutes) "
                f"VALUES ({p}, {p}, {p}, {p}, {p}, {p}, {p})",
                (uid, d["name"], d["race"], d["gold"], d["pomodoros"], d["timer"][0], d["timer"][1]))
            cur.execute(f"DELETE FROM player_stats WHERE user_id = {p}", (uid,))
            cur.executemany(
                f"INSERT INTO player_stats (user_id, name, level, xp, total_xp) VALUES ({p}, {p}, {p}, {p}, {p})",
                [(uid, n, v[0], v[1], v[2]) for n, v in d["stats"].items()])
            cur.execute(f"DELETE FROM quests WHERE user_id = {p}", (uid,))
            if d["tasks"]:
                cur.executemany(
                    f"INSERT INTO quests (user_id, position, kind, title, xp, gold, done) "
                    f"VALUES ({p}, {p}, {p}, {p}, {p}, {p}, {p})",
                    [(uid, i, t["kind"], t["title"], t["xp"], t["gold"], int(t["done"]))
                     for i, t in enumerate(d["tasks"])])
            # riwayat hanya ditambah, tidak pernah ditimpa
            for entry in player.activity:
                if entry.id is None:
                    cur.execute(
                        f"INSERT INTO activity_logs (user_id, kind, stat_name, xp, completed_at) "
                        f"VALUES ({p}, {p}, {p}, {p}, {p})",
                        (uid, entry.kind, entry.stat_name, entry.xp, entry.when.strftime("%Y-%m-%d %H:%M:%S")))
                    entry.id = cur.lastrowid
            con.commit()          # semua tersimpan bersamaan (transaksi)
        except Exception:
            con.rollback()        # kalau ada yang gagal, batalkan semuanya
            raise
        finally:
            con.close()


class MySQLDatabase(SQLDatabase):
    PH = "%s"
    UPSERT = "REPLACE"

    def __init__(self, host, port, user, password, database):
        import pymysql                      # pip install pymysql
        self.pymysql = pymysql
        self.settings = dict(host=host, port=port, user=user, password=password)
        self.database = database
        con = pymysql.connect(**self.settings, charset="utf8mb4")
        try:
            con.cursor().execute(
                f"CREATE DATABASE IF NOT EXISTS `{database}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
            con.commit()
        finally:
            con.close()
        self.create_tables()

    def connect(self):
        return self.pymysql.connect(**self.settings, database=self.database, charset="utf8mb4",
                                    cursorclass=self.pymysql.cursors.DictCursor, autocommit=False)

    def schema(self):
        end = "ENGINE=InnoDB DEFAULT CHARSET=utf8mb4"
        fk = "FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE"
        return [
            f"""CREATE TABLE IF NOT EXISTS users (
                id INT AUTO_INCREMENT PRIMARY KEY,
                username VARCHAR(20) NOT NULL UNIQUE,
                password_hash VARCHAR(200) NOT NULL,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP) {end}""",
            f"""CREATE TABLE IF NOT EXISTS players (
                user_id INT PRIMARY KEY,
                name VARCHAR(20) NOT NULL,
                race VARCHAR(20) NOT NULL,
                gold INT NOT NULL DEFAULT 0,
                pomodoros INT NOT NULL DEFAULT 0,
                focus_minutes INT NOT NULL DEFAULT 25,
                break_minutes INT NOT NULL DEFAULT 5,
                {fk}) {end}""",
            f"""CREATE TABLE IF NOT EXISTS player_stats (
                user_id INT NOT NULL,
                name VARCHAR(20) NOT NULL,
                level INT NOT NULL,
                xp INT NOT NULL,
                total_xp INT NOT NULL,
                PRIMARY KEY (user_id, name), {fk}) {end}""",
            f"""CREATE TABLE IF NOT EXISTS quests (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL,
                position INT NOT NULL,
                kind VARCHAR(20) NOT NULL,
                title VARCHAR(60) NOT NULL,
                xp INT NOT NULL,
                gold INT NOT NULL,
                done TINYINT(1) NOT NULL, {fk}) {end}""",
            f"""CREATE TABLE IF NOT EXISTS activity_logs (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL,
                kind VARCHAR(20) NOT NULL,
                stat_name VARCHAR(20) NOT NULL,
                xp INT NOT NULL,
                completed_at DATETIME NOT NULL,
                INDEX (user_id, completed_at), {fk}) {end}""",
        ]


class SQLiteDatabase(SQLDatabase):
    PH = "?"
    UPSERT = "INSERT OR REPLACE"

    def __init__(self, path):
        self.path = path
        self.create_tables()

    def connect(self):
        con = sqlite3.connect(self.path)
        con.row_factory = sqlite3.Row
        con.execute("PRAGMA foreign_keys = ON")
        return con

    def schema(self):
        fk = "REFERENCES users(id) ON DELETE CASCADE"
        return [
            """CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP)""",
            f"""CREATE TABLE IF NOT EXISTS players (
                user_id INTEGER PRIMARY KEY {fk}, name TEXT NOT NULL, race TEXT NOT NULL,
                gold INTEGER NOT NULL DEFAULT 0, pomodoros INTEGER NOT NULL DEFAULT 0,
                focus_minutes INTEGER NOT NULL DEFAULT 25, break_minutes INTEGER NOT NULL DEFAULT 5)""",
            f"""CREATE TABLE IF NOT EXISTS player_stats (
                user_id INTEGER NOT NULL {fk}, name TEXT NOT NULL, level INTEGER NOT NULL,
                xp INTEGER NOT NULL, total_xp INTEGER NOT NULL, PRIMARY KEY (user_id, name))""",
            f"""CREATE TABLE IF NOT EXISTS quests (
                id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL {fk},
                position INTEGER NOT NULL, kind TEXT NOT NULL, title TEXT NOT NULL,
                xp INTEGER NOT NULL, gold INTEGER NOT NULL, done INTEGER NOT NULL)""",
            f"""CREATE TABLE IF NOT EXISTS activity_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL {fk},
                kind TEXT NOT NULL, stat_name TEXT NOT NULL, xp INTEGER NOT NULL,
                completed_at TEXT NOT NULL)""",
        ]


def open_database(folder):
    """Buka database sesuai config.py."""
    import config
    if config.DB_ENGINE == "mysql":
        try:
            return MySQLDatabase(**config.MYSQL)
        except ImportError:
            raise SystemExit("Library MySQL belum ada. Jalankan:  pip install pymysql")
        except Exception as error:
            raise SystemExit(
                "Tidak bisa terhubung ke MySQL. Pastikan MySQL di XAMPP/Laragon sudah dinyalakan "
                f"dan pengaturan di config.py benar.\nDetail: {error}")
    return SQLiteDatabase(os.path.join(folder, "quest_system.db"))
