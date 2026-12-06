# unit tests for the week 8 checker: three rules, stable ids and fail-closed behaviour
# run from the Week 8 folder: python3 -m unittest discover -s tests -v
import json
import sys
import unittest
from pathlib import Path

weekDir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(weekDir))
import checker  # noqa: E402

rulesPath = weekDir / 'rules.json'
rules, requiredSections, _ = checker.loadRules(rulesPath)


def runOneRule(ruleId, section, items):
    # check a tiny environment against a single rule, so each test only sees that rule
    rule = [r for r in rules if r['id'] == ruleId]
    return checker.checkEnvironment({section: items}, rule)


def flagged(findings):
    return sorted(f['resource'] for f in findings)


class TestPublicBucketRule(unittest.TestCase):
    # CLD-001: storage bucket is publicly accessible

    def testPublicBucketIsFlagged(self):
        findings = runOneRule('CLD-001', 'storageBuckets', [{'name': 'leaky', 'publicAccess': True}])
        self.assertEqual(flagged(findings), ['leaky'])
        self.assertEqual(findings[0]['ruleId'], 'CLD-001')
        self.assertEqual(findings[0]['severity'], 'high')

    def testPrivateBucketPasses(self):
        findings = runOneRule('CLD-001', 'storageBuckets', [{'name': 'private', 'publicAccess': False}])
        self.assertEqual(findings, [])

    def testPublicByDesignIsAllowed(self):
        bucket = {'name': 'website', 'publicAccess': True, 'publicByDesign': True}
        self.assertEqual(runOneRule('CLD-001', 'storageBuckets', [bucket]), [])


class TestOpenAdminPortRule(unittest.TestCase):
    # CLD-004: ssh or rdp open to the whole internet

    def testSshFromAnywhereIsFlagged(self):
        group = {'name': 'admin', 'ingress': [{'port': 22, 'cidr': '0.0.0.0/0'}]}
        self.assertEqual(flagged(runOneRule('CLD-004', 'securityGroups', [group])), ['admin'])

    def testRdpFromAnyIpv6AddressIsFlagged(self):
        group = {'name': 'jump', 'ingress': [{'port': 3389, 'cidr': '::/0'}]}
        self.assertEqual(flagged(runOneRule('CLD-004', 'securityGroups', [group])), ['jump'])

    def testSshFromVpnRangePasses(self):
        group = {'name': 'vpn', 'ingress': [{'port': 22, 'cidr': '10.8.0.0/16'}]}
        self.assertEqual(runOneRule('CLD-004', 'securityGroups', [group]), [])

    def testHttpsFromAnywherePasses(self):
        group = {'name': 'web', 'ingress': [{'port': 443, 'cidr': '0.0.0.0/0'}]}
        self.assertEqual(runOneRule('CLD-004', 'securityGroups', [group]), [])


class TestDefaultCredentialsRule(unittest.TestCase):
    # IOT-001: device still uses default credentials

    def testDefaultPasswordIsFlagged(self):
        device = {'name': 'camera', 'defaultCredentials': True}
        findings = runOneRule('IOT-001', 'iotDevices', [device])
        self.assertEqual(flagged(findings), ['camera'])
        self.assertEqual(findings[0]['severity'], 'critical')

    def testChangedPasswordPasses(self):
        device = {'name': 'thermostat', 'defaultCredentials': False}
        self.assertEqual(runOneRule('IOT-001', 'iotDevices', [device]), [])


class TestStableIds(unittest.TestCase):

    def testRuleFileIsValid(self):
        self.assertEqual(checker.validateRules(rules), [])

    def testIdsAreUniqueAndWellFormed(self):
        ids = [r['id'] for r in rules]
        self.assertEqual(len(ids), len(set(ids)))
        for ruleId in ids:
            self.assertRegex(ruleId, r'^[A-Z]{3}-\d{3}$')

    def testReportIsDeterministic(self):
        # same input, same findings in the same order, so ci diffs are meaningful
        first = checker.checkFile(weekDir / 'data' / 'environment.json', rulesPath)
        second = checker.checkFile(weekDir / 'data' / 'environment.json', rulesPath)
        self.assertEqual(json.dumps(first), json.dumps(second))


class TestFailClosed(unittest.TestCase):
    # malformed input must produce a finding, never a silent pass

    def testEveryMalformedFileProducesAFinding(self):
        malformed = sorted((weekDir / 'data' / 'malformed').glob('*.json'))
        self.assertGreaterEqual(len(malformed), 5)
        for path in malformed:
            with self.subTest(file=path.name):
                findings = checker.checkFile(path, rulesPath)
                self.assertTrue(findings, f'{path.name} passed silently')
                self.assertTrue(any(f['ruleId'].startswith('CHK-') for f in findings))
                self.assertEqual(checker.exitCode(findings, 'high'), 1)

    def testMissingFileProducesAFinding(self):
        findings = checker.checkFile(weekDir / 'data' / 'doesNotExist.json', rulesPath)
        self.assertEqual([f['ruleId'] for f in findings], ['CHK-000'])

    def testBrokenRuleIsReportedNotSkipped(self):
        broken = [{'id': 'TST-001', 'title': 'uses an operator that does not exist', 'severity': 'high',
                   'resource': 'iotDevices', 'when': [{'field': 'name', 'op': 'regex', 'value': '.*'}],
                   'responsibility': 'customer', 'remediation': 'n/a'}]
        findings = checker.checkEnvironment({'iotDevices': [{'name': 'x'}]}, broken)
        self.assertEqual([f['ruleId'] for f in findings], ['CHK-002'])

    def testCleanEnvironmentHasNoFindings(self):
        # fail closed must not mean "always fail": the fixed environment should be clean
        findings = checker.checkFile(weekDir / 'data' / 'secureEnvironment.json', rulesPath)
        self.assertEqual(findings, [])
        self.assertEqual(checker.exitCode(findings, 'info'), 0)


if __name__ == '__main__':
    unittest.main()
