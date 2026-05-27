# cognifunc-statistics

Python skripte za predobradu, deskriptivnu statističku analizu i ekstrakciju obeležja iz podataka o trajektoriji računarskog miša prikupljenih tokom kognitivnih eksperimenata (Flanker test i zadatak vizuelne pretrage).

> Ovaj repozitorijum je deo diplomskog rada **„Realizacija mernog sistema za ispitivanje pažnje i inhibicije“** (Anastasija Mladić, ETF Beograd, 2025). Veb-aplikacija za prikupljanje podataka nalazi se u repozitorijumu [cognifunc-Bachelor-Thesis-](https://github.com/a1stasija/cognifunc-Bachelor-Thesis-).

## Pregled

Skripte rade nad MongoDB kolekcijama izvezenim u `.json` formatu (Flanker test, vizuelna pretraga, beleženje pokreta miša tokom čitanja). Za svaku sesiju računaju se signali **linearne brzine** i **ugaone brzine** trajektorije miša, detektuju se **lokalni maksimumi** koji predstavljaju karakteristične korekcije kretanja, i izvode se deskriptivne statističke mere po eksperimentalnom uslovu.

## Sadržaj

| Skripta | Namena |
|---------|--------|
| `flankerStatistics.py` | Grupna obrada Flanker testa: vreme reakcije, tačnost, efekat interferencije, boxplot prikaz |
| `vsStatistics.py` | Grupna obrada zadatka vizuelne pretrage: tačnost i vreme reakcije po uslovu (kontrolne vs. eksperimentalne iteracije) |
| `sessionVelocityAndPeaksF.py` | Računanje brzine i ugaone brzine + detekcija lokalnih maksimuma za Flanker sesije |
| `sessionVelocityVSC.py` | Računanje brzine i ugaone brzine + detekcija lokalnih maksimuma za sesije vizuelne pretrage |
| `iterationVelocityF.py` | Analiza brzine na nivou pojedinačne iteracije Flanker testa |
| `iterationVelocityVS.py` | Analiza brzine na nivou pojedinačne iteracije zadatka vizuelne pretrage |
| `readingVelocity.py` | Analiza trajektorija miša tokom čitanja (uvodno čitanje, instrukcije, završni ekran) |

## Metodologija

### Izračunavanje brzina

Iz uzoraka koordinata kursora `(x, y, t)` koji su prikupljeni na frekvenciji od ~100 Hz:

- **Linearna brzina:** numerički gradijent po osama (`numpy.gradient`) — komponente po `x` i `y`, ukupna brzina kao njihov korenovni zbir kvadrata
- **Ugaona brzina:** preuzeta formulacija iz literature [Tanasković et al., 2023], sa pragom fizioloških vrednosti

### Detekcija lokalnih maksimuma

`scipy.signal.find_peaks` sa parametrima:
- `height = 2σ` (dvostruka standardna devijacija apsolutne vrednosti signala)
- `distance = 4` uzorka (≈ 40 ms — usaglašeno sa minimalnim trajanjem sakade prema [Nyström & Holmqvist, 2010])

### Izvedene metrike

- broj lokalnih maksimuma po uslovu
- srednja vrednost, medijana, standardna devijacija, minimum i maksimum amplitude pikova
- **vremenski normalizovan broj maksimuma** (broj pikova / ukupno trajanje uslova u sekundama) — osnovna metrika za poređenje između uslova nezavisno od dužine trajanja

## Zavisnosti

```bash
pip install numpy pandas matplotlib scipy
```

Testirano sa Python 3.13.

## Upotreba

1. Izvesti MongoDB kolekcije iz aplikacije u `.json` format
2. Postaviti putanje do JSON fajlova u skriptama (na vrhu svake skripte)
3. Pokrenuti željenu skriptu:

```bash
python flankerStatistics.py
python sessionVelocityVSC.py
```

Izlaz: `.csv` tabele sa rezultatima i `.png` grafici (signali brzina sa označenim pikovima, boxplot prikazi, vizualizacije trajektorija).

## Povezani repozitorijum

➡️ **[cognifunc-Bachelor-Thesis-](https://github.com/a1stasija/cognifunc-Bachelor-Thesis-)** — Angular + Node.js + MongoDB veb-aplikacija koja prikuplja podatke

## Reference

- Tanasković, I., Miljković, N. et al. (2023). *Saccade Identification During Driving Simulation from Eye Tracker Data with Low-sampling Frequency.* ICIST 2023.
- Nyström, M. & Holmqvist, K. (2010). *An adaptive algorithm for fixation, saccade, and glissade detection in eye-tracking data.* Behavior Research Methods, 42(1).
- Virtanen, P. et al. (2020). *SciPy 1.0: Fundamental algorithms for scientific computing in Python.* Nature Methods, 17(3).

## Licenca

Akademski projekat — diplomski rad na ETF-u Univerziteta u Beogradu.
