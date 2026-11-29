# data_processing/windows

Okna produkcyjne i diagnostyczne; odrębne reguły selekcji.

[Architektura i reguły zależności](../../../../docs/ARCHITECTURE.md).

| Moduł | Definicje i punkty wejścia |
| --- | --- |
| [domain/candidates.py](domain/candidates.py) | `training_windows`, `candidates`, `validate_selection`, `coverage` |
| [domain/models.py](domain/models.py) | `Window` |
| [domain/selection.py](domain/selection.py) | `select_real_windows`, `select_training` |
| [io/training_csv.py](io/training_csv.py) | `read_training_csv` |

Testy: `tests/unit/` i `tests/integration/`; wspólne dane pomocnicze: `tests/support/`.
