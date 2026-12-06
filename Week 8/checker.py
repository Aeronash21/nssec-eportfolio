# week 8 – toy cloud and iot configuration checker
# the checks live in rules.json (data); this file is only the engine that runs them.
# usage: python3 checker.py data/environment.json [--rules rules.json] [--json report.json] [--fail-on high]
import argparse
import ipaddress
import json
import re
import sys
from pathlib import Path

severityOrder = {'info': 0, 'low': 1, 'medium': 2, 'high': 3, 'critical': 4}
requiredRuleKeys = ('id', 'title', 'severity', 'resource', 'when', 'responsibility', 'remediation')


class CannotEvaluate(Exception):
    # raised when a rule can't be checked, so the caller reports it instead of passing
    pass


# operators: each takes (actual value, expected value) and returns True when the rule matches
def sameType(actual, expected):
    # "yes" is not true and "0" is not 0: a value of the wrong type can't be checked
    if isinstance(expected, bool) or isinstance(actual, bool):
        ok = isinstance(expected, bool) and isinstance(actual, bool)
    elif isinstance(expected, (int, float)):
        ok = isinstance(actual, (int, float))
    else:
        ok = isinstance(actual, type(expected))
    if not ok:
        raise CannotEvaluate(f'expected {type(expected).__name__}, got {actual!r}')


def opEquals(actual, expected):
    sameType(actual, expected)
    return actual == expected


def opNotEquals(actual, expected):
    sameType(actual, expected)
    return actual != expected


