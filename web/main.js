const $ = id => document.getElementById(id);
const address = $('address'), dialog = document.querySelector('dialog');
const labels = {low:'Appears safe', review:'Suspicious', high:'High risk'};
const tips = {
 low:'We found no strong warning signs. Double-check the domain before entering any personal information.',
 review:'Check the domain carefully. If the link came in an unexpected message, open the official app or type the known address yourself.',
 high:'Avoid opening this link. If you already entered a password, change it through the official site or app.'
};
function el(tag, text, parent) {
 const item = document.createElement(tag);
 item.textContent = text;
 parent.append(item);
 return item;
}
function row(parent, name, value, alert=false) {
 const line = el('div','',parent);
 line.className='row';
 el('div',name,line);
 if (alert) line.title='Worth checking';
 el('span',value,line).className=alert?'flag':'';
}
function draw() {
 const c=$('orbit'), ctx=c.getContext('2d');
 const w=c.clientWidth,h=c.clientHeight;
 if (!w) return;
 c.width=w*2;c.height=h*2;
 ctx.scale(2,2);ctx.translate(w/2,h/2);
 const light=document.body.classList.contains('light');
 const rgb=light?'0,131,102':'90,255,206';
 const color=a=>'rgba('+rgb+','+a+')';
 const glow=ctx.createRadialGradient(0,0,0,0,0,h*.52);
 glow.addColorStop(0,color(.18));glow.addColorStop(1,color(0));
 ctx.fillStyle=glow;ctx.fillRect(-w/2,-h/2,w,h);
 const radius=Math.min(w*.44,h*1.02);
 for(let i=0;i<11;i++){
   const r=radius*(.5+.05*i);
   ctx.beginPath();ctx.ellipse(0,0,r,h*(.145+i*.015),-.19+i*.038,0,Math.PI*2);
   ctx.strokeStyle=color(i%3===0?.32:.13);ctx.lineWidth=.8;ctx.stroke();
   const a=i*4.71+.42+i*.14;
   ctx.save();ctx.rotate(-.19+i*.038);ctx.fillStyle=color(.88);ctx.shadowColor=color(1);ctx.shadowBlur=9;
   ctx.beginPath();ctx.arc(r*Math.cos(a),h*(.145+i*.015)*Math.sin(a),i%3?1.6:3,0,7);ctx.fill();ctx.restore();
 }
 for(let i=0;i<380;i++){
   const x=Math.sin(i*140.19)*w*.48, y=Math.cos(i*73.71)*h*.45;
   const fade=1-Math.hypot(x/(w*.49),y/(h*.47));
   if(fade>0){ctx.fillStyle=color(fade*.8);ctx.fillRect(x,y,1.6,1.6)}
 }
}
window.addEventListener('resize',draw);
$('theme').onclick=()=>{document.body.classList.toggle('light');draw()};
draw();

let historyRows=[];
function modal(title,...lines){
 $('title').textContent=title;
 $('body').replaceChildren();
 lines.forEach(line=>el('p',line,$('body')));
 dialog.showModal();
}
$('close').onclick=()=>dialog.close();
$('about').onclick=()=>modal('How it works',
 'Paste a public link or choose a QR image. Review the address, then select Check link.',
 'LinkLens looks for unusual spelling, misleading brand names and other patterns in the address. A model trained on examples of phishing links also reviews the hostname.',
 'The site is never opened. Shortened links, compromised sites and redirects can hide risks that this check cannot see.');
$('privacy').onclick=()=>modal('Privacy',
 'The address is sent to this Space for analysis. Avoid private links, passwords and access tokens.',
 'QR images are decoded on this device. The last ten hostnames and verdicts stay in this tab until you clear them or reload.');
