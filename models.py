"""
models.py - semua class (logika / backend) Productivity Quest.
Tidak ada kode tampilan dan tidak ada SQL di sini.

Ringkasan class:
  Leveled (dasar level & XP)
   └─ Stat ............ Power, Intelligence, Willpower
  Race (ABC) ........... ras hasil gacha (Human, Elf, Beastkin, Demon, Angel, Dragonborn, Shadowborn)
  RaceGacha ............ mengundi ras untuk pemain baru
  Task (ABC) ........... quest
   ├─ WorkoutTask ..... menaikkan Power
   ├─ StudyTask ....... menaikkan Intelligence
   └─ HabitTask ....... menaikkan Willpower
  Session (ABC) ........ sesi pomodoro
   ├─ FocusSession
   └─ BreakSession
  ActivityEntry ........ catatan satu quest/sesi yang selesai (untuk statistik & gelar)
  Title, TitleSystem ... gelar dari kebiasaan 30 hari terakhir
  Player ............... pemain: memiliki Race, 3 Stat, daftar Task, dan catatan aktivitas
"""
import random
from abc import ABC, abstractmethod
from datetime import date, datetime, timedelta

STAT_NAMES = ("Power", "Intelligence", "Willpower")


# =====================================================================
#  LEVEL & ATRIBUT
# =====================================================================
class Leveled:
    """Sesuatu yang punya level dan XP."""

    def __init__(self):
        self._level = 1
        self._xp = 0

    @property
    def level(self):
        return self._level

    @property
    def xp(self):
        return self._xp

    def xp_needed(self):
        return self._level * 100

    def progress(self):
        """Persentase XP menuju level berikutnya (0.0 - 1.0)."""
        return self._xp / self.xp_needed()

    def add_xp(self, amount):
        """Tambah XP, kembalikan True kalau naik level."""
        self._xp += amount
        leveled_up = False
        while self._xp >= self.xp_needed():
            self._xp -= self.xp_needed()
            self._level += 1
            leveled_up = True
        return leveled_up


class Stat(Leveled):
    """Satu atribut statistik: Power, Intelligence, atau Willpower."""

    def __init__(self, name, level=1, xp=0, total_xp=0):
        super().__init__()
        self.name = name
        self._level = level
        self._xp = xp
        self._total_xp = total_xp

    @property
    def total_xp(self):
        return self._total_xp

    def add_xp(self, amount):
        # override: catat total XP dulu, lalu naik level dengan cara milik induk
        self._total_xp += amount
        return super().add_xp(amount)


# =====================================================================
#  RAS (hanya untuk seru-seruan, didapat lewat gacha saat daftar)
# =====================================================================
class Race(ABC):
    KEY = "race"
    NAME = "Ras"
    RARITY = "N"
    WEIGHT = 0          # peluang muncul (makin besar makin sering)
    ICON = "?"

    @abstractmethod
    def description(self):
        pass

    @abstractmethod
    def greeting(self, name):
        """Sapaan khas ras ini."""
        pass

    def chance(self):
        total = sum(cls.WEIGHT for cls in RACE_TYPES.values())
        return self.WEIGHT * 100 / total


class Human(Race):
    KEY, NAME, RARITY, WEIGHT, ICON = "human", "Manusia", "N", 38, "🧑"

    def description(self):
        return "Serba bisa. Tidak ada yang mustahil bagi yang tekun."

    def greeting(self, name):
        return f"Hari baru, kesempatan baru, {name}."


class Elf(Race):
    KEY, NAME, RARITY, WEIGHT, ICON = "elf", "Elf", "R", 22, "🧝"

    def description(self):
        return "Hidup selaras dengan alam. Sabar, teliti, dan haus ilmu."

    def greeting(self, name):
        return f"Angin membawa kabar baik untukmu, {name}."


class Beastkin(Race):
    KEY, NAME, RARITY, WEIGHT, ICON = "beastkin", "Beastkin", "R", 18, "🐺"

    def description(self):
        return "Lincah dan bertenaga. Insting bertarungnya tak pernah tidur."

    def greeting(self, name):
        return f"Ekormu bergoyang. Waktunya berburu quest, {name}!"


