import json
import os
import csv
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt
from scipy.signal import find_peaks


INPUT_JSON = (r"C:/Users/darko.mladic/Desktop/istraživanje_db/diplomski.flanker.json")
OUT_DIR = "flanker_plots_sessions"
os.makedirs(OUT_DIR, exist_ok=True)


MIN_PEAK_DIST_PTS = 4  # oko 40 ms pri 100 Hz


PHI_X = 82.0 / 1920.0
PHI_Y = 52.0 / 1080.0
ANG_CLIP = 1000.0  # deg/s (fiziološki maksimum)



def peak_threshold(signal, mode="std", factor=2.0, ignore_zeros=False, eps=0.0):
    a = np.asarray(signal, float)
    a = a[np.isfinite(a)]
    a = np.abs(a)
    if ignore_zeros:
        a = a[a > eps]
    if mode == "median":
        thr = factor * float(np.median(a))
    else:
        thr = factor * float(np.std(a, ddof=1))
    return float(thr)

#za pretvaranje događaja u niz
def events_to_arrays(events):
    evs = sorted(events, key=lambda e: e["stamp"])
    x = np.array([e["x"] for e in evs], dtype=float)
    y = np.array([e["y"] for e in evs], dtype=float)
    t = np.array([e["stamp"] for e in evs], dtype=float)
    return x, y, t

#brzina px/s
def compute_speed_series(x, y, t_ms):
    t_s = np.asarray(t_ms, float) / 1000.0
    vx = np.gradient(np.asarray(x, float), t_s)
    vy = np.gradient(np.asarray(y, float), t_s)
    speed = np.hypot(vx, vy)                  # px/s
    speed = np.where(np.isfinite(speed), speed, np.nan)
    times_ms = t_ms - t_ms[0]                  # ms od početka sesije
    return times_ms, speed

#ugaona brzina deg/s
def compute_angular_velocity(x, y, t_ms):
    t_s = np.asarray(t_ms, float) / 1000.0
    vx = np.gradient(np.asarray(x, float), t_s)
    vy = np.gradient(np.asarray(y, float), t_s)
    ang = np.hypot(PHI_X * vx, PHI_Y * vy)    # deg/s
    ang = np.where(ang > ANG_CLIP, np.nan, ang)
    return ang


"""
    Za svaku vremensku tačku vrati:
      1.0 ako pripada kongruentnoj iteraciji,
      0.0 ako pripada inkongruentnoj iteraciji,
    intervals = lista (start_ms, end_ms, is_congr_bool)
"""
def label_times_by_intervals(times_ms, intervals):

    out = np.full(times_ms.shape, np.nan)
    for i, t in enumerate(times_ms):
        for (s, e, is_congr) in intervals:
            if s <= t <= e:
                out[i] = 1.0 if is_congr else 0.0
                break
    return out


def describe(arr):
    a = np.asarray(arr, float)
    a = a[np.isfinite(a)]
    if a.size == 0:
        return {}
    return {
        "N": int(a.size),
        "Mean": round(float(np.mean(a)), 2),
        "Median": round(float(np.median(a)), 2),
        "Std": round(float(np.std(a, ddof=1)), 2) if a.size > 1 else float("nan"),
        "Min": round(float(np.min(a)), 2),
        "Max": round(float(np.max(a)), 2),
    }


def safe_div(a, b):
    return (a / b) if (b and b > 0) else float("nan")


data = json.loads(Path(INPUT_JSON).read_text(encoding="utf-8"))

bySession = {}          # (sessionId), svi događaji u sesiji
trialsBySession = {}    # (sessionId), lista info o iteracijama {"events": [...], "is_congr": bool}
rtsBySession = {}       # (sessionId), lista RT (ms) za svaku iteraciju
perSessionCond = {}     # (sessionId, isCongruent), broji n, n_correct, rt_sum

for rec in data:
    sid = str(rec.get("sessionId"))
    evs = rec.get("events", []) or []

    bySession.setdefault(sid, []).extend(evs)

    isCongr = bool(rec.get("isCongruent", True))
    trialsBySession.setdefault(sid, []).append({"events": evs, "is_congr": isCongr})

    rtsBySession.setdefault(sid, [])
    if len(evs) >= 2:
        rt_ms = float(evs[-1]["stamp"]) - float(evs[0]["stamp"])
        rtsBySession[sid].append(rt_ms)

        isCorr = bool(rec.get("isCorrect", True))
        key = (sid, isCongr)
        if key not in perSessionCond:
            perSessionCond[key] = {"n": 0, "n_correct": 0, "rt_sum": 0.0}
        perSessionCond[key]["n"] += 1
        perSessionCond[key]["n_correct"] += int(isCorr)
        perSessionCond[key]["rt_sum"] += rt_ms

