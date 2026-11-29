# Market Levels

Projekt pracy inżynierskiej dotyczący dostrajania modelu multimodalnego do
wyznaczania poziomów wsparcia i oporu na wykresach finansowych. Pakiet obejmuje
pozyskiwanie OHLC, generowanie danych syntetycznych, rysowanie wykresów,
etykietowanie poziomów, budowę zbioru, dostrajanie QLoRA i ocenę odpowiedzi.

## Dane i wyniki

Dane rzeczywiste pochodzą z Binance Vision: BTCUSDT i ETHUSDT, interwał 4h,
od stycznia 2020 do października 2026. Lokalny zbiór zawiera po 14 975 świec
na instrument. W obu szeregach brakuje świecy z 2020-02-19 12:00 UTC;
luki nie są interpolowane.

Zbiór `ds35-800-20261107-a` zawiera 800 wykresów po 120 świec, w rozdzielczości
1024 × 768 px. Podział chronologiczny i liczebności:

| Podział | Okres danych rzeczywistych | Rzeczywiste | Syntetyczne | Razem |
| --- | --- | ---: | ---: | ---: |
| Trening | 2020–2023 | 258 | 440 | 698 |
| Walidacja | 2024 | 36 | 0 | 36 |
| Test | 2025–2026-10 | 66 | 0 | 66 |

Syntetyki pochodzą z generatora V2 w wariancie `full` z dostrojoną zmiennością.
Kalibracja korzysta wyłącznie z okresu treningowego. Etykiety S/R wyznacza
algorytm ekstremów i grupowania cen według ATR.

Dostrojono `Qwen/Qwen3-VL-2B-Instruct` metodą QLoRA. Wybrany na walidacji
adapter uzyskał micro-F1 **0,4682274247** przy tolerancji 0,5 ATR.
Końcowy test zakończono dla obu wariantów modelu:

| Wariant NF4 | Micro-F1 przy 0,5 ATR | Poprawny JSON |
| --- | ---: | ---: |
| Bazowy | 0 | 0/66 |
| Dostrojony | 0,4082397004 | 66/66 |

Oficjalny ewaluator wymaga surowego JSON. Model bazowy otaczał odpowiedzi
blokiem Markdown, dlatego wszystkie odpowiedzi odrzucono. Pomocnicza analiza
po usunięciu tego opakowania jest opisana oddzielnie w raporcie; nie zastępuje
wyniku oficjalnego. Test nie służył do wyboru adaptera.

- [Dostrajanie i wybór adaptera](docs/vlm/RAPORT_KONCOWY_DOSTRAJANIA_4_1_4_4.md).
- [Zapis wyboru modelu i sumy SHA-256](docs/vlm/FINAL_MODEL_SELECTION.json).
- [Końcowa ewaluacja testowa](docs/vlm/RAPORT_4_6B_KONCOWA_EWALUACJA_TESTOWA.md).
- [Protokół oceny sr-eval-v1](docs/evaluation/PROTOKOL_3_6.md).

[Opublikowane artefakty eksperymentu](docs/experiments/README.md) zawierają
konfiguracje, 525 kroków treningu, surowe odpowiedzi i referencje oraz
weryfikator odtwarzający metryki offline bez GPU i lokalnego zbioru danych.

## Instalacja i testy

