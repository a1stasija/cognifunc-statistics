import json
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
import warnings

# (Opcionalno) utišaj Windows/SSL upozorenje
warnings.filterwarnings(
    "ignore",
    message="Bad certificate in Windows certificate store.*",
    category=UserWarning,
    module="ssl",
)

# OVAJ PRISTUP VS-U NEMA SMISLA JER NEMA INKONGRUENTNU I KONGRUENTNU SITUACIJU.
INPUT_JSON = r"C:/Users/darko.mladic/Desktop/db_collections/diplomski.visualSearch.json"

OUT_DIR = Path("./visual_search_group_outputs")
OUT_DIR.mkdir(parents=True, exist_ok=True)

# -------- helpers --------
def safe_float(x):
    try:
        return float(x)
    except Exception:
        return None

def compute_rt_ms(trial: dict) -> float | None:
    evs = trial.get("events") or []
    if not evs:
        return None
    first = safe_float(evs[0].get("stamp"))
    last  = safe_float(evs[-1].get("stamp"))
    if first is None or last is None:
        return None
    return last - first

def to_bool(x) -> bool:
    if isinstance(x, bool): return x
    if isinstance(x, (int, float)): return bool(int(x))
    if isinstance(x, str): return x.strip().lower() in {"1","true","t","yes","da"}
    return False

# -------- main --------
def main():
    # Učitavanje JSON-a (očekujemo listu zapisa)
    txt = Path(INPUT_JSON).read_text(encoding="utf-8").strip()
    data = json.loads(txt)
    raw = data if isinstance(data, list) else [data]

    # Tidy po probama
    rows = []
    for tr in raw:
        rt = compute_rt_ms(tr)
        if rt is None:
            continue
        rows.append({
            "sessionId": str(tr.get("sessionId", "S1")),
            "iteration": tr.get("iteration"),
            "isControl":  to_bool(tr.get("isControl", False)),
            "isCorrect":  to_bool(tr.get("isCorrect", True)),
            "rt_ms": float(rt),
        })

    df = pd.DataFrame(rows)
    if df.empty:
        print("Nema validnih proba u fajlu.")
        return

    print(f"Broj ispitanika (sessionId): {df['sessionId'].nunique()}  |  Broj proba: {len(df)}")

    # ---------- (1) MEDIAN RT po ispitaniku (Control vs Non-Control), correct-only ----------
    df_rt = df[df["isCorrect"] == True].copy()
    med_long = (
        df_rt.groupby(["sessionId", "isControl"])["rt_ms"]
             .median()
             .reset_index()
    )

    # wide: kolone True/False -> "Control"/"NonControl"
    wide_rt = (med_long
               .pivot(index="sessionId", columns="isControl", values="rt_ms")
               .rename(columns={True: "Control_medianRT_ms", False: "NonControl_medianRT_ms"})
               .reset_index())

    # Razlika (NonControl − Control) po ispitaniku (samo gde postoje oba)
    if {"Control_medianRT_ms","NonControl_medianRT_ms"}.issubset(wide_rt.columns):
        wide_rt["diff_ms"] = wide_rt["NonControl_medianRT_ms"] - wide_rt["Control_medianRT_ms"]

    print("\n=== Visual Search — Median RT po ispitaniku (correct-only) ===")
    display_rt = wide_rt.copy()
    for col in ["Control_medianRT_ms", "NonControl_medianRT_ms", "diff_ms"]:
        if col in display_rt.columns:
            display_rt[col] = display_rt[col].round(2)
    print(display_rt.to_string(index=False))
    # display_rt.to_csv(OUT_DIR / "VS_subject_median_RT_and_diff.csv", index=False)

    # ---------- (2) Tačnost po ispitaniku (Control vs Non-Control), sve probe ----------
    acc_long = (
        df.groupby(["sessionId", "isControl"])["isCorrect"]
          .mean()
          .reset_index()
    )

    wide_acc = (acc_long
                .pivot(index="sessionId", columns="isControl", values="isCorrect")
                .rename(columns={True: "Control_accuracy", False: "NonControl_accuracy"})
                .reset_index())

    print("\n=== Visual Search — Tačnost po ispitaniku (u %) ===")
    display_acc = wide_acc.copy()
    for c in ["Control_accuracy", "NonControl_accuracy"]:
        if c in display_acc.columns:
            display_acc[c + "_%"] = (display_acc[c] * 100).round(2)
    cols_to_show = ["sessionId"] + [c for c in ["Control_accuracy_%","NonControl_accuracy_%"] if c in display_acc.columns]
    print(display_acc[cols_to_show].to_string(index=False))
    # display_acc.to_csv(OUT_DIR / "VS_subject_accuracy_Control_vs_NonControl.csv", index=False)

    # ---------- (3) Boxplot median RT preko ispitanika (Control vs Non-Control) ----------
    have_cols = {"Control_medianRT_ms","NonControl_medianRT_ms"}.issubset(wide_rt.columns)
    rt_for_box = wide_rt.dropna(subset=["Control_medianRT_ms","NonControl_medianRT_ms"]) if have_cols else pd.DataFrame()
    if have_cols and not rt_for_box.empty:
        grpC_sessions = rt_for_box["Control_medianRT_ms"].tolist()
        grpN_sessions = rt_for_box["NonControl_medianRT_ms"].tolist()

        plt.figure(figsize=(6,4))
        plt.boxplot(
            [grpC_sessions, grpN_sessions],
            tick_labels=["Control", "Non-Control"],
            showfliers=True
        )
        plt.ylabel("Medijana vremena reakcije po ispitaniku (ms)")
        plt.title("Visual Search — Medijana RT po ispitaniku (samo tačni odgovori)")
        plt.tight_layout()
        out_png = OUT_DIR / "VS_box_subject_median_RT_Control_vs_NonControl.png"
        plt.savefig(out_png)
        plt.show()
        print("Sačuvano:", out_png)
    else:
        print("\n[Upozorenje] Nema dovoljno subjekata sa oba uslova za boxplot median RT.")

if __name__ == "__main__":
    main()
