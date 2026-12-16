"""
main.py - mencoba semua class di terminal, tanpa web dan tanpa database.
Jalankan:  python main.py
"""
from models import Player, RaceGacha, WorkoutTask, StudyTask, HabitTask, FocusSession, TitleSystem


def show(player):
    title = TitleSystem().evaluate(player)
    print(f"\n=== {player.name} | Level {player.level} | Ras: {player.race.NAME} ({player.race.RARITY}) "
          f"| Gelar: {title.name} | Coin {player.gold} ===")
    for stat in player.stats.values():
        print(f"  {stat.name:<13} Lv {stat.level}  ({stat.xp}/{stat.xp_needed()} EXP)")


def main():
    race = RaceGacha().roll()                       # gacha ras untuk pemain baru
    player = Player("tiara", race)
    print(f"Gacha ras: {race.ICON} {race.NAME} [{race.RARITY}] - {race.description()}")
    print(race.greeting(player.name))

    player.add_task(WorkoutTask("Push up 20 kali"))
    player.add_task(StudyTask("Belajar PBO 1 jam", xp=120))
    player.add_task(HabitTask("Minum air 8 gelas"))
    show(player)

    for task in player.tasks:                       # polymorphism: tiap jenis quest menaikkan atribut berbeda
        print(f"\n[{task.label()}] {task.title}")
        print(" ", task.complete(player))

    print("\n[Fokus] 25 menit")
    print(" ", FocusSession(25).finish(player))
    show(player)


if __name__ == "__main__":
    main()
