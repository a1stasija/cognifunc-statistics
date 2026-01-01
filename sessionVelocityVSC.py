import json
import os
import csv
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt
from scipy.signal import find_peaks


INPUT_JSON = r"C:/Users/darko.mladic/Desktop/istraživanje_db/diplomski.visualSearch.json"
OUT_DIR = "plots_sessions"
os.makedirs(OUT_DIR, exist_ok=True)

MIN_PEAK_DIST_PTS = 4  # 40 ms na 100 Hz

PHI_X = 82.0 / 1920.0
PHI_Y = 52.0 / 1080.0
ANG_CLIP = 1000.0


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


def events_to_arrays(events):
    evs = sorted(events, key=lambda e: e["stamp"])
    x = np.array([e["x"] for e in evs], dtype=float)
    y = np.array([e["y"] for e in evs], dtype=float)
    t = np.array([e["stamp"] for e in evs], dtype=float)
    return x, y, t


def compute_speed_series(x, y, t_ms):
    t_s = np.asarray(t_ms, float) / 1000.0
    vx  = np.gradient(np.asarray(x, float), t_s)
    vy  = np.gradient(np.asarray(y, float), t_s)
    speed = np.hypot(vx, vy)  # px/s
    speed = np.where(np.isfinite(speed), speed, np.nan)
    times_ms = t_ms - t_ms[0]
    return times_ms, speed


def compute_angular_velocity(x, y, t_ms):
    t_s = t_ms / 1000.0
    vx = np.gradient(x, t_s)
    vy = np.gradient(y, t_s)
    ang = np.hypot(PHI_X * vx, PHI_Y * vy)  # deg/s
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
        for (s, e, is_ctrl) in intervals:
            if s <= t <= e:
                out[i] = 1.0 if is_ctrl else 0.0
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

bySession = {}
trialsBySession = {}
rtsBySession = {}
perSessionCond = {}

# Grupisanje po sesiji i agregati za tačnost/RT po uslovu
for rec in data:
    sid = str(rec.get("sessionId"))
    evs = rec.get("events", []) or []

    bySession.setdefault(sid, []).extend(evs)

    isCtrl = bool(rec.get("isControl", False))
    trialsBySession.setdefault(sid, []).append({"events": evs, "is_ctrl": isCtrl})

    rtsBySession.setdefault(sid, [])
    if len(evs) >= 2:
        rt_ms = evs[-1]["stamp"] - evs[0]["stamp"]
        rtsBySession[sid].append(rt_ms)

        isCorr = bool(rec.get("isCorrect", True))
        key = (sid, isCtrl)
        if key not in perSessionCond:
            perSessionCond[key] = {"n": 0, "nCorrect": 0, "rtSum": 0.0}
        perSessionCond[key]["n"] += 1
        perSessionCond[key]["nCorrect"] += int(isCorr)
        perSessionCond[key]["rtSum"] += float(rt_ms)


speedPeakHeightsCtrl   = []
speedPeakHeightsTarget = []
angPeakHeightsCtrl     = []
angPeakHeightsTarget   = []


timeTotalsMs = {"Kontrolne": 0.0, "Eksperimentalne": 0.0}
speedCounts  = {"Kontrolne": 0,   "Eksperimentalne": 0}
angCounts    = {"Kontrolne": 0,   "Eksperimentalne": 0}