# nizovi visina maksimuma razdvojeni po uslovu (K/I)
speedPeakHeightsCong   = []
speedPeakHeightsIncong = []
angPeakHeightsCong     = []
angPeakHeightsIncong   = []

# liste za računanje gustine maksimuma  (counts i ukupno trajanje po situaciji)
timeTotalsMs = {"Kongruentne": 0.0, "Inkongruentne": 0.0}
speedCounts  = {"Kongruentne": 0,   "Inkongruentne": 0}
angCounts    = {"Kongruentne": 0,   "Inkongruentne": 0}

# OBRADA
for sid, evs in bySession.items():
    if len(evs) < 2:
        continue

    # Sesijski signali
    x, y, t = events_to_arrays(evs)
    t0 = t[0]

    # BRZINA
    timesSpd, speed = compute_speed_series(x, y, t)
    thrSpd = peak_threshold(speed, mode="std", factor=2, ignore_zeros=False)
    pSpdIdx, pSpdProps = find_peaks(speed, height=thrSpd, distance=MIN_PEAK_DIST_PTS)
    pSpdTimes   = timesSpd[pSpdIdx]
    pSpdHeights = pSpdProps.get("peak_heights", np.array([]))

    # UGAONA BRZINA
    ang = compute_angular_velocity(x, y, t)
    timesAng = t - t0
    angAbs = np.abs(ang)
    thrAng = peak_threshold(angAbs, mode="std", factor=2, ignore_zeros=False)
    angForPeaks = np.where(np.isfinite(angAbs), angAbs, 0.0)
    pAngIdx, pAngProps = find_peaks(angForPeaks, height=thrAng, distance=MIN_PEAK_DIST_PTS)
    pAngTimes   = timesAng[pAngIdx]
    pAngHeights = pAngProps.get("peak_heights", np.array([]))

    # intervali iteracija (K/I) u ms od početka sesije, za label_times_by_intervals
    intervals = []
    for tr in trialsBySession.get(sid, []):
        ev_tr = sorted(tr["events"], key=lambda e: e["stamp"])
        if len(ev_tr) < 2:
            continue
        s = float(ev_tr[0]["stamp"]) - t0
        e = float(ev_tr[-1]["stamp"]) - t0
        intervals.append((s, e, bool(tr["is_congr"])))

    # labeliranje sesijskih maksimuma i akumulacija visina po uslovu
    spdLabels = label_times_by_intervals(pSpdTimes, intervals)
    spdCongMask   = np.isfinite(spdLabels) & (spdLabels == 1.0)
    spdIncongMask = np.isfinite(spdLabels) & (spdLabels == 0.0)
    speedPeakHeightsCong.extend(pSpdHeights[spdCongMask].tolist())
    speedPeakHeightsIncong.extend(pSpdHeights[spdIncongMask].tolist())


    angLabels = label_times_by_intervals(pAngTimes, intervals)
    angCongMask   = np.isfinite(angLabels) & (angLabels == 1.0)
    angIncongMask = np.isfinite(angLabels) & (angLabels == 0.0)
    angPeakHeightsCong.extend(pAngHeights[angCongMask].tolist())
    angPeakHeightsIncong.extend(pAngHeights[angIncongMask].tolist())

    #Ukupno trajanje intervala po situaciji + broj maksimuma po situaciji
    CongMiliseconds   = sum((e - s) for (s, e, isCongr) in intervals if isCongr)
    IncongMiliseconds = sum((e - s) for (s, e, isCongr) in intervals if not isCongr)
    timeTotalsMs["Kongruentne"]   += CongMiliseconds
    timeTotalsMs["Inkongruentne"] += IncongMiliseconds

    nSpeedCong   = int(np.sum(spdCongMask))
    nSpeedIncong = int(np.sum(spdIncongMask))
    speedCounts["Kongruentne"]   += nSpeedCong
    speedCounts["Inkongruentne"] += nSpeedIncong

    nAngCong   = int(np.sum(angCongMask))
    nAngIncong = int(np.sum(angIncongMask))
    angCounts["Kongruentne"]     += nAngCong
    angCounts["Inkongruentne"]   += nAngIncong

    # grafik brzine
    plt.figure(figsize=(10, 4))
    firstCong, firstIncong = True, True
    for (s, e, isCongr) in intervals:
        if isCongr:
            plt.axvspan(s, e, color="C1", alpha=0.12, label="Kongruentne" if firstCong else None)
            firstCong = False
        else:
            plt.axvspan(s, e, color="C2", alpha=0.10, label="Inkongruentne" if firstIncong else None)
            firstIncong = False

    plt.plot(timesSpd, speed, label="Brzina (px/s)", linewidth=0.8, color="C0")
    if pSpdIdx.size:
        plt.scatter(pSpdTimes, pSpdHeights, s=18, color="crimson",
                    label=f"Broj maksimuma: {pSpdIdx.size}")
    plt.title(f"Flanker — Brzina kursora — Sesija: {sid}")
    plt.xlabel("Vreme (ms od početka sesije)")
    plt.ylabel("px/s")
    plt.grid(True); plt.legend(loc="upper right"); plt.tight_layout()
    plt.figtext(0.5, -0.10, f"min. visina praga: {thrSpd:.1f}", ha="center")
    plt.savefig(os.path.join(OUT_DIR, f"FL_session_{sid}_speed.png"), bbox_inches="tight")
    plt.close()

    # grafik ugaone brzine
    if ang.size:
        plt.figure(figsize=(10, 4))
        firstCong, firstIncong = True, True
        for (s, e, isCongr) in intervals:
            if isCongr:
                plt.axvspan(s, e, color="C1", alpha=0.12, label="Kongruentne" if firstCong else None)
                firstCong = False
            else:
                plt.axvspan(s, e, color="C2", alpha=0.10, label="Inkongruentne" if firstIncong else None)
                firstIncong = False

        plt.plot(timesAng, angAbs, label="Ugaona brzina (deg/s)", linewidth=0.9, color="orange")
        if pAngIdx.size:
            plt.scatter(pAngTimes, pAngHeights, s=18, color="darkgreen",
                        label=f"Broj maksimuma: {pAngIdx.size}")
        plt.title(f"Flanker — Ugaona brzina — Sesija: {sid}")
        plt.xlabel("Vreme (ms od početka sesije)")
        plt.ylabel("deg/s")
        plt.grid(True); plt.legend(loc="upper right"); plt.tight_layout()
        plt.figtext(0.5, -0.10, f"min. visina praga: {thrAng:.1f}", ha="center")
        plt.savefig(os.path.join(OUT_DIR, f"FL_session_{sid}_ang.png"), bbox_inches="tight")
        plt.close()

