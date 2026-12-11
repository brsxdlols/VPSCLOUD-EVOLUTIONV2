<?php
if(getenv('GITHUB_ACTIONS')!=='true' || getenv('VPSCLOUD_CI_WEB_TEST')!=='1')exit(1);
$tmp=sys_get_temp_dir().'/receipt-replay-'.bin2hex(random_bytes(6));mkdir($tmp,0770);putenv('RECIBO_DATA_DIR='.$tmp);
$code=file_get_contents(__DIR__.'/../addon/Recibo_Evolution/common.php');$code=str_replace('function recibo_http(', 'function unused_recibo_http(', $code);file_put_contents($tmp.'/common.php',$code);require $tmp.'/common.php';
$GLOBALS['test_send_count']=0;$GLOBALS['test_ambiguous']=false;
function recibo_http($s,$path,$payload=null){if($payload===null)return array('http'=>200,'error'=>0,'body'=>array('instance'=>array('state'=>'open')));$GLOBALS['test_send_count']++;return $GLOBALS['test_ambiguous']?array('http'=>0,'error'=>28,'body'=>null):array('http'=>201,'error'=>0,'body'=>array('key'=>array('id'=>'fixture-id')));}
function verify($v,$message){if(!$v)throw new Exception($message);}
$d=new mysqli('127.0.0.1','root','ci-db-only','mkradius',3307);mysqli_report(MYSQLI_REPORT_ERROR|MYSQLI_REPORT_STRICT);
$d->query('CREATE TABLE brl_pago(id INT PRIMARY KEY,data DATETIME,login VARCHAR(64),datapag DATETIME,datavenc DATE,valor DECIMAL(10,2),valorpag DECIMAL(10,2),coletor VARCHAR(64),formapag VARCHAR(32),envio INT)');
$d->query('CREATE TABLE sis_cliente(login VARCHAR(64),nome VARCHAR(64),celular VARCHAR(32),cpf_cnpj VARCHAR(32),zap VARCHAR(8),cli_ativado VARCHAR(8))');
$d->query('CREATE TABLE vpscloud_recibo_delivery(queue_id INT PRIMARY KEY,status INT,http_code INT,message_id VARCHAR(128),updated_at DATETIME)');
$d->query("INSERT INTO sis_cliente VALUES('fixture','Example','5511999999999','000','sim','s')");
foreach(array(1=>0,2=>1,3=>2,4=>3,5=>4,6=>0,7=>0) as $id=>$state){$when=$id===6?'NOW()-INTERVAL 25 HOUR':($id===7?'NOW()+INTERVAL 1 HOUR':'NOW()-INTERVAL 1 HOUR');$d->query("INSERT INTO brl_pago VALUES($id,NOW(),'fixture',$when,CURDATE(),10,10,'fixture','PIX',$state)");}
$job=recibo_replay24_snapshot($d);verify($job['ids']===array(1,4,5),'Only unsent last24 rolling window, excluding accepted, ambiguous, older and future');verify(recibo_replay24_start($d,$job)===3,'Queue created');
$s=recibo_defaults();$s['token']='fixture';$s['receipts_enabled']=false;$s['enabled']=false;recibo_save($s);recibo_run($d,false);verify($GLOBALS['test_send_count']===0,'Master disabled must stop recovery');
$s['receipts_enabled']=true;$s['enabled']=true;recibo_save($s);
for($n=0;$n<3;$n++){if(is_file($tmp.'/last-run'))unlink($tmp.'/last-run');$result=recibo_run($d,false);verify($result['sent']===1,'One recovered receipt per execution');}
verify($GLOBALS['test_send_count']===3,'Only three eligible receipts sent');verify(!is_file($tmp.'/replay-24h.json'),'Recovery completed');
verify((int)$d->query('SELECT envio FROM brl_pago WHERE id=2')->fetch_assoc()['envio']===1,'Accepted unchanged');verify((int)$d->query('SELECT envio FROM brl_pago WHERE id=3')->fetch_assoc()['envio']===2,'Uncertain unchanged');
$d->query("INSERT INTO brl_pago VALUES(8,NOW(),'fixture',NOW(),CURDATE(),10,10,'fixture','PIX',0)");$job=recibo_replay24_snapshot($d);recibo_replay24_start($d,$job);$GLOBALS['test_ambiguous']=true;unlink($tmp.'/last-run');recibo_run($d,false);verify((int)$d->query('SELECT envio FROM brl_pago WHERE id=8')->fetch_assoc()['envio']===2,'Ambiguous attempt requires review');verify(!in_array(8,recibo_replay24_snapshot($d)['ids'],true),'Never auto retry ambiguous delivery');
$job=array('ids'=>array(6),'from'=>time()-86400,'until'=>time());recibo_replay24_start($d,$job);$before=(int)$d->query('SELECT COUNT(*) AS n FROM brl_pago')->fetch_assoc()['n'];recibo_discard_pending($d,'all');verify(!is_file($tmp.'/replay-24h.json'),'Clear cancels recovery');verify((int)$d->query('SELECT COUNT(*) AS n FROM brl_pago')->fetch_assoc()['n']===$before,'Clear preserves all history');
foreach(glob($tmp.'/*') as $file)unlink($file);rmdir($tmp);echo "PASS rolling 24h recovery, per-run pacing, master pause, accepted/ambiguous exclusions and clear preserving history; fake transport only.\n";
