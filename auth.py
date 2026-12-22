"""
auth.py - daftar & masuk akun.

User           : data akun (id, username)
PasswordHasher : mengacak password (PBKDF2 + salt), password asli tidak pernah disimpan
AttemptLimiter : membatasi percobaan supaya password tidak bisa ditebak terus-menerus
AuthService    : aturan daftar & masuk; pemain baru langsung mendapat ras dari RaceGacha
"""
import hashlib
import hmac
import os
import re
import time

from models import Player, RaceGacha


class User:
    def __init__(self, user_id, username):
        self.id = user_id
        self.username = username


class PasswordHasher:
    ITERATIONS = 200_000

    def hash(self, password):
        salt = os.urandom(16).hex()
        digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), self.ITERATIONS).hex()
        return f"pbkdf2${self.ITERATIONS}${salt}${digest}"

    def verify(self, password, stored):
        try:
            _, iterations, salt, digest = stored.split("$")
        except ValueError:
            return False
        check = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), int(iterations)).hex()
        return hmac.compare_digest(check, digest)


class AttemptLimiter:
    """Hitung percobaan tiap kunci (misalnya alamat IP) dalam jangka waktu tertentu."""

    def __init__(self, limit, minutes):
        self.limit = limit
        self.seconds = minutes * 60
        self._attempts = {}                 # kunci -> daftar waktu percobaan

    def _recent(self, key):
        now = time.monotonic()
        return [t for t in self._attempts.get(key, []) if now - t < self.seconds]

    def is_blocked(self, key):
        return len(self._recent(key)) >= self.limit

    def add(self, key):
        if len(self._attempts) > 5000:      # buang catatan lama supaya memori tidak penuh
            self._attempts = {k: r for k in self._attempts if (r := self._recent(k))}
        self._attempts[key] = self._recent(key) + [time.monotonic()]

    def reset(self, key):
        self._attempts.pop(key, None)


class AuthService:
    USERNAME_PATTERN = re.compile(r"^[a-z0-9_]{3,20}$")
    MIN_PASSWORD = 6
    MAX_PASSWORD = 128

    def __init__(self, database, gacha=None):
        self.db = database
        self.hasher = PasswordHasher()
        self.gacha = gacha or RaceGacha()
        self.account_limit = AttemptLimiter(limit=5, minutes=5)       # satu akun dari satu alamat
        self.address_limit = AttemptLimiter(limit=30, minutes=5)      # semua akun dari satu alamat
        self.register_limit = AttemptLimiter(limit=20, minutes=60)

    @staticmethod
    def clean(username):
        return (username or "").strip().lower()

    def check_username(self, username):
        """Pesan kesalahan untuk username, atau None kalau bisa dipakai."""
        username = self.clean(username)
        if not self.USERNAME_PATTERN.match(username):
            return "3-20 karakter: huruf kecil, angka, atau garis bawah."
        if self.db.username_taken(username):
            return "Username sudah dipakai."
        return None

    def register(self, username, password, password_again, address=""):
        """Kembalikan (User, pesan). User bernilai None kalau gagal."""
        username = self.clean(username)
        error = self.check_username(username)
        if error:
            return None, error
        if len(password or "") < self.MIN_PASSWORD:
            return None, f"Password minimal {self.MIN_PASSWORD} karakter."
        if len(password) > self.MAX_PASSWORD:
            return None, f"Password maksimal {self.MAX_PASSWORD} karakter."
        if password != password_again:
            return None, "Konfirmasi password tidak sama."
        if self.register_limit.is_blocked(address):
            return None, "Terlalu banyak akun baru dari jaringan ini. Coba lagi nanti."
        self.register_limit.add(address)
        user_id = self.db.create_user(username, self.hasher.hash(password))
        player = Player(username, self.gacha.roll())      # gacha ras untuk pemain baru
        self.db.save(user_id, player)
        return User(user_id, username), f"Player {username} terdaftar."

    def login(self, username, password, address=""):
        username = self.clean(username)
        account = (username[:20], address)
        if self.account_limit.is_blocked(account) or self.address_limit.is_blocked(address):
            return None, "Terlalu banyak percobaan. Coba lagi 5 menit lagi."
        found = self.db.find_user(username)
        password = password or ""
        if (not found or len(password) > self.MAX_PASSWORD
                or not self.hasher.verify(password, found["password_hash"])):
            self.account_limit.add(account)
            self.address_limit.add(address)
            return None, "Username atau password salah."
        self.account_limit.reset(account)
        return User(found["id"], username), f"Selamat datang kembali, {username}."