#ispis po sesiji i uslovu
condRows = []
for (sid, isCongr), agg in perSessionCond.items():
    n = agg["n"]
    acc = (agg["n_correct"] / n) if n else float("nan")
    meanRTMiliseconds = (agg["rt_sum"] / n) if n else float("nan")
    condRows.append({
        "sessionId": sid,
        "isCongruent": isCongr,
        "iterations": n,
        "accuracy_%": round(100.0 * acc, 2) if np.isfinite(acc) else float("nan"),
        "mean_rt_ms": round(meanRTMiliseconds, 2) if np.isfinite(meanRTMiliseconds) else float("nan"),
    })

if condRows:
    outCsv2 = os.path.join(OUT_DIR, "FL_session_condition_summary.csv")
    with open(outCsv2, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(condRows[0].keys()))
        w.writeheader(); w.writerows(condRows)


descSpeedCong    = describe(speedPeakHeightsCong)
descSpeedIncong  = describe(speedPeakHeightsIncong)
descAngCong      = describe(angPeakHeightsCong)
descAngIncong    = describe(angPeakHeightsIncong)

descRows = []

# SPEED
if descSpeedCong:
    totalTime = timeTotalsMs["Kongruentne"]
    cnt    = speedCounts["Kongruentne"]
    descRows.append({
        "signal": "speed_peaks",
        "condition": "Kongruentne",
        **descSpeedCong,
        "peaks_per_s":  round(safe_div(cnt, totalTime / 1000.0), 2),
    })

if descSpeedIncong:
    totalTime = timeTotalsMs["Inkongruentne"]
    cnt    = speedCounts["Inkongruentne"]
    descRows.append({
        "signal": "speed_peaks",
        "condition": "Inkongruentne",
        **descSpeedIncong,
        "peaks_per_s":  round(safe_div(cnt, totalTime / 1000.0), 2),
    })

# ANG
if descAngCong:
    totalTime = timeTotalsMs["Kongruentne"]
    cnt    = angCounts["Kongruentne"]
    descRows.append({
        "signal": "ang_peaks",
        "condition": "Kongruentne",
        **descAngCong,
        "peaks_per_s":  round(safe_div(cnt, totalTime / 1000.0), 2),
    })

if descAngIncong:
    totalTime = timeTotalsMs["Inkongruentne"]
    cnt    = angCounts["Inkongruentne"]
    descRows.append({
        "signal": "ang_peaks",
        "condition": "Inkongruentne",
        **descAngIncong,
        "peaks_per_s":  round(safe_div(cnt, totalTime / 1000.0), 2),
    })

if descRows:
    outCsvDesc = os.path.join(OUT_DIR, "F_peak_heights_descriptives.csv")
    with open(outCsvDesc, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(descRows[0].keys()))
        w.writeheader(); w.writerows(descRows)

