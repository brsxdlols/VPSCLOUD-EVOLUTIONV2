/* VPSCLOUD-EVOLUTION-BEGIN */
;(function(){
 if(window.__vpscloudEvolutionMenu)return;window.__vpscloudEvolutionMenu=true;
 if(typeof add_menu!=='undefined'&&typeof add_menu.opcoes==='function'){
  add_menu.opcoes(JSON.stringify({plink:location.origin+'/admin/addons/evolution/',ptext:'Evolution API',picone:'fa fa-whatsapp'}));
  add_menu.opcoes(JSON.stringify({plink:location.origin+'/admin/addons/evolution/?view=monitor',ptext:'Evolution \xb7 Alertas Telegram',picone:'fa fa-bell'}));
 }
 function fill(){
  if(!/\/admin\/conf_zap_serv\.hhvm$/.test(location.pathname))return;
  const host=document.querySelector('input[name="wapp_host"],input#wapp_host,input[name="host"],input[name="servidor"]');
  const type=document.querySelector('select[name="wappservidor"],select[name="wapp_servidor"],select#wapp_servidor')||Array.from(document.querySelectorAll('select')).find(s=>Array.from(s.options).some(o=>o.value==='evolution2_api'));
  const gateway=type&&Array.from(type.options).some(o=>o.value==='evolution2_api')?'evolution2_api':'evolution_api';
  if(!host||host.type==='password')return;
  if(!document.getElementById('evolution-server-test-card')){
   const card=document.createElement('section');card.id='evolution-server-test-card';card.style.cssText='box-sizing:border-box;max-width:700px;margin:24px 0;padding:24px;border:1px solid #d7e1e8;border-radius:10px;background:#fff;color:#263b4b';
   const heading=document.createElement('h3');heading.textContent='Envio real de teste';
   const help=document.createElement('p');help.textContent='Envia uma mensagem de teste usando o servidor e a inst\xe2ncia j\xe1 gravados. Use seu pr\xf3prio n\xfamero ou de algu\xe9m que concordou com o teste.';help.style.cssText='line-height:1.5;margin:12px 0';
   const label=document.createElement('label');label.htmlFor='evolution-server-test-phone';label.textContent='N\xfamero de teste';label.style.display='block';
   const phone=document.createElement('input');phone.id=label.htmlFor;phone.type='tel';phone.inputMode='tel';phone.maxLength=25;phone.placeholder='55 + DDD + n\xfamero';phone.style.cssText='box-sizing:border-box;display:block;width:100%;min-width:0;margin:6px 0 14px;padding:12px;border:1px solid #b9cbd9;border-radius:5px;font-size:16px';
   const kindLabel=document.createElement('label');kindLabel.htmlFor='evolution-server-test-type';kindLabel.textContent='Tipo de teste';
   const kind=document.createElement('select');kind.id=kindLabel.htmlFor;kind.style.cssText=phone.style.cssText;[['text','Mensagem de texto'],['image','Imagem da logo do provedor'],['billing_pdf','Cobran\xe7a: logo com mensagem + PDF separado']].forEach(([value,text])=>{const option=document.createElement('option');option.value=value;option.textContent=text;kind.append(option);});
   const note=document.createElement('p');note.textContent='O PDF usa dados fict\xedcios, sem valor para pagamento. N\xe3o cria t\xedtulos nem altera a fila.';
   const send=document.createElement('button');send.type='button';send.className='button';send.textContent='Enviar teste para este n\xfamero';send.style.cssText='background:#11865f;color:white;border:0;border-radius:5px;padding:12px;white-space:normal;height:auto;cursor:pointer';
   const result=document.createElement('p');result.setAttribute('role','status');result.style.cssText='margin-top:12px;line-height:1.5;overflow-wrap:anywhere';
   card.append(heading,help,kindLabel,kind,note,label,phone,send,result);
   const nativeForm=host.closest('form');if(nativeForm)nativeForm.insertAdjacentElement('afterend',card);else host.parentElement.append(card);
   function alignTestCard(){
    card.style.maxWidth='none';card.style.marginLeft='0';card.style.width='100%';
    const field=host.getBoundingClientRect(),own=card.getBoundingClientRect();
    if(field.width>0){card.style.marginLeft=Math.max(0,field.left-own.left)+'px';card.style.width=Math.max(0,Math.min(field.width,innerWidth-field.left-12))+'px';}
   }
   requestAnimationFrame(alignTestCard);window.addEventListener('resize',alignTestCard);
   if(window.ResizeObserver)new ResizeObserver(alignTestCard).observe(host);
   const endpoint='/admin/addons/evolution/server-test.php';
   send.onclick=async()=>{
    if(send.disabled)return;
    if(!phone.value.trim()){result.textContent='Informe o n\xfamero de teste com DDD.';phone.focus();return;}
    send.disabled=true;result.textContent='Enviando teste...';
    async function request(url,options){const response=await fetch(url,{credentials:'same-origin',cache:'no-store',...options});let data;try{data=await response.json();}catch{throw Error('Sess\xe3o expirada ou resposta inv\xe1lida. Entre novamente no MK-AUTH.');}if(!response.ok)throw Error(data.error||'Falha no teste.');return data;}
    try{const challenge=await request(endpoint+'?csrf=1');const data=await request(endpoint,{method:'POST',headers:{'Content-Type':'application/x-www-form-urlencoded'},body:new URLSearchParams({phone:phone.value,test_type:kind.value,csrf:challenge.csrf})});result.textContent=data.message||data.error;}
    catch(error){result.textContent=error.message+' Confira o WhatsApp antes de repetir.';}finally{send.disabled=false;}
   };
   phone.addEventListener('keydown',event=>{if(event.key==='Enter'){event.preventDefault();send.click();}});
  }
  const instance=document.querySelector('input[name="wapp_login"]')||document.querySelector('input[name="instancia"]');
  const key=document.querySelector('input[name="wapp_pass"]')||document.querySelector('input[name="instancia_token"]');
  if(instance&&key){
   const button=document.createElement('button');button.type='button';button.textContent='Ver inst\xe2ncias do Evolution';button.className='button is-info';button.style.margin='10px 0';
   const note=document.createElement('p');note.setAttribute('role','status');
   host.insertAdjacentElement('afterend',button);button.insertAdjacentElement('afterend',note);
   button.onclick=async()=>{
    const dialog=document.createElement('dialog');dialog.setAttribute('aria-label','Inst\xe2ncias do Evolution');dialog.style.cssText='width:min(620px,90vw);padding:24px;border:1px solid #bdd3df;border-radius:10px';
    const title=document.createElement('h2');title.textContent='Inst\xe2ncias do Evolution';
    const message=document.createElement('p');message.setAttribute('role','status');message.textContent='Consultando WhatsApp\u2026';
    const list=document.createElement('div');const close=document.createElement('button');close.type='button';close.textContent='Fechar';close.className='button';close.onclick=()=>dialog.close();
    const create=document.createElement('a');create.href='/admin/addons/evolution/?view=manager';create.target='_blank';create.rel='noopener noreferrer';create.className='button is-info';create.textContent='Criar/Conectar WhatsApp';create.setAttribute('aria-label','Criar/Conectar WhatsApp (nova aba)');
    const actions=document.createElement('div');actions.style.cssText='display:flex;flex-wrap:wrap;gap:10px;margin-top:16px';actions.append(create,close);
    dialog.append(title,message,list,actions);document.body.append(dialog);dialog.onclose=()=>dialog.remove();dialog.showModal();
    const endpoint='/admin/addons/evolution/index.php?instances=1';
    async function request(options){const r=await fetch(endpoint,{credentials:'same-origin',cache:'no-store',...options});let data;try{data=await r.json();}catch{throw Error('Sess\xe3o expirada ou resposta inv\xe1lida. Entre novamente no MK-AUTH.');}if(!r.ok)throw Error(data.error||'Falha na consulta.');return data;}
    try{
     const data=await request();message.textContent=data.instances.length?'Selecione para preencher os campos. Depois clique em Gravar.':'Nenhuma inst\xe2ncia WhatsApp encontrada na Evolution local.';
     for(const item of data.instances){
      const row=document.createElement('div');row.style.cssText='display:flex;align-items:center;justify-content:space-between;gap:12px;padding:14px 0;border-bottom:1px solid #ddd';
      const label=document.createElement('span');label.textContent=item.name+' \u2014 '+(item.state==='open'?'\u25cf WhatsApp conectado':item.state==='connecting'?'\u25d0 Conectando':'\u25cb WhatsApp desconectado');label.style.color=item.state==='open'?'#087b40':'#a13927';
      const select=document.createElement('button');select.type='button';select.className='button is-info';select.textContent='Usar esta inst\xe2ncia';
      select.onclick=async()=>{select.disabled=true;try{
       const chosen=await request({method:'POST',headers:{'Content-Type':'application/x-www-form-urlencoded'},body:new URLSearchParams({name:item.name,csrf:data.csrf})});
       host.value=chosen.address;instance.value=encodeURIComponent(chosen.name).replace(/[!'()*]/g,c=>'%'+c.charCodeAt(0).toString(16).toUpperCase());key.value=chosen.token;if(type)type.value=gateway;
       for(const input of [host,instance,key,type].filter(Boolean))for(const event of ['input','change'])input.dispatchEvent(new Event(event,{bubbles:true}));
       note.textContent='Inst\xe2ncia '+chosen.name+' preenchida \u2014 '+(chosen.state==='open'?'WhatsApp conectado.':'WhatsApp desconectado.')+' Clique em Gravar para salvar.';dialog.close();
      }catch(error){message.textContent=error.message;select.disabled=false;}};
      row.append(label,select);list.append(row);
     }
    }catch(error){message.textContent=error.message;}
   };
  }
  if(host.value.trim()&&!new URLSearchParams(location.search).has('vpscloud_evolution'))return;
  host.value=__EVOLUTION_NATIVE_ADDRESS__;
  if(type){type.value=gateway;type.dispatchEvent(new Event('change',{bubbles:true}));}
  host.dispatchEvent(new Event('input',{bubbles:true}));host.dispatchEvent(new Event('change',{bubbles:true}));
 }
 if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',fill);else fill();
})();
/* VPSCLOUD-EVOLUTION-END */
