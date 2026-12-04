# week 4 – file integrity checker: sha-256 baseline, change detection, hmac-signed baseline, restore, watch mode
# usage:
#   python3 integrity.py baseline monitored --out baseline.csv --key-file ~/.nssec_week4_hmac.key
#   python3 integrity.py check monitored --baseline baseline.csv --key-file ~/.nssec_week4_hmac.key [--restore backup] [--watch 10]
import argparse
import csv
import hashlib
import hmac
import os
import secrets
import shutil
import time
from datetime import datetime, timezone
from pathlib import Path

fields = ['file', 'sha256', 'size', 'modified', 'recorded']


def nowIso():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def hashFile(path, chunkSize=65536):
    # read in chunks so big files don't fill memory
    digest = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(chunkSize), b''):
            digest.update(chunk)
    return digest.hexdigest()


def listFiles(folder):
    folder = Path(folder)
    return sorted(p for p in folder.rglob('*') if p.is_file())


def snapshot(folder):
    # current state of every file: hash plus the metadata an attacker can fake
    folder = Path(folder)
    rows = {}
    for path in listFiles(folder):
        info = path.stat()
        rows[path.relative_to(folder).as_posix()] = {
            'file': path.relative_to(folder).as_posix(),
            'sha256': hashFile(path),
            'size': info.st_size,
            'modified': datetime.fromtimestamp(info.st_mtime, timezone.utc).isoformat(timespec='seconds'),
            'recorded': nowIso(),
        }
    return rows


