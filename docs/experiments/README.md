# Wyniki eksperymentu i weryfikacja offline

Materiały do pracy inżynierskiej Wojciecha Pawlika dotyczącej dostrajania
Qwen3-VL-2B-Instruct do wyznaczania poziomów wsparcia i oporu.
Eksperyment obejmuje zbiór 800 wykresów, dwa harmonogramy uczenia
oraz końcowy test na 66 rzeczywistych wykresach BTCUSDT i ETHUSDT.

Historycznej implementacji końcowego eksperymentu odpowiada commit
[`ecf6e37`](https://github.com/W-Pawlik/market-levels-multimodal-finetuning/tree/ecf6e374be220cf83cf523066dfe5620e6525679).
Pełne identyfikatory modelu, zbioru, adaptera i wersji eksportu zawiera
[EXPERIMENT.json](EXPERIMENT.json). [SOURCES.json](SOURCES.json) podaje
pochodzenie plików i opis wykonanych eksportów.

## Wyniki

Główna metryka to micro-F1 przy tolerancji 0,5 końcowego ATR(14).

| Ocena | TP | FP | FN | Micro-F1 | Poprawny JSON |
| --- | ---: | ---: | ---: | ---: | ---: |
| Walidacja po 175 krokach | 57 | 83 | 90 | 0,3972125436 | 36/36 |
| Walidacja po 350 krokach | 70 | 84 | 77 | 0,4651162791 | 36/36 |
| Walidacja po dodatkowych 175 krokach | 70 | 82 | 77 | 0,4682274247 | 36/36 |
| Test: model bazowy NF4, oficjalnie | 0 | 0 | 257 | 0 | 0/66 |
| Test: model dostrojony NF4, oficjalnie | 109 | 168 | 148 | 0,4082397004 | 66/66 |
| Test: model bazowy, diagnostyka bez zewnętrznego Markdown | 73 | 323 | 184 | 0,2235834609 | 66/66 po transformacji |

Oficjalny parser wymaga pojedynczego obiektu JSON. Wszystkie odpowiedzi
bazy zawierały zewnętrzny blok Markdown, dlatego zostały odrzucone.
W diagnostyce usunięto wyłącznie ten blok, zachowując wygenerowane ceny.
Diagnostyka ma osobne pliki; nie zastępuje oficjalnego wyniku bazy.

Średni czas generowania na 66 obrazach wynosił 5,4171 s dla bazy
i 4,5397 s dla modelu dostrojonego. Pomiar obejmuje generowanie po
przygotowaniu wejścia i synchronizację CUDA. Długości odpowiedzi różnią się,
dlatego różnica czasu nie jest samodzielnym dowodem wzrostu wydajności modelu.

## Odtworzenie ocen

Z katalogu głównego repozytorium, w Pythonie 3.10 lub nowszym:

```powershell
python -m pip install -e .
python -X utf8 docs/experiments/verify.py
```

W istniejącym środowisku projektu:

```powershell
.\.venv\Scripts\python.exe -X utf8 docs/experiments/verify.py
```

Program odczytuje wyłącznie opublikowany katalog i kod pakietu. Sprawdza
SHA-256, kompletność ID, 525 kroków, zgodność logów z CSV i harmonogramem LR,
łańcuchy 132 odpowiedzi oraz ponownie oblicza pięć oficjalnych ocen
i diagnostykę bazy. Porównuje wszystkie wyniki jednostkowe i metryki
zbiorcze z zapisanymi raportami. Sukces zwraca `"verified": true` i kod 0.

Weryfikacja działa offline z biblioteką standardową. Do obliczania ocen
nie są potrzebne lokalne `data/`, `results/`, GPU ani biblioteki ML.
Skrypt nie zapisuje ocen i nie uruchamia modelu. `--directory` pozwala
sprawdzić kopię katalogu w innej lokalizacji.

## Zawartość

| Ścieżka | Zawartość |
| --- | --- |
| `training/steps.csv` | Wszystkie 525 kroków: loss, norma gradientów, LR, czas i pamięć |
| `training/segments/` | Oryginalne wiersze zdarzeń `step` z pięciu uruchomień |
| `training/segments.json` | Granice segmentów i postęp zapisany przez runner |
| `training/main-config.json`, `extra-config.json` | Efektywne konfiguracje obu harmonogramów |
| `training/loss_lr.png`, `memory.png` | Wykresy przebiegu dostrajania |
| `training/adapter-identity.json`, `adapter-config.json` | Hash, konfiguracja i kształty tensorów wybranego adaptera |
| `dataset/` | Konfiguracja, profile, liczebności i identyfikator oryginalnego manifestu |
| `validation/references.jsonl` | 36 referencji, podział, instrument i końcowy ATR |
| `validation/step-175/`, `step-350/`, `extra-175/` | Odpowiedzi oraz oficjalne wyniki trzech walidacji |
| `test/references.jsonl` | 66 referencji, podział, instrument i końcowy ATR |
| `test/base-nf4/`, `finetuned-nf4/` | Surowe odpowiedzi, rekordy, metadane i oficjalne oceny testu |
| `test/base-nf4/diagnostic-*.json*` | Pomocnicza ocena bazy po usunięciu zewnętrznego bloku Markdown |
| `model-selection.json` | Oryginalny zapis wyboru adaptera z 2026-11-11, przed testem |
| `protocol.json` | Reguły i identyfikator protokołu `sr-eval-v1` |
| `environment/` | Przypięte zależności środowiska Windows/CUDA użytego w eksperymencie |
| `MANIFEST_SHA256.json` | Inwentarz i sumy kontrolne opublikowanych plików |

Główny trening obejmował dwie epoki i 350 aktualizacji, LR=0,0002,
warmup=18, seed=20261110. Dodatkowa epoka zaczęła się od wag adaptera po
kroku 350, z nowym AdamW, schedulerem i RNG: 175 aktualizacji, LR=0,00005,
warmup=9, seed=20261112. Oryginalne statusy zakończenia procesów zachowano;
postęp harmonogramów określają numery kroków i liczby przetworzonych przykładów.

Zapis wyboru modelu utrwala stan sprzed testu, w tym ówczesne pole
`test_evaluation_run=false`. Ukończony test dokumentują pliki w `test/`.
Oryginalnego zapisu nie zmieniano na podstawie wyników testowych.

Kopie predykcji, konfiguracji i raportów są identyczne bajtowo z lokalnymi
źródłami. Dla wybranych pól metadanych i wierszy logów opis przekształcenia
znajduje się w `SOURCES.json`. Nowy manifest obejmuje eksport; historycznych
manifestów, danych i odpowiedzi nie przepisywano.

Konwersja końców linii przez Git jest wyłączona w tym katalogu, aby kopie
zachowały oryginalne bajty i sumy kontrolne po sklonowaniu repozytorium.

Pakiet pozwala prześledzić wykonanie eksperymentu i ponownie obliczyć jego
oceny. Ponowne wykonanie treningu wymaga także odtworzenia pełnego zbioru,
pobrania przypiętych wag bazowych i przygotowania środowiska VLM.
SHA-256 służy sprawdzaniu integralności. Sam hash nie jest podpisem autora
ani niezależnym potwierdzeniem czasu powstania wyników.

## Źródła i warunki wykorzystania

Dane źródłowe: Binance Vision, rynek spot, BTCUSDT i ETHUSDT, interwał 4h,
styczeń 2020 do października 2026. Opracowanie własne: generator, wykresy,
automatyczne etykiety, dostrajanie i ewaluacja. Referencje są wynikami
algorytmu opisanego w pracy; nie są niezależnymi ocenami analityków.

[NOTICE.md](NOTICE.md) rozdziela kod i materiały pochodne danych.
Pełne OHLC, obrazy zbioru, wagi bazowe i checkpointy pozostają poza tym pakietem.

Dokumentacja metody i wyników:

- [Protokół oceny](../evaluation/PROTOKOL_3_6.md).
- [Raport dostrajania](../vlm/RAPORT_KONCOWY_DOSTRAJANIA_4_1_4_4.md).
- [Raport końcowego testu](../vlm/RAPORT_4_6B_KONCOWA_EWALUACJA_TESTOWA.md).
