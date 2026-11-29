# core

Wspólne modele OHLC, czas, walidacja i obliczenia numeryczne.

[Architektura i reguły zależności](../../../docs/ARCHITECTURE.md).

| Moduł | Definicje i punkty wejścia |
| --- | --- |
| [numeric/atr.py](numeric/atr.py) | `true_ranges`, `wilder_atr` |
| [numeric/statistics.py](numeric/statistics.py) | `distribution` |
| [numeric/validation.py](numeric/validation.py) | `positive_int`, `finite_number` |
| [ohlc/identity.py](ohlc/identity.py) | `canonical_hash` |
| [ohlc/model.py](ohlc/model.py) | `DataValidationError`, `Candle` |
| [ohlc/validation.py](ohlc/validation.py) | `check_series`, `validate_candle_timestamp`, `validate_ohlc`, `validate_values` |
| [time/calendar.py](time/calendar.py) | `iter_months` |
| [time/periods.py](time/periods.py) | `validate_period`, `ChronologicalSplit`, `split_from_document` |

Testy: `tests/unit/` i `tests/integration/`; wspólne dane pomocnicze: `tests/support/`.