class Demon(Race):
    KEY, NAME, RARITY, WEIGHT, ICON = "demon", "Iblis", "SR", 10, "😈"

    def description(self):
        return "Ambisius dan keras kepala. Menolak kalah dari rasa malas."

    def greeting(self, name):
        return f"Taklukkan harimu, {name}. Jangan beri ampun."


class Angel(Race):
    KEY, NAME, RARITY, WEIGHT, ICON = "angel", "Malaikat", "SR", 8, "😇"

    def description(self):
        return "Tenang dan disiplin. Cahayanya menular ke sekitarnya."

    def greeting(self, name):
        return f"Semoga harimu terang, {name}."


class Dragonborn(Race):
    KEY, NAME, RARITY, WEIGHT, ICON = "dragonborn", "Keturunan Naga", "SSR", 3, "🐉"

    def description(self):
        return "Darah naga mengalir di nadimu. Langka dan ditakuti."

    def greeting(self, name):
        return f"Raungkan semangatmu, {name}!"


class Shadowborn(Race):
    KEY, NAME, RARITY, WEIGHT, ICON = "shadowborn", "Bayangan", "UR", 1, "🌑"

    def description(self):
        return "Lahir dari kegelapan. Hanya satu dari seratus Player yang mendapatkannya."

    def greeting(self, name):
        return f"Arise, {name}."


RACE_TYPES = {cls.KEY: cls for cls in (Human, Elf, Beastkin, Demon, Angel, Dragonborn, Shadowborn)}


class RaceGacha:
    """Mengundi ras secara acak berdasarkan WEIGHT tiap ras."""

    def roll(self):
        classes = list(RACE_TYPES.values())
        chosen = random.choices(classes, weights=[cls.WEIGHT for cls in classes], k=1)[0]
        return chosen()


# =====================================================================
#  QUEST
# =====================================================================
class Task(ABC):
    KIND = "task"
    DEFAULT_XP = 20
    DEFAULT_GOLD = 10

    def __init__(self, title, xp=None, gold=None, done=False):
        self.title = title
        self.xp = xp if xp is not None else self.DEFAULT_XP
        self.gold = gold if gold is not None else self.DEFAULT_GOLD
        self._done = done

    @property
    def done(self):
        return self._done

    @abstractmethod
    def stat_name(self):
        """Atribut yang naik saat quest ini selesai."""
        pass

    @abstractmethod
    def label(self):
        pass

    def complete(self, player):
        if self._done:
            return "Quest ini sudah selesai."
        self._done = True
        return player.receive_reward(self.stat_name(), self.xp, self.gold, self.KIND)


class WorkoutTask(Task):
    KIND, DEFAULT_XP, DEFAULT_GOLD = "workout", 30, 10

    def stat_name(self):
        return "Power"

    def label(self):
        return "Olahraga"


class StudyTask(Task):
    KIND, DEFAULT_XP, DEFAULT_GOLD = "study", 40, 15

    def stat_name(self):
        return "Intelligence"

    def label(self):
        return "Belajar"


class HabitTask(Task):
    KIND, DEFAULT_XP, DEFAULT_GOLD = "habit", 20, 8

    def stat_name(self):
        return "Willpower"

    def label(self):
        return "Kebiasaan"


TASK_TYPES = {cls.KIND: cls for cls in (WorkoutTask, StudyTask, HabitTask)}


# =====================================================================
#  POMODORO
# =====================================================================
class Session(ABC):
    LABEL = "Sesi"

    def __init__(self, minutes):
        self.minutes = minutes

    @abstractmethod
    def finish(self, player):
        pass


