# week 4 – signature scanner: regex patterns over source files, plus a weighted heuristic version
# it only reads files as text; nothing it scans is ever run
import json
import re
from pathlib import Path

# lab sheet signatures
SIGNATURES = [r"eval\(", r"base64\.b64decode", r"socket\.connect", r"exec\(", r"import os"]

# my improved patterns: look for combinations and hiding tricks instead of ordinary calls
improvedSignatures = {
    r'\b(exec|eval)\s*\(\s*(base64|codecs|zlib|marshal|bytes\.fromhex)': 'runs decoded data',
    r'__import__\s*\(\s*[\'"]': 'imports a module by name at run time',
    r'getattr\s*\(\s*(__builtins__|builtins)': 'looks up a builtin by name',
    r'[\'"](ex|ev)[\'"]\s*\+\s*[\'"](ec|al)[\'"]': 'builds "exec" or "eval" from pieces',
    r'\b(exec|eval)\s*\([^)\n]*\b(decode|decompress|loads)\s*\(': 'runs something it just decoded',
    r'socket\.connect.*\n(.*\n){0,5}.*(subprocess|os\.dup2|pty\.spawn)': 'connects out then hands over a shell',
}

# heuristic weights: each clue adds suspicion, only a high total is reported
heuristicWeights = {
    r'\b(exec|eval)\s*\(': 2,
    r'base64\.b64decode|codecs\.decode|bytes\.fromhex|zlib\.decompress': 2,
    r'__import__\s*\(|getattr\s*\(\s*(__builtins__|builtins)': 3,
    r'[\'"](ex|ev)[\'"]\s*\+\s*[\'"](ec|al)[\'"]': 3,
    r'socket\.connect': 1,
    r'subprocess|os\.system|pty\.spawn|os\.dup2': 2,
    r'[A-Za-z0-9+/=]{80,}': 2,  # a long encoded blob
    r'\^\s*key|\bxor\b': 1,
}
heuristicThreshold = 5


def readCode(path):
    # .py as text; .ipynb as the code cells only
    path = Path(path)
    text = path.read_text(encoding='utf-8', errors='replace')
    if path.suffix == '.ipynb':
        try:
            cells = json.loads(text).get('cells', [])
            text = '\n'.join(''.join(c.get('source', '')) for c in cells if c.get('cell_type') == 'code')
        except ValueError:
            pass
    return text


def scanText(text, patterns):
    hits = []
    lines = text.splitlines()
    for pattern in patterns:
        for match in re.finditer(pattern, text):
            lineNo = text.count('\n', 0, match.start()) + 1
            hits.append({'signature': pattern, 'line': lineNo, 'code': lines[lineNo - 1].strip()[:90]})
    return hits


def scanFile(path, patterns=SIGNATURES):
    return scanText(readCode(path), patterns)


def heuristicScore(text):
    score, reasons = 0, []
    for pattern, weight in heuristicWeights.items():
        if re.search(pattern, text):
            score += weight
            reasons.append(f'{pattern} (+{weight})')
    return score, reasons


def scanFolder(folder, patterns=SIGNATURES, extensions=('.py', '.ipynb'), skip=('.git', 'venv', '.venv', 'site-packages', '__pycache__', '.ipynb_checkpoints')):
    rows = []
    for path in sorted(Path(folder).rglob('*')):
        if not path.is_file() or path.suffix not in extensions or any(part in skip for part in path.parts):
            continue
        text = readCode(path)
        hits = scanText(text, patterns)
        score, _ = heuristicScore(text)
        rows.append({'file': str(path.relative_to(folder)), 'hits': len(hits),
                     'signatures': sorted({h['signature'] for h in hits}), 'heuristicScore': score})
    return rows


def confusion(predicted, actual):
    # predicted/actual: {file: True if malicious}
    tp = sum(predicted[f] and actual[f] for f in actual)
    fp = sum(predicted[f] and not actual[f] for f in actual)
    fn = sum(not predicted[f] and actual[f] for f in actual)
    tn = sum(not predicted[f] and not actual[f] for f in actual)
    return {'TP': tp, 'FP': fp, 'FN': fn, 'TN': tn,
            'precision': round(tp / (tp + fp), 2) if tp + fp else None,
            'recall': round(tp / (tp + fn), 2) if tp + fn else None,
            'false positive rate': round(fp / (fp + tn), 2) if fp + tn else None}


if __name__ == '__main__':
    import sys
    for row in scanFolder(sys.argv[1] if len(sys.argv) > 1 else '.'):
        if row['hits']:
            print(f"{row['file']}: {row['hits']} hits {row['signatures']} (heuristic score {row['heuristicScore']})")