$('history').setAttribute('aria-label','History');
$('history').onclick=()=>{
 modal('Recent checks',historyRows.length?'This tab only · newest first':'No links checked in this tab.');
 historyRows.forEach(r=>row($('body'),r.host,labels[r.verdict]));
 if(historyRows.length) el('button','Clear history',$('body')).onclick=()=>{historyRows=[];dialog.close()};
};
function reset(){
 $('report').hidden=true;
 document.body.classList.remove('result');
 $('notice').textContent='';
 draw();
}
address.oninput=reset;
function fill(text){reset();address.value=text.trim();address.focus()}
$('again').onclick=()=>fill('');
$('save').onclick=()=>window.print();
document.querySelectorAll('#examples button').forEach(b=>b.onclick=()=>fill(b.textContent));
$('paste').onclick=async()=>{
 try{fill(await navigator.clipboard.readText())}
 catch{address.focus();$('notice').textContent='Paste directly into the box with Ctrl+V, ⌘V or a long press.'}
};
$('read').onclick=()=>$('file').click();
$('file').onchange=async e=>{
 const file=e.target.files[0];e.target.value='';
 if(!file)return;
 reset();
 if(file.size>8*1024*1024){$('notice').textContent='Choose an image smaller than 8 MB.';return}
 try{
  if(!window.jsQR) await new Promise((resolve,reject)=>{
   const script=el('script','',document.head);script.onload=resolve;script.onerror=reject;script.src='/web/jsQR.js';
  });
  const bitmap=await createImageBitmap(file);
  const scale=Math.min(1,1600/Math.max(bitmap.width,bitmap.height));
  const canvas=document.createElement('canvas');
  canvas.width=bitmap.width*scale;canvas.height=bitmap.height*scale;
  const ctx=canvas.getContext('2d');
  ctx.drawImage(bitmap,0,0,canvas.width,canvas.height);bitmap.close();
  const qr=jsQR(ctx.getImageData(0,0,canvas.width,canvas.height).data,canvas.width,canvas.height);
  if(!qr || !/^https?:\/\//i.test(qr.data))throw Error();
  fill(qr.data);$('notice').textContent='Link extracted. Review it before checking.';
 }catch{$('notice').textContent='No web link found. Try a clearer QR image.'}
};
function display(data, url) {
 const {host,verdict,flags,model,score,reasons,components}=data;
 historyRows=[{host,verdict},...historyRows].slice(0,10);
 $('report').dataset.level=verdict;
 $('badge').textContent=verdict==='low'?'✓':'!';
 $('verdict').textContent=labels[verdict];
 $('host').textContent=host;
 $('advice').textContent=tips[verdict];
 const checks=$('checks'),metrics=$('metrics');
 checks.replaceChildren();metrics.replaceChildren();
 row(checks,'Address pattern',model>=.8?'Strong match to phishing patterns':model>=.2?'Unusual hostname':'No strong match',model>=.2);
 const has=key=>flags.some(f=>f.startsWith(key));
 for(const [key,name,warning,normal] of [
 ['brand_impersonation','Brand names','Possible imitation','No obvious imitation'],
 ['suspicious_lure_tokens','Wording','Several attention-grabbing words','No unusual combination'],
 ['raw_ip_host','Destination','Number instead of a domain','Uses a domain name'],
 ['punycode_idn','Encoded characters','Check for lookalike letters','No unusual encoding found'],
 ['at_symbol','@ symbol','Check the actual destination above','None found'],
 ['double_slash','Extra double slashes','May disguise a destination','None found']
 ])row(checks,name,has(key)?warning:normal,has(key));
 row(checks,'Link format',/^https:\/\//i.test(url)?'HTTPS specified · certificate unchecked':/^http:\/\//i.test(url)?'HTTP · no encryption requested':'No protocol specified');
 const pct=x=>(x*100).toFixed(1)+'%';
 row(metrics,'Hostname model',pct(model));row(metrics,'Final risk score',pct(score));
 if(score>model)el('p','Multiple warning signs raised the score to 90%.',metrics);
 else if(flags.length && model<.2)el('p','A warning sign raised the verdict to Suspicious.',metrics);
 for(const [key,label] of Object.entries({debiased_xgb_host:'XGBoost',debiased_lgb_host:'LightGBM',debiased_char_ngram:'Character model'}))row(metrics,label,pct(components[key]));
 el('p','SHAP contributions explain XGBoost only. Positive values increase its estimate, negative values lower it (log odds).',metrics);
 reasons.forEach(r=>row(metrics,r.feature.replaceAll('_',' '),r.shap_value.toFixed(3)));
 $('report').hidden=false;document.body.classList.add('result');
 $('verdict').focus({preventScroll:true});window.scrollTo(0,0);
}
$('form').onsubmit=async e=>{
 e.preventDefault();
 const url=address.value.trim();
 reset();
 if(!url||url.length>2048){$('notice').textContent='Enter one link up to 2,048 characters.';return}
 const controls=[...document.querySelectorAll("form input, form button, #examples button")];
 controls.forEach(c=>c.disabled=true);
 $('notice').textContent='Checking the address…';
 try{
  const response=await fetch('/scan',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({url}),signal:AbortSignal.timeout(45000)});
  if(!response.ok){$('notice').textContent=[400,422].includes(response.status)?'Enter a valid web address without passwords.':'Could not check this link. Try again shortly.';return}
  $('notice').textContent='';display(await response.json(),url);
 }catch{$('notice').textContent='Connection interrupted. Please try again.'}
 finally{controls.forEach(c=>c.disabled=false)}
};