for sid, evs in bySession.items():
    if len(evs) < 2:
        continue

    # Sesijski signali
    x, y, t = events_to_arrays(evs)
    t0 = t[0]

    # --- LINEARNA BRZINA (px/s) ---


    timesSpd, speed = compute_speed_series(x, y, t)
    minHeightSpd = peak_threshold(speed, mode="std", factor=2, ignore_zeros=False)
    peaksSpeed, propsSpeed = find_peaks(speed, height=minHeightSpd, distance=MIN_PEAK_DIST_PTS)
    nSpeed = int(peaksSpeed.size)


    pSpdTimes   = timesSpd[peaksSpeed]                  # ms od početka sesije
    pSpdHeights = propsSpeed.get("peak_heights", np.array([]))

    # --- UGAONA BRZINA (deg/s) ---
    ang = compute_angular_velocity(x, y, t)
    timesAng = t - t0
    angAbs = np.abs(ang)
    minHeightAng = peak_threshold(angAbs, mode="std", factor=2, ignore_zeros=False)
    angForPeaks = np.where(np.isfinite(angAbs), angAbs, 0.0)
    peaksAng, propsAng = find_peaks(angForPeaks, height=minHeightAng, distance=MIN_PEAK_DIST_PTS)
    nPeaksAng = int(peaksAng.size)
    pAngTimes   = timesAng[peaksAng]                    # ms od početka sesije
    pAngHeights = propsAng.get("peak_heights", np.array([]))


    intervals = []
    for tr in trialsBySession.get(sid, []):
        evTr = sorted(tr["events"], key=lambda e: e["stamp"])
        if len(evTr) < 2:
            continue
        s = evTr[0]["stamp"] - t0
        e = evTr[-1]["stamp"] - t0
        intervals.append((float(s), float(e), bool(tr["is_ctrl"])))


    # SPEED
    spdLabels = label_times_by_intervals(pSpdTimes, intervals)
    spdCtrlMask   = np.isfinite(spdLabels) & (spdLabels == 1.0)
    spdTargetMask = np.isfinite(spdLabels) & (spdLabels == 0.0)
    speedPeakHeightsCtrl.extend(pSpdHeights[spdCtrlMask].tolist())
    speedPeakHeightsTarget.extend(pSpdHeights[spdTargetMask].tolist())

    # ANG
    angLabels = label_times_by_intervals(pAngTimes, intervals)
    angCtrlMask   = np.isfinite(angLabels) & (angLabels == 1.0)
    angTargetMask = np.isfinite(angLabels) & (angLabels == 0.0)
    angPeakHeightsCtrl.extend(pAngHeights[angCtrlMask].tolist())
    angPeakHeightsTarget.extend(pAngHeights[angTargetMask].tolist())


    ctrlMiliseconds = sum((e - s) for (s, e, isCtrl) in intervals if isCtrl)
    targetMiliseconds = sum((e - s) for (s, e, isCtrl) in intervals if not isCtrl)
    timeTotalsMs["Kontrolne"]      += ctrlMiliseconds
    timeTotalsMs["Eksperimentalne"] += targetMiliseconds

    nSpeedCtrl  = int(np.sum(spdCtrlMask))
    nSpeedTarg  = int(np.sum(spdTargetMask))
    speedCounts["Kontrolne"]       += nSpeedCtrl
    speedCounts["Eksperimentalne"] += nSpeedTarg

    nAngCtrl  = int(np.sum(angCtrlMask))
    nAngTarg  = int(np.sum(angTargetMask))
    angCounts["Kontrolne"]         += nAngCtrl
    angCounts["Eksperimentalne"]   += nAngTarg


    rts = rtsBySession.get(sid, [])


    plt.figure(figsize=(10, 4))
    firstCtrl, firstNctrl = True, True
    for (s, e, isCtrl) in intervals:
        if isCtrl:
            plt.axvspan(s, e, color="C1", alpha=0.12, label="Kontrolne" if firstCtrl else None)
            firstCtrl = False
        else:
            plt.axvspan(s, e, color="C2", alpha=0.10, label="Eksperimentalne" if firstNctrl else None)
            firstNctrl = False

    plt.plot(timesSpd, speed, label="Brzina (px/s)", linewidth=0.8, color="C0")
    if nSpeed:
        plt.scatter(pSpdTimes, pSpdHeights, s=18, color="crimson",
                    label=f"Broj maksimuma: {nSpeed}")
    plt.title(f"Vizuelna pretraga - Brzina kursora - Sesija: {sid}")
    plt.xlabel("Vreme (ms od početka sesije)")
    plt.ylabel("px/s")
    plt.grid(True); plt.legend(loc="upper right"); plt.tight_layout()
    plt.figtext(0.5, -0.10, f"min. visina praga: {minHeightSpd:.1f}", ha="center")
    plt.savefig(os.path.join(OUT_DIR, f"VS_session_{sid}_speed.png"), bbox_inches="tight")
    plt.close()


    if ang.size:
        plt.figure(figsize=(10, 4))
        firstCtrl, firstNctrl = True, True
        for (s, e, isCtrl) in intervals:
            if isCtrl:
                plt.axvspan(s, e, color="C2", alpha=0.12, label="Kontrolne" if firstCtrl else None)
                firstCtrl = False
            else:
                plt.axvspan(s, e, color="C1", alpha=0.10, label="Eksperimentalne" if firstNctrl else None)
                firstNctrl = False

        plt.plot(timesAng, angAbs, label="Ugaona brzina (deg/s)", linewidth=0.9, color="orange")
        if nPeaksAng:
            plt.scatter(pAngTimes, pAngHeights, s=18, color="darkgreen",
                        label=f"Broj maksimuma: {nPeaksAng}")
        plt.title(f"Vizuelna pretraga - Ugaona brzina - Sesija: {sid}")
        plt.xlabel("Vreme (ms od početka sesije)")
        plt.ylabel("deg/s")
        plt.grid(True); plt.legend(loc="upper right"); plt.tight_layout()
        plt.figtext(0.5, -0.10, f"min. visina praga: {minHeightAng:.1f}", ha="center")
        plt.savefig(os.path.join(OUT_DIR, f"VS_session_{sid}_ang.png"), bbox_inches="tight")
        plt.close()


