import importlib.util, os, re, tempfile, unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SOURCE = (ROOT / 'evolution-install-recibo.py').read_text()

try:
    spec = importlib.util.spec_from_file_location('recibo_owner', ROOT / 'evolution-install-recibo.py')
    recibo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(recibo)
except ImportError:  # grp/pwd are POSIX only
    recibo = None


@unittest.skipIf(recibo is None, 'POSIX only')
class ReciboLogOwnerTests(unittest.TestCase):
    def test_logs_get_web_user_and_group(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = Path(tmp)
            (data / 'log_pagamentos.txt').write_text('linha antiga\n')
            calls = []
            with patch.object(recibo.os, 'chown', lambda p, u, g: calls.append((Path(p).name, u, g))):
                recibo.own_logs(data, 33, 34)
            self.assertEqual(sorted(calls), [('log_pagamentos.txt', 33, 34), ('php-errors.log', 33, 34)])
            self.assertEqual((data / 'log_pagamentos.txt').read_text(), 'linha antiga\n')
            for name in ['log_pagamentos.txt', 'php-errors.log']:
                self.assertEqual((data / name).stat().st_mode & 0o777, 0o660)

    def test_main_does_not_give_logs_to_root(self):
        self.assertIn("own_logs(DATA, pwd.getpwnam('www-data').pw_uid, web_group)", SOURCE)
        body = SOURCE[SOURCE.index('def own_logs'):SOURCE.index('def menu')]
        self.assertNotRegex(body, r'chown\([^)]*,\s*0\s*,')
        self.assertIsNone(re.search(r"log_pagamentos.*\n.*\n.*chown\(str\(path\),\s*0,", SOURCE))


if __name__ == '__main__':
    unittest.main()
