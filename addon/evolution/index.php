<?php
$global=isset($_GET['globalkey']);
$photo=isset($_GET['titlephoto']);
$picker=isset($_GET['instances'])||$global||$photo;
if($picker){
 header('Content-Type: application/json; charset=utf-8');header('Cache-Control: no-store');header('X-Content-Type-Options: nosniff');
 register_shutdown_function(function(){if(!defined('EVOLUTION_PICKER_READY')){while(ob_get_level())ob_end_clean();http_response_code(401);echo json_encode(['error'=>'Entre novamente pelo MK-AUTH.']);}});
}
ob_start();
include __DIR__.'/addons.class.php';
ob_end_clean();
if($picker)define('EVOLUTION_PICKER_READY',true);
function picker_reply($code,$body){header('Content-Type: application/json; charset=utf-8');header('Cache-Control: no-store');http_response_code($code);echo json_encode($body,JSON_UNESCAPED_UNICODE);exit;}
if($picker && (session_status()!==PHP_SESSION_ACTIVE || (empty($_SESSION['mka_logado']) && empty($_SESSION['MKA_Logado']))))picker_reply(401,['error'=>'Entre novamente pelo MK-AUTH.']);
if(session_status()!==PHP_SESSION_ACTIVE || (empty($_SESSION['mka_logado']) && empty($_SESSION['MKA_Logado']))){http_response_code(401);exit('Entre pelo MK-AUTH para acessar a Evolution.');}
$config=json_decode(@file_get_contents('/opt/mk-auth/dados/evolution/bridge.json'),true);
if($photo){require_once __DIR__.'/title-photo.php';evolution_title_photo($config);}
if($global){
 if(!is_array($config)||empty($config['api_key']))picker_reply(503,['error'=>'Atualize o addon Evolution.']);
 $login=$_SESSION['MKA_Usuario']??'';if(!is_string($login)||$login==='')$login=$_SESSION['MM_Usuario']??'';
 if(!is_string($login)||$login==='')picker_reply(403,['error'=>'Usuario conectado nao identificado. Entre novamente no MK-AUTH.']);
 if(empty($_SESSION['evolution_key_csrf']))$_SESSION['evolution_key_csrf']=bin2hex(random_bytes(32));
 if(($_SERVER['REQUEST_METHOD']??'GET')==='GET')picker_reply(200,['csrf'=>$_SESSION['evolution_key_csrf'],'user'=>$login]);
 if(($_SERVER['REQUEST_METHOD']??'')!=='POST')picker_reply(405,['error'=>'Metodo nao permitido.']);
 if(!is_string($_POST['csrf']??null)||!hash_equals($_SESSION['evolution_key_csrf'],$_POST['csrf']))picker_reply(403,['error'=>'Sessao expirada. Abra a confirmacao novamente.']);
 $password=$_POST['password']??null;
 if(!is_string($password)||$password===''||strlen($password)>1024)picker_reply(400,['error'=>'Informe sua senha do MK-AUTH.']);
 // Reuse MK-AUTH's configured connection; never copy database credentials.
 $connection=function(){$pick=function($scope){foreach(['conn','LOADMYSQL'] as $n)if(($scope[$n]??null) instanceof mysqli)return $scope[$n];return null;};if($c=$pick($GLOBALS))return $c;ob_start();include_once '/opt/mk-auth/admin/config.php';ob_end_clean();if($c=$pick(get_defined_vars())?:$pick($GLOBALS))return $c;if(defined('CONHOSTNAME')||is_file('/opt/mk-auth/include/conexao.php')){ob_start();include_once '/opt/mk-auth/include/conexao.php';ob_end_clean();if($c=$pick(get_defined_vars())?:$pick($GLOBALS))return $c;}return null;};
 $conn=$connection();
 if(!($conn instanceof mysqli))picker_reply(503,['error'=>'Validacao de senha indisponivel nesta versao do MK-AUTH.']);
 require_once __DIR__.'/reauth.php';
 try{
  $valid=evolution_reauth($login,$password,'/opt/mk-auth/dados/evolution/reauth',function($user)use($conn){
   $stmt=$conn->prepare('SELECT sha,ativo FROM sis_acesso WHERE login = ? LIMIT 1');
   if(!$stmt)throw new RuntimeException('Validacao de senha indisponivel.',503);
   $stmt->bind_param('s',$user);if(!$stmt->execute()){ $stmt->close();throw new RuntimeException('Validacao de senha indisponivel.',503); }
   $stmt->bind_result($hash,$active);$found=$stmt->fetch();$stmt->close();return $found?['sha'=>$hash,'ativo'=>$active]:null;
  });
 }catch(RuntimeException $error){unset($password,$_POST['password']);picker_reply($error->getCode()===429?429:503,['error'=>$error->getCode()===429?$error->getMessage():'Nao foi possivel validar a senha no MK-AUTH.']);}
 unset($password,$_POST['password']);
 if(!$valid)picker_reply(403,['error'=>'Senha incorreta ou usuario desativado.']);
 picker_reply(200,['key'=>$config['api_key']]);
}
if($picker){
 if(!is_array($config)||empty($config['api_key'])||empty($config['port'])||!is_int($config['port'])||$config['port']<1||$config['port']>65535)picker_reply(503,['error'=>'Atualize o addon Evolution para habilitar a lista.']);
 $method=$_SERVER['REQUEST_METHOD']??'GET';
 if($method!=='GET'&&$method!=='POST')picker_reply(405,['error'=>'Metodo nao permitido.']);
 if(empty($_SESSION['evolution_picker_csrf']))$_SESSION['evolution_picker_csrf']=bin2hex(random_bytes(32));
 $csrf=$_SESSION['evolution_picker_csrf'];
 if($method==='POST'&&!hash_equals($csrf,(string)($_POST['csrf']??'')))picker_reply(403,['error'=>'Sessao do seletor expirada. Abra a lista novamente.']);
 session_write_close();
 $url='http://127.0.0.1:'.$config['port'].'/instance/fetchInstances';
 if(function_exists('curl_init')){
  $ch=curl_init($url);curl_setopt_array($ch,[CURLOPT_RETURNTRANSFER=>true,CURLOPT_CONNECTTIMEOUT=>3,CURLOPT_TIMEOUT=>8,CURLOPT_FOLLOWLOCATION=>false,CURLOPT_PROXY=>'',CURLOPT_HTTPHEADER=>['apikey: '.$config['api_key']]]);$raw=curl_exec($ch);$status=curl_getinfo($ch,CURLINFO_HTTP_CODE);curl_close($ch);
 }else{
  $ctx=stream_context_create(['http'=>['method'=>'GET','header'=>'apikey: '.$config['api_key']."\r\n",'timeout'=>8,'follow_location'=>0,'ignore_errors'=>true]]);$raw=@file_get_contents($url,false,$ctx);$status=isset($http_response_header[0])&&preg_match('/^HTTP\/\S+ 200 /',$http_response_header[0])?200:0;
 }
 $rows=is_string($raw)?json_decode($raw,true):null;
 if($status!==200||!is_array($rows))picker_reply(502,['error'=>'Nao foi possivel consultar a Evolution local. Verifique Docker e API.']);
 $instances=[];
 foreach($rows as $row){
  if(!is_array($row)||!isset($row['name'])||!is_string($row['name']))continue;
  if(($row['integration']??'WHATSAPP-BAILEYS')!=='WHATSAPP-BAILEYS')continue;
  $state=$row['connectionStatus']??'unknown';
  if($method==='POST'&&$row['name']===($_POST['name']??'')){
   if(empty($row['token'])||!is_string($row['token']))picker_reply(409,['error'=>'A API nao disponibilizou a chave desta instancia.']);
   picker_reply(200,['address'=>$config['address'],'name'=>$row['name'],'token'=>$row['token'],'state'=>$state]);
  }
  $instances[]=['name'=>$row['name'],'state'=>$state];
 }
 if($method==='POST')picker_reply(404,['error'=>'Instancia nao encontrada. Atualize a lista.']);
 picker_reply(200,['instances'=>$instances,'csrf'=>$csrf]);
}
if(!is_array($config)||!preg_match('/^[a-f0-9]{64}$/',$config['secret']??'')){http_response_code(503);exit('Addon ainda nao configurado. Execute o instalador.');}
$expiry=(string)(time()+180);$nonce=bin2hex(random_bytes(16));$token=$expiry.'.'.$nonce;
$token.='.'.hash_hmac('sha256',$token,$config['secret']);
$secure=!empty($_SERVER['HTTPS'])&&$_SERVER['HTTPS']!=='off';
header('Set-Cookie: vpscloud_evolution_bridge='.$token.'; Max-Age=180; Path=/admin/addons/evolution/; HttpOnly; SameSite=Strict'.($secure?'; Secure':''),false);
header('Cache-Control: no-store');header('X-Frame-Options: SAMEORIGIN');
if(isset($_GET['refresh'])){header('Content-Type: application/json');echo '{"ok":true}';exit;}
$view=($_GET['view']??'')==='monitor'?'monitor/':'manager/';
session_write_close();
?><!doctype html><html lang="pt-BR" class="has-navbar-fixed-top"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Evolution · MK-AUTH</title><link rel="stylesheet" href="../../estilos/mk-auth.css"><script src="../../scripts/jquery.js"></script><script src="../../scripts/mk-auth.js"></script><style>
.evolution-addon{padding:22px 16px}.evolution-addon h1{font-size:22px;font-weight:600;margin:0 0 14px}
nav.evolution-tabs{display:flex;gap:10px;flex-wrap:wrap;align-items:center;margin:12px 0}
.evolution-tabs>a,.evolution-tabs>button,.evolution-dialog button{box-sizing:border-box;display:inline-flex;align-items:center;justify-content:center;min-height:40px;margin:0;padding:10px 16px;border:1px solid #12815f;border-radius:6px;background:#12815f;color:#fff;text-decoration:none;font:600 14px/20px Arial,sans-serif;cursor:pointer;appearance:none;box-shadow:none}
.evolution-tabs>a:hover,.evolution-tabs>button:hover,.evolution-dialog button:hover{background:#0c694d;color:#fff}
.evolution-tabs>:focus-visible,.evolution-dialog button:focus-visible{outline:3px solid #78c7b0;outline-offset:2px}
.evolution-dialog button:disabled{opacity:.6;cursor:wait}
.evolution-addon iframe{width:100%;height:calc(100vh - 230px);min-height:600px;border:0;border-radius:8px;background:#08120f}.evolution-addon p{margin:8px 0;color:#395469}#session-error{color:#a42c28;font-weight:bold}
.evolution-dialog{box-sizing:border-box;width:480px;max-width:calc(100vw - 32px);padding:24px;border:1px solid #c4d4df;border-radius:12px;background:#fff;color:#183347;font:14px/1.5 Arial,sans-serif;box-shadow:0 16px 48px #10283b33}
.evolution-dialog::backdrop{background:#10283b66}.evolution-dialog h2{font-size:20px;font-weight:700;line-height:1.3;margin:0 0 12px}.evolution-dialog p{margin:0 0 20px}.evolution-dialog form{margin:0}.evolution-dialog label{font-size:14px;font-weight:600}.evolution-dialog input{box-sizing:border-box;display:block;width:100%;height:44px;margin:8px 0 0;padding:10px 12px;border:1px solid #aabfce;border-radius:6px;background:#fff;color:#183347;font:16px/22px Arial,sans-serif}.evolution-dialog input:focus{outline:2px solid #55b99c;outline-offset:1px}.evolution-dialog input[readonly]{font:14px/22px monospace;background:#f2f7f5}.evolution-dialog [hidden]{display:none!important}.evolution-actions{display:flex;gap:10px;justify-content:flex-end;flex-wrap:wrap;margin-top:22px}.evolution-dialog button.evolution-secondary{background:#fff;color:#294b60;border-color:#b7cad7}.evolution-dialog button.evolution-secondary:hover{background:#edf4f7}.evolution-key-result button{margin-top:12px}
@media(max-width:520px){.evolution-tabs>a,.evolution-tabs>button{flex:1 1 190px}.evolution-dialog{padding:20px}.evolution-actions button{flex:1 1 100%}}

html,body{height:100%;overflow:hidden!important}html.has-navbar-fixed-top{padding-top:0!important}
.evolution-addon{position:fixed;inset:0;z-index:10000;box-sizing:border-box;height:100vh;height:100dvh;padding:0!important;display:flex;flex-direction:column;min-width:0;background:#fff}
.evolution-shell-header{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:10px 14px}.evolution-shell-header h1{font-size:18px;margin:0}
.evolution-home{color:#294b60;text-decoration:none}.evolution-home:hover{text-decoration:underline}.evolution-header-actions{display:flex;gap:8px;align-items:center}.evolution-back{display:inline-flex;align-items:center;min-height:36px;padding:8px 12px;border-radius:6px;background:#209cee;color:white;font:600 14px Arial,sans-serif;text-decoration:none;box-sizing:border-box}.evolution-back:hover{background:#1686ca;color:white}.evolution-back-short{display:none}.evolution-tabs>.evolution-back{background:#209cee;border-color:#209cee}.evolution-tabs>.evolution-back:hover{background:#1686ca;border-color:#1686ca}
.evolution-menu-toggle{display:none;border:1px solid #12815f;border-radius:6px;background:#12815f;color:#fff;padding:8px 14px;font:600 14px Arial,sans-serif}
.evolution-addon nav.evolution-tabs{flex:none;margin:0;padding:0 14px 10px;gap:8px}.evolution-tabs>a,.evolution-tabs>button{min-width:0;font-size:14px}
.evolution-addon iframe{display:block;flex:1 1 0;width:100%;height:0;min-height:0;min-width:0;border:0;border-radius:0;margin:0}
.evolution-addon>.evolution-intro{display:none}.evolution-addon>#session-error:empty{display:none}.evolution-addon>#session-error{padding:0 14px;margin:0}
@media(max-width:767px),(max-height:500px){.evolution-back-long{display:none}.evolution-back-short{display:inline}.evolution-shell-header h1{font-size:16px}.evolution-back{padding:8px;font-size:12px}.evolution-menu-toggle{display:block}.evolution-addon nav.evolution-tabs{display:none}.evolution-addon.evolution-menu-open nav.evolution-tabs{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));max-height:45vh;overflow-y:auto}.evolution-tabs>a,.evolution-tabs>button{flex:initial;min-height:42px;padding:8px;font-size:13px}.evolution-shell-header{padding-top:max(10px,env(safe-area-inset-top))}}
</style></head><body>
<?php include __DIR__.'/../../topo.php'; ?>
<main class="evolution-addon"><header class="evolution-shell-header"><h1><a class="evolution-home" href="?view=manager" aria-label="Início da Evolution">Evolution API</a></h1><div class="evolution-header-actions"><a class="evolution-back" href="../../index.hhvm" aria-label="Voltar ao MK-AUTH"><span class="evolution-back-long">Voltar ao MK-AUTH</span><span class="evolution-back-short">MK-AUTH</span></a><button type="button" class="evolution-menu-toggle" aria-controls="evolution-navigation" aria-expanded="false">Menu</button></div></header><nav id="evolution-navigation" class="evolution-tabs"><a href="?view=manager">Manager</a><a href="?view=monitor">Alertas Telegram</a><a href="../../conf_zap_serv.hhvm?vpscloud_evolution=1">Configurar servidor WhatsApp</a><button type="button" id="show-global-key">Ver chave global</button><button type="button" id="check-updates">Verificar atualizações</button></nav><p class="evolution-intro">Use a API Key Global para entrar no Manager e no monitor. O acesso usa o mesmo endereco web do MK-AUTH.</p><p id="session-error" role="alert"></p><iframe title="Evolution" src="app/<?php echo $view; ?>" referrerpolicy="same-origin"></iframe></main>
<script>
const shell=document.querySelector('.evolution-addon'),menuToggle=document.querySelector('.evolution-menu-toggle');
const exitLink=document.querySelector('.evolution-back'),navigation=document.getElementById('evolution-navigation'),headerActions=document.querySelector('.evolution-header-actions'),compactNavigation=matchMedia('(max-width:767px),(max-height:500px)');
function placeExitLink(){if(compactNavigation.matches)headerActions.insertBefore(exitLink,menuToggle);else navigation.prepend(exitLink);}
placeExitLink();if(compactNavigation.addEventListener)compactNavigation.addEventListener('change',placeExitLink);else compactNavigation.addListener(placeExitLink);
menuToggle.onclick=()=>{const open=shell.classList.toggle('evolution-menu-open');menuToggle.setAttribute('aria-expanded',String(open));};
const application=document.querySelector('iframe[title="Evolution"]');
function fitApplication(){try{
 const doc=application.contentDocument;if(!doc||doc.getElementById('evolution-page-fit'))return;
 const style=doc.createElement('style');style.id='evolution-page-fit';style.textContent="html,body{max-width:100%;overflow-x:clip}#root{min-width:0;max-width:100%}@media(max-width:767px){#root [class*=\"min-w-\"]{min-width:0!important}#root [class*=\"w-\"]{max-width:100%!important}#root [class*=\"grid-cols-\"]{grid-template-columns:minmax(0,1fr)!important}#root .justify-between{flex-wrap:wrap;gap:8px}#root footer{flex-wrap:wrap;overflow-wrap:anywhere}#root main{min-width:0;max-width:100%}#root .w-screen{width:100%}body{box-sizing:border-box;margin:0;padding:12px;width:100%}section{box-sizing:border-box;max-width:100%;padding:16px}input{max-width:100%;min-width:0}strong,h1,h2{overflow-wrap:anywhere}}@media(max-width:767px){html[data-evolution-instance-page],html[data-evolution-instance-page] body,html[data-evolution-instance-page] #root{height:auto!important;overflow-y:auto!important}html[data-evolution-instance-page] #root .h-screen{height:auto!important;overflow-y:visible!important}[data-evolution-instance-layout]{display:flex!important;flex-direction:column!important;height:auto!important;min-height:0!important;overflow:visible!important}[data-evolution-instance-menu]{display:none!important;position:static!important;inset:auto!important;width:100%!important;max-width:100%!important;height:auto!important;max-height:none!important;overflow:visible!important;flex:none!important}[data-evolution-instance-menu][data-open=true]{display:block!important}[data-evolution-instance-menu] .fixed,[data-evolution-instance-menu] .sticky{position:static!important;inset:auto!important}[data-evolution-instance-menu] [class*=overflow]{height:auto!important;max-height:none!important;overflow:visible!important}[data-evolution-instance-content]{margin-left:0!important;width:100%!important;max-width:100%!important;min-width:0!important;height:auto!important;overflow-y:visible!important}[data-evolution-instance-content] .overflow-y-auto,[data-evolution-instance-content] .overflow-y-scroll{height:auto!important;max-height:none!important;overflow-y:visible!important}[data-evolution-instance-toggle]{display:block!important;width:100%;padding:12px;margin:8px 0;border:1px solid #164638;border-radius:6px;background:#102f27;color:#6ce8bd;text-align:left;font:600 14px Arial}}[data-evolution-instance-toggle]{display:none}";doc.head.append(style);
 function adaptInstanceMenu(){
  if(!doc.defaultView.location.pathname.includes('/instance/'))return;
  const root=doc.getElementById('root');if(!root||root.querySelector('[data-evolution-instance-menu]'))return;
  const heading=Array.from(root.querySelectorAll('h1,h2,h3,h4,div,span')).find(el=>/^(Contacts|Contatos)$/.test(el.textContent.trim()));
  const entry=Array.from(root.querySelectorAll('a,button,div')).find(el=>/^(Dashboard|Painel)$/.test(el.textContent.trim()));
  if(!heading||!entry)return;
  let panel=null;
  for(let node=entry.parentElement;node&&node!==root;node=node.parentElement){if(node.contains(heading))break;if(Array.from(node.querySelectorAll('a,button,div')).some(el=>/^(Chat|Conversas)$/.test(el.textContent.trim())))panel=node;}
  if(!panel||!panel.parentElement.contains(heading))return;
  doc.documentElement.setAttribute('data-evolution-instance-page','');const layout=panel.parentElement;panel.setAttribute('data-evolution-instance-menu','');layout.setAttribute('data-evolution-instance-layout','');
  for(const child of layout.children)if(child!==panel&&child.contains(heading))child.setAttribute('data-evolution-instance-content','');
  const toggle=doc.createElement('button');toggle.type='button';toggle.textContent='Menu da instância';toggle.setAttribute('data-evolution-instance-toggle','');toggle.setAttribute('aria-expanded','false');
  toggle.onclick=()=>{const open=panel.getAttribute('data-open')!=='true';panel.setAttribute('data-open',String(open));toggle.setAttribute('aria-expanded',String(open));};
  panel.before(toggle);
 }
 let queued=false;new doc.defaultView.MutationObserver(()=>{if(!queued){queued=true;doc.defaultView.requestAnimationFrame(()=>{queued=false;adaptInstanceMenu();});}}).observe(doc.documentElement,{childList:true,subtree:true});
 adaptInstanceMenu();
}catch{}}
application.addEventListener('load',fitApplication);fitApplication();
</script>
<script>setInterval(async()=>{try{const r=await fetch('index.php?refresh=1',{credentials:'same-origin',cache:'no-store'});const o=await r.json();if(!r.ok||!o.ok)throw Error();}catch{document.getElementById('session-error').textContent='Sessao expirada. Entre novamente pelo MK-AUTH e reabra o addon.';}},90000);</script>
<script>
document.getElementById('show-global-key').onclick=async function(){
 if(document.querySelector('.evolution-dialog'))return;
 const dialog=document.createElement('dialog');dialog.className='evolution-dialog';dialog.setAttribute('aria-label','Ver chave global');
 const title=document.createElement('h2');title.textContent='Ver chave global';
 const message=document.createElement('p');message.setAttribute('role','status');message.textContent='Confirmando sua sessão…';
 const form=document.createElement('form');form.id='evolution-key-form';const label=document.createElement('label');label.textContent='Sua senha do MK-AUTH';
 const password=document.createElement('input');password.type='password';password.autocomplete='current-password';password.required=true;label.append(password);
 const submit=document.createElement('button');submit.type='submit';submit.setAttribute('form',form.id);submit.disabled=true;submit.textContent='Confirmar e mostrar';form.onsubmit=event=>event.preventDefault();
 const result=document.createElement('div');result.className='evolution-key-result';const key=document.createElement('input');key.readOnly=true;key.setAttribute('aria-label','Chave global');
 const copy=document.createElement('button');copy.type='button';copy.textContent='Copiar chave';copy.onclick=async()=>{try{await navigator.clipboard.writeText(key.value);message.textContent='Chave copiada. Ela será ocultada ao completar 30 segundos.';}catch{key.select();message.textContent='Selecione a chave e copie com Ctrl+C.';}};
 result.append(key,copy);result.hidden=true;const close=document.createElement('button');close.type='button';close.textContent='Cancelar';close.className='evolution-secondary';close.onclick=()=>dialog.close();
 const actions=document.createElement('div');actions.className='evolution-actions';actions.append(close,submit);
 let timer,csrf='';dialog.onclose=()=>{clearTimeout(timer);password.value='';key.value='';dialog.remove();};form.append(label);dialog.append(title,message,form,result,actions);document.body.append(dialog);dialog.showModal();password.focus();
 const endpoint='index.php?globalkey=1';
 async function request(options){const r=await fetch(endpoint,{credentials:'same-origin',cache:'no-store',...options});let body;try{body=await r.json();}catch{throw Error('Entre novamente pelo MK-AUTH e reabra o addon.');}if(!r.ok)throw Error(body.error||'Falha ao confirmar a senha.');return body;}
 try{const body=await request();csrf=body.csrf;submit.disabled=false;if(dialog.isConnected)message.textContent='Confirme a senha de '+body.user+'. A chave ficará visível por 30 segundos.';}catch(error){message.textContent=error.message;submit.disabled=true;}
 form.onsubmit=async event=>{event.preventDefault();if(!csrf)return;submit.disabled=true;message.textContent='Validando senha…';
  try{const body=await request({method:'POST',headers:{'Content-Type':'application/x-www-form-urlencoded'},body:new URLSearchParams({csrf,password:password.value})});password.value='';if(!dialog.isConnected)return;key.value=body.key;form.hidden=true;submit.hidden=true;close.textContent='Fechar';result.hidden=false;message.textContent='Chave global. Será ocultada em 30 segundos.';timer=setTimeout(()=>dialog.close(),30000);}
  catch(error){password.value='';message.textContent=error.message;submit.disabled=false;password.focus();}
 };
};
</script>
<script>
document.getElementById('check-updates').onclick=async()=>{
 if(document.getElementById('evolution-update-dialog'))return;
 const dialog=document.createElement('dialog');dialog.id='evolution-update-dialog';dialog.className='evolution-dialog';dialog.setAttribute('aria-label','Atualizações da Evolution');
 const title=document.createElement('h2');title.textContent='Atualizações da Evolution';const message=document.createElement('p');message.setAttribute('role','status');message.textContent='Carregando...';
 const details=document.createElement('p');details.style.cssText='white-space:pre-line;font-size:13px;line-height:1.6';const note=document.createElement('p');note.hidden=true;note.textContent='Atualiza a Evolution e seus addons com as correções publicadas. Configurações e pareamentos são preservados. Pode haver uma breve interrupção do painel.';note.style.cssText='font-size:13px;line-height:1.5;color:#526b7b';
 const label=document.createElement('label');label.textContent='Sua senha do MK-AUTH';label.htmlFor='evolution-update-password';const password=document.createElement('input');password.id=label.htmlFor;password.type='password';password.autocomplete='current-password';password.style.cssText='box-sizing:border-box;width:100%;padding:12px;margin:8px 0;border:1px solid #b9cbd9;border-radius:5px;font-size:16px';
 const check=document.createElement('button');check.type='button';check.textContent='Verificar agora';const apply=document.createElement('button');apply.type='button';apply.textContent='Atualizar agora';const close=document.createElement('button');close.type='button';close.textContent='Fechar';const actions=document.createElement('div');actions.className='evolution-actions';actions.append(check,apply,close);
 label.hidden=password.hidden=apply.hidden=true;dialog.append(title,message,details,note,label,password,actions);document.body.append(dialog);dialog.showModal();let csrf='',timer=null,active=false,clockOffset=0;
 close.onclick=()=>dialog.close();dialog.onclose=()=>{clearTimeout(timer);password.value='';dialog.remove()};
 const endpoint='update.php';async function api(options,id){const controller=new AbortController();const timeout=setTimeout(()=>controller.abort(),15000);let r;try{r=await fetch(endpoint+'?t='+Date.now()+(id?'&request_id='+encodeURIComponent(id):''),{credentials:'same-origin',cache:'no-store',signal:controller.signal,...options});}finally{clearTimeout(timeout);}let data;try{data=await r.json()}catch{throw Error('Resposta inválida ou sessão expirada. Entre novamente no MK-AUTH.')}if(!r.ok)throw Error(data.error||'Falha na atualização.');if(data.server_time)clockOffset=Date.now()/1000-data.server_time;return data;}
 function render(state){message.textContent=state.phase==='current'?'Sua instalação já está atualizada. Nenhuma atualização foi necessária.':state.message||'Clique em Verificar agora.';const info=[];if(state.phase==='updating'){const now=Math.floor(Date.now()/1000-clockOffset);const seconds=Math.max(0,now-(state.started_at||now));if(state.stage_label)info.push('Etapa: '+state.stage_label);info.push('Tempo decorrido: '+Math.floor(seconds/60)+' min '+seconds%60+' s');if(state.heartbeat_at){const age=Math.max(0,now-state.heartbeat_at);info.push('Último sinal do processo: há '+age+' s');if(age>30)info.push('Sem sinal recente do processo. Aguardando confirmação do servidor.');else if(now-(state.stage_updated_at||now)>300)info.push('Esta etapa está demorando, mas o processo continua ativo.');else info.push('Processo ativo. Aguarde a próxima etapa.');}}if(state.api_version)info.push('Evolution API: '+state.api_version);if(state.target_api_version&&state.target_api_version!==state.api_version)info.push('Versão disponível da API: '+state.target_api_version);if(state.checked_at)info.push('Verificado em: '+new Date(state.checked_at*1000).toLocaleString('pt-BR'));if(state.installed_at)info.push('Última instalação: '+new Date(state.installed_at*1000).toLocaleString('pt-BR'));details.textContent=info.join('\n');details.hidden=!info.length;note.hidden=state.phase!=='available';const available=state.phase==='available';note.textContent=state.api_upgrade?'Atualiza a Evolution e seus addons. Cria backup e valida a migração dos bancos. Pode levar alguns minutos e interromper temporariamente os envios. Configurações e pareamentos serão preservados.':'Atualiza a Evolution e seus addons com as correções publicadas. Configurações e pareamentos são preservados. Pode haver uma breve interrupção do painel.';if(available&&state.api_upgrade)message.textContent='Atualização da Evolution API disponível: '+state.api_version+' → '+state.target_api_version+'.';label.hidden=password.hidden=apply.hidden=!available;check.disabled=active;apply.disabled=active;}
 async function poll(id,until){if(!dialog.isConnected)return;try{const data=await api(undefined,id);csrf=data.csrf;const state=data.status||{};if(state.request_id===id){render(state);if(['current','available','success','error'].includes(state.phase)){active=false;render(state);return}}if(Date.now()>until)throw Error('A operação continua no servidor. Reabra esta janela para consultar o resultado.');timer=setTimeout(()=>poll(id,until),3000)}catch(error){if(Date.now()<until){message.textContent='Aguardando resultado do servidor...';timer=setTimeout(()=>poll(id,until),3000);return}active=false;message.textContent=error.message;check.disabled=apply.disabled=false;}}
 async function start(action){if(active)return;active=true;check.disabled=apply.disabled=true;try{const data=await api({method:'POST',headers:{'Content-Type':'application/x-www-form-urlencoded'},body:new URLSearchParams({csrf,action,password:action==='update'?password.value:'',confirm:action==='update'?'ATUALIZAR':''})});password.value='';message.textContent=data.message;note.hidden=true;label.hidden=password.hidden=apply.hidden=true;poll(data.request_id,Date.now()+22*60*1000)}catch(error){active=false;message.textContent=error.message;check.disabled=apply.disabled=false;}}
 check.onclick=()=>start('check');apply.onclick=()=>{if(!password.value){message.textContent='Informe sua senha do MK-AUTH para confirmar.';password.focus();return}start('update')};password.onkeydown=event=>{if(event.key==='Enter'){event.preventDefault();apply.click()}};
 try{const data=await api();csrf=data.csrf;render(data.status||{});if(!data.ready){check.disabled=true;return}if(['checking','updating'].includes(data.status?.phase)){active=true;poll(data.status.request_id,Date.now()+22*60*1000)}else if(data.status?.phase!=='available')start('check');}catch(error){message.textContent=error.message;check.disabled=true;}
};
</script>
<?php include __DIR__.'/../../baixo.php'; ?><script src="../../menu.js.hhvm"></script></body></html>