condRows = []
for (sid, isCtrl), agg in perSessionCond.items():
    n = agg["n"]
    acc = (agg["nCorrect"] / n) if n else float("nan")
    meanRTMiliseconds = (agg["rtSum"] / n) if n else float("nan")
    condRows.append({
        "sessionId": sid,
        "isControl": isCtrl,
        "iterations": n,
        "accuracy_%": round(100.0 * acc, 2) if np.isfinite(acc) else float("nan"),
        "mean_rt_ms": round(meanRTMiliseconds, 2) if np.isfinite(meanRTMiliseconds) else float("nan"),
    })

if condRows:
    outCsv2 = os.path.join(OUT_DIR, "VS_session_condition_summary.csv")
    with open(outCsv2, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(condRows[0].keys()))
        w.writeheader(); w.writerows(condRows)


descSpeedCtrl  = describe(speedPeakHeightsCtrl)
descSpeedTarg  = describe(speedPeakHeightsTarget)
descAngCtrl    = describe(angPeakHeightsCtrl)
descAngTarg    = describe(angPeakHeightsTarget)

descRows = []


if descSpeedCtrl:
    totalMiliseconds = timeTotalsMs["Kontrolne"]
    cnt    = speedCounts["Kontrolne"]
    descRows.append({
        "signal": "speed_peaks",
        "condition": "Kontrolne",
        **descSpeedCtrl,
        "peaks_per_s":  round(safe_div(cnt, totalMiliseconds / 1000.0), 2),
    })

if descSpeedTarg:
    totalMiliseconds = timeTotalsMs["Eksperimentalne"]
    cnt    = speedCounts["Eksperimentalne"]
    descRows.append({
        "signal": "speed_peaks",
        "condition": "Eksperimentalne",
        **descSpeedTarg,
        "peaks_per_s":  round(safe_div(cnt, totalMiliseconds / 1000.0), 2),
    })

if descAngCtrl:
    totalMiliseconds = timeTotalsMs["Kontrolne"]
    cnt    = angCounts["Kontrolne"]
    descRows.append({
        "signal": "ang_peaks",
        "condition": "Kontrolne",
        **descAngCtrl,
        "peaks_per_s":  round(safe_div(cnt, totalMiliseconds / 1000.0), 2),
    })

if descAngTarg:
    totalMiliseconds = timeTotalsMs["Eksperimentalne"]
    cnt    = angCounts["Eksperimentalne"]
    descRows.append({
        "signal": "ang_peaks",
        "condition": "Eksperimentalne",
        **descAngTarg,
        "peaks_per_s":  round(safe_div(cnt, totalMiliseconds / 1000.0), 2),
    })

if descRows:
    outCsvDesc = os.path.join(OUT_DIR, "VS_peak_heights_descriptives.csv")
    with open(outCsvDesc, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(descRows[0].keys()))
        w.writeheader(); w.writerows(descRows)


