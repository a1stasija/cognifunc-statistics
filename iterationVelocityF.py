import json
import os
import matplotlib.pyplot as plt

# Učitaj JSON fajl
with open('C:/Users/darko.mladic/Desktop/db_collections/diplomski.flanker.json', 'r') as f:
    data = json.load(f)

# Folder za čuvanje grafika
os.makedirs("plots", exist_ok=True)

# Pravimo strukturu: sesija → iteracije → podaci (eventi + ostali metapodaci)
sessions = {}
for entry in data:
    session_id = entry["sessionId"]
    iteration = entry["iteration"]
    events = entry["events"]
    is_correct = entry.get("isCorrect")
    is_congruent = entry.get("isCongruent")

    if session_id not in sessions:
        sessions[session_id] = {}
    sessions[session_id][iteration] = {
        "events": events,
        "isCorrect": is_correct,
        "isCongruent": is_congruent
    }

# Funkcija za pravljenje brzinskog signala
def compute_speed(events):
    speeds = []
    times = []

    base_time = events[0]['stamp']  # početak iteracije

    for i in range(1, len(events)):
        x0, y0, t0 = events[i - 1]['x'], events[i - 1]['y'], events[i - 1]['stamp']
        x1, y1, t1 = events[i]['x'], events[i]['y'], events[i]['stamp']
        dt = (t1 - t0) / 1000  # u sekundama
        if dt <= 0:
            continue
        dx = x1 - x0
        dy = y1 - y0
        distance = (dx ** 2 + dy ** 2) ** 0.5
        speed = distance / dt
        times.append(((t0 + t1) / 2) - base_time)  # normalizovano vreme
        speeds.append(speed)

    return times, speeds

# Za svaku sesiju i iteraciju crtaj grafik
for session_id, iterations in sessions.items():
    for iteration, info in iterations.items():
        events = info["events"]
        if len(events) < 2:
            continue

        times, speeds = compute_speed(events)

        if not speeds:
            continue

        # Računanje reaction time iz eventova
        reaction_time_ms = events[-1]['stamp'] - events[0]['stamp']
        reaction_time_sec = reaction_time_ms / 1000

        # Prikaz grafika
        plt.figure(figsize=(8, 5))
        plt.plot(times, speeds, label='Brzina')
        plt.title(f'Sesija: {session_id} | Iteracija: {iteration}')
        plt.xlabel('Vreme (ms od početka iteracije)')
        plt.ylabel('Brzina (px/s)')
        plt.grid(True)

        # Opis ispod grafika
        description = (
            f'isCorrect: {info["isCorrect"]}, '
            f'reactionTime: {reaction_time_sec:.3f} s, '
            f'isCongruent: {info["isCongruent"]}'
        )
        plt.figtext(0.5, -0.05, description, wrap=True, horizontalalignment='center', fontsize=10)

        plt.tight_layout()
        fname = f"plots/session_{session_id}_iter_{iteration}.png"
        plt.savefig(fname, bbox_inches="tight")
        plt.close()

print("Grafici su uspešno generisani i sačuvani u folderu 'plots'")