def createBaseline(folder, baselinePath):
    rows = snapshot(folder)
    with open(baselinePath, 'w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows.values())
    return rows


def loadBaseline(baselinePath):
    with open(baselinePath, newline='') as f:
        return {row['file']: row for row in csv.DictReader(f)}


def checkIntegrity(folder, baseline):
    # compare now against the baseline: modified, deleted, new (and what the metadata alone would have said)
    current = snapshot(folder)
    changes = []
    for name in sorted(set(baseline) | set(current)):
        old, new = baseline.get(name), current.get(name)
        if old and not new:
            changes.append({'file': name, 'status': 'deleted', 'hashChanged': None, 'sizeChanged': None, 'mtimeChanged': None})
            continue
        if new and not old:
            changes.append({'file': name, 'status': 'new', 'hashChanged': None, 'sizeChanged': None, 'mtimeChanged': None})
            continue
        hashChanged = old['sha256'] != new['sha256']
        sizeChanged = int(old['size']) != new['size']
        mtimeChanged = old['modified'] != new['modified']
        if hashChanged:
            status = 'modified'
        elif sizeChanged or mtimeChanged:
            status = 'metadata only'  # timestamp touched, content identical: not a real change
        else:
            status = 'unchanged'
        changes.append({'file': name, 'status': status, 'hashChanged': hashChanged,
                        'sizeChanged': sizeChanged, 'mtimeChanged': mtimeChanged})
    return changes


def alerts(changes):
    return [c for c in changes if c['status'] in ('modified', 'deleted', 'new')]


# hmac: a keyed hash of the whole baseline file, so editing the csv without the key is detectable
def loadKey(keyPath, create=False):
    keyPath = Path(keyPath).expanduser()
    if not keyPath.exists():
        if not create:
            raise FileNotFoundError(f'no key at {keyPath}')
        keyPath.write_bytes(secrets.token_bytes(32))
        os.chmod(keyPath, 0o600)  # only my user can read it
    return keyPath.read_bytes()


def signBaseline(baselinePath, key):
    tag = hmac.new(key, Path(baselinePath).read_bytes(), hashlib.sha256).hexdigest()
    Path(str(baselinePath) + '.hmac').write_text(tag + '\n')
    return tag


def verifyBaseline(baselinePath, key):
    tagPath = Path(str(baselinePath) + '.hmac')
    if not tagPath.exists():
        return False
    expected = hmac.new(key, Path(baselinePath).read_bytes(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, tagPath.read_text().strip())  # constant-time comparison


# restore: copy clean versions back, but only if the backup itself still matches the baseline
def makeBackup(folder, backupDir):
    backupDir = Path(backupDir)
    if backupDir.exists():
        shutil.rmtree(backupDir)
    shutil.copytree(folder, backupDir)
    return backupDir


def logLine(logPath, action, name, detail=''):
    with open(logPath, 'a') as f:
        f.write(f'{nowIso()}\t{action}\t{name}\t{detail}\n')


def restoreChanges(changes, folder, backupDir, baseline, logPath, quarantineDir=None):
    folder, backupDir = Path(folder), Path(backupDir)
    done = []
    for change in alerts(changes):
        name = change['file']
        if change['status'] in ('modified', 'deleted'):
            source = backupDir / name
            if not source.exists():
                logLine(logPath, 'restore-failed', name, 'no backup copy')
                continue
            backupHash = hashFile(source)
            if backupHash != baseline[name]['sha256']:
                logLine(logPath, 'restore-refused', name, 'backup copy does not match baseline')
                continue
            (folder / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, folder / name)
            logLine(logPath, 'restored', name, f'{change["status"]}, sha256 {backupHash[:16]}...')
            done.append((name, 'restored'))
        elif change['status'] == 'new' and quarantineDir:
            target = Path(quarantineDir) / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(folder / name), target)  # moved, not deleted, so it can be analysed
            logLine(logPath, 'quarantined', name, f'moved to {target}')
            done.append((name, 'quarantined'))
    return done


def watch(folder, baselinePath, interval=10, rounds=None, key=None, onAlert=print):
    # re-check every interval seconds; rounds=None runs until ctrl-c
    count = 0
    seen = set()
    while rounds is None or count < rounds:
        count += 1
        if key is not None and not verifyBaseline(baselinePath, key):
            onAlert(f'[{nowIso()}] round {count}: BASELINE TAMPERED – hmac does not match, stopping')
            return
        found = alerts(checkIntegrity(folder, loadBaseline(baselinePath)))
        fresh = [c for c in found if (c['file'], c['status']) not in seen]
        for c in fresh:
            onAlert(f'[{nowIso()}] round {count}: {c["status"].upper()} {c["file"]}')
            seen.add((c['file'], c['status']))
        if not found:
            onAlert(f'[{nowIso()}] round {count}: all files match the baseline')
        if rounds is None or count < rounds:
            time.sleep(interval)


def main():
    parser = argparse.ArgumentParser(description='sha-256 file integrity checker')
    parser.add_argument('mode', choices=['baseline', 'check'])
    parser.add_argument('folder')
    parser.add_argument('--out', default='baseline.csv')
    parser.add_argument('--baseline', default='baseline.csv')
    parser.add_argument('--key-file', help='hmac key kept outside the monitored folder')
    parser.add_argument('--restore', help='clean backup folder to restore from')
    parser.add_argument('--watch', type=float, help='re-check every N seconds')
    args = parser.parse_args()
    if args.mode == 'baseline':
        rows = createBaseline(args.folder, args.out)
        print(f'baseline of {len(rows)} files written to {args.out}')
        if args.key_file:
            signBaseline(args.out, loadKey(args.key_file, create=True))
            print(f'signed: {args.out}.hmac')
        return
    key = loadKey(args.key_file) if args.key_file else None
    if key is not None and not verifyBaseline(args.baseline, key):
        print('BASELINE TAMPERED: hmac does not match, refusing to trust it')
        raise SystemExit(2)
    if args.watch:
        watch(args.folder, args.baseline, args.watch, key=key)
        return
    baseline = loadBaseline(args.baseline)
    changes = checkIntegrity(args.folder, baseline)
    for c in alerts(changes):
        print(f'{c["status"].upper():9} {c["file"]}')
    if not alerts(changes):
        print('all files match the baseline')
    if args.restore:
        for name, action in restoreChanges(changes, args.folder, args.restore, baseline, 'restore.log'):
            print(f'{action}: {name}')


if __name__ == '__main__':
    main()