class FocusSession(Session):
    LABEL = "Fokus"

    def xp(self):
        return self.minutes                  # 1 XP per menit fokus

    def gold(self):
        return max(1, self.minutes // 3)     # 1 coin per 3 menit fokus

    def finish(self, player):
        player.add_pomodoro()
        return "Fokus selesai! " + player.receive_reward("Willpower", self.xp(), self.gold(), "focus")


class BreakSession(Session):
    LABEL = "Istirahat"

    def finish(self, player):
        return "Istirahat selesai. Siap fokus lagi?"


# =====================================================================
#  CATATAN AKTIVITAS & GELAR
# =====================================================================
class ActivityEntry:
    """Satu quest atau sesi fokus yang selesai, beserta waktunya."""

    def __init__(self, kind, stat_name, xp, when=None, entry_id=None):
        self.id = entry_id            # None = belum tersimpan di database
        self.kind = kind
        self.stat_name = stat_name
        self.xp = xp
        self.when = when or datetime.now()


class Title:
    RANKS = ("E", "D", "C", "B", "A", "S")

    def __init__(self, role, rank, icon, details):
        self.role = role
        self.rank = rank
        self.icon = icon
        self.details = details

    @property
    def name(self):
        return f"{self.role} Rank {self.rank}"


class TitleSystem:
    """
    Gelar dihitung dari 30 hari terakhir:
      1. Kebiasaan   : berapa hari kamu aktif (maks 30 poin)
      2. Ketinggian  : level atribut tertinggi x 3 (maks 30 poin)
      3. Kecondongan : jenis quest yang paling sering diselesaikan -> menentukan peran
    Skor 0-60 menentukan rank E sampai S.
    """
    WINDOW_DAYS = 30
    ROLES = {
        "Power": ("Ksatria", "⚔️"),
        "Intelligence": ("Penyihir", "🔮"),
        "Willpower": ("Pertapa", "🔥"),
    }
    RANK_LIMITS = ((50, "S"), (40, "A"), (30, "B"), (20, "C"), (10, "D"), (0, "E"))

    def evaluate(self, player, today=None):
        today = today or date.today()
        start = today - timedelta(days=self.WINDOW_DAYS - 1)
        recent = [e for e in player.activity if start <= e.when.date() <= today]

        active_days = len({e.when.date() for e in recent})
        peak = max(player.stats.values(), key=lambda s: (s.level, s.total_xp))
        counts = {name: sum(1 for e in recent if e.stat_name == name) for name in STAT_NAMES}
        total = sum(counts.values())
        shares = {name: (counts[name] * 100 // total if total else 0) for name in STAT_NAMES}

        habit_points = min(active_days, 30)
        height_points = min(peak.level * 3, 30)
        score = habit_points + height_points
        rank = next(r for limit, r in self.RANK_LIMITS if score >= limit)

        if total == 0:
            role, icon = "Pemula", "🌱"
        else:
            leaning = max(STAT_NAMES, key=lambda n: counts[n])
            tie = sum(1 for n in STAT_NAMES if counts[n] == counts[leaning]) > 1
            if shares[leaning] >= 45 and not tie:
                role, icon = self.ROLES[leaning]
            else:
                role, icon = "Petualang", "🧭"

        details = {
            "active_days": active_days, "window": self.WINDOW_DAYS,
            "peak_name": peak.name, "peak_level": peak.level,
            "counts": counts, "shares": shares, "total": total,
            "habit_points": habit_points, "height_points": height_points,
            "score": score,
        }
        return Title(role, rank, icon, details)


# =====================================================================
#  PLAYER
# =====================================================================
class Player:
    def __init__(self, name, race):
        self.name = name
        self.race = race
        self._gold = 0
        self.stats = {name: Stat(name) for name in STAT_NAMES}
        self.tasks = []
        self.activity = []            # daftar ActivityEntry
        self._pomodoros = 0
        self._focus_minutes = 25
        self._break_minutes = 5

    # ---- level dihitung dari atribut ----
    @property
    def level(self):
        """Level pemain = jumlah level ketiga atribut - 2 (mulai dari Level 1)."""
        return sum(stat.level for stat in self.stats.values()) - (len(self.stats) - 1)

    def level_progress(self):
        """Rata-rata kemajuan XP ketiga atribut (0.0 - 1.0)."""
        return sum(stat.progress() for stat in self.stats.values()) / len(self.stats)

    # ---- coin ----
    @property
    def gold(self):
        return self._gold

    def add_gold(self, amount):
        if amount > 0:
            self._gold += amount

    # ---- quest ----
    def add_task(self, task):
        self.tasks.append(task)

    def remove_task(self, task):
        if task in self.tasks:
            self.tasks.remove(task)

    def clear_done_tasks(self):
        before = len(self.tasks)
        self.tasks = [t for t in self.tasks if not t.done]
        return before - len(self.tasks)

    def receive_reward(self, stat_name, xp, gold, kind):
        """Dipanggil saat quest/sesi fokus selesai."""
        level_before = self.level
        self.add_gold(gold)
        stat = self.stats[stat_name]
        messages = [f"+{xp} EXP {stat_name}, +{gold} coin"]
        if stat.add_xp(xp):
            messages.append(f"{stat_name} naik ke Lv {stat.level}!")
        if self.level > level_before:
            messages.append(f"LEVEL UP! {self.name} sekarang Lv {self.level}!")
        self.activity.append(ActivityEntry(kind, stat_name, xp))
        return "  ".join(messages)

    # ---- gelar ----
    def title(self, system=None):
        return (system or TitleSystem()).evaluate(self)

    # ---- pomodoro ----
    @property
    def pomodoros(self):
        return self._pomodoros

    def add_pomodoro(self):
        self._pomodoros += 1

    @property
    def focus_minutes(self):
        return self._focus_minutes

    @property
    def break_minutes(self):
        return self._break_minutes

    def set_timer(self, focus_minutes, break_minutes):
        """Fokus 5-120 menit, istirahat 1-30 menit."""
        self._focus_minutes = min(120, max(5, focus_minutes))
        self._break_minutes = min(30, max(1, break_minutes))

    # ---- statistik untuk halaman Statistik ----
    def activity_by_day(self, days=30, today=None):
        """Daftar (tanggal, jumlah aktivitas) untuk N hari terakhir."""
        today = today or date.today()
        counts = {}
        for entry in self.activity:
            counts[entry.when.date()] = counts.get(entry.when.date(), 0) + 1
        return [(today - timedelta(days=i), counts.get(today - timedelta(days=i), 0))
                for i in range(days - 1, -1, -1)]

    def streak(self, today=None):
        """Berapa hari berturut-turut aktif sampai hari ini (atau kemarin)."""
        today = today or date.today()
        days = {entry.when.date() for entry in self.activity}
        day = today if today in days else today - timedelta(days=1)
        count = 0
        while day in days:
            count += 1
            day -= timedelta(days=1)
        return count

    # ---- simpan & muat (dipakai database.py) ----
    def to_dict(self):
        return {
            "name": self.name, "race": self.race.KEY, "gold": self._gold,
            "pomodoros": self._pomodoros,
            "timer": [self._focus_minutes, self._break_minutes],
            "stats": {n: [s.level, s.xp, s.total_xp] for n, s in self.stats.items()},
            "tasks": [{"kind": t.KIND, "title": t.title, "xp": t.xp, "gold": t.gold, "done": t.done}
                      for t in self.tasks],
        }

    @classmethod
    def from_dict(cls, data, activity=()):
        race_class = RACE_TYPES.get(data["race"], Human)
        player = cls(data["name"], race_class())
        player._gold = data["gold"]
        player._pomodoros = data.get("pomodoros", 0)
        player.set_timer(*data.get("timer", [25, 5]))
        for name, (level, xp, total) in data["stats"].items():
            if name in player.stats:
                player.stats[name] = Stat(name, level, xp, total)
        for t in data["tasks"]:
            player.add_task(TASK_TYPES[t["kind"]](t["title"], t["xp"], t["gold"], t["done"]))
        player.activity = list(activity)
        return player
