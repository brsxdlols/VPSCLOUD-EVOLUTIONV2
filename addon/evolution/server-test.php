<?php
ob_start();include __DIR__.'/addons.class.php';ob_end_clean();
$active=session_status()===PHP_SESSION_ACTIVE && (!empty($_SESSION['mka_logado']) || !empty($_SESSION['MKA_Logado']));
if(!$active){http_response_code(401);exit('Entre novamente pelo MK-AUTH.');}
define('VPSCLOUD_SERVER_TEST_MEDIA',true);require_once __DIR__.'/test-media.php';
header('Cache-Control: no-store');header('X-Content-Type-Options: nosniff');
if(empty($_SESSION['evolution_send_test_csrf']))$_SESSION['evolution_send_test_csrf']=bin2hex(random_bytes(32));
function evolution_test_reply($code,$data){http_response_code($code);header('Content-Type: application/json; charset=utf-8');echo json_encode($data,JSON_UNESCAPED_UNICODE);exit;}
function evolution_test_native($config,$includeBrand=false){
 $connection=function(){$pick=function($scope){foreach(['conn','LOADMYSQL'] as $n)if(($scope[$n]??null) instanceof mysqli)return $scope[$n];return null;};if($c=$pick($GLOBALS))return $c;ob_start();include_once '/opt/mk-auth/admin/config.php';ob_end_clean();if($c=$pick(get_defined_vars())?:$pick($GLOBALS))return $c;if(defined('CONHOSTNAME')||is_file('/opt/mk-auth/include/conexao.php')){ob_start();include_once '/opt/mk-auth/include/conexao.php';ob_end_clean();if($c=$pick(get_defined_vars())?:$pick($GLOBALS))return $c;}return null;};$db=$connection();
 if(!($db instanceof mysqli))throw new RuntimeException('Configuracao do MK-AUTH indisponivel.');
 $q=$db->query("SELECT nome,valor FROM sis_opcao WHERE nome IN ('wapp_servidor','wapp_host','wapp_login','wapp_pass','libzap')");
 if(!$q)throw new RuntimeException('Nao foi possivel consultar o servidor WhatsApp.');
 $s=[];while($row=$q->fetch_assoc())$s[$row['nome']]=$row['valor'];
 $v2=($s['wapp_servidor']??'')==='evolution2_api'||(($s['wapp_servidor']??'')==='evolution_api'&&($s['libzap']??'')==='/opt/mk-auth/libs/ZAP/evolution2.php');
 $host=trim($s['wapp_host']??'');$url=parse_url(strpos($host,'://')===false?'http://'.$host:$host);$installed=parse_url('http://'.($config['address']??''));
 if(!$v2)throw new RuntimeException('Selecione Evolution2 API no servidor WhatsApp e clique em Gravar.');
 if(!$url||!$installed||($url['scheme']??'')!=='http'||isset($url['user'])||isset($url['pass'])||isset($url['query'])||isset($url['fragment'])||!in_array($url['host']??'',['127.0.0.1','localhost',$installed['host']??''],true)||(int)($url['port']??80)!==(int)$config['port']||!in_array($url['path']??'',['','/'],true))throw new RuntimeException('Este teste atende a Evolution local. Confira o endereco e grave o servidor WhatsApp.');
 if(empty($s['wapp_login'])||empty($s['wapp_pass']))throw new RuntimeException('Grave a instancia e a chave antes de testar.');
 if($includeBrand){$brand=$db->query("SELECT nome FROM sis_provedor LIMIT 1");$s['_provider_name']=$brand?($brand->fetch_assoc()['nome']??'Provedor'):'Provedor';}
 return $s;
}
function evolution_test_request($config,$native,$path,$payload=null){
 $ch=curl_init('http://127.0.0.1:'.$config['port'].$path);
 curl_setopt_array($ch,[CURLOPT_RETURNTRANSFER=>true,CURLOPT_CONNECTTIMEOUT=>3,CURLOPT_TIMEOUT=>25,CURLOPT_FOLLOWLOCATION=>false,CURLOPT_PROXY=>'',CURLOPT_HTTPHEADER=>['Content-Type: application/json','apikey: '.$native['wapp_pass']]]);
 if($payload!==null){curl_setopt($ch,CURLOPT_POST,true);curl_setopt($ch,CURLOPT_POSTFIELDS,json_encode($payload));}
 $raw=curl_exec($ch);$code=(int)curl_getinfo($ch,CURLINFO_HTTP_CODE);$error=curl_errno($ch);curl_close($ch);
 return ['http'=>$code,'error'=>$error,'body'=>is_string($raw)?json_decode($raw,true):null];
}
if(($_SERVER['REQUEST_METHOD']??'GET')==='POST'){
 if(!is_string($_POST['csrf']??null)||!hash_equals($_SESSION['evolution_send_test_csrf'],$_POST['csrf']))evolution_test_reply(403,['error'=>'Sessao expirada. Reabra o teste.']);
 $kind=$_POST['test_type']??'text';if(!is_string($kind)||!in_array($kind,['text','image','billing_pdf'],true))evolution_test_reply(400,['error'=>'Tipo de teste invalido.']);
 $phone=$_POST['phone']??'';
 if(!is_string($phone)||!preg_match('/^[0-9 +()\-]+$/D',$phone))evolution_test_reply(400,['error'=>'Informe o numero com DDI 55 e DDD.']);
 $phone=preg_replace('/\D/','',$phone);
 if(preg_match('/^[1-9][0-9]{9,10}$/D',$phone))$phone='55'.$phone;
 if(!preg_match('/^55[1-9][0-9]{9,10}$/D',$phone))evolution_test_reply(400,['error'=>'Informe o numero com DDI 55 e DDD.']);
 if(time()-(int)($_SESSION['evolution_send_test_last']??0)<60)evolution_test_reply(429,['error'=>'Aguarde 60 segundos antes de repetir o teste.']);
 try{
  $config=json_decode(@file_get_contents('/opt/mk-auth/dados/evolution/bridge.json'),true);
  if(!is_array($config)||empty($config['port'])||!is_int($config['port'])||$config['port']<1||$config['port']>65535||!function_exists('curl_init'))throw new RuntimeException('Atualize o addon Evolution para habilitar o teste.');
  $native=evolution_test_native($config,$kind!=='text');$tests=evolution_server_test_messages($kind,$phone,$native['_provider_name']??'Provedor');$_SESSION['evolution_send_test_last']=time();session_write_close();
  $path=rawurlencode(rawurldecode($native['wapp_login']));$health=evolution_test_request($config,$native,'/instance/connectionState/'.$path);
  if($health['http']!==200||($health['body']['instance']['state']??'')!=='open')throw new RuntimeException('Instancia desconectada, conectando ou API indisponivel. Nenhum teste enviado.');
  $accepted=0;
  foreach($tests as $test){
   $r=evolution_test_request($config,$native,'/message/'.$test['route'].'/'.$path,$test['payload']);
   if(!$r['error']&&in_array($r['http'],[200,201],true)&&!empty($r['body']['key']['id'])){$accepted++;continue;}
   if($accepted)throw new RuntimeException('Logo com a mensagem aceita pela API, mas o envio do PDF nao foi confirmado. Confira o WhatsApp antes de repetir; nao houve reenvio automatico.');
   break;
  }
  if($accepted===count($tests))evolution_test_reply(200,['message'=>$kind==='billing_pdf'?'Teste aceito pela API: logo com a mensagem e, em seguida, PDF separado. Confira a chegada no numero informado; aceite nao comprova entrega.':'Teste aceito pela API. Confira a chegada no numero informado; aceite nao comprova entrega.']);
  $message=$r['body']['response']['message']??null;
  if($message==='Connection Closed'||(is_array($message)&&in_array('Connection Closed',$message,true)))throw new RuntimeException('A sessao WhatsApp fechou durante o envio, mesmo aparecendo conectada. Verifique conflitos de sessao no Evolution.');
  if(!$r['error']&&$r['http']>=400&&$r['http']<500&&$r['http']!==408)throw new RuntimeException('Teste recusado pela API. Confira a instancia, a chave e o numero.');
  throw new RuntimeException('Resultado incerto. Confira o WhatsApp antes de repetir; nao houve reenvio automatico.');
 }catch(Throwable $e){evolution_test_reply(400,['error'=>$e instanceof RuntimeException?$e->getMessage():'Falha ao executar o teste. Confira a configuracao do servidor WhatsApp.']);}
}
if(($_SERVER['REQUEST_METHOD']??'GET')!=='GET'){http_response_code(405);exit;}
if(isset($_GET['csrf']))evolution_test_reply(200,['csrf'=>$_SESSION['evolution_send_test_csrf']]);
?><!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Teste do servidor WhatsApp</title><style>body{font:16px Arial,sans-serif;background:#f5f8fb;color:#263b4b;margin:0;padding:24px;box-sizing:border-box}main{max-width:600px;background:white;padding:24px;margin:auto;border:1px solid #d7e1e8;border-radius:10px}label,input,select,button{display:block;margin-top:16px}input,select{box-sizing:border-box;width:100%;padding:12px;border:1px solid #b9cbd9;border-radius:5px;font-size:16px}button,a{background:#209cee;color:white;border:0;border-radius:5px;padding:12px;text-decoration:none;cursor:pointer}p{line-height:1.5}button:disabled{opacity:.6}a{display:inline-block;margin-top:16px}</style></head><body><main><h1>Teste do servidor WhatsApp</h1><p>Usa o servidor, a instancia e a chave ja gravados no MK-AUTH. Escolha texto, logo ou cobrança com mensagem na imagem e PDF separado. O PDF não tem valor para pagamento e não cria títulos nem altera a fila.</p><form id="test-form"><label for="test-type">Tipo de teste</label><select id="test-type" name="test_type"><option value="text">Mensagem de texto</option><option value="image">Imagem da logo do provedor</option><option value="billing_pdf">Cobrança: logo com mensagem + PDF separado</option></select><label for="phone">Seu numero de teste</label><input id="phone" name="phone" type="tel" inputmode="tel" placeholder="55 + DDD + numero" required maxlength="25"><input type="hidden" name="csrf" value="<?=htmlspecialchars($_SESSION['evolution_send_test_csrf'],ENT_QUOTES,'UTF-8')?>"><button id="send" type="submit">Enviar mensagem de teste</button></form><p id="result" role="status"></p><a href="/admin/conf_zap_serv.hhvm">Voltar ao servidor WhatsApp</a></main><script>
document.getElementById('test-form').onsubmit=async function(event){event.preventDefault();const button=document.getElementById('send'),result=document.getElementById('result');button.disabled=true;result.textContent='Enviando teste...';try{const r=await fetch(location.pathname,{method:'POST',credentials:'same-origin',headers:{'Content-Type':'application/x-www-form-urlencoded'},body:new URLSearchParams(new FormData(this))});let data;try{data=await r.json();}catch{throw Error('Resposta invalida ou sessao expirada. Reabra o teste.');}result.textContent=data.message||data.error||'Confira o numero antes de repetir.';}catch(error){result.textContent='Resultado incerto: '+error.message+' Confira o WhatsApp antes de repetir.';}finally{button.disabled=false;}};
</script></body></html>
