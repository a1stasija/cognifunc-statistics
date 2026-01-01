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

# === PODESI PUTANJU ===
INPUT_JSON = r"C:/Users/darko.mladic/Desktop/new_db_collections/diplomski.flanker.json"
OUT_DIR = Path("./flanker_group_outputs")
OUT_DIR.mkdir(parents=True, exist_ok=True)




def compute_rt_ms(trial: dict) -> float | None:
    evs = trial.get("events") or []
    if not evs:
        return None
    first = float(evs[0].get("stamp"))
    last = float(evs[-1].get("stamp"))
    if first is None or last is None:
        return None
    return last - first



def main():
    data = json.loads(Path(INPUT_JSON).read_text(encoding="utf-8").strip())
    raw = data

    rows = []
    for tr in raw:
        rt = compute_rt_ms(tr)
        if rt is None:
            continue
        rows.append({"sessionId": tr.get("sessionId"),
                     "isCongruent": tr.get("isCongruent"),
                     "isCorrect": tr.get("isCorrect"),
                     "rt_ms": rt,
        })
    df = pd.DataFrame(rows)

    dfRT = df[df["isCorrect"] == True].copy() #filtriraj samo tačne iteracije, mora copy da se izbegne SettingWithCopyWarning

    medLong = (
        dfRT.groupby(["sessionId", "isCongruent"])["rt_ms"]
        .median()
        .reset_index()
    ) # grupišemo po ispitaniku i uslovu (K/I) pa onda tražimo medijanu, reset_index je za jedan red po kombinaciji i dobijamo long

    wideRT = (
        medLong.pivot(index="sessionId", columns="isCongruent", values="rt_ms")
        .rename(columns={True: "K_medijanaVR_ms", False: "I_medijanaVR_ms"})
        .reset_index()
    ) #prebacujemo u wide format i preimenujemo kolone

    wideRT["Interferencija_ms"] = wideRT["I_medijanaVR_ms"] - wideRT["K_medijanaVR_ms"]

    wideRTRounded = wideRT.copy()
    # posle wideRT["Interferencija_ms"] = ...
    colsRT = ["K_medijanaVR_ms", "I_medijanaVR_ms", "Interferencija_ms"]
    wideRTRounded[colsRT] = wideRTRounded[colsRT].round(2)

    # rt_csv_path = OUT_DIR / "subject_median_RT_and_interference.csv"
   # wideRTRounded.to_csv(rt_csv_path, index=False)

    accLong = (
        df.groupby(["sessionId", "isCongruent"])["isCorrect"]
        .mean()
        .reset_index()
    )

    wideAcc = (
        accLong.pivot(index="sessionId", columns="isCongruent", values="isCorrect")
        .rename(columns={True: "Kongruentna_tačnost", False: "Inkokgruentna_tačnost"})
        .reset_index()
    )

    displayAcc = wideAcc.copy()
    displayAcc["Kongruentna_tačnost_%"] = (displayAcc["Kongruentna_tačnost"] * 100).round(2)
    displayAcc["Inkokgruentna_tačnost_%"] = (displayAcc["Inkokgruentna_tačnost"] * 100).round(2)
    #acc_csv_path = OUT_DIR / "subject_accuracy_C_vs_I.csv"
    #displayAcc.to_csv(acc_csv_path, index=False)

    accForMerge = displayAcc[["sessionId", "Kongruentna_tačnost_%", "Inkokgruentna_tačnost_%"]]
    combined = pd.merge(wideRTRounded, accForMerge, on="sessionId", how="inner")
    ordered_cols = [
        "sessionId",
        "K_medijanaVR_ms",
        "I_medijanaVR_ms",
        "Interferencija_ms",
        "Kongruentna_tačnost_%",
        "Inkokgruentna_tačnost_%"
    ]
    combined = combined.reindex(columns=ordered_cols)
    combined_csv_path = OUT_DIR / "subject_RT_interference_and_accuracy.csv"
    combined.to_csv(combined_csv_path, index=False)

    numCols = combined.select_dtypes(include="number").columns
    combined[numCols] = combined[numCols].round(2)

    rtForBox = wideRT.dropna(subset=["K_medijanaVR_ms", "I_medijanaVR_ms"])
    if not rtForBox.empty:
        grpCSessions = rtForBox["K_medijanaVR_ms"].tolist()
        grpISessions = rtForBox["I_medijanaVR_ms"].tolist()


        len_c = len(grpCSessions)
        len_i = len(grpISessions)
        print(len_c, len_i)

        plt.figure(figsize=(6, 4))
        plt.boxplot(
            [grpCSessions, grpISessions],
            tick_labels=["Kongruentna situacija", "Inkongruentna situacija"],
            showfliers=True,
        )
        plt.ylabel("Medijana vremena reakcije po ispitaniku (ms)")
        plt.title("Flanker test - Medijana vremena reakcije po ispitaniku")
        plt.tight_layout()
        out_png = OUT_DIR / "box_subject_median_RT_C_vs_I.png"
        plt.savefig(out_png)
        plt.close()

        cong_all = dfRT.loc[dfRT["isCongruent"] == True, "rt_ms"].dropna().tolist()
        incong_all = dfRT.loc[dfRT["isCongruent"] == False, "rt_ms"].dropna().tolist()

        print("N (trial-level) K/I:", len(cong_all), len(incong_all))

        if cong_all and incong_all:
            plt.figure(figsize=(6, 4))
            plt.boxplot(
                [cong_all, incong_all],
                labels=["Kongruentne iteracije ", "Inkongruentne iteracije"],
                showfliers=True,
            )
            plt.ylabel("Vreme reakcije (ms)")
            plt.title("Flanker test - samo tačne iteracije")
            plt.tight_layout()
            out_png2 = OUT_DIR / "box_all_trials_correct_RT_C_vs_I.png"
            plt.savefig(out_png2, dpi=150)
            plt.close()


if __name__ == "__main__":
    main()
