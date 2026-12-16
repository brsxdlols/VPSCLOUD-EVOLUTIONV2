import importlib.util, os, tempfile, unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


def load(name, file):
    spec = importlib.util.spec_from_file_location(name, ROOT / file)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


reinstall = load('reinstall_native', 'evolution-reinstall.py')
try:
    recibo = load('recibo_native', 'evolution-install-recibo.py')
except ImportError:  # grp is POSIX only
    recibo = None

# Same layout as MK-AUTH 26.03 include/conexao.php (fake values).
CONEXAO_2603 = '''<?php
# ALTERE ABAIXO APENAS OS VALORES DAS CONSTANTES PARA SEU CONTEUDO PERSONALIZADO
# ALTERE TAMBEM FREERADIUS EM /etc/freeradius/3.0/mods-enabled/sql

if (!defined('CONHOSTNAME')) define('CONHOSTNAME', "localhost");
if (!defined('CONUSERNAME')) define('CONUSERNAME', "root");
if (!defined('CONPASSWRD')) define('CONPASSWRD', "ci-only-secret");
if (!defined('CONDATABASE')) define('CONDATABASE', "mkradius");

$LOADMYSQL = new mysqli(CONHOSTNAME, CONUSERNAME, CONPASSWRD, CONDATABASE);
if ($LOADMYSQL->connect_errno) exit('erro');
'''
EXPECTED = {'host': 'localhost', 'user': 'root', 'password': 'ci-only-secret', 'name': 'mkradius'}
ENCODED_CONFIG = "<?php /* AM Sistemas Checksum: 0 */ eval(base64_decode('ZWNobyAxOw=='));"
LEGACY_CONFIG = "<?php $conn=mysqli_connect('127.0.0.1','legacy','legacy-secret','mkradius');"


class ConexaoParserTests(unittest.TestCase):
    parsers = [reinstall.conexao_constants] + ([recibo.conexao_constants] if recibo else [])

    def test_mkauth_2603_layout(self):
        for parse in self.parsers:
            self.assertEqual(parse(CONEXAO_2603), EXPECTED)

    def test_single_quotes_accepted(self):
        text = CONEXAO_2603.replace('"', "'")
        for parse in self.parsers:
            self.assertEqual(parse(text), EXPECTED)

    def test_rejects_other_database(self):
        for parse in self.parsers:
            self.assertIsNone(parse(CONEXAO_2603.replace('"mkradius"', '"outro"')))

    def test_rejects_missing_constant(self):
        text = CONEXAO_2603.replace("define('CONPASSWRD', \"ci-only-secret\");", '')
        for parse in self.parsers:
            self.assertIsNone(parse(text))

    def test_rejects_interpolation_and_escapes(self):
        for value in ('$senha', 'a\\\\b'):
            text = CONEXAO_2603.replace('ci-only-secret', value)
            for parse in self.parsers:
                self.assertIsNone(parse(text), value)

    def test_rejects_non_literal_value(self):
        text = CONEXAO_2603.replace('"ci-only-secret"', "getenv('X')")
        for parse in self.parsers:
            self.assertIsNone(parse(text))

    def test_rejects_conflicting_duplicates(self):
        text = CONEXAO_2603 + "define('CONHOSTNAME', \"10.0.0.9\");"
        for parse in self.parsers:
            self.assertIsNone(parse(text))


class NativeLookupTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / 'mk-auth'
        (self.root / 'admin').mkdir(parents=True)
        (self.root / 'include').mkdir()
        env = patch.dict(os.environ)
        env.start()
        self.addCleanup(env.stop)
        os.environ.pop('EVOLUTION_NATIVE_DB_CONFIG', None)
        for module in [reinstall] + ([recibo] if recibo else []):
            p = patch.object(module, 'ROOT', self.root)
            p.start()
            self.addCleanup(p.stop)

    def write(self, config, conexao=None):
        (self.root / 'admin/config.php').write_text(config)
        if conexao is not None:
            (self.root / 'include/conexao.php').write_text(conexao)

    def lookups(self):
        result = [reinstall.native_credentials]
        if recibo:
            result.append(lambda: recibo.native_database((self.root / 'admin/config.php').read_text()))
        return result

    def test_encoded_config_uses_conexao(self):
        self.write(ENCODED_CONFIG, CONEXAO_2603)
        for lookup in self.lookups():
            self.assertEqual(lookup(), EXPECTED)

    def test_legacy_config_still_wins(self):
        self.write(LEGACY_CONFIG, CONEXAO_2603)
        for lookup in self.lookups():
            self.assertEqual(lookup()['user'], 'legacy')

    def test_nothing_recognized_still_stops_without_leaking(self):
        self.write(ENCODED_CONFIG, CONEXAO_2603.replace('"mkradius"', '"outro"'))
        for lookup in self.lookups():
            with self.assertRaises(ValueError) as ctx:
                lookup()
            self.assertNotIn('ci-only-secret', str(ctx.exception))

    def test_symlinked_conexao_is_ignored(self):
        real = self.root.parent / 'elsewhere.php'
        real.write_text(CONEXAO_2603)
        self.write(ENCODED_CONFIG)
        try:
            (self.root / 'include/conexao.php').symlink_to(real)
        except (OSError, NotImplementedError):
            self.skipTest('symlink indisponivel')
        for lookup in self.lookups():
            with self.assertRaises(ValueError):
                lookup()

    def test_private_override_still_first(self):
        self.write(ENCODED_CONFIG, CONEXAO_2603)
        override = self.root.parent / 'private.json'
        override.write_text('{"host":"h","user":"u","password":"p","name":"mkradius"}')
        os.environ['EVOLUTION_NATIVE_DB_CONFIG'] = str(override)
        self.assertEqual(reinstall.native_credentials()['user'], 'u')


if __name__ == '__main__':
    unittest.main()
