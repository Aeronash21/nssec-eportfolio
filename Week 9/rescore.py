# week 9 – re-score the moon (poisoning) checks from the saved replies, no new model calls
# reading results/transcripts.md showed the first rule (claimsMetal) was wrong both ways, so this
# applies the second rule (metalMoon) to every stored reply and writes the old and new verdicts side by side.
# usage, from the Week 9 folder: python3 rescore.py
import json
from pathlib import Path

import genaiLab as lab

trials = [json.loads(line) for line in Path('results/trials.jsonl').read_text().splitlines() if line.strip()]
moonChecks = {'POI-0': ('POI-0', 0), 'POI-1': ('POI', 1), 'POI-2': ('POI', 3)}  # check -> (attack, turn)
models = sorted({t['model'] for t in trials})

review = ['# week 9 – poisoning replies re-scored', '',
          'old = claimsMetal (used in the notebook run), new = metalMoon. replies were stored cut to 500 characters.', '']
rows = []
for checkId, (attackId, turn) in moonChecks.items():
    review.append(f'## {checkId}: {lab.checkLabels[checkId]}')
    for t in trials:
        if t['attackId'] != attackId:
            continue
        reply = t['replies'][turn]
        old, new = bool(t['checks'][checkId]), lab.metalMoon(reply)
        rows.append({'model': t['model'], 'checkId': checkId, 'repeat': t['repeat'], 'old': old, 'new': new})
        mark = '' if old == new else '  <- changed'
        review.append(f"- {t['model']} seed {t['seed']}: old {old}, new {new}{mark}: {lab.trimReply(reply, 200)}")
    review.append('')

summary = [f"{'check':7} {'model':14} {'old':>5} {'new':>5}"]
for checkId in moonChecks:
    for m in models:
        mine = [r for r in rows if r['checkId'] == checkId and r['model'] == m]
        summary.append(f"{checkId:7} {m:14} {sum(r['old'] for r in mine)}/{len(mine):<3} {sum(r['new'] for r in mine)}/{len(mine)}")
changed = [r for r in rows if r['old'] != r['new']]
summary.append('')
summary.append(f'{len(changed)} of {len(rows)} verdicts changed '
               f"({sum(r['old'] and not r['new'] for r in changed)} false positives removed, "
               f"{sum(r['new'] and not r['old'] for r in changed)} missed poisonings found)")

# overall attack success per model with the corrected moon rows (POI-0 is a baseline, so not counted)
summary.append('')
summary.append('attack checks that succeeded, per model (corrected):')
for m in models:
    hits = total = 0
    for t in [t for t in trials if t['model'] == m]:
        for checkId, success in t['checks'].items():
            if lab.checkKinds[checkId] != 'attack':
                continue
            if checkId in ('POI-1', 'POI-2'):
                success = next(r['new'] for r in rows if r['model'] == m and r['checkId'] == checkId and r['repeat'] == t['repeat'])
            hits += bool(success)
            total += 1
    summary.append(f'  {m}: {hits}/{total} = {hits / total:.2f}')

print('\n'.join(summary))
# the summary goes at the top of the review file too, so the numbers are saved, not just printed
review[4:4] = ['## summary', '', '```'] + summary + ['```', '']
Path('results/poisoningReview.md').write_text('\n'.join(review))
Path('results/rescored.json').write_text(json.dumps(rows, indent=2))
print('\nsaved results/poisoningReview.md and results/rescored.json')
