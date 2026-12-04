# week 7 – tcp connect port scanner (my own machine and authorised hosts only)
# usage: python3 scanner.py 127.0.0.1 --ports 1-1024,3000,8080 --banners
import argparse
import errno
import platform
import re
import socket
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor

# my own machine, plus nmap's test server, which nmap.org says anyone may scan (gently)
allowedHosts = {'127.0.0.1', 'localhost', 'scanme.nmap.org'}


def checkAllowed(host, extraAllowed=()):
    # refuse anything i haven't been given permission to scan
    if host not in allowedHosts and host not in extraAllowed:
        raise PermissionError(f'{host} is not on my authorised list – get written permission first')
    return socket.gethostbyname(host)  # resolve once, not once per port


def parsePorts(text):
    # '1-1024,3000,8080' -> sorted list of ints
    ports = set()
    for part in text.split(','):
        part = part.strip()
        if '-' in part:
            low, high = part.split('-')
            ports.update(range(int(low), int(high) + 1))
        elif part:
            ports.add(int(part))
    return sorted(p for p in ports if 0 < p < 65536)


def scanPorts(host, ports):
    # lab sheet version: one full tcp connect at a time, open or not-open only
    checkAllowed(host)
    openPorts = []
    for port in ports:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(1)
        result = sock.connect_ex((host, port))
        if result == 0:
            openPorts.append(port)
        sock.close()
    return openPorts


def probePort(ip, port, timeout=1.0):
    # full three-way handshake: syn, syn-ack, ack, then close
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(timeout)
    try:
        code = sock.connect_ex((ip, port))
    except socket.timeout:
        code = errno.ETIMEDOUT
    except OSError as e:
        code = e.errno or -1
    finally:
        sock.close()
    if code == 0:
        return port, 'open'
    if code == errno.ECONNREFUSED:
        return port, 'closed'  # the host answered with a reset
    return port, 'filtered'  # no answer in time (or the network refused), so i can't tell


def scanSequential(host, ports, timeout=1.0):
    ip = checkAllowed(host)
    return dict(probePort(ip, port, timeout) for port in ports)


def scanConcurrent(host, ports, timeout=1.0, workers=100):
    # same probes, many at once: the waiting overlaps, so timeouts stop adding up
    ip = checkAllowed(host)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        return dict(pool.map(lambda port: probePort(ip, port, timeout), ports))


def timeScan(scanFunction, *args, **kwargs):
    start = time.perf_counter()
    result = scanFunction(*args, **kwargs)
    return result, time.perf_counter() - start


def serviceName(port):
    # the name iana registered for the port (from the os services file), not proof of what's running
    try:
        return socket.getservbyport(port, 'tcp')
    except OSError:
        return 'unknown'


def grabBanner(host, port, timeout=2.0):
    # listen first (ssh, ftp and smtp introduce themselves), then try an http request if it stays quiet
    ip = socket.gethostbyname(host)
    try:
        with socket.create_connection((ip, port), timeout=timeout) as sock:
            try:
                data = sock.recv(1024)
            except socket.timeout:
                data = b''
            if not data:
                sock.sendall(f'HEAD / HTTP/1.0\r\nHost: {host}\r\n\r\n'.encode())
                try:
                    data = sock.recv(1024)
                except socket.timeout:
                    data = b''
    except OSError as e:
        return f'(no banner: {e})'
    if not data:
        return '(connected, no banner)'
    text = data.decode('utf-8', errors='replace')
    serverLine = re.search(r'^Server:\s*(.+)$', text, re.M | re.I)
    firstLine = text.splitlines()[0].strip() if text.strip() else ''
    banner = f'{firstLine} | Server: {serverLine.group(1).strip()}' if serverLine else firstLine
    return banner[:120]


def splitAddress(address):
    # netstat uses 127.0.0.1.3000 on mac and 127.0.0.1:3000 on linux; lsof uses [::1]:8000
    address = address.replace('[', '').replace(']', '')
    sep = ':' if re.search(r':\d+$', address) else '.'
    host, _, port = address.rpartition(sep)
    return host, int(port)


def listeningPorts():
    # ground truth: ask the os which tcp sockets are listening
    rows = []
    system = platform.system()
    try:
        if system == 'Darwin':
            # netstat sees every process's sockets without sudo (lsof only sees mine)
            output = subprocess.run(['netstat', '-an', '-p', 'tcp'], capture_output=True, text=True, timeout=30).stdout
            for line in output.splitlines():
                parts = line.split()
                if len(parts) >= 6 and parts[-1] == 'LISTEN':
                    host, port = splitAddress(parts[3])
                    rows.append({'proto': parts[0], 'address': host, 'port': port})
        else:
            output = subprocess.run(['lsof', '+c', '0', '-nP', '-iTCP', '-sTCP:LISTEN'], capture_output=True, text=True, timeout=30).stdout
            for line in output.splitlines()[1:]:
                parts = line.split()
                if len(parts) >= 9:
                    host, port = splitAddress(parts[8])
                    family = 'tcp4'
                    if parts[4] == 'IPv6':
                        family = 'tcp46' if host in ('*', '::') else 'tcp6'  # linux wildcard v6 sockets usually take ipv4 too
                    rows.append({'proto': family, 'address': host, 'port': port, 'process': parts[0]})
    except (OSError, subprocess.SubprocessError) as e:
        print(f'could not list listening sockets: {e}')
    return rows


def processNames():
    # which program owns each port (mac lsof without sudo only shows my own processes)
    names = {}
    try:
        output = subprocess.run(['lsof', '+c', '0', '-nP', '-iTCP', '-sTCP:LISTEN'], capture_output=True, text=True, timeout=30).stdout
        for line in output.splitlines()[1:]:
            parts = line.split()
            if len(parts) >= 9:
                _, port = splitAddress(parts[8])
                names.setdefault(port, parts[0].replace('\\x20', ' '))  # lsof writes spaces as \x20
    except (OSError, subprocess.SubprocessError, ValueError):
        pass
    return names


def reachableOnLoopback(row):
    # can an ipv4 connect to 127.0.0.1 reach this socket?
    ipv4 = row['proto'] in ('tcp4', 'tcp46', 'tcp')
    anyAddress = row['address'] in ('*', '0.0.0.0', '127.0.0.1')
    return ipv4 and anyAddress


def compareWithTruth(scanResult, truthRows):
    # scanResult: {port: state} from scanning 127.0.0.1
    foundOpen = {p for p, state in scanResult.items() if state == 'open'}
    reachable = {r['port'] for r in truthRows if reachableOnLoopback(r)}
    notReachable = {r['port'] for r in truthRows if not reachableOnLoopback(r)} - reachable
    scanned = set(scanResult)
    return {
        'matched': sorted(foundOpen & reachable),
        'missedByScanner': sorted((reachable & scanned) - foundOpen),
        'openButNotListed': sorted(foundOpen - reachable),
        'listeningElsewhereOnly': sorted(notReachable & scanned),
        'outsideScanRange': sorted(reachable - scanned),
    }


def main():
    parser = argparse.ArgumentParser(description='tcp connect scanner for authorised hosts')
    parser.add_argument('host')
    parser.add_argument('--ports', default='1-1024')
    parser.add_argument('--workers', type=int, default=100)
    parser.add_argument('--timeout', type=float, default=1.0)
    parser.add_argument('--banners', action='store_true')
    parser.add_argument('--allow', action='append', default=[], help='extra host you have written permission to scan')
    args = parser.parse_args()
    allowedHosts.update(args.allow)
    ports = parsePorts(args.ports)
    result, seconds = timeScan(scanConcurrent, args.host, ports, args.timeout, args.workers)
    openPorts = [p for p, state in sorted(result.items()) if state == 'open']
    counts = {s: list(result.values()).count(s) for s in ('open', 'closed', 'filtered')}
    print(f'scanned {args.host} ({len(ports)} ports) in {seconds:.2f}s: {counts}')
    for port in openPorts:
        line = f'{port}/tcp open  {serviceName(port)}'
        if args.banners:
            line += f'  {grabBanner(args.host, port)}'
        print(line)


if __name__ == '__main__':
    main()