# week 4 – monitoring prototype: flags processes making unusually many outbound connections,
# re-runs the integrity check, and logs every alert (section 5 countermeasure challenge)
# usage: python3 monitor.py --interval 10 --rounds 6 [--folder monitored --baseline baseline.csv --key-file ~/.nssec_week4_hmac.key]
import argparse
import json
import platform
import subprocess
import time
from datetime import datetime, timezone

import integrity

maxDestinations = 20  # distinct remote endpoints one process may hold open
maxNewPerRound = 15  # new destinations per check (worms fan out fast)


def nowIso():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def splitEndpoint(text):
    host, _, port = text.replace('[', '').replace(']', '').rpartition(':')
    return host, int(port)


def connectionsFromLsof():
    # mac: lsof without sudo shows my own processes, which is enough for a demo
    rows = []
    output = subprocess.run(['lsof', '-nP', '-iTCP', '-sTCP:ESTABLISHED,LISTEN'], capture_output=True, text=True, timeout=30).stdout
    for line in output.splitlines()[1:]:
        parts = line.split()
        if len(parts) < 10:
            continue
        name, state = parts[8], parts[9].strip('()')
        if state == 'LISTEN':
            rows.append({'process': parts[0], 'pid': int(parts[1]), 'local': splitEndpoint(name), 'remote': None, 'state': 'LISTEN'})
        elif '->' in name:
            local, remote = name.split('->')
            rows.append({'process': parts[0], 'pid': int(parts[1]), 'local': splitEndpoint(local), 'remote': splitEndpoint(remote), 'state': state})
    return rows


def connectionsFromPsutil():
    import psutil
    rows = []
    for c in psutil.net_connections(kind='tcp'):
        if c.status not in ('ESTABLISHED', 'LISTEN') or not c.pid:
            continue
        try:
            processName = psutil.Process(c.pid).name()
        except psutil.Error:
            processName = '?'
        rows.append({'process': processName, 'pid': c.pid, 'local': (c.laddr.ip, c.laddr.port),
                     'remote': (c.raddr.ip, c.raddr.port) if c.raddr else None, 'state': c.status})
    return rows


def getConnections():
    if platform.system() != 'Darwin':
        try:
            return connectionsFromPsutil()
        except Exception:
            pass  # psutil missing or not allowed, fall back to lsof
    return connectionsFromLsof()


def outboundByProcess(rows):
    # outbound = an established connection whose local port isn't one we're listening on
    listening = {r['local'][1] for r in rows if r['state'] == 'LISTEN'}
    grouped = {}
    for r in rows:
        if r['state'] == 'ESTABLISHED' and r['remote'] and r['local'][1] not in listening:
            key = (r['process'], r['pid'])
            grouped.setdefault(key, set()).add(r['remote'])
    return grouped


def checkConnections(previous=None):
    # returns (alerts, current destinations per process)
    current = outboundByProcess(getConnections())
    found = []
    for (processName, pid), destinations in current.items():
        if len(destinations) > maxDestinations:
            found.append({'type': 'too many outbound connections', 'process': processName, 'pid': pid,
                          'count': len(destinations)})
        if previous is not None:
            new = destinations - previous.get((processName, pid), set())
            if len(new) > maxNewPerRound:
                found.append({'type': 'rapid fan-out to new destinations', 'process': processName, 'pid': pid,
                              'count': len(new)})
    return found, current


def logAlert(logPath, alert):
    alert = {'time': nowIso(), **alert}
    with open(logPath, 'a') as f:
        f.write(json.dumps(alert) + '\n')
    print(f"ALERT {alert['time']} {alert['type']}: {alert.get('process', alert.get('file', ''))} ({alert.get('count', alert.get('status', ''))})")
    return alert


def monitorOnce(previous=None, folder=None, baselinePath=None, key=None, logPath='monitor.log'):
    raised = []
    netAlerts, current = checkConnections(previous)
    for a in netAlerts:
        raised.append(logAlert(logPath, a))
    if folder and baselinePath:
        if key is not None and not integrity.verifyBaseline(baselinePath, key):
            raised.append(logAlert(logPath, {'type': 'baseline tampered', 'file': baselinePath}))
        else:
            for c in integrity.alerts(integrity.checkIntegrity(folder, integrity.loadBaseline(baselinePath))):
                raised.append(logAlert(logPath, {'type': 'file integrity', 'file': c['file'], 'status': c['status']}))
    return raised, current


def main():
    parser = argparse.ArgumentParser(description='connection and integrity monitor')
    parser.add_argument('--interval', type=float, default=10)
    parser.add_argument('--rounds', type=int, default=0, help='0 = run until ctrl-c')
    parser.add_argument('--folder')
    parser.add_argument('--baseline')
    parser.add_argument('--key-file')
    parser.add_argument('--log', default='monitor.log')
    args = parser.parse_args()
    key = integrity.loadKey(args.key_file) if args.key_file else None
    previous, count = None, 0
    while args.rounds == 0 or count < args.rounds:
        count += 1
        raised, previous = monitorOnce(previous, args.folder, args.baseline, key, args.log)
        if not raised:
            print(f'{nowIso()} round {count}: nothing unusual ({sum(len(d) for d in previous.values())} outbound connections)')
        if args.rounds == 0 or count < args.rounds:
            time.sleep(args.interval)


if __name__ == '__main__':
    main()
