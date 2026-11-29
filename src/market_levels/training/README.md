# Trening

Moduł dostraja Qwen3-VL metodą QLoRA i zapisuje stan potrzebny do wznowienia.
Część wizualna pozostaje zamrożona; adaptery obejmują projekcje `q_proj`
i `v_proj` części językowej.

| Plik | Odpowiedzialność |
| --- | --- |
| `config.py` | Walidacja ustawień i wyznaczanie efektywnej konfiguracji |
| `domain/masking.py` | Maskowanie prefiksu obrazu i instrukcji w funkcji straty |
| `domain/schedule.py` | Kolejność przykładów, akumulacja i harmonogram LR |
| `domain/provenance.py` | Postęp dodatkowego eksperymentu względem adaptera rodzica |
| `io/data.py` | Odczyt train i przygotowanie przykładów |
| `io/checkpoints.py` | Zapis i odczyt adaptera, AdamW, schedulera, samplera i RNG |
| `io/initialization.py` | Inicjalizacja nowego eksperymentu z wag adaptera |
| `io/resources.py`, `io/events.py` | Pomiary zasobów i logi |
| `workflows/pipeline.py` | Plan, preflight i pętla treningowa |
| `workflows/one_step.py`, `workflows/stability.py` | Próby jednego i ośmiu kroków |

CLI: `python -m market_levels.cli.train_vlm`. Tryby treningowe to
`smoke-test`, `full` i `extra-epoch`; `dry-run` oraz `preflight` służą
kontroli przed uruchomieniem. STOP kończy proces na granicy kroku optymalizatora.
Inicjalizacja z adaptera i wznowienie pełnego checkpointu są rozłączne.

Walidacja adaptera odbywa się w osobnym procesie przez moduł `inference`.
Trening nie przyjmuje podziału testowego.

[Trening i wznowienie](../../../docs/vlm/INSTRUKCJA_POWERSHELL_4_3_CZ1.md),
[dodatkowa epoka](../../../docs/vlm/INSTRUKCJA_POWERSHELL_4_4.md),
[wyniki dostrajania](../../../docs/vlm/RAPORT_KONCOWY_DOSTRAJANIA_4_1_4_4.md).
