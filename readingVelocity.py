import json
import matplotlib.pyplot as plt
import os

# Učitaj JSON fajl
with open('C:/Users/darko.mladic/Desktop/db_collections/diplomski.reading.json', 'r') as f:
    data = json.load(f)

# Grupisanje po testName i sessionId
grouped = {}
for entry in data:
    test_name = entry.get("testName", "UnknownTest")
    session_id = entry["sessionId"]
    events = entry.get("events", [])

    if test_name not in grouped:
        grouped[test_name] = {}
    if session_id not in grouped[test_name]:
        grouped[test_name][session_id] = []

    grouped[test_name][session_id].extend(events)

# Funkcija za izračunavanje brzine
def compute_speed(events):
    events = sorted(events, key=lambda e: e["stamp"])
    speeds = []
    times = []

    if len(events) < 2:
        return times, speeds

    base_time = events[0]['stamp']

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

        times.append((t0 + t1) / 2 - base_time)  # normalizovano vreme (ms)
        speeds.append(speed)

    return times, speeds

# Iscrtavanje signala brzine za svaku sesiju unutar testName
for test_name, sessions in grouped.items():
    for session_id, events in sessions.items():
        if len(events) < 2:
            continue

        times, speeds = compute_speed(events)
        reading_time = (events[-1]['stamp'] - events[0]['stamp']) / 1000  # u sekundama

        plt.figure(figsize=(10, 4))
        plt.plot(times, speeds, color='blue', label="Brzina (px/s)")
        plt.title(f"Test: {test_name} | Sesija: {session_id}")
        plt.xlabel("Vreme (ms od početka sesije)")
        plt.ylabel("Brzina (px/s)")
        plt.grid(True)

        description = f"testName: {test_name} | readingTime: {reading_time:.2f} s"
        plt.figtext(0.5, -0.1, description, wrap=True, horizontalalignment='center', fontsize=10)

        # Kreiraj direktorijum za grafikone po testu
        output_dir = os.path.join("plots_by_test", test_name)
        os.makedirs(output_dir, exist_ok=True)
        plt.tight_layout()
        plt.savefig(os.path.join(output_dir, f"{session_id}_speed.png"), bbox_inches="tight")
        plt.close()

print("Grafikoni su sačuvani u folderu 'plots_by_test'.")