Polecenia wykonuj z katalogu głównego projektu. Pakiet deklaruje Python 3.10+.
Pobieranie i walidacja OHLC korzystają z biblioteki standardowej.

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[charts]"
$env:PYTHONUTF8 = '1'
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v
```

Dodatek `[charts]` instaluje Matplotlib. Zależności VLM są przypięte
w `configs/vlm/requirements-windows-cu128.txt` oraz
`configs/vlm/environment-lock.txt`. Trening i inferencja korzystają z osobnego
środowiska; [instrukcja uruchomienia](docs/vlm/INSTRUKCJA_POWERSHELL_4_1.md)
opisuje użyte środowisko Windows/CUDA. Zwykłe testy działają offline
bez ładowania modeli. Dodatkowe testy PyTorch/PEFT są w `tests/checks/`.

## Pobieranie OHLC

Plan jednego miesiąca, bez pobierania i zapisu:

```powershell
.\.venv\Scripts\python.exe -m market_levels.cli.download --start 2020-01 --end 2020-01 --dry-run
```

Przetworzenie lokalnych archiwów:

```powershell
.\.venv\Scripts\python.exe -m market_levels.cli.download --start 2020-01 --end 2020-01 --offline
```

Po pominięciu `--offline` program pobiera brakujące archiwa. Weryfikuje
SHA-256 i pliki CHECKSUM, czyta ZIP bez wypakowywania oraz sprawdza OHLC,
znaczniki czasu i ciągłość. Ceny zachowuje jako `Decimal`, czas jako UTC.
Fallback dzienny dotyczy tylko ostatniego zakończonego miesiąca przy braku
archiwum miesięcznego; błędna suma kontrolna go nie uruchamia.

Ponowne uruchomienie zapisuje CSV i raporty pod tymi samymi nazwami. Do prób
używaj osobnego `--output`; tryb offline szuka archiwów w `<output>/raw/`.
Domyślny zakres z konfiguracji obejmuje całą historię projektu.

| Argument | Znaczenie |
| --- | --- |
| `--config` | Plik konfiguracji; domyślnie `configs/experiment.json` |
| `--start`, `--end` | Pierwszy i ostatni miesiąc w formacie `YYYY-MM` |
| `--symbols` | `BTCUSDT`, `ETHUSDT` lub oba symbole |
| `--output` | Katalog danych; domyślnie `data` |
| `--offline` / `--no-offline` | Korzystanie wyłącznie z lokalnych archiwów |
| `--strict-gaps` / `--no-strict-gaps` | Przerwanie po zapisie raportu wykrytych luk |
| `--daily-fallback` / `--no-daily-fallback` | Obsługa archiwów dziennych |
| `--dry-run` | Wyświetlenie planu bez zapisu |

## Pozostałe polecenia

Po instalacji dostępne są polecenia konsolowe. Można też uruchamiać moduły
przez `python -m market_levels.cli.<moduł>`.

| Etap | Moduł CLI | Dokumentacja |
| --- | --- | --- |
| Generowanie OHLC | `generate_synthetic` | [Generator v1](docs/SYNTHETIC_GENERATOR.md), [v2](docs/SYNTHETIC_GENERATOR_V2.md) |
| Kalibracja | `calibrate_synthetic` | [Kalibracja i porównania](docs/SYNTHETIC_CALIBRATION_COMPARISON.md) |
| Porównanie syntetyków | `compare_synthetic` | [Polecenia v2](docs/SYNTHETIC_V2_POWERSHELL.md) |
| Dostrajanie zmienności v2 | `refine_v2_volatility` | [Procedura](docs/INSTRUKCJA_REFINEMENT_POWERSHELL.md) |
| Porównanie profili | `refinement_comparison` | [Uruchamianie i wznowienie](docs/INSTRUKCJA_POWERSHELL.md) |
| Audyt i pilotaż wykresów | `audit_charts` | [Wykresy](docs/charts/INSTRUKCJA_POWERSHELL.md) |
| Etykietowanie pilotażu | `label_pilot` | [Etykietowanie](docs/labeling/INSTRUKCJA_POWERSHELL.md) |
| Budowa i weryfikacja zbioru | `build_dataset` | [Zbiory](docs/datasets/INSTRUKCJA_POWERSHELL.md) |
| Ocena zapisanych odpowiedzi | `evaluate` | [Ewaluacja](docs/evaluation/INSTRUKCJA_POWERSHELL.md) |
| Trening i walidacja adaptera | `train_vlm` | [Trening](docs/vlm/INSTRUKCJA_POWERSHELL_4_3_CZ1.md), [dodatkowa epoka](docs/vlm/INSTRUKCJA_POWERSHELL_4_4.md) |
| Końcowy test | `final_test` | [Sesja testowa](docs/vlm/INSTRUKCJA_POWERSHELL_4_6.md) |

Trening i końcowy test wymagają ustawień zatwierdzenia oraz odpowiednich flag
CLI. Zakończonej generacji testowej nie można ponowić w tej samej sesji.
Wznowienie sprawdza tożsamość konfiguracji, kodu i zapisanych artefaktów.
Obrazy z naniesionymi poziomami służą do diagnostyki; wejściem VLM są czyste
wykresy i instrukcja.

## Konfiguracja

`configs/experiment.json` wskazuje fragmenty ustawień danych, generatorów
i budowy zbioru przez `$file` / `$section`. `$file` jest względny wobec pliku
wejściowego, a ścieżki danych i wyjścia są względne wobec katalogu uruchomienia.
Argumenty CLI mają pierwszeństwo przed JSON. Obsługiwane są także pełne pliki
konfiguracji, w tym snapshoty zapisane z wynikami.

[Mapa konfiguracji](configs/README.md) opisuje podział sekcji.
Osobne ustawienia modelu, treningu i testu są w `configs/vlm/`.

## Struktura kodu

```text
src/market_levels/
    cli/                    argumenty i polecenia
    core/                   OHLC, czas, statystyki i ATR
    shared/                 konfiguracja, integralność, zapis i publikacja
    data_processing/
        real/               archiwa Binance, HTTP i parser
        synthetic/          generatory, profile i kalibracja
        windows/            selekcja okien cenowych
        io/                 odczyt i zapis CSV
    charts/                 renderer i audyt wykresów
    labeling/               etykietowanie S/R i nakładki
    datasets/               planowanie, budowa i weryfikacja zbioru
    modeling/               ładowanie modeli i pomiary zasobów
    training/               QLoRA, maskowanie i checkpointy
    inference/              generowanie i zapis odpowiedzi
    evaluation/             walidacja JSON, dopasowanie i metryki
    experiments/refinement/ porównania profili i wznowienie
