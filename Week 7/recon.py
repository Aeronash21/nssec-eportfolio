# week 7 – reconnaissance helpers
# passive lookups go to public registries and third-party services, not to the target itself.
# the only functions that touch the target are headerRecon and fetchHeaders (one normal web request).
import json
import re
import socket

import requests

timeoutSecs = 15
userAgent = {'User-Agent': 'nssec-week7-recon (student lab)'}


def getDomainInfo(domain):
    # lab sheet version, with a timeout and the ip's network owner added
    try:
        ip = socket.gethostbyname(domain)  # dns lookup through my normal resolver
        print(f'Domain: {domain}')
        print(f'IP Address: {ip}')
        response = requests.get(f'https://ipapi.co/{ip}/json/', headers=userAgent, timeout=timeoutSecs)
        if response.status_code == 200:
            data = response.json()
            print(f"Organization: {data.get('org', 'Unknown')}")
            print(f"ASN: {data.get('asn', 'Unknown')}")
            print(f"City: {data.get('city', 'Unknown')}")
            print(f"Country: {data.get('country_name', 'Unknown')}")
            return {'domain': domain, 'ip': ip, **{k: data.get(k) for k in ('org', 'asn', 'city', 'country_name')}}
        print(f'Could not fetch IP data (HTTP {response.status_code})')
        return {'domain': domain, 'ip': ip}
    except Exception as e:
        print(f'Error: {e}')
        return {'domain': domain, 'error': str(e)}


def whoisQuery(server, query):
    # raw whois: open tcp 43, send the query, read until the server closes
    with socket.create_connection((server, 43), timeout=timeoutSecs) as sock:
        sock.sendall((query + '\r\n').encode())
        chunks = []
        while True:
            data = sock.recv(4096)
            if not data:
                break
            chunks.append(data)
    return b''.join(chunks).decode('utf-8', errors='replace')


def whoisLookup(domain):
    # iana says which registry runs the tld, the registry may point to the registrar
    tld = domain.rsplit('.', 1)[-1]
    ianaText = whoisQuery('whois.iana.org', tld)
    match = re.search(r'^refer:\s*(\S+)', ianaText, re.M)
    if not match:
        return {'servers': ['whois.iana.org'], 'text': ianaText}
    servers = [match.group(1)]
    text = whoisQuery(servers[0], domain)
    registrarMatch = re.search(r'Registrar WHOIS Server:\s*(\S+)', text, re.I)
    if registrarMatch and registrarMatch.group(1).lower() != servers[0].lower():
        try:
            servers.append(registrarMatch.group(1))
            text += '\n' + whoisQuery(registrarMatch.group(1), domain)
        except OSError:
            pass  # registrar server down, keep the registry answer
    return {'servers': servers, 'text': text}


def whoisFields(text):
    # pick out the fields a tester cares about
    wanted = ['Registrar', 'Creation Date', 'Registry Expiry Date', 'Updated Date', 'Name Server',
              'Registrant Organization', 'Registrant Country', 'DNSSEC', 'Domain Status']
    fields = {}
    for line in text.splitlines():
        if ':' not in line:
            continue
        key, value = [part.strip() for part in line.split(':', 1)]
        for name in wanted:
            if key.lower() == name.lower() and value:
                fields.setdefault(name, [])
                if value not in fields[name]:
                    fields[name].append(value)
    return fields


def dnsRecords(domain, types=('A', 'AAAA', 'MX', 'NS', 'TXT')):
    # dns over https through google's public resolver, so the query never goes to the target directly
    records = {}
    for recordType in types:
        try:
            response = requests.get('https://dns.google/resolve', params={'name': domain, 'type': recordType},
                                    headers=userAgent, timeout=timeoutSecs)
            answers = response.json().get('Answer', [])
            records[recordType] = [a['data'].strip('"') for a in answers]
        except Exception as e:
            records[recordType] = [f'error: {e}']
    return records


# txt record clues -> which outside services the organisation uses
vendorClues = {
    'google-site-verification': 'Google (Search Console / Workspace)',
    'include:_spf.google.com': 'Google Workspace email',
    'ms=': 'Microsoft 365',
    'include:spf.protection.outlook.com': 'Microsoft 365 email',
    'atlassian-domain-verification': 'Atlassian (Jira / Confluence)',
    'facebook-domain-verification': 'Meta business account',
    'apple-domain-verification': 'Apple',
    'docusign': 'DocuSign',
    'zoom_verify': 'Zoom',
    'zoom-domain-verification': 'Zoom',
    'stripe-verification': 'Stripe',
    'include:mailgun.org': 'Mailgun email',
    'include:sendgrid.net': 'SendGrid email',
    'include:amazonses.com': 'Amazon SES email',
    'include:_spf.salesforce.com': 'Salesforce',
    'hubspot': 'HubSpot',
    'globalsign': 'GlobalSign certificates',
    'adobe-idp-site-verification': 'Adobe',
    'have-i-been-pwned-verification': 'Have I Been Pwned domain search',
}


