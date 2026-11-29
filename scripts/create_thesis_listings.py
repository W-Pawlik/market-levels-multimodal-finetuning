"""Extract verified thesis excerpts and render identical Python, PNG and SVG."""
from __future__ import annotations

import ast
import hashlib
import io
import keyword
from pathlib import Path
import textwrap
import tokenize

import matplotlib

matplotlib.use('Agg')
from matplotlib import font_manager
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.font_manager import FontProperties
from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / 'docs/thesis/listings'
GEN = 'src/market_levels/data_processing/synthetic/domain/generation/'
PIPE = 'src/market_levels/training/workflows/pipeline.py'
WIDTH_CM, DPI, FONT_SIZE = 16, 400, 9

# Only whitespace, implicit continuation parentheses and line breaks are edited.
# AST equality below checks every excerpt before any artifact is written.
REPLACEMENTS = {
    '# Otwarcie bierze dokładną poprzednią cenę, Close dokładny exp zaplanowanego końca.':
        '# Otwarcie bierze dokładną poprzednią cenę,\n# Close dokładny exp zaplanowanego końca.',
    "        raise ValueError('Pełna rozmowa nie zachowuje prefiksu instrukcji i obrazu')":
        "        raise ValueError(\n            'Pełna rozmowa nie zachowuje prefiksu instrukcji i obrazu'\n        )",
    'multiplier = volatility_multiplier(states[index], params.volatility_stationary_std) if active["volatility"] else 1.0':
        'multiplier = (\n    volatility_multiplier(states[index], params.volatility_stationary_std)\n    if active["volatility"] else 1.0\n)',
    'innovation = (mixture_value(epsilon, rng["tail_selector"].random(), params.tail_probability, params.tail_scale)\n              if active["tails"] else epsilon)':
        'innovation = (\n    mixture_value(epsilon, rng["tail_selector"].random(),\n                  params.tail_probability, params.tail_scale)\n    if active["tails"] else epsilon\n)',
    'drift = regime["mu"] - regime["mean_reversion"] * (opening_log - regime["center_log_price"])':
        'drift = regime["mu"] - regime["mean_reversion"] * (\n    opening_log - regime["center_log_price"]\n)',
    'log_path = brownian_bridge(rng["intracandle"], opening_log, log_price, sigma, gamma)':
        'log_path = brownian_bridge(\n    rng["intracandle"], opening_log, log_price, sigma, gamma\n)',
    'candles.append(Candle(SIMULATION_START + index * CANDLE_DELTA, *values, source))':
        'candles.append(Candle(\n    SIMULATION_START + index * CANDLE_DELTA, *values, source\n))',
    'path = [opening + (k / 12) * (closing - opening)\n        + gamma * sigma * (motion[k] - (k / 12) * motion[-1]) for k in range(13)]':
        'path = [\n    opening + (k / 12) * (closing - opening)\n    + gamma * sigma * (motion[k] - (k / 12) * motion[-1])\n    for k in range(13)\n]',
    '    o, h, l, c = (float(getattr(candle, k)) for k in ("open", "high", "low", "close"))':
        '    o, h, l, c = (\n        float(getattr(candle, k))\n        for k in ("open", "high", "low", "close")\n    )',
    '           if re.fullmatch(r\'model\\.language_model\\.layers\\.\\d+\\.self_attn\\.(q_proj|v_proj)\', name)]':
        '           if re.fullmatch(\n            r\'model\\.language_model\\.layers\\.\\d+\\.self_attn\\.(q_proj|v_proj)\',\n            name)]',
    "model = get_peft_model(model, LoraConfig(r=8, lora_alpha=16, lora_dropout=0.0,\n    target_modules=targets, bias='none', task_type='CAUSAL_LM'))":
        "model = get_peft_model(model, LoraConfig(\n    r=8, lora_alpha=16, lora_dropout=0.0,\n    target_modules=targets, bias='none', task_type='CAUSAL_LM'\n))",
    "if (any(p.requires_grad for p in visual.parameters()) or any('lora_' not in name for name, p in model.named_parameters() if p.requires_grad)\n        or sum(p.numel() for p in trainable) != 1605632)":
        "if (any(p.requires_grad for p in visual.parameters())\n        or any('lora_' not in name\n               for name, p in model.named_parameters() if p.requires_grad)\n        or sum(p.numel() for p in trainable) != 1605632)",
    "    if input_ids.shape[-1] <= prefix or not input_ids[:, :prefix].equal(prompt_ids):":
        "    if (input_ids.shape[-1] <= prefix\n            or not input_ids[:, :prefix].equal(prompt_ids)):",
    "    return state['order'][state['position']:state['position'] + settings['gradient_accumulation']]":
        "    return state['order'][\n        state['position']:state['position'] + settings['gradient_accumulation']\n    ]",
    "    batch, info = make_batch(self.rows[identity], Path(self.config['runtime']['dataset']),\n                            self.processor, self.config['runtime'], self.config['pipeline']['max_sequence_tokens'])":
        "    batch, info = make_batch(\n        self.rows[identity], Path(self.config['runtime']['dataset']),\n        self.processor, self.config['runtime'],\n        self.config['pipeline']['max_sequence_tokens']\n    )",
    "norm = float(torch.nn.utils.clip_grad_norm_([p for p in self.model.parameters() if p.requires_grad],\n                                           1.0, error_if_nonfinite=True))":
        "norm = float(torch.nn.utils.clip_grad_norm_(\n    [p for p in self.model.parameters() if p.requires_grad],\n    1.0, error_if_nonfinite=True\n))",
}

SPECS = [
    ('4_1', '4.3.1',
     'Fragment implementacji generatora syntetycznych danych OHLC.',
     [(GEN + 'v2.py', 60, 77), (GEN + 'processes.py', 78, 83)],
     'Pierwszy fragment obejmuje zmienność, losową innowację, zmianę log-ceny, '
     'wywołanie mostu oraz budowę OHLC z ekstremów ścieżki. Drugi pokazuje '
     'konstrukcję mostu Browna z dokładnymi końcami. To dwa osobne fragmenty, '
     'a nie ciągła funkcja. Większa liczba wierszy po zawinięciu pozwala pokazać '
     'zarówno generator, jak i sam wzór mostu.'),
    ('4_2', '4.3.2',
     'Fragment funkcji generującej wykres świecowy na podstawie danych OHLC.',
     [('src/market_levels/charts/io/rendering.py', 31, 39)],
     'Ciągły fragment build_figure(): odczyt OHLC, wybór koloru, Rectangle '
     'dla korpusu i LineCollection dla knotów. Nie zawiera independent_reactions().'),
    ('4_3', '4.5',
     'Fragment konfiguracji adapterów LoRA w części językowej modelu Qwen3-VL-2B-Instruct.',
     [(PIPE, 233, 248)],
     'Produkcyjna ścieżka treningowa: przygotowanie NF4, selekcja i kontrola '
     '56 projekcji językowych, r=8, alpha=16, dropout=0.0 oraz dodanie adapterów. '
     'visual.eval() ustawia tryb ewaluacyjny; osobny warunek requires_grad '
     'potwierdza zamrożenie enkodera. Zamrożenie parametrów bazowych następuje '
     'w prepare_model_for_kbit_training(), wywoływanym przez prepare_nf4() '
     '(src/market_levels/modeling/io/adapter_check.py:5–10).'),
    ('4_4', '4.6.1',
     'Implementacja maskowania tokenów wejściowych podczas treningu modelu.',
     [('src/market_levels/training/domain/masking.py', 5, 11)],
     'Cała assistant_labels(): długość i weryfikacja prefiksu, klonowanie '
     'identyfikatorów, maska -100 i return labels. Funkcja maskuje prefiks; '
     'nie dodaje sama osobnej maski paddingu.'),
    ('4_5', '4.6.2',
     'Fragment pętli treningowej realizującej akumulację gradientów i aktualizację parametrów.',
     [('src/market_levels/training/domain/schedule.py', 27, 28),
      (PIPE, 148, 168)],
     'Osobne fragmenty next_group() i ciała TorchBackend._step(). Wycięcie '
     'listy zwraca również niepełną grupę, a loss / len(group) dzieli przez jej '
     'rzeczywisty rozmiar. Dla 698 przykładów i akumulacji 4 ostatnia grupa '
     'ma 2 przykłady. Pokazano backward, normę ograniczoną do 1.0, optimizer.step(), '
     'scheduler.step() i zerowanie gradientów. train_loop() łączy te operacje '
     'w pipeline.py:98–102; fragment _step() kończy się przed obsługą pamięci '
     'i zwracaniem statystyk.'),
]


def extract(path, first, last):
    lines = (ROOT / path).read_text(encoding='utf-8').splitlines()
    original = textwrap.dedent('\n'.join(lines[first - 1:last])) + '\n'
    formatted = original
    for before, after in REPLACEMENTS.items():
        formatted = formatted.replace(before, after)
    if ast.dump(ast.parse(original)) != ast.dump(ast.parse(formatted)):
        raise ValueError(f'Changed AST: {path}:{first}-{last}')
    if max(map(len, formatted.splitlines())) > 80:
        raise ValueError(f'Line exceeds 80 columns: {path}:{first}-{last}')
    return formatted


def token_colors(code):
    """Use Python's tokenizer; keep positions and whitespace verbatim."""
    lines = code.splitlines()
    colors = [['#24292f'] * len(line) for line in lines]
    tokens = list(tokenize.generate_tokens(io.StringIO(code).readline))
    for index, item in enumerate(tokens):
        color = None
        if item.type == tokenize.COMMENT:
            color = '#607060'
        elif item.type == tokenize.STRING:
            color = '#238230'
        elif item.type == tokenize.NUMBER:
            color = '#b35a00'
        elif item.type == tokenize.NAME and keyword.iskeyword(item.string):
            color = '#9224b5'
        elif item.type == tokenize.NAME:
            following = tokens[index + 1].string if index + 1 < len(tokens) else ''
            if item.string[0].isupper():
                color = '#946000'
            elif following == '(':
                color = '#007c83'
            else:
                color = '#1756b5'
        elif item.type == tokenize.OP and item.string not in '()[]{}.,:':
            color = '#bc303b'
        if color:
            for row in range(item.start[0], min(item.end[0], len(lines)) + 1):
                start = item.start[1] if row == item.start[0] else 0
                end = item.end[1] if row == item.end[0] else len(lines[row - 1])
                colors[row - 1][start:end] = [color] * (end - start)
    return colors


def render(code, stem):
    # 80 columns at 9 pt fit in 16 cm, without resizing a finished bitmap.
    font = FontProperties(family='DejaVu Sans Mono', size=FONT_SIZE)
    font_manager.findfont(font, fallback_to_default=False)
    width_pt = WIDTH_CM / 2.54 * 72
    margin, spacing = 9, 12.4
    lines = code.splitlines()
    height_pt = 2 * margin + len(lines) * spacing
    fig = Figure(figsize=(width_pt / 72, height_pt / 72), dpi=DPI,
                 facecolor='white')
    canvas = FigureCanvasAgg(fig)
    renderer = canvas.get_renderer()
    char_width = renderer.get_text_width_height_descent('M', font, False)[0] * 72 / DPI
    artists = []
    for row, (line, palette) in enumerate(zip(lines, token_colors(code))):
        start = 0
        while start < len(line):
            end = start + 1
            while end < len(line) and palette[end] == palette[start]:
                end += 1
            artists.append(fig.text(
                (margin + start * char_width) / width_pt,
                1 - (margin + row * spacing) / height_pt,
                line[start:end], fontproperties=font, color=palette[start],
                va='top', ha='left', parse_math=False,
            ))
            start = end
    canvas.draw()
    for artist in artists:
        box = artist.get_window_extent(renderer)
        if box.x0 < 0 or box.y0 < 0 or box.x1 > fig.bbox.width or box.y1 > fig.bbox.height:
            raise ValueError(f'Clipped text: {stem}: {artist.get_text()}')
    fig.savefig(stem.with_suffix('.png'), dpi=DPI, facecolor='white')
    # Glyph paths keep the exact font without requiring it on the Word computer.
    with matplotlib.rc_context({'svg.fonttype': 'path'}):
        fig.savefig(stem.with_suffix('.svg'), facecolor='white',
                    metadata={'Date': None})
    fig.clear()
    with Image.open(stem.with_suffix('.png')) as im:
        if min(im.info['dpi']) < 300:
            raise ValueError('PNG resolution below 300 DPI')
        return im.size


