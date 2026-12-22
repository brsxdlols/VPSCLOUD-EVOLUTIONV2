<?php
define('VPSCLOUD_SERVER_TEST_MEDIA',true);require __DIR__.'/../addon/evolution/test-media.php';
function check($ok,$name){if(!$ok)throw new RuntimeException($name);echo "PASS $name\n";}
$root=sys_get_temp_dir().'/server-test-media-'.bin2hex(random_bytes(6));mkdir($root.'/mkfiles',0700,true);
file_put_contents($root.'/mkfiles/logo.png',base64_decode('iVBORw0KGgoAAAANSUhEUgAAAAgAAAAECAIAAAA8r+mnAAAAFElEQVR4nGNUmPOOARtgwipKlgQApDoBspdnycoAAAAASUVORK5CYII='));
try {
 $text=evolution_server_test_payload('text','5511999999999','CI',$root);check($text['route']==='sendText'&&isset($text['payload']['text']),'existing text route');
 $image=evolution_server_test_payload('image','5511999999999','CI',$root);check($image['route']==='sendMedia'&&$image['payload']['mediatype']==='image'&&base64_decode($image['payload']['media'])===file_get_contents($root.'/mkfiles/logo.png'),'provider logo image');
 $messages=evolution_server_test_messages('billing_pdf','5511999999999','CI PROVIDER',$root);check(count($messages)===2&&$messages[0]['payload']['mediatype']==='image'&&$messages[1]['payload']['mediatype']==='document'&&strpos($messages[0]['payload']['caption'],'R$ 100,00')!==false,'logo with billing caption precedes separate PDF');
 $document=evolution_server_test_payload('billing_pdf','5511999999999','CI PROVIDER',$root);$payload=$document['payload'];$pdf=base64_decode($payload['media']);
 check($document['route']==='sendMedia'&&$payload['mediatype']==='document'&&$payload['mimetype']==='application/pdf','document send route');
 check(strpos($pdf,'%PDF-')===0&&strpos($pdf,'/Subtype /Image')!==false&&preg_match_all('~/Type /Page\b~',$pdf)===1,'one page PDF with embedded logo');
 check(strpos($payload['caption'],'SEM VALOR PARA PAGAMENTO')!==false,'explicit fictitious caption');
 $rejected=false;try{evolution_server_test_payload('arbitrary','5511999999999','CI',$root);}catch(RuntimeException $e){$rejected=true;}check($rejected,'reject invalid type');
 unlink($root.'/mkfiles/logo.png');
 $rejected=false;try{evolution_server_test_payload('billing_pdf','5511999999999','CI',$root);}catch(RuntimeException $e){$rejected=true;}check($rejected,'missing logo fails before send');
} finally {if(is_file($root.'/mkfiles/logo.png'))unlink($root.'/mkfiles/logo.png');rmdir($root.'/mkfiles');rmdir($root);}
