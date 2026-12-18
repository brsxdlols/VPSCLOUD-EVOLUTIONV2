<?php
ob_start();include __DIR__.'/addons.class.php';ob_end_clean();
header('Content-Type: application/json; charset=utf-8');header('Cache-Control: no-store');header('X-Content-Type-Options: nosniff');
function update_reply($code,$value){http_response_code($code);echo json_encode($value,JSON_UNESCAPED_UNICODE);exit;}
if(session_status()!==PHP_SESSION_ACTIVE || (empty($_SESSION['mka_logado'])&&empty($_SESSION['MKA_Logado'])))update_reply(401,['error'=>'Entre novamente pelo MK-AUTH.']);
$login=$_SESSION['MKA_Usuario']??($_SESSION['MM_Usuario']??'');if(!is_string($login)||$login==='')update_reply(403,['error'=>'Usuario conectado nao identificado.']);
if(empty($_SESSION['evolution_update_csrf']))$_SESSION['evolution_update_csrf']=bin2hex(random_bytes(32));
$root='/var/lib/vpscloud-evolution-update';$status=is_file($root.'/status.json')?json_decode(file_get_contents($root.'/status.json'),true):null;
if(($_SERVER['REQUEST_METHOD']??'GET')==='GET' && isset($_GET['request_id'])){
 $id=$_GET['request_id'];if(!is_string($id)||!preg_match('/^[a-f0-9]{32}$/D',$id))update_reply(400,['error'=>'Pedido invalido.']);
 $result=$root.'/results/'.$id.'.json';
 if(is_file($result))$status=json_decode(file_get_contents($result),true);
 elseif(($status['request_id']??'')!==$id)$status=['request_id'=>$id,'phase'=>'queued','message'=>'Verificacao agendada. Aguarde...'];
}
if(($_SERVER['REQUEST_METHOD']??'GET')==='GET')update_reply(200,['server_time'=>time(),'csrf'=>$_SESSION['evolution_update_csrf'],'user'=>$login,'ready'=>is_dir($root.'/requests'),'status'=>$status?:['phase'=>'unavailable','message'=>'Atualize uma vez pelo instalador para habilitar esta funcao.']]);
if(($_SERVER['REQUEST_METHOD']??'')!=='POST')update_reply(405,['error'=>'Metodo nao permitido.']);
if(!is_string($_POST['csrf']??null)||!hash_equals($_SESSION['evolution_update_csrf'],$_POST['csrf']))update_reply(403,['error'=>'Sessao expirada. Abra a verificacao novamente.']);
$action=$_POST['action']??'';if(!in_array($action,['check','update'],true))update_reply(400,['error'=>'Acao invalida.']);
if(!is_dir($root.'/requests')||!is_writable($root.'/requests'))update_reply(503,['error'=>'Atualize uma vez pelo instalador para habilitar esta funcao.']);
if(in_array($status['phase']??'',['checking','updating'],true))update_reply(409,['error'=>'Uma operacao ja esta em andamento. Aguarde.']);
if(count(glob($root.'/requests/*.json'))>=5)update_reply(429,['error'=>'Existem pedidos aguardando. Aguarde a verificacao.']);
if(time()-(int)($_SESSION['evolution_update_last_request']??0)<10)update_reply(429,['error'=>'Aguarde alguns segundos antes de repetir.']);
$sha='';
if($action==='update'){
 if(($status['phase']??'')!=='available'||!preg_match('/^[a-f0-9]{40}$/D',$status['latest_sha']??''))update_reply(409,['error'=>'Verifique as atualizacoes antes de confirmar.']);
 if(($_POST['confirm']??'')!=='ATUALIZAR')update_reply(400,['error'=>'Confirme a atualizacao.']);
 $password=$_POST['password']??null;if(!is_string($password)||$password===''||strlen($password)>1024)update_reply(400,['error'=>'Informe sua senha do MK-AUTH.']);
 $connection=function(){$pick=function($scope){foreach(['conn','LOADMYSQL'] as $n)if(($scope[$n]??null) instanceof mysqli)return $scope[$n];return null;};if($c=$pick($GLOBALS))return $c;ob_start();include_once '/opt/mk-auth/admin/config.php';ob_end_clean();if($c=$pick(get_defined_vars())?:$pick($GLOBALS))return $c;if(defined('CONHOSTNAME')||is_file('/opt/mk-auth/include/conexao.php')){ob_start();include_once '/opt/mk-auth/include/conexao.php';ob_end_clean();if($c=$pick(get_defined_vars())?:$pick($GLOBALS))return $c;}return null;};
 $db=$connection();if(!($db instanceof mysqli))update_reply(503,['error'=>'Validacao de senha indisponivel.']);
 require_once __DIR__.'/reauth.php';
 try{$valid=evolution_reauth($login,$password,'/opt/mk-auth/dados/evolution/reauth',function($user)use($db){$q=$db->prepare('SELECT sha,ativo FROM sis_acesso WHERE login=? LIMIT 1');if(!$q)return null;$q->bind_param('s',$user);$q->execute();$q->bind_result($hash,$active);$found=$q->fetch();$q->close();return $found?['sha'=>$hash,'ativo'=>$active]:null;});}
 catch(Throwable $e){update_reply(429,['error'=>'Nao foi possivel validar agora. Aguarde e tente novamente.']);}
 if(!$valid)update_reply(403,['error'=>'Senha incorreta ou usuario desativado.']);
 $sha=$status['latest_sha'];
}
$id=bin2hex(random_bytes(16));$value=['id'=>$id,'actor'=>$login,'action'=>$action,'sha'=>$sha,'created_at'=>time()];
$file=@fopen($root.'/requests/'.$id.'.json','x');if(!$file)update_reply(503,['error'=>'Nao foi possivel registrar o pedido.']);
$raw=json_encode($value);$written=fwrite($file,$raw);fclose($file);if($written!==strlen($raw)){@unlink($root.'/requests/'.$id.'.json');update_reply(503,['error'=>'Pedido incompleto. Tente novamente.']);}
$_SESSION['evolution_update_last_request']=time();update_reply(202,['request_id'=>$id,'message'=>$action==='check'?'Verificacao agendada. Aguarde...':'Atualizacao agendada. Aguarde...']);
