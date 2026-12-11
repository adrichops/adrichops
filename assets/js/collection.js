(()=>{
 const $=s=>document.querySelector(s),form=$('[data-account-form]'),knifeForm=$('[data-knife-form]'),dialog=$('[data-knife-dialog]'),status=$('[data-collection-status]'),emailForm=$('[data-email-preferences]');
 const publicUser=new URLSearchParams(location.search).get('user');
 let state={user:null,knives:[]},mode='login',editing=null,removing=null,list='owned';
 const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
 const kind=k=>k.status||'owned';
 const display=(v,suffix='')=>v===null||v===undefined||v===''?'Not recorded':esc(v)+suffix;
 async function api(payload){
  const response=await fetch('/api/collection'+(!payload&&publicUser?'?user='+encodeURIComponent(publicUser):''),{credentials:'same-origin',cache:'no-store',...(payload?{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify(payload)}:{})});
  const data=await response.json();if(!response.ok)throw new Error(data.error||'Please try again.');return data;
 }
 async function busy(button,work,error){button.disabled=true;error.textContent='';try{await work();}catch(e){error.textContent=e.message;}finally{button.disabled=false;}}
 async function load(){
  state=await api();render();status.textContent='';
  if(state.user&&!state.public_view){emailForm.elements.email.value=state.preferences?.email||'';emailForm.elements.email_opt_in.checked=!!state.preferences?.email_opt_in;emailForm.elements.email.required=emailForm.elements.email_opt_in.checked;}
 }
 function clearAccount(){state={user:null,knives:[]};list='owned';emailForm.reset();$('[data-recovery-notice]').hidden=true;$('[data-recovery-code]').textContent='';$('[data-share-link]').replaceChildren();render();}
 function render(){
  $('[data-account-gate]').hidden=!!state.user||!!publicUser;$('[data-collection-workspace]').hidden=!state.user;
  if(!state.user){$('[data-collection-grid]').replaceChildren();$('[data-username]').textContent='';return;}
  const readonly=!!state.public_view,owned=state.knives.filter(k=>kind(k)==='owned'),wishes=state.knives.filter(k=>kind(k)==='wishlist');
  if(readonly)list='owned';
  $('[data-owner-controls]').hidden=readonly;$('[data-visibility-form]').hidden=readonly;$('[data-collection-workspace] .collection-settings').hidden=readonly;$('[data-list-switch]').hidden=readonly;
  $('[data-public-notice]').hidden=!readonly;$('[data-public-notice]').textContent='A public collection shared by '+state.user.username+'.';
  if(readonly){$('.collection-page h1').innerHTML=esc(state.user.username)+'’s collection <span class="heading-jp" lang="ja">// 包丁の記録</span>';$('.library-heading>p').textContent='Knives, makers and measurements from this collection.';}
  else{const visible=state.user.is_public;$('[data-visibility-form]').elements.visibility.value=visible?'public':'private';$('[data-share-link]').hidden=!visible;$('[data-share-link]').innerHTML=visible?'<a href="/collection/?user='+encodeURIComponent(state.user.username)+'">Open your public collection ↗</a>':'';}
  $('[data-username]').textContent=state.user.username;
  $('[data-knife-count]').textContent=owned.length+' owned · '+wishes.length+' on wishlist';
  const distinct=key=>new Set(owned.map(k=>k[key]?.trim().toLowerCase()).filter(Boolean)).size;
  const stats=readonly?[[owned.length,'Owned knives'],[distinct('maker'),'Makers'],[distinct('shape'),'Shapes'],[distinct('steel'),'Steels']]:[[owned.length,'Owned knives'],[wishes.length,'Wishlist'],[distinct('maker'),'Makers owned'],[distinct('steel'),'Steels owned']];
  $('[data-collection-summary]').innerHTML=stats.map(([count,label])=>`<span class="eu-episode-card"><strong>${count}</strong>${label}</span>`).join('');
  document.querySelectorAll('[data-knife-list]').forEach(button=>button.setAttribute('aria-pressed',String(button.dataset.knifeList===list)));
  $('[data-list-note]').textContent=list==='wishlist'?'Your private wishlist. Move a knife to your collection when you buy it.':'A record of the knives '+(readonly?'in this collection.':'you own.');
  $('[data-collection-search-label]').textContent=list==='wishlist'?'Find in your wishlist':readonly?'Find in this collection':'Find in your collection';
  const query=$('[data-collection-search]').value.toLowerCase(),entries=list==='wishlist'?wishes:owned;
  const knives=entries.filter(k=>[k.name,k.maker,k.steel,k.sharpener,k.shape].join(' ').toLowerCase().includes(query));
  $('[data-collection-grid]').innerHTML=knives.length?knives.map(k=>`<article class="collection-card eu-episode-card"><span class="card-index eu-badge" data-variant="${kind(k)==='wishlist'?'mint':'blue'}">${esc(k.shape||'Knife')} · ${kind(k)==='wishlist'?'Wishlist':display(k.year)}</span><h2>${esc(k.name)}</h2><dl>${[['Maker',k.maker],['Sharpener',k.sharpener],['Steel',k.steel],['Bevel',k.bevel],['Blade length',k.length,' mm'],['Heel height',k.height,' mm'],['Handle type',k.handle_type],['Handle material',k.handle_material],['Spine: heel / middle / near tip',[k.taper_heel,k.taper_mid,k.taper_tip].map(v=>v==null?'—':v+' mm').join(' / ')]].filter(([,value])=>kind(k)!=='wishlist'||(value!==null&&value!==undefined&&value!==''&&value!=='— / — / —')).map(([label,value,suffix])=>`<div><dt>${label}</dt><dd>${display(value,suffix)}</dd></div>`).join('')}</dl><div class="card-actions">${readonly?'':`<button class="button eu-btn" data-edit="${esc(k.id)}">Edit</button><button class="button eu-btn" data-remove="${esc(k.id)}">Remove</button>${kind(k)==='wishlist'?`<button class="button eu-btn" data-move="${esc(k.id)}">Move to collection</button>`:''}`}${k.maker?`<a class="button eu-btn" href="/maker-map/?q=${encodeURIComponent(k.maker)}">Explore maker ↗</a>`:''}${k.product_url&&/^https:\/\//i.test(k.product_url)?`<a class="button eu-btn" href="${esc(k.product_url)}" target="_blank" rel="noopener noreferrer">Saved link ↗</a>`:''}</div></article>`).join(''):`<div class="collection-empty"><h2>${entries.length?'No matching knives.':list==='wishlist'?'What would you like to try?':'Your first entry starts here.'}</h2><p>${entries.length?'Try another name, maker or steel.':readonly?'No owned knives have been shared yet.':list==='wishlist'?'Save a knife you have your eye on. Only you can see this list.':'Add a knife you own. You can fill in the measurements later.'}</p></div>`;
 }
 document.querySelectorAll('[data-account-mode]').forEach(button=>button.onclick=()=>{
  mode=button.dataset.accountMode;document.querySelectorAll('[data-account-mode]').forEach(b=>b.setAttribute('aria-pressed',String(b===button)));
  $('[data-signup-fields]').hidden=mode!=='signup';$('[data-signup-fields]').disabled=mode!=='signup';
  $('[data-recovery-field]').hidden=mode!=='recover';form.elements.recovery.disabled=mode!=='recover';form.elements.recovery.required=mode==='recover';
  form.elements.password.autocomplete=mode==='login'?'current-password':'new-password';$('[data-password-label]').textContent=mode==='recover'?'New password':'Password';
  $('[data-account-submit]').textContent={login:'Sign in',signup:'Create account',recover:'Reset password'}[mode];$('[data-account-error]').textContent='';
 });
 for(const target of [form,emailForm]){
  target.elements.email_opt_in.onchange=()=>{target.elements.email.required=target.elements.email_opt_in.checked;};
  target.elements.email.oninput=()=>{target.elements.email_opt_in.checked=false;target.elements.email.required=false;};
 }
 form.onsubmit=e=>{e.preventDefault();busy($('[data-account-submit]'),async()=>{
  const payload={action:mode,...Object.fromEntries(new FormData(form))};
  if(mode==='signup'){payload.accept_terms=form.elements.accept_terms.checked;payload.email_opt_in=form.elements.email_opt_in.checked;}
  const result=await api(payload);form.reset();form.elements.email.required=false;
  if(result.recovery){$('[data-recovery-code]').textContent=result.recovery;$('[data-recovery-notice]').hidden=false;}
  await load();
 },$('[data-account-error]'));};
 $('[data-recovery-saved]').onclick=()=>{$('[data-recovery-notice]').hidden=true;$('[data-recovery-code]').textContent='';};
 $('[data-signout]').onclick=e=>busy(e.currentTarget,async()=>{await api({action:'logout'});clearAccount();},status);
 function openKnife(knife,targetList){
  editing=knife?.id||null;knifeForm.reset();$('[data-knife-error]').textContent='';
  if(knife)for(const input of knifeForm.elements){if(input.name&&knife[input.name]!=null)input.value=knife[input.name];}
  knifeForm.elements.status.value=targetList||kind(knife||{status:list});
  const wishlist=knifeForm.elements.status.value==='wishlist';
  $('#knife-form-title').innerHTML=(editing?'Edit knife':wishlist?'Add to wishlist':'Add a knife')+' <span lang="ja">// '+(editing?'登録の編集':wishlist?'欲しい包丁':'包丁を登録')+'</span>';
  dialog.showModal();
 }
 $('[data-add-knife]').onclick=()=>openKnife(null,'owned');$('[data-add-wish]').onclick=()=>openKnife(null,'wishlist');
 $('[data-close-knife]').onclick=$('[data-cancel-knife]').onclick=()=>dialog.close();
 knifeForm.onsubmit=e=>{e.preventDefault();busy(knifeForm.querySelector('[type=submit]'),async()=>{const knife=Object.fromEntries(new FormData(knifeForm));await api({action:'save',id:editing,knife});list=knife.status;$('[data-collection-search]').value='';dialog.close();await load();},$('[data-knife-error]'));};
 $('[data-collection-search]').oninput=render;
 document.querySelectorAll('[data-knife-list]').forEach(button=>button.onclick=()=>{list=button.dataset.knifeList;$('[data-collection-search]').value='';render();});
 $('[data-collection-grid]').onclick=e=>{
  const edit=e.target.closest('[data-edit]'),remove=e.target.closest('[data-remove]'),move=e.target.closest('[data-move]');
  if(edit)openKnife(state.knives.find(k=>k.id===edit.dataset.edit));
  if(move)openKnife(state.knives.find(k=>k.id===move.dataset.move),'owned');
  if(remove){removing=remove.dataset.remove;$('[data-remove-name]').textContent=state.knives.find(k=>k.id===removing).name;$('[data-remove-error]').textContent='';$('[data-remove-dialog]').showModal();}
 };
 $('[data-cancel-remove]').onclick=()=>$('[data-remove-dialog]').close();
 $('[data-confirm-remove]').onclick=e=>busy(e.currentTarget,async()=>{await api({action:'delete',id:removing});$('[data-remove-dialog]').close();await load();},$('[data-remove-error]'));
 $('[data-export-collection]').onclick=()=>{const blob=new Blob([JSON.stringify({username:state.user.username,exported_at:new Date().toISOString(),preferences:state.preferences,knives:state.knives.filter(k=>kind(k)==='owned'),wishlist:state.knives.filter(k=>kind(k)==='wishlist')},null,2)],{type:'application/json'});const url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download='adrichops-collection.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);};
 $('[data-delete-account]').onsubmit=e=>{e.preventDefault();const target=e.currentTarget;busy(target.querySelector('button'),async()=>{await api({action:'delete-account',password:target.elements.password.value});target.reset();clearAccount();status.textContent='Your account, collection and wishlist have been deleted.';},$('[data-delete-error]'));};
 fetch('/data/maker-graph.json').then(r=>r.json()).then(g=>{$('#maker-names').innerHTML=[...new Set(g.regions.flatMap(r=>r.nodes.map(n=>n.name)))].sort().map(n=>`<option value="${esc(n)}">`).join('');}).catch(()=>{});
 $('[data-visibility-form]').onsubmit=e=>{e.preventDefault();const target=e.currentTarget;busy(target.querySelector('button'),async()=>{const is_public=target.elements.visibility.value==='public';await api({action:'visibility',is_public});await load();$('[data-visibility-status]').textContent=is_public?'Your owned collection is now public. Your wishlist stays private.':'Your collection is now private.';},$('[data-visibility-status]'));};
 emailForm.onsubmit=e=>{e.preventDefault();busy(emailForm.querySelector('[type=submit]'),async()=>{await api({action:'preferences',email:emailForm.elements.email.value,email_opt_in:emailForm.elements.email_opt_in.checked,consent_version:emailForm.elements.consent_version.value});await load();$('[data-email-status]').textContent=state.preferences.email_opt_in?'Email updates enabled.':'Email updates are off.';},$('[data-email-status]'));};
 load().catch(e=>{status.textContent=e.message;$('[data-account-gate]').hidden=!!publicUser;});
})();