def main():
    ready = []
    for number, section, caption, parts, reason in SPECS:
        fragments = [extract(*part) for part in parts]
        if len(parts) > 1:
            code = '\n\n'.join(
                f'# Fragment {chr(65 + i)}: {Path(path).name}, '
                f'wiersze {first}-{last}\n' + fragment.rstrip()
                for i, ((path, first, last), fragment) in enumerate(zip(parts, fragments))
            ) + '\n'
        else:
            code = fragments[0]
        ast.parse(code)
        ready.append((number, section, caption, parts, reason, code))
    OUTPUT.mkdir(parents=True, exist_ok=True)
    readme = [
        '# Listingi kodu do rozdziału 4\n',
        'Fragmenty pobrano z bieżących plików roboczych, bez uruchamiania '
        'generatora, modelu ani treningu. Pliki aplikacji i konfiguracja pozostają '
        'bez zmian. Każdy plik `.py` zawiera dokładnie tekst renderowany na grafice.\n',
        'Usunięto wspólne zewnętrzne wcięcie fragmentów i zawinięto '
        'długie instrukcje (maksymalnie 80 znaków), czasem dodając nawiasy '
        'kontynuacji. Względne wcięcia bloków i nazwy zachowano. Skrypt '
        'porównuje AST każdego fragmentu z oryginałem; różnica przerywa generowanie. '
        'Komentarze „Fragment A/B” oznaczają oddzielne wycinki różnych funkcji; '
        'kod pomiędzy nimi nie jest przedstawiany jako ciągła implementacja. '
        'Fragmenty są ilustracjami wymagającymi kontekstu i importów z plików '
        'źródłowych, nie samodzielnymi programami.\n',
        'Grafiki: białe tło, wyraźne kolorowanie składni '
        '(fioletowe słowa kluczowe, niebieskie nazwy, turkusowe wywołania, '
        'zielone napisy, pomarańczowe liczby i czerwone operatory), '
        'DejaVu Sans Mono 9 pt, szerokość '
        '16 cm, PNG 400 DPI, SVG wektorowy z glifami jako ścieżkami. Bez podpisów '
        'i numeracji wierszy na obrazach. W Wordzie ustaw szerokość 16 cm '
        'i zachowaj proporcje; preferowany SVG.\n',
        'V2-full-refined jest generatorem v2 w wariancie `full` z profilem '
        'refinement, a nie osobną funkcją. Powiązanie zatwierdzonych profili '
        'BTC/ETH znajduje się w `configs/datasets/build.json:38–39`; '
        'aktywacja trzech mechanizmów wariantu `full` w '
        '`src/market_levels/data_processing/synthetic/domain/parameters.py:16–23`. '
        'Listing 4.1 korzysta również z lokalnej wersji v2.py zastanej przed zadaniem.\n',
    ]
    for number, section, caption, parts, reason, code in ready:
        stem = OUTPUT / f'listing_{number}'
        stem.with_suffix('.py').write_text(code, encoding='utf-8', newline='\n')
        size = render(code, stem)
        label = number.replace('_', '.')
        readme.extend([
            f'## Listing {label}\n',
            f'**Listing {label}. {caption}**\n',
            f'Podrozdział: {section}.\n',
            'Źródła (numery wierszy od 1, przed formatowaniem):\n',
            *[f'- [{path}](../../../{path}#L{first}), wiersze **{first}–{last}**. '
              f'SHA-256 pliku: `{hashlib.sha256((ROOT / path).read_bytes()).hexdigest()}`.'
              for path, first, last in parts],
            '\n' + reason + '\n',
            f'Pliki: [PNG]({stem.name}.png), [SVG]({stem.name}.svg), '
            f'[Python]({stem.name}.py). PNG: {size[0]} × {size[1]} px. '
            f'Liczba wyświetlanych wierszy: {len(code.splitlines())}.\n',
        ])
        print(f'{stem.name}: {size[0]} x {size[1]} px; AST and bounds OK')
    readme.extend([
        '## Ponowne generowanie\n',
        'Z głównego katalogu repozytorium, w istniejącym środowisku z dodatkiem '
        '`[charts]` (Matplotlib i Pillow; bez nowych zależności):\n',
        '```powershell\n.\\.venv\\Scripts\\python.exe -X utf8 '
        'scripts/create_thesis_listings.py\n```\n',
        'Polecenie odtwarza i nadpisuje wyłącznie pięć zestawów listingów i ten '
        'README. Zakresy źródłowe zapisano jawnie w `SPECS` skryptu. Po zmianie '
        'źródeł należy ponownie sprawdzić zakresy i opis; numery odnoszą się '
        'do wersji roboczej w chwili generowania.\n',
    ])
    (OUTPUT / 'README.md').write_text('\n'.join(readme), encoding='utf-8')


if __name__ == '__main__':
    main()
