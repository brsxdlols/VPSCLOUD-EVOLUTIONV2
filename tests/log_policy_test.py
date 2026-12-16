import os, shutil, stat, subprocess, tempfile, unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / 'evolution-log-policy.sh'
LEGACY = '''/opt/mk-auth/dados/Recibo_Evolution/log_pagamentos.txt {
    hourly
    maxsize 10M
    rotate 72
    maxage 3
    missingok
    notifempty
    compress
    copytruncate
    su www-data www-data
}
'''


@unittest.skipUnless(os.geteuid() == 0 and shutil.which('sh'), 'requires root and sh')
class LogPolicyTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, str(self.root))
        for d in ('etc/logrotate.d', 'etc/logrotate-mkauth', 'etc/cron.d', 'opt/mk-auth/dados/Recibo_Evolution',
                  'opt/vpscloud-evolution-v2/backups', 'var/lib/logrotate', 'bin'):
            (self.root / d).mkdir(parents=True)
        fake = self.root / 'bin/logrotate'
        fake.write_text('#!/bin/sh\nexit 0\n')
        fake.chmod(0o755)

    def run_policy(self):
        text = SCRIPT.read_text()
        for prefix in ('/etc/', '/opt/', '/var/lib/'):
            text = text.replace(' ' + prefix, ' ' + str(self.root) + prefix).replace('=' + prefix, '=' + str(self.root) + prefix)
        text = text.replace('"' + '/opt/', '"' + str(self.root) + '/opt/')
        script = self.root / 'policy.sh'
        script.write_text(text)
        env = dict(os.environ, PATH=str(self.root / 'bin') + ':' + os.environ['PATH'])
        return subprocess.run(['sh', str(script)], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)

    def conf(self):
        return (self.root / 'etc/logrotate-vpscloud-evolution.conf').read_text()

    def test_without_legacy_rotates_both_recibo_files(self):
        r = self.run_policy()
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn('Recibo_Evolution/log_pagamentos.txt ' + str(self.root) + '/opt/mk-auth/dados/Recibo_Evolution/php-errors.log {', self.conf())

    def test_recibo_only_legacy_is_preserved_and_not_duplicated(self):
        legacy = self.root / 'etc/logrotate-mkauth/recibo-evolution'
        legacy.write_text(LEGACY.replace('/opt/', str(self.root) + '/opt/'))
        r = self.run_policy()
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn('politica Recibo existente preservada', r.stdout)
        conf = self.conf()
        self.assertNotIn('log_pagamentos.txt', conf)
        self.assertIn('Recibo_Evolution/php-errors.log {', conf)
        self.assertEqual(legacy.read_text(), LEGACY.replace('/opt/', str(self.root) + '/opt/'))
        self.assertTrue(list((self.root / 'opt/vpscloud-evolution-v2/backups').glob('log-policy-*/legacy-recibo-evolution')))

    def test_legacy_covering_both_files_omits_recibo_block(self):
        legacy = self.root / 'etc/logrotate.d/mkauth-recibo-evolution'
        base = str(self.root) + '/opt/mk-auth/dados/Recibo_Evolution/'
        legacy.write_text(base + 'log_pagamentos.txt\n' + base + 'php-errors.log {\n  daily\n}\n')
        r = self.run_policy()
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertNotIn('Recibo_Evolution', self.conf())

    def test_legacy_with_other_files_still_stops(self):
        legacy = self.root / 'etc/logrotate-mkauth/recibo-evolution'
        legacy.write_text(LEGACY.replace('/opt/', str(self.root) + '/opt/') + '/var/log/syslog {\n daily\n}\n')
        r = self.run_policy()
        self.assertNotEqual(r.returncode, 0)
        self.assertIn('fora de', r.stdout)
        self.assertFalse((self.root / 'etc/logrotate-vpscloud-evolution.conf').exists())

    def test_legacy_with_wildcard_still_stops(self):
        legacy = self.root / 'etc/logrotate-mkauth/recibo-evolution'
        legacy.write_text(str(self.root) + '/opt/mk-auth/dados/Recibo_Evolution/*.txt {\n daily\n}\n')
        r = self.run_policy()
        self.assertNotEqual(r.returncode, 0)


if __name__ == '__main__':
    unittest.main()
