"""
auth.py - daftar & masuk akun.

User           : data akun (id, username)
PasswordHasher : mengacak password (PBKDF2 + salt), password asli tidak pernah disimpan
AuthService    : aturan daftar & masuk; pemain baru langsung mendapat ras dari RaceGacha
"""
import hashlib
import hmac
import os
import re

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


class AuthService:
    USERNAME_PATTERN = re.compile(r"^[a-z0-9_]{3,20}$")
    MIN_PASSWORD = 6

    def __init__(self, database, gacha=None):
        self.db = database
        self.hasher = PasswordHasher()
        self.gacha = gacha or RaceGacha()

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

    def register(self, username, password, password_again):
        """Kembalikan (User, pesan). User bernilai None kalau gagal."""
        username = self.clean(username)
        error = self.check_username(username)
        if error:
            return None, error
        if len(password or "") < self.MIN_PASSWORD:
            return None, f"Password minimal {self.MIN_PASSWORD} karakter."
        if password != password_again:
            return None, "Konfirmasi password tidak sama."
        user_id = self.db.create_user(username, self.hasher.hash(password))
        player = Player(username, self.gacha.roll())      # gacha ras untuk pemain baru
        self.db.save(user_id, player)
        return User(user_id, username), f"Player {username} terdaftar."

    def login(self, username, password):
        username = self.clean(username)
        found = self.db.find_user(username)
        if not found or not self.hasher.verify(password or "", found["password_hash"]):
            return None, "Username atau password salah."
        return User(found["id"], username), f"Selamat datang kembali, {username}."