```

[Architektura](docs/ARCHITECTURE.md) opisuje zależności i mapę modułów.
Testy jednostkowe są w `tests/unit/`, integracyjne w `tests/integration/`,
a wzorce w `tests/fixtures/`. `scripts/` zawiera skrypty PowerShell,
kontrole artefaktów i generowanie materiałów do pracy.

## Materiały do pracy

- [Rysunki do podrozdziału 5.4](docs/thesis/README.md): PNG i SVG odtwarzane z zapisanych wyników testu.
- [Listingi do rozdziału 4](docs/thesis/listings/README.md): fragmenty kodu w Pythonie, PNG i SVG.
- [Decyzje dotyczące danych i generatora](docs/DECYZJE_3_3.md).
- [Budowa zbioru 800 przykładów](docs/datasets/RAPORT_3_5_CZ2.md).

Raporty etapów zachowują stan z daty ich powstania. Ich zapisy o planowanych
pracach odnoszą się do tamtych etapów. Końcowe wyniki opisują raporty
dostrajania i testu wskazane powyżej.

## Dane i licencja

Dane, wagi, adaptery i checkpointy pozostają lokalne. Układ danych:
`data/raw/<symbol>/4h/<monthly|daily>/`, `data/processed/`, `data/reports/`.
CSV ma nagłówek `open_time_utc,open,high,low,close`.
Manifesty zawierają źródła i sumy kontrolne.

Kod jest udostępniony na [licencji MIT](LICENSE). Licencja kodu nie obejmuje
danych Binance ani materiałów pochodnych; [warunki i ograniczenia danych](docs/LICENCJA_DANYCH.md).

[Repozytorium GitHub](https://github.com/W-Pawlik/market-levels-multimodal-finetuning).
