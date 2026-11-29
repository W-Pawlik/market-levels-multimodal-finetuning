# evaluation

Ocena zapisanych odpowiedzi, metryki i porównania według sr-eval-v1.

[Architektura i reguły zależności](../../../docs/ARCHITECTURE.md).

| Moduł | Definicje i punkty wejścia |
| --- | --- |
| [domain/comparison.py](domain/comparison.py) | Różnice między sparowanymi ocenami |
| [domain/matching.py](domain/matching.py) | `match_levels` |
| [domain/metrics.py](domain/metrics.py) | `aggregate` |
| [domain/models.py](domain/models.py) | `Levels`, `Response`, `Reference`, `Match` |
| [domain/responses.py](domain/responses.py) | `parse_response` |
| [domain/scoring.py](domain/scoring.py) | `final_atr`, `score_example` |
| [io/inputs.py](io/inputs.py) | `InputError`, `read_references`, `read_predictions`, `read_run_manifest` |
| [io/reports.py](io/reports.py) | Kontrola katalogu wyjściowego i zapis raportów |
| [protocol.py](protocol.py) | `ratio`, `dumps`, `reject_constant`, `unique_object`, `loads` |
| [reporting/markdown.py](reporting/markdown.py) | Raport Markdown |
| [reporting/figures.py](reporting/figures.py) | `comparison_figure`, `save_figure` |
| [workflows/visualization.py](workflows/visualization.py) | `load_visualization_examples` |
| [workflows/compare.py](workflows/compare.py) | `compare` |
| [workflows/evaluate.py](workflows/evaluate.py) | `evaluate` |
| [workflows/verification.py](workflows/verification.py) | `read_evaluation`, `read_comparison` |

Testy: `tests/unit/` i `tests/integration/`; wspólne dane pomocnicze: `tests/support/`.
