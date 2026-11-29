# Inferencja

Wejściem modelu jest obraz wykresu i instrukcja. Wartości etykiet oraz OHLC
nie trafiają do rozmowy. Odpowiedzi są zapisywane w surowej postaci;
ewaluator nie naprawia formatu JSON.

| Pliki | Odpowiedzialność |
| --- | --- |
| `domain/inputs.py` | Wejście obraz–instrukcja i budowa wiadomości |
| `io/pilot.py`, `io/stability.py` | Odczyt przykładów pilotażu i walidacji |
| `workflows/pilot.py` | Inferencja na ośmiu obrazach walidacyjnych |
| `workflows/validation.py`, `workflows/adapter_validation.py` | Pełna walidacja modelu bazowego i adaptera |
| `workflows/scoring.py`, `workflows/price_diagnostics.py` | Pomocnicza ocena pilotażu i zapisanych predykcji |
| `final_config.py` | Walidacja planu końcowego testu |
| `io/final_inputs.py` | Odczyt manifestu i obrazów testowych |
| `io/final_model.py` | Ładowanie NF4 i wybranego adaptera |
| `io/final_state.py` | Zapis odpowiedzi, łańcuch hashy i blokada sesji |
| `workflows/final_test.py` | Przygotowanie, inferencja, wznowienie i kontrola kompletności |
| `workflows/final_scoring.py` | Ocena po sprawdzeniu obu kompletnych wariantów |

Końcowy test ma osobne CLI: `python -m market_levels.cli.final_test`.
Sesja obejmuje model bazowy NF4 oraz NF4 z wybranym adapterem. Wznowienie
pomija już zapisane odpowiedzi po sprawdzeniu ich integralności.
Ocena jest dostępna po zakończeniu obu wariantów.

[Pilotaż](../../../docs/vlm/INSTRUKCJA_POWERSHELL_4_1.md),
[walidacja adaptera](../../../docs/vlm/INSTRUKCJA_POWERSHELL_4_4.md),
[końcowy test](../../../docs/vlm/INSTRUKCJA_POWERSHELL_4_6.md),
[wyniki testu](../../../docs/vlm/RAPORT_4_6B_KONCOWA_EWALUACJA_TESTOWA.md).
