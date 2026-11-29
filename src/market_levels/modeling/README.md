# Modele i środowisko VLM

Wspólna obsługa lokalnych modeli używana przez pilotaż, trening i inferencję.
Biblioteki ML są importowane przy uruchamianiu operacji na modelu.

| Plik | Odpowiedzialność |
| --- | --- |
| `config.py` | Walidacja modeli, rewizji i ustawień pilotażu |
| `stability_config.py` | Warunki próby stabilności |
| `io/checkpoints.py` | Pobieranie i kontrola rewizji, rozmiaru oraz SHA-256 wag |
| `io/runtime.py` | Ładowanie modelu i procesora, ustawienia obrazu i pomiary GPU/RAM |
| `io/adapter_check.py` | Przygotowanie NF4 oraz kontrola struktury i tensorów LoRA |

CLI pilotażu: `python -m market_levels.cli.vlm_feasibility`.
Model wybrany do eksperymentu i jego rewizję utrwala
[FINAL_MODEL_SELECTION.json](../../../docs/vlm/FINAL_MODEL_SELECTION.json).

[Środowisko i pilotaż](../../../docs/vlm/INSTRUKCJA_POWERSHELL_4_1.md),
[wyniki wyboru i dostrajania](../../../docs/vlm/RAPORT_KONCOWY_DOSTRAJANIA_4_1_4_4.md).
