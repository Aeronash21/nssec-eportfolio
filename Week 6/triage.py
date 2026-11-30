# triage.py
# static triage of windows executables: hashes, strings, iocs, pe structure, imports, yara
# usage: python3 triage.py samples/Procmon.exe [more files or folders] [--json triagereport.json]
import argparse
import datetime
import hashlib
import ipaddress
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse

try:
    import pefile
except ImportError:
    sys.exit('pefile is missing: python3 -m pip install pefile')

try:
    import yara
except ImportError:
    yara = None

rulesPath = Path(__file__).parent / 'rules.yar'

# section names that normal compilers (msvc, mingw) produce
standardSections = {'.text', '.rdata', '.data', '.pdata', '.rsrc', '.reloc', '.idata', '.edata', '.tls',
                    '.bss', '.crt', '.didat', '.xdata', '_rdata', '.gfids', '.00cfg', '.retplne',
                    '.voltbl', '.fptable', '.mrdata'}

# imports grouped by what they let a program do
notableApis = {
    'dynamic loading': ['LoadLibrary', 'GetProcAddress', 'LdrLoadDll'],
    'process / memory': ['OpenProcess', 'VirtualAlloc', 'VirtualProtect', 'WriteProcessMemory',
                         'ReadProcessMemory', 'CreateRemoteThread', 'NtUnmapViewOfSection'],
    'drivers / services': ['CreateService', 'StartService', 'OpenSCManager', 'DeviceIoControl', 'NtLoadDriver'],
    'privileges': ['AdjustTokenPrivileges', 'LookupPrivilegeValue', 'OpenProcessToken'],
    'registry': ['RegOpenKey', 'RegCreateKey', 'RegSetValue', 'RegQueryValue', 'RegDeleteKey'],
    'network': ['WSAStartup', 'socket', 'connect', 'InternetOpen', 'InternetConnect', 'HttpSendRequest',
                'URLDownloadToFile', 'WinHttpOpen'],
    'anti-debugging': ['IsDebuggerPresent', 'CheckRemoteDebuggerPresent', 'OutputDebugString'],
    'crypto': ['CryptEncrypt', 'CryptDecrypt', 'CryptAcquireContext', 'BCryptEncrypt'],
}

# ioc patterns, run over the decoded strings
urlPattern = re.compile(r'https?://[^\s"\'<>]+', re.I)
ipPattern = re.compile(r'\b(?:\d{1,3}\.){3}\d{1,3}\b')
emailPattern = re.compile(r'\b[\w.+-]+@[\w-]+\.[\w.-]*[a-z]\b', re.I)
registryPattern = re.compile(r'\b(?:HKEY_[A-Z_]+|HKLM|HKCU|Software|System)\\[^\s"*?<>|]{3,}', re.I)
pathPattern = re.compile(r'(?:\b[a-z]:\\(?=[\w$%.])|\\\\\?\\|\\Device\\|\\SystemRoot\\|%\w+%\\)[^\s"*?<>|]{2,}', re.I)
pdbPattern = re.compile(r'[^\s"]+\.pdb\b', re.I)


def fileHashes(data):
    return {name: hashlib.new(name, data).hexdigest() for name in ('md5', 'sha1', 'sha256')}


# shannon entropy in bits per byte: 0 = all the same byte, 8 = completely random
def entropy(data):
    if not data:
        return 0.0
    counts = Counter(data)
    return -sum(c / len(data) * math.log2(c / len(data)) for c in counts.values())


# printable ascii runs of 4 or more characters
def asciiStrings(data, minLen=4):
    return [m.decode('ascii') for m in re.findall(rb'[\x20-\x7e]{%d,}' % minLen, data)]


# utf-16le runs: a printable byte then a zero byte, repeated (how windows stores most text)
def wideStrings(data, minLen=4):
    return [m.decode('utf-16le') for m in re.findall(rb'(?:[\x20-\x7e]\x00){%d,}' % minLen, data)]


def extractIocs(strings):
    iocs = {'urls': set(), 'domains': set(), 'ips': {}, 'emails': set(), 'registryKeys': set(),
            'filePaths': set(), 'pdbPaths': set()}
    for i, s in enumerate(strings):
        # version resources store "FileVersion" and its value as two strings in a row
        afterVersionKey = i > 0 and strings[i - 1].lower().endswith('version')
        for url in urlPattern.findall(s):
            url = url.rstrip('.,;)\'"')
            iocs['urls'].add(url)
            host = urlparse(url).hostname
            if host:
                iocs['domains'].add(host.lower())
        # the ip regex also matches version numbers, so validate and label each one
        for match in ipPattern.finditer(s):
            candidate = match.group()
            try:
                ip = ipaddress.ip_address(candidate)
            except ValueError:
                continue  # e.g. 999.1.1.1 has a part over 255
            before = s[max(0, match.start() - 20):match.start()].lower()
            if 'version' in before or (afterVersionKey and s.strip() == candidate):
                label = 'likely a version number'
            elif ip.is_loopback or ip.is_private or ip.is_reserved or ip.is_unspecified or ip.is_multicast:
                label = 'non-routable'
            else:
                label = 'public'
            iocs['ips'][candidate] = label
        iocs['emails'].update(emailPattern.findall(s))
        iocs['registryKeys'].update(k.rstrip('.,;)\'"') for k in registryPattern.findall(s))
        iocs['filePaths'].update(p.rstrip('.,;)\'"') for p in pathPattern.findall(s))
        iocs['pdbPaths'].update(pdbPattern.findall(s))
    return {k: (v if isinstance(v, dict) else sorted(v)) for k, v in iocs.items()}


def cleanName(raw):
    return raw.rstrip(b'\x00').decode(errors='replace')


# fixed-version info from the resources (company, product, version)
def versionInfo(pe):
    info = {}
    for group in getattr(pe, 'FileInfo', None) or []:
        for item in (group if isinstance(group, list) else [group]):
            for table in getattr(item, 'StringTable', []):
                for key, value in table.entries.items():
                    info[key.decode(errors='replace')] = value.decode(errors='replace')
    return info


def peInfo(data):
    try:
        pe = pefile.PE(data=data)
    except pefile.PEFormatError:
        return None  # not a windows executable

    fh, oh = pe.FILE_HEADER, pe.OPTIONAL_HEADER
    compiled = datetime.datetime.fromtimestamp(fh.TimeDateStamp, tz=datetime.timezone.utc)
    entryPoint = oh.AddressOfEntryPoint

    sections = []
    entrySection = None
    for s in pe.sections:
        name = cleanName(s.Name)
        if s.VirtualAddress <= entryPoint < s.VirtualAddress + max(s.Misc_VirtualSize, s.SizeOfRawData):
            entrySection = name
        perms = ''.join(flag for flag, bit in (('R', 0x40000000), ('W', 0x80000000), ('X', 0x20000000))
                        if s.Characteristics & bit)
        sections.append({'name': name, 'virtualAddress': hex(s.VirtualAddress), 'virtualSize': s.Misc_VirtualSize,
                         'rawSize': s.SizeOfRawData, 'entropy': round(s.get_entropy(), 2), 'permissions': perms})

    imports = {}
    for entry in getattr(pe, 'DIRECTORY_ENTRY_IMPORT', []):
        dll = entry.dll.decode(errors='replace')
        imports[dll] = [imp.name.decode(errors='replace') if imp.name else f'ordinal {imp.ordinal}'
                        for imp in entry.imports]

    securityDir = oh.DATA_DIRECTORY[pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_SECURITY']]
    info = {
        'machine': pefile.MACHINE_TYPE.get(fh.Machine, hex(fh.Machine)).replace('IMAGE_FILE_MACHINE_', ''),
        'compiled': compiled.isoformat(),
        'entryPoint': hex(entryPoint),
        'entrySection': entrySection,
        'imageBase': hex(oh.ImageBase),
        'subsystem': pefile.SUBSYSTEM_TYPE.get(oh.Subsystem, str(oh.Subsystem)).replace('IMAGE_SUBSYSTEM_', ''),
        'isDll': pe.is_dll(),
        'signatureBlock': securityDir.Size > 0,  # present, not verified
        'imphash': pe.get_imphash(),
        'versionInfo': versionInfo(pe),
        'sections': sections,
        'imports': imports,
        'importCount': sum(len(funcs) for funcs in imports.values()),
    }
    pe.close()
    return info


def findNotableApis(imports):
    allFuncs = {f for funcs in imports.values() for f in funcs}
    found = {}
    for category, prefixes in notableApis.items():
        hits = sorted(f for f in allFuncs if any(f.startswith(p) for p in prefixes))
        if hits:
            found[category] = hits
    return found


def yaraMatches(path):
    if yara is None or not rulesPath.exists():
        return None
    rules = yara.compile(filepath=str(rulesPath))
    return sorted(m.rule for m in rules.match(str(path)))


# heuristics that point at packing or malware, none of them is a verdict on its own
def indicators(report):
    flags = []
    pe = report.get('pe')
    if pe:
        for s in pe['sections']:
            if s['entropy'] >= 7.2:
                flags.append(f"high entropy in {s['name']} ({s['entropy']}): compressed or encrypted data")
            if s['rawSize'] == 0 and s['virtualSize'] > 0 and s['name'].lower() != '.bss':
                flags.append(f"{s['name']} is empty on disk but {s['virtualSize']:,} bytes in memory: filled at runtime")
        odd = [s['name'] for s in pe['sections'] if s['name'].lower() not in standardSections]
        if odd:
            flags.append(f"non-standard section names: {', '.join(odd)}")
        if pe['entrySection'] and pe['entrySection'].lower() != '.text':
            flags.append(f"entry point is in {pe['entrySection']}, not .text")
        if pe['importCount'] < 15:
            flags.append(f"only {pe['importCount']} imported functions")
        dynamic = report['notableApis'].get('dynamic loading', [])
        if any(f.startswith('LoadLibrary') for f in dynamic) and 'GetProcAddress' in dynamic:
            flags.append('LoadLibrary + GetProcAddress: can resolve apis at runtime (common in normal programs too)')
        if not pe['signatureBlock']:
            flags.append('no authenticode signature block')
        year = int(pe['compiled'][:4])
        if year < 1995 or year > datetime.datetime.now().year:
            flags.append(f"compile timestamp {pe['compiled'][:10]} is implausible (forged, or a reproducible-build hash)")
    for rule in report.get('yara') or []:
        if rule != 'ContainsHTTP':
            flags.append(f'yara rule matched: {rule}')
    return flags


def triageFile(path):
    path = Path(path)
    data = path.read_bytes()
    ascii, wide = asciiStrings(data), wideStrings(data)
    report = {
        'file': path.name,
        'size': len(data),
        'hashes': fileHashes(data),
        'entropy': round(entropy(data), 2),
        'strings': {'ascii': len(ascii), 'wide': len(wide)},
        'iocs': extractIocs(ascii + wide),
        'pe': peInfo(data),
        'yara': yaraMatches(path),
    }
    report['notableApis'] = findNotableApis(report['pe']['imports']) if report['pe'] else {}
    report['indicators'] = indicators(report)
    return report


def printReport(r, limit=8):
    print('=' * 70)
    print(f"{r['file']}  ({r['size']:,} bytes, overall entropy {r['entropy']})")
    for name, value in r['hashes'].items():
        print(f'  {name:7} {value}')
    print(f"  strings: {r['strings']['ascii']:,} ascii, {r['strings']['wide']:,} utf-16le")
    pe = r['pe']
    if pe:
        print(f"  pe: {pe['machine']}, {pe['subsystem']}, {'dll' if pe['isDll'] else 'exe'}, compiled {pe['compiled']}")
        print(f"  entry point {pe['entryPoint']} in {pe['entrySection']}, image base {pe['imageBase']}, "
              f"signature block: {'yes' if pe['signatureBlock'] else 'no'}")
        for key in ('CompanyName', 'FileDescription', 'FileVersion'):
            if key in pe['versionInfo']:
                print(f"  {key}: {pe['versionInfo'][key]}")
        print(f"  {'section':10} {'virtual':>10} {'raw':>10} {'entropy':>8}  perms")
        for s in pe['sections']:
            print(f"  {s['name']:10} {s['virtualSize']:>10,} {s['rawSize']:>10,} {s['entropy']:>8}  {s['permissions']}")
        print(f"  imports: {pe['importCount']} functions from {len(pe['imports'])} dlls, imphash {pe['imphash']}")
        for category, funcs in r['notableApis'].items():
            print(f"    {category}: {', '.join(funcs[:limit])}{' ...' if len(funcs) > limit else ''}")
    else:
        print('  not a pe file')
    for key, values in r['iocs'].items():
        if values:
            items = [f'{ip} ({label})' for ip, label in values.items()] if key == 'ips' else values
            print(f"  {key}: {', '.join(items[:limit])}{' ...' if len(items) > limit else ''}")
    print(f"  yara: {', '.join(r['yara']) if r['yara'] else ('none' if r['yara'] is not None else 'yara-python not installed')}")
    print(f"  indicators ({len(r['indicators'])}):")
    for flag in r['indicators'] or ['none']:
        print(f'    - {flag}')


def main():
    parser = argparse.ArgumentParser(description='static triage of windows executables')
    parser.add_argument('paths', nargs='+', help='files or folders to triage')
    parser.add_argument('--json', help='also write the full reports to this json file')
    args = parser.parse_args()

    # folders are expanded to every file inside them
    files = []
    for p in map(Path, args.paths):
        files += sorted(f for f in p.rglob('*') if f.is_file()) if p.is_dir() else [p]

    reports = []
    for f in files:
        report = triageFile(f)
        printReport(report)
        reports.append(report)

    if args.json:
        Path(args.json).write_text(json.dumps(reports, indent=2))
        print(f'\nwrote {len(reports)} report(s) to {args.json}')


if __name__ == '__main__':
    main()