# shared

Integralność plików, publikacja, manifesty, JSON i kontrola ścieżek.

[Architektura i reguły zależności](../../../docs/ARCHITECTURE.md).

| Moduł | Definicje i punkty wejścia |
| --- | --- |
| [integrity.py](integrity.py) | `sha256_file`, `SourceLedger` |
| [json_io.py](json_io.py) | `write_json`, `read_json` |
| [configuration.py](configuration.py) | `read_configuration`, `configuration_sources`, `track_configuration`, `configuration_snapshot` |
| [manifests.py](manifests.py) | `seal`, `verify_files` |
| [paths.py](paths.py) | `require_short_path`, `child` |
| [publication.py](publication.py) | `publish_directory`, `publication_workspace` |

Testy: `tests/unit/` i `tests/integration/`; wspólne dane pomocnicze: `tests/support/`.
