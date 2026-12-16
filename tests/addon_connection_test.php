<?php
// Exercises the addon's native-connection lookup against fake MK-AUTH layouts (old $conn, 26.x $LOADMYSQL).
$source = file_get_contents(__DIR__ . '/../addon/evolution/index.php');
if (!preg_match('/\$connection=function\(\)\{\$pick=.*?\}return null;\};/s', $source, $m)) { fwrite(STDERR, "closure not found\n"); exit(1); }
$closure = $m[0];
foreach (['server-test.php', 'title-photo.php'] as $other) {
    if (strpos(file_get_contents(__DIR__ . '/../addon/evolution/' . $other), $closure) === false) { fwrite(STDERR, "$other differs\n"); exit(1); }
}
class FakeMysqli extends mysqli { public $tag; public function __construct($tag = '') { $this->tag = $tag; } }
$cases = [
    'old-conn'       => ['config' => '<?php $conn=new FakeMysqli("conn");', 'conexao' => null, 'global' => null, 'want' => 'conn'],
    'global-loadmy'  => ['config' => '<?php ', 'conexao' => null, 'global' => 'LOADMYSQL', 'want' => 'global'],
    'conexao-only'   => ['config' => '<?php ', 'conexao' => '<?php $LOADMYSQL=new FakeMysqli("conexao");', 'global' => null, 'want' => 'conexao'],
    'config-loadmy'  => ['config' => '<?php $LOADMYSQL=new FakeMysqli("config-local");', 'conexao' => null, 'global' => null, 'want' => 'config-local'],
    'nothing'        => ['config' => '<?php ', 'conexao' => null, 'global' => null, 'want' => null],
];
$failed = 0;
foreach ($cases as $name => $case) {
    $root = sys_get_temp_dir() . '/addon-conn-' . bin2hex(random_bytes(6));
    mkdir("$root/admin", 0700, true); mkdir("$root/include", 0700, true);
    file_put_contents("$root/admin/config.php", $case['config']);
    if ($case['conexao'] !== null) file_put_contents("$root/include/conexao.php", $case['conexao']);
    $script = "$root/case.php";
    $prelude = $case['global'] ? '$' . $case['global'] . '=new FakeMysqli("global");' : '';
    file_put_contents($script, "<?php\nclass FakeMysqli extends mysqli { public \$tag; public function __construct(\$t=''){\$this->tag=\$t;} }\n$prelude\n"
        . str_replace('/opt/mk-auth', $root, $closure) . "\n\$c=\$connection();echo \$c instanceof mysqli?\$c->tag:'none';");
    $got = shell_exec(escapeshellarg(PHP_BINARY) . ' ' . escapeshellarg($script));
    array_map('unlink', glob("$root/*/*.php")); unlink($script); rmdir("$root/admin"); rmdir("$root/include"); rmdir($root);
    $want = $case['want'] ?? 'none';
    echo ($got === $want ? 'PASS' : 'FAIL') . " $name (got $got)\n";
    if ($got !== $want) $failed++;
}
exit($failed ? 1 : 0);