def needNumber(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise CannotEvaluate(f'expected a number, got {value!r}')
    return value


def opGreaterThan(actual, expected):
    return needNumber(actual) > expected


def opLessThan(actual, expected):
    return needNumber(actual) < expected


def needList(value):
    if not isinstance(value, list):
        raise CannotEvaluate(f'expected a list, got {value!r}')
    return value


def opContains(actual, expected):
    return expected in needList(actual)


def opIsEmpty(actual, expected):
    empty = actual in (None, '', [], {}, False)
    return empty == expected


def opOpenToWorld(actual, expected):
    # actual: list of {port, cidr}; matches if any rule lets the whole internet reach the listed ports
    wanted = expected.get('ports')
    for rule in needList(actual):
        if not isinstance(rule, dict) or 'port' not in rule or 'cidr' not in rule:
            raise CannotEvaluate(f'ingress rule needs port and cidr: {rule!r}')
        try:
            network = ipaddress.ip_network(rule['cidr'], strict=False)
        except ValueError:
            raise CannotEvaluate(f'invalid cidr {rule["cidr"]!r}')
        if network.prefixlen != 0:
            continue  # only 0.0.0.0/0 or ::/0 means "anyone"
        port = rule['port']
        if port == 'all':
            return True  # every port, including the ones asked about
        if wanted != 'all' and port in wanted:
            return True
    return False


operators = {
    'equals': opEquals,
    'notEquals': opNotEquals,
    'greaterThan': opGreaterThan,
    'lessThan': opLessThan,
    'contains': opContains,
    'isEmpty': opIsEmpty,
    'openToWorld': opOpenToWorld,
}


def validateRules(rules):
    # a broken rule is reported, never skipped silently
    problems = []
    seen = set()
    for index, rule in enumerate(rules):
        label = rule.get('id', f'rule #{index}') if isinstance(rule, dict) else f'rule #{index}'
        if not isinstance(rule, dict):
            problems.append((label, 'rule is not an object'))
            continue
        missing = [key for key in requiredRuleKeys if key not in rule]
        if missing:
            problems.append((label, f'missing keys: {", ".join(missing)}'))
        if not re.fullmatch(r'[A-Z]{3}-\d{3}', str(rule.get('id', ''))):
            problems.append((label, 'id must look like ABC-123 so findings stay trackable'))
        if rule.get('id') in seen:
            problems.append((label, 'duplicate id'))
        seen.add(rule.get('id'))
        if rule.get('severity') not in severityOrder:
            problems.append((label, f'unknown severity {rule.get("severity")!r}'))
        for condition in rule.get('when', []) or []:
            if condition.get('op') not in operators:
                problems.append((label, f'unknown operator {condition.get("op")!r}'))
    return problems


def loadRules(path):
    data = json.loads(Path(path).read_text())
    return data.get('rules', []), data.get('requiredSections', []), data.get('version', 'unknown')


def getField(item, condition):
    # dotted paths like "settings.tls"; a missing field fails closed unless the rule gives a default
    value = item
    for part in condition['field'].split('.'):
        if isinstance(value, dict) and part in value:
            value = value[part]
        elif 'default' in condition:
            return condition['default']
        else:
            raise CannotEvaluate(f'field {condition["field"]!r} is missing')
    return value


def engineFinding(ruleId, title, resourceType, resource, detail):
    # findings the engine raises itself when it can't check something
    return {'ruleId': ruleId, 'title': title, 'severity': 'high', 'resourceType': resourceType,
            'resource': resource, 'detail': detail, 'responsibility': 'customer',
            'reference': 'fail closed: unverifiable counts as a finding',
            'remediation': 'fix the configuration data so this rule can be checked'}


def itemName(item, resourceType, index):
    if isinstance(item, dict):
        return str(item.get('name') or item.get('id') or f'{resourceType}[{index}]')
    return f'{resourceType}[{index}]'


def checkEnvironment(env, rules, requiredSections=()):
    findings = []
    for ruleId, problem in validateRules(rules):
        findings.append(engineFinding('CHK-002', 'Rule definition is invalid', 'rules', ruleId, problem))
    badRules = {ruleId for ruleId, _ in validateRules(rules)}
    if not isinstance(env, dict):
        return findings + [engineFinding('CHK-000', 'Input could not be checked', 'input', 'environment',
                                         'top level must be an object of resource sections')]
    reportedSections = set()
    for section in requiredSections:
        if section not in env:
            findings.append(engineFinding('CHK-000', 'Input could not be checked', section, section,
                                          f'required section {section!r} is missing, so its rules could not run'))
            reportedSections.add(section)
    for rule in rules:
        if not isinstance(rule, dict) or rule.get('id') in badRules:
            continue
        section = rule['resource']
        if section not in env:
            continue  # already reported if required; optional sections may be absent
        items = env[section]
        if isinstance(items, dict):
            items = [items]  # single-object sections such as audit logging
        if not isinstance(items, list):
            if section not in reportedSections:
                findings.append(engineFinding('CHK-000', 'Input could not be checked', section, section,
                                              f'section {section!r} should be a list or object'))
                reportedSections.add(section)
            continue
        for index, item in enumerate(items):
            name = itemName(item, section, index)
            if not isinstance(item, dict):
                findings.append(engineFinding('CHK-001', 'Resource could not be checked', section, name,
                                              f'{rule["id"]}: entry is not an object'))
                continue
            try:
                matched = []
                for condition in rule['when']:
                    actual = getField(item, condition)
                    if not operators[condition['op']](actual, condition.get('value')):
                        break
                    matched.append(f'{condition["field"]}={actual!r}')
                else:
                    findings.append({'ruleId': rule['id'], 'title': rule['title'], 'severity': rule['severity'],
                                     'resourceType': section, 'resource': name, 'detail': ', '.join(matched),
                                     'responsibility': rule['responsibility'],
                                     'reference': rule.get('reference', ''), 'remediation': rule['remediation']})
            except CannotEvaluate as e:
                findings.append(engineFinding('CHK-001', 'Resource could not be checked', section, name,
                                              f'{rule["id"]} ({rule["title"]}): {e}'))
    findings.sort(key=lambda f: (-severityOrder[f['severity']], f['ruleId'], f['resource']))
    return findings


def checkFile(inputPath, rulesPath):
    rules, required, _ = loadRules(rulesPath)
    try:
        env = json.loads(Path(inputPath).read_text())
    except (OSError, ValueError) as e:
        return [engineFinding('CHK-000', 'Input could not be checked', 'input', str(inputPath),
                              f'could not read or parse the file: {e}')]
    return checkEnvironment(env, rules, required)


def summarise(findings):
    counts = {level: 0 for level in sorted(severityOrder, key=severityOrder.get, reverse=True)}
    for f in findings:
        counts[f['severity']] += 1
    return counts


def buildReport(inputPath, rulesPath, findings):
    _, _, version = loadRules(rulesPath)
    return {'tool': 'week8 config checker', 'input': str(inputPath), 'rulesVersion': version,
            'summary': summarise(findings), 'findings': findings}


def exitCode(findings, failOn):
    if failOn == 'none':
        return 0
    return 1 if any(severityOrder[f['severity']] >= severityOrder[failOn] for f in findings) else 0


def main(argv=None):
    parser = argparse.ArgumentParser(description='rules-as-data configuration checker')
    parser.add_argument('input')
    parser.add_argument('--rules', default=str(Path(__file__).with_name('rules.json')))
    parser.add_argument('--json', help='write the full report as json here')
    parser.add_argument('--fail-on', default='high', choices=['none'] + list(severityOrder),
                        help='exit 1 if any finding is at least this severe (for ci)')
    args = parser.parse_args(argv)
    findings = checkFile(args.input, args.rules)
    report = buildReport(args.input, args.rules, findings)
    if args.json:
        Path(args.json).parent.mkdir(parents=True, exist_ok=True)
        Path(args.json).write_text(json.dumps(report, indent=2))
    print(f"{len(findings)} findings in {args.input}: {report['summary']}")
    for f in findings:
        print(f"[{f['severity'].upper():8}] {f['ruleId']} {f['resource']}: {f['title']} ({f['detail']})")
    return exitCode(findings, args.fail_on)


if __name__ == '__main__':
    sys.exit(main())