def vendorHints(txtRecords):
    hints = []
    for record in txtRecords:
        lowered = record.lower()
        for clue, vendor in vendorClues.items():
            found = lowered.startswith(clue) if clue == 'ms=' else clue in lowered  # ms= tokens start the record
            if found and vendor not in hints:
                hints.append(vendor)
    return hints


def ctSubdomains(domain):
    # certificate transparency: every public tls certificate is logged, crt.sh lets anyone search the logs
    try:
        response = requests.get('https://crt.sh/', params={'q': f'%.{domain}', 'output': 'json'},
                                headers=userAgent, timeout=60)
        names = set()
        for entry in response.json():
            for name in entry.get('name_value', '').splitlines():
                name = name.strip().lower().lstrip('*.')
                if name.endswith(domain):
                    names.add(name)
        return sorted(names)
    except Exception as e:
        return [f'error: {e}']


def headerRecon(url):
    # lab sheet black box check, showing the redirect chain instead of hiding it
    try:
        response = requests.head(url, headers=userAgent, timeout=timeoutSecs, allow_redirects=True)
        print('Black Box Findings:')
        for hop in response.history + [response]:
            print(f"  {hop.status_code} {hop.url}  Server: {hop.headers.get('Server', 'Unknown')}")
        print(f"Content-Type: {response.headers.get('Content-Type', 'Unknown')}")
        for name in ('X-Powered-By', 'Via', 'X-Served-By', 'X-Cache'):
            if name in response.headers:
                print(f'{name}: {response.headers[name]}')
        return response
    except Exception as e:
        print(f'Error: {e}')
        return None


# security headers and what each one is for
securityHeaders = {
    'Content-Security-Policy': 'limits where scripts and frames can load from',
    'Strict-Transport-Security': 'forces https on later visits (only counts over https)',
    'X-Content-Type-Options': 'stops browsers guessing a file type and running it',
    'X-Frame-Options': 'stops other sites framing the page (clickjacking)',
    'Referrer-Policy': 'limits how much of the url leaks to other sites',
    'Permissions-Policy': 'switches off browser features the site doesn\'t use',
    'Cross-Origin-Opener-Policy': 'isolates the page from windows it opens',
}


def auditHeaders(headers, https=False):
    # headers: any case-insensitive mapping (requests or flask response headers)
    rows = []
    for name, purpose in securityHeaders.items():
        value = headers.get(name)
        if name == 'Strict-Transport-Security' and not https:
            verdict = 'n/a (plain http)'
        elif name == 'X-Frame-Options' and not value and 'frame-ancestors' in (headers.get('Content-Security-Policy') or ''):
            verdict = 'pass (covered by CSP frame-ancestors)'
        elif value:
            verdict = 'pass'
        else:
            verdict = 'missing'
        rows.append({'header': name, 'value': value or '', 'verdict': verdict, 'purpose': purpose})
    # information leaks: version numbers help an attacker look up cves
    for name in ('Server', 'X-Powered-By', 'X-AspNet-Version'):
        value = headers.get(name)
        if value:
            leaks = bool(re.search(r'\d', value))
            rows.append({'header': name, 'value': value,
                         'verdict': 'leaks version' if leaks else 'present, no version',
                         'purpose': 'software banner (better hidden)'})
    cookieHeader = headers.get('Set-Cookie')
    if cookieHeader:
        missing = [flag for flag in ('Secure', 'HttpOnly', 'SameSite') if flag.lower() not in cookieHeader.lower()]
        rows.append({'header': 'Set-Cookie', 'value': cookieHeader[:60],
                     'verdict': 'missing ' + ', '.join(missing) if missing else 'pass',
                     'purpose': 'cookie flags protect session cookies'})
    return rows


def fetchHeaders(url):
    # one normal GET, which is what a browser does anyway
    response = requests.get(url, headers=userAgent, timeout=timeoutSecs, allow_redirects=True)
    return response.headers, response.url.startswith('https://')


if __name__ == '__main__':
    import sys
    target = sys.argv[1] if len(sys.argv) > 1 else 'python.org'
    getDomainInfo(target)
    print(json.dumps(whoisFields(whoisLookup(target)['text']), indent=2))