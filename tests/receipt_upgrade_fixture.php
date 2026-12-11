<?php
if(getenv('GITHUB_ACTIONS')!=='true' || getenv('VPSCLOUD_CI_WEB_TEST')!=='1')exit(1);
mysqli_report(MYSQLI_REPORT_ERROR|MYSQLI_REPORT_STRICT);$d=new mysqli('127.0.0.1','root','ci-db-only','',3307);$d->query('CREATE DATABASE receipt_upgrade_fixture');$d->select_db('receipt_upgrade_fixture');
$d->query('CREATE TABLE sis_lanc(id INT,login VARCHAR(64),status VARCHAR(16),coletor VARCHAR(64),datavenc DATE,datapag DATETIME,valor DECIMAL(10,2),valorpag DECIMAL(10,2),formapag VARCHAR(32))');
$d->query('CREATE TABLE sis_cliente(login VARCHAR(64),nome VARCHAR(64),celular VARCHAR(32),cpf_cnpj VARCHAR(32),zap VARCHAR(8),cli_ativado VARCHAR(8))');$d->query('CREATE TABLE sis_opcao(nome VARCHAR(64),valor VARCHAR(255))');$d->query("INSERT INTO sis_opcao VALUES('wapp_servidor','evolution2_api')");
$d->query("CREATE USER 'vpscloud_recibo'@'localhost' IDENTIFIED BY 'ci-orphan-only'");
$tmp=sys_get_temp_dir().'/receipt-upgrade-'.bin2hex(random_bytes(6));mkdir($tmp,0770);$data=$tmp.'/data';mkdir($data);$backup=$tmp.'/backup';mkdir($backup);
$payload=array('database'=>array('host'=>'127.0.0.1:3307','user'=>'root','password'=>'ci-db-only','name'=>'receipt_upgrade_fixture'),'backup'=>$backup,'data'=>$data);file_put_contents($tmp.'/input.json',json_encode($payload));
// The disposable DB is reached through Docker NAT, so this fixture-only account uses %.
$d->query("CREATE USER 'vpscloud_recibo_aabbccddeeff'@'%' IDENTIFIED BY 'ci-runtime-only'");$d->query("GRANT ALL ON receipt_upgrade_fixture.* TO 'vpscloud_recibo_aabbccddeeff'@'%'");
$existing=array('host'=>'127.0.0.1:3307','user'=>'vpscloud_recibo_aabbccddeeff','password'=>'ci-runtime-only','name'=>'receipt_upgrade_fixture');file_put_contents($data.'/database.php','<?php return '.var_export($existing,true).';');
$setup=__DIR__.'/../addon/setup.php';$command=escapeshellarg(PHP_BINARY).' '.escapeshellarg($setup).' '.escapeshellarg($tmp.'/input.json').' 2>&1';
exec($command,$output,$status);if($status)throw new Exception('First setup failed: '.implode(' ',$output));$first=include($data.'/database.php');if($first!==$existing)throw new Exception('Existing generated account must be preserved');
$output=array();exec($command,$output,$status);if($status)throw new Exception('Repeated setup failed: '.implode(' ',$output));$second=include($data.'/database.php');if($first!==$second)throw new Exception('Update changed credentials');
$q=$d->query('SELECT nome,valor FROM vpscloud_recibo_whatsapp LIMIT 0');if(!$q)throw new Exception('Empty view probe failed');$q=$d->query("SELECT nome FROM vpscloud_recibo_whatsapp WHERE nome='libzap'");if($q->num_rows!==0)throw new Exception('Fixture should omit libzap');
$d->query('DROP DATABASE receipt_upgrade_fixture');foreach(array('localhost','127.0.0.1','%') as $host)$d->query("DROP USER IF EXISTS '".$first['user']."'@'".$host."'");$d->query("DROP USER 'vpscloud_recibo'@'localhost'");foreach(glob($data.'/*') as $f)unlink($f);foreach(glob($backup.'/*') as $f)unlink($f);rmdir($data);rmdir($backup);unlink($tmp.'/input.json');rmdir($tmp);echo "PASS cloned reinstall account survives repeated setup; native view without libzap accepted.\n";
