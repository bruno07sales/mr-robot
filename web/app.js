'use strict';
const $=id=>document.getElementById(id), esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
let data=JSON.parse($('data').textContent), events=[], cursor=0, playing=false, phase=0, lastTime=0, view='map', tab='Saída', dirty=false, cleared=false, transition=false, oldState=null, newState=null;
let filename='V01.robot', noticeTimer, compilation=0;
let manual=false, manualBusy=false, manualVersion=0, savedPlayback=null, manualSpeech=null;
const source=$('source'), canvas=$('scene'), ctx=canvas.getContext('2d');
const tabs=['Saída','Tokens','Árvore sintática abstrata','Tabela de símbolos','Bytecode','Máquina virtual','Histórico','Erros'];
const online=location.protocol!=='file:';
$('mode').textContent=online?'SERVIDOR LOCAL':'REPRODUÇÃO OFFLINE';
function notice(s){$('notice').textContent=s;$('notice').style.display='block';clearTimeout(noticeTimer);noticeTimer=setTimeout(()=>$('notice').style.display='none',4500)}
function syntax(){const text=source.value;let html='',end=0;const re=/\/\/[^\n]*|"[^"\n]*"|\b\d+\b|\b(?:var|const|se|senao|sensor|distancia|posicao_x|posicao_y|andar|recuar|girar|articular|braco_direito|braco_esquerdo|cabeca|mostrar|falar|repetir|parar|treinar|avaliar|executar|navegacao|por|verdadeiro|falso|nao|e|ou)\b/g;for(const m of text.matchAll(re)){html+=esc(text.slice(end,m.index));const c=m[0].startsWith('//')?'comment':m[0][0]==='"'?'str':/^\d/.test(m[0])?'num':'kw';html+=`<span class="${c}">${esc(m[0])}</span>`;end=m.index+m[0].length}html+=esc(text.slice(end));$('highlight').innerHTML=html+'\n';$('numbers').textContent=text.split('\n').map((_,i)=>i+1).join('\n');syncScroll()}
function syncScroll(){$('highlight').scrollTop=source.scrollTop;$('highlight').scrollLeft=source.scrollLeft;$('numbers').scrollTop=source.scrollTop;focusLine(false)}
function current(){return events[cursor]||null}
function state(){return current()?.estado||{pos:[0,0],rumo:0,angulos:{braco_direito:0,braco_esquerdo:0,cabeca:0},memoria:{},pilha:[],saida:[],sensores:{distancia:4},passos:0,episodios:0}}
function focusLine(scroll=true){if(manual){$('lineFocus').style.display='none';return;}const e=current(),error=!events.length&&data?.erro;const n=error?data.erro.linha:e?.linha;const lineHeight=document.body.classList.contains('presentation')?30:25;const focus=$('lineFocus');focus.classList.toggle('error',Boolean(error||e?.tipo==='erro'));focus.style.display=n&&!dirty?'block':'none';if(n){if(scroll){const top=(n-1)*lineHeight;if(top<source.scrollTop||top>source.scrollTop+source.clientHeight-60){source.scrollTop=Math.max(0,top-70);$('highlight').scrollTop=source.scrollTop;$('numbers').scrollTop=source.scrollTop}}focus.style.top=(17+(n-1)*lineHeight-source.scrollTop)+'px'}}
function install(d){data=d;events=d.eventos||[];filename=d.nome;cursor=0;phase=0;playing=false;transition=false;dirty=false;cleared=false;oldState=newState=null;source.value=d.fonte; $('filename').textContent=filename;$('compileState').textContent=d.erro&& !events.length?'Erro '+d.erro.fase:'Compilado';$('examples').innerHTML=Object.keys(d.exemplos||{}).map(n=>`<option>${esc(n)}</option>`).join('');$('examples').value=filename;syntax();render();if(d.erro){tab='Erros';renderConsole()}}
function status(){if(manual)return manualBusy?'Movendo…':current()?.tipo==='erro'?'Movimento bloqueado':'Controle pelas setas';return dirty?'Código alterado':playing?'Executando':cursor===events.length-1&&events.length>1?(current().tipo==='erro'?'Erro de execução':'Concluído'):cursor===0?'Pronto':'Pausado'}
function render(){const e=current(),s=state();$('playState').textContent=status();$('progress').max=Math.max(0,events.length-1);$('progress').value=cursor;$('eventCount').textContent=`${cursor} / ${Math.max(0,events.length-1)}`;$('percent').textContent=`${events.length>1?Math.round(cursor/(events.length-1)*100):0}%`;$('metrics').innerHTML=[['POSIÇÃO X',s.pos[0]],['POSIÇÃO Y',s.pos[1]],['DIREÇÃO',data?.ambiente?.rumos[s.rumo]||'leste'],['DISTÂNCIA',s.sensores.distancia],['INSTRUÇÕES',s.passos],['EPISÓDIOS',s.episodios]].map(([k,v])=>`<div class="metric"><label>${k}</label><strong>${esc(v)}</strong></div>`).join('');$('joints').innerHTML=Object.entries(s.angulos).map(([k,v])=>`<div class="joint"><span>${esc(k.replaceAll('_',' '))}</span><span>${v}°</span><progress max="180" value="${k==='cabeca'?v+90:v}"></progress></div>`).join('');$('variables').innerHTML=(data.simbolos||[]).map(v=>{const val=s.memoria[v.endereco],prev=e?.anterior?.memoria[v.endereco];return `<div class="${val!==prev?'changed':''}">${esc(v.nome)} [${v.endereco}/b${v.bloco}] = ${val===undefined?'—':esc(val)}</div>`}).join('')||'<span class="muted">Nenhuma variável declarada</span>';$('instruction').textContent=e?`${e.ip>=0?String(e.ip).padStart(2,'0'):'—'}  ${e.instrucao} ${e.argumento??''}\n${e.linha?'L'+e.linha+':'+e.coluna:'Estado inicial'}`:'Sem execução';$('caption').textContent=e?.mensagem||e?.comando||'Posição inicial · orientação leste';const speak=manual&&manualSpeech!==null||e?.instrucao==='SPEAK'&&s.saida.length>e.anterior.saida.length;$('bubble').hidden=!speak;$('bubble').textContent=speak?(manual&&manualSpeech!==null?manualSpeech:s.saida.at(-1)):'';const ready=events.length>1&&!dirty;$('pause').disabled=!playing;$('resume').disabled=!ready||playing||cursor>=events.length-1;$('back').disabled=!ready||cursor===0;$('step').disabled=!ready||cursor>=events.length-1;$('run').disabled=!online&&dirty;$('compile').disabled=!online&&dirty;$('export').disabled=!online&&dirty;manualControls();focusLine();learning();renderConsole()}
function learning(){const active=events.slice(0,cursor+1);const evaluation=active.findLast(e=>e.tipo==='avaliacao'),train=active.findLast(e=>e.tipo==='treinamento'),ep=active.findLast(e=>e.tipo==='episodio');const s=state();let t=`Semente: ${data.semente}\nEpisódios: ${s.episodios}\nEstado: (${s.pos})\nAções: leste, norte, oeste, sul\nRecompensas: meta +20 · avanço −1 · bloqueio −5`;if(evaluation){const [n,success,min,steps,blocked]=evaluation.avaliacao;t+=`\nAvaliação (${n} episódios):\nSucesso: ${success}/15 (${(success/15*100).toFixed(1)}%)\nCaminhos mínimos: ${min}\nAções: ${steps} · bloqueios: ${blocked}`;}if(ep){const m=ep.movimentos;t+=`\nEpisódio ${ep.episodio}: retorno ${m.reduce((a,v)=>a+v.recompensa,0)}\nTentativas bloqueadas: ${m.filter(v=>v.bloqueado).length}`}$('learningStats').textContent=t;$('qtable').textContent=train?'  (x,y)    L       N       O       S\n'+train.q.map(r=>`  (${r.pos})  `+r.valores.map(n=>n.toFixed(2).padStart(7)).join(' ')).join('\n'):'Tabela Q inicial: todas as 16 células livres têm [0, 0, 0, 0].';}
function renderConsole(){$('tabs').innerHTML=tabs.map(t=>`<button role="tab" aria-selected="${tab===t}" class="${tab===t?'active':''}" data-tab="${esc(t)}">${esc(t==='Árvore sintática abstrata'?'AST':t)}</button>`).join('');let lines=[];const s=state();if(!cleared){if(tab==='Saída')lines=s.saida;else if(tab==='Histórico')lines=events.slice(0,cursor+1).map(e=>`${String(e.indice).padStart(4,'0')} · ${e.tipo} · ${e.instrucao} · L${e.linha??'—'}:${e.coluna??'—'} · (${e.estado.pos})${e.mensagem?' · '+e.mensagem:''}`);else if(tab==='Erros'&&manual)lines=current()?.mensagem?[current().mensagem]:['Nenhum erro.'];else if(tab==='Erros')lines=data.erro?[`${data.erro.fase}:`,...data.erro.mensagens]:['Nenhum erro.'];else if(tab==='Máquina virtual')lines=[`IP: ${current()?.ip??'—'} · Pilha: ${JSON.stringify(s.pilha)}`,`Memória: ${JSON.stringify(s.memoria)}`,`Posição: (${s.pos}) · direção: ${data.ambiente.rumos[s.rumo]}`,`Estado: ${status()}`, ...s.saida];else lines=data.paineis?.[tab]||[]}$('console').textContent=lines.join('\n');}
async function compile(run=false){if(!online){if(dirty)return notice('Edição e compilação exigem: python servidor.py');seek(0);if(run){playing=true;render()}return}const request=++compilation;playing=false;const text=source.value,name=filename;$('compileState').textContent='Compilando…';try{const r=await fetch('/api/compilar',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({fonte:text,nome:name,semente:data.semente??42})});if(!r.ok)throw Error((await r.json()).mensagem||'Falha do servidor');const d=await r.json();if(request!==compilation||source.value!==text)return;install(d);if(run&&events.length>1){playing=true;render()}}catch(e){$('compileState').textContent='Falha de conexão';notice(e.message)}}
function seek(n,animate=false){playing=false;const old=state();cursor=Math.max(0,Math.min(n,events.length-1));phase=0;oldState=old;newState=state();transition=animate;cleared=false;render()}
$('compile').onclick=()=>compile();$('run').onclick=async()=>{if(dirty)await compile(true);else{if(cursor>=events.length-1)seek(0);playing=events.length>1;render()}};$('pause').onclick=()=>{playing=false;render()};$('resume').onclick=()=>{playing=true;render()};$('reset').onclick=()=>manual?manualMove('inicio'):seek(0);$('step').onclick=()=>seek(cursor+1,true);$('back').onclick=()=>seek(cursor-1);$('progress').oninput=()=>seek(Number($('progress').value));$('clear').onclick=()=>{cleared=true;renderConsole()};$('tabs').onclick=e=>{if(e.target.dataset.tab){tab=e.target.dataset.tab;cleared=false;renderConsole()}};source.oninput=()=>{compilation++;dirty=true;playing=false;transition=false;syntax();$('compileState').textContent='A compilar';render()};source.onscroll=syncScroll;
$('examples').onchange=()=>{source.value=data.exemplos[$('examples').value];filename=$('examples').value;$('filename').textContent=filename;source.oninput();if(online)compile();else if(source.value===data.fonte){install(data)}else notice('Para compilar outro exemplo, inicie python servidor.py.')};
function download(text,name,type){const a=document.createElement('a');const url=URL.createObjectURL(new Blob([text],{type}));a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)}
$('save').onclick=()=>download(source.value,filename,'text/plain;charset=utf-8');$('open').onclick=()=>$('file').click();$('file').onchange=async()=>{const f=$('file').files[0];if(!f)return;if(f.size>131072)return notice('Arquivo limitado a 128 KiB.');source.value=await f.text();filename=f.name;$('filename').textContent=filename;source.oninput();$('file').value=''};
$('export').onclick=async()=>{if(!online){download('<!doctype html>\n'+document.documentElement.outerHTML,filename.replace(/\.robot$/i,'')+'.html','text/html');return}try{const r=await fetch('/api/exportar',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({fonte:source.value,nome:filename,semente:data.semente})});if(!r.ok)throw Error('Falha ao exportar');download(await r.text(),filename.replace(/\.robot$/i,'')+'.html','text/html')}catch(e){notice(e.message)}};
$('theme').onclick=()=>{document.body.classList.toggle('dark')};$('present').onclick=()=>{document.body.classList.toggle('presentation');$('present').textContent=document.body.classList.contains('presentation')?'Sair da apresentação':'Apresentação';focusLine()};$('fullscreen').onclick=async()=>{try{if(document.fullscreenElement)await document.exitFullscreen();else await document.documentElement.requestFullscreen()}catch{notice('Tela cheia indisponível neste navegador.')}};
$('mapView').onclick=()=>{view='map';$('mapView').classList.add('selected');$('frontView').classList.remove('selected')};$('frontView').onclick=()=>{view='front';$('frontView').classList.add('selected');$('mapView').classList.remove('selected')};
// Renderização: só interpola estados emitidos pela VM; nenhuma regra da DSL é executada aqui.
const mix=(a,b,t)=>a+(b-a)*t, smooth=t=>t*t*(3-2*t);
function point(p){return [130+p[0]*87+p[1]*48,405-p[1]*49+p[0]*10]}
function path(points,fill,stroke='#9dafc3',width=1){ctx.beginPath();points.forEach(([x,y],i)=>i?ctx.lineTo(x,y):ctx.moveTo(x,y));ctx.closePath();if(fill){ctx.fillStyle=fill;ctx.fill()}if(stroke){ctx.strokeStyle=stroke;ctx.lineWidth=width;ctx.stroke()}}
function line(x,y,X,Y,color,width=1){ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(X,Y);ctx.strokeStyle=color;ctx.lineWidth=width;ctx.lineCap='round';ctx.stroke()}
function text(t,x,y,color='#64748b',size=12){ctx.fillStyle=color;ctx.font=`${size}px "Segoe UI", Arial`;ctx.fillText(t,x,y)}
function rounded(x,y,w,h,r,fill,stroke='#66798d'){ctx.beginPath();ctx.roundRect(x,y,w,h,r);ctx.fillStyle=fill;ctx.fill();if(stroke){ctx.strokeStyle=stroke;ctx.lineWidth=1.4;ctx.stroke()}}
function circle(x,y,r,fill,stroke){ctx.beginPath();ctx.arc(x,y,r,0,Math.PI*2);ctx.fillStyle=fill;ctx.fill();if(stroke){ctx.strokeStyle=stroke;ctx.lineWidth=1.4;ctx.stroke()}}
function map(s){const dark=document.body.classList.contains('dark');for(let y=2;y>=0;y--)for(let x=0;x<6;x++){const [px,py]=point([x,y]);path([[px-43,py-25],[px+43,py-15],[px+91,py-64],[px+5,py-74]],(x+y)%2?(dark?'#253c53':'#dbe7f0'):(dark?'#203449':'#ecf3f8'),dark?'#3b5269':'#b9cbdc');if(y===0)text(x,px-2,py+3,dark?'#96abc2':'#71859b');if(x===0)text(y,px-62,py-45,dark?'#96abc2':'#71859b')}
text('X',660,474);text('Y',206,225);const start=point(data.ambiente.inicio);circle(start[0]+22,start[1]-39,11,'#ffffff55','#2563eb');text('INÍCIO',start[0]-1,start[1]+27,'#2563eb',10);
const goal=point(data.ambiente.meta);line(goal[0]+24,goal[1]-40,goal[0]+24,goal[1]-111,'#4a6577',3);path([[goal[0]+25,goal[1]-110],[goal[0]+62,goal[1]-100],[goal[0]+25,goal[1]-87]],'#16a34a','#15803d');
const positions=events.slice(0,cursor+1).filter(e=>e.tipo==='movimento').map(e=>e.estado.pos);const route=[data.ambiente.inicio,...positions];ctx.beginPath();route.forEach((p,i)=>{const [x,y]=point(p);i?ctx.lineTo(x+22,y-39):ctx.moveTo(x+22,y-39)});ctx.strokeStyle='#14b8a6';ctx.lineWidth=4;ctx.setLineDash([5,5]);ctx.stroke();ctx.setLineDash([]);
// Área do sensor usa a direção e a distância registradas pela VM.
const vec=[[1,0],[0,1],[-1,0],[0,-1]][s.rumo],end=[s.pos[0]+vec[0]*(s.sensores.distancia-.5),s.pos[1]+vec[1]*(s.sensores.distancia-.5)];const [ax,ay]=point(s.pos),[bx,by]=point(end);ctx.save();ctx.globalAlpha=.12;path([[ax+22,ay-42],[bx+10,by-51],[bx+35,by-28]],'#14b8a6',null);ctx.restore();line(ax+22,ay-39,bx+22,by-39,'#14b8a688',2);
for(const p of data.ambiente.paredes){const [x,y]=point(p);path([[x-34,y-20],[x+36,y-12],[x+36,y-94],[x-34,y-102]],'#8196aa');path([[x+36,y-12],[x+78,y-55],[x+78,y-137],[x+36,y-94]],'#586f86');path([[x-34,y-102],[x+36,y-94],[x+78,y-137],[x+8,y-145]],'#b3c2d0');for(let h=1;h<4;h++){line(x-34,y-20-h*20,x+36,y-12-h*20,'#60778f');line(x+36,y-12-h*20,x+78,y-55-h*20,'#3d566e')}line(x,y-98,x,y-17,'#60778f');line(x+57,y-115,x+57,y-33,'#3d566e')}
}
function limb(angle,x,y,leg=false,knee=0){ctx.save();ctx.translate(x,y);ctx.rotate(angle*Math.PI/180);circle(0,0,leg?8:9,'#9cabb9','#536878');const len=leg?30:29;rounded(-6,0,12,len,5,'#f1f5f9');circle(0,len,6,'#708599','#4e6478');ctx.translate(0,len);ctx.rotate(knee*Math.PI/180);rounded(-5,1,10,len-3,4,'#d9e2eb');if(leg){rounded(-8,len-3,23,10,4,'#415468');line(-4,len-1,11,len-1,'#a8bbcb',2)}else{rounded(-7,len-1,14,16,4,'#94a6b6');line(-3,len+5,-3,len+12,'#d5dfe8',1);line(2,len+5,2,len+12,'#d5dfe8',1)}ctx.restore()}
function robot(x,y,scale,s,walk,t,heading){ctx.save();ctx.translate(x,y);ctx.scale(scale,scale);ctx.save();ctx.scale(1,.25);const shadow=ctx.createRadialGradient(0,0,2,0,0,65);shadow.addColorStop(0,'#172c4d40');shadow.addColorStop(1,'#172c4d00');ctx.fillStyle=shadow;ctx.beginPath();ctx.ellipse(0,0,65,43,0,0,7);ctx.fill();ctx.restore();const swing=walk?Math.sin(t*Math.PI*4)*22:0,bob=walk?-Math.abs(Math.sin(t*Math.PI*4))*3:Math.sin(performance.now()/1100)*.7;ctx.translate(0,-155+bob);const facing=Math.cos(heading*Math.PI/180);ctx.scale(.76+Math.abs(facing)*.24,1);ctx.transform(1,0,Math.sin(heading*Math.PI/180)*.09,1,0,0);
limb(swing,-14,84,true,Math.max(0,-swing)*1.2);limb(-swing,14,84,true,Math.max(0,swing)*1.2);
const metal=ctx.createLinearGradient(-25,0,30,100);metal.addColorStop(0,'#fff');metal.addColorStop(.55,'#e1e9f0');metal.addColorStop(1,'#97aabd');
limb(-s.angulos.braco_esquerdo-swing*.55,32,34);limb(s.angulos.braco_direito+swing*.55,-32,34);
rounded(-8,7,16,20,4,'#64798c');line(-5,12,5,12,'#c1d0db',2);line(-5,17,5,17,'#c1d0db',2);path([[-25,23],[25,23],[21,66],[16,87],[-16,87],[-21,66]],metal,'#71869a',2);rounded(-15,35,30,17,5,'#183448');rounded(-10,40,20,6,2,'#14b8a6',null);circle(0,68,3,'#14b8a6');line(-15,75,15,75,'#9aaebb',2);circle(-30,32,8,'#dce6ee','#647a8e');circle(30,32,8,'#dce6ee','#647a8e');
ctx.save();ctx.translate(0,5);ctx.rotate(-s.angulos.cabeca*Math.PI/180);rounded(-27,-38,54,43,12,metal);rounded(-22,-27,44,21,7,'#102438','#435b70');const blink=Math.sin(performance.now()/2300)>.997;rounded(-15,-21,9,blink?2:7,3,'#5eead4',null);rounded(6,-21,9,blink?2:7,3,'#5eead4',null);line(-7,-1,7,-1,'#a8bbc9',2);ctx.restore();ctx.restore()}
function duration(e){if(e?.tipo==='movimento')return .75;if(e?.tipo==='episodio')return .065;if(e?.instrucao==='JOINT'||e?.instrucao==='TURN')return .65;return .32}
function draw(now){const dt=Math.min(.08,(now-lastTime)/1000||0);lastTime=now;const speed=Number($('speed').value);if(playing||transition){phase+=dt*speed/duration(current());if(phase>=1){phase=0;transition=false;if(manual)manualControls();if(playing){if(cursor<events.length-1){oldState=state();cursor++;newState=state();transition=true;cleared=false;render()}else{playing=false;render()}}}}
const dpr=Math.min(devicePixelRatio||1,2),w=canvas.clientWidth,h=canvas.clientHeight;if(canvas.width!==Math.round(w*dpr)||canvas.height!==Math.round(h*dpr)){canvas.width=Math.round(w*dpr);canvas.height=Math.round(h*dpr)}ctx.setTransform(dpr,0,0,dpr,0,0);ctx.clearRect(0,0,w,h);const k=Math.min(w/800,h/550);ctx.translate((w-800*k)/2,(h-550*k)/2);ctx.scale(k,k);const s=state();let visual={...s,pos:[...s.pos],angulos:{...s.angulos}},walk=false,heading=s.rumo*90;if(transition&&oldState&&newState){const p=smooth(Math.min(1,phase));visual.pos=oldState.pos.map((a,i)=>mix(a,newState.pos[i],p));for(const key in visual.angulos)visual.angulos[key]=mix(oldState.angulos[key],newState.angulos[key],p);walk=oldState.pos.some((v,i)=>v!==newState.pos[i]);const delta=((newState.rumo-oldState.rumo+6)%4)-2;heading=(oldState.rumo+delta*p)*90}
if(view==='map'){map(visual);const [x,y]=point(visual.pos);robot(x+22,y-40,.79,visual,walk,phase,heading);const e=current();if(e?.tipo==='erro'){ctx.save();ctx.strokeStyle='#dc2626';ctx.lineWidth=3;ctx.beginPath();ctx.ellipse(x+22,y-39,40,15,0,0,7);ctx.stroke();ctx.restore()}text(`(${s.pos}) · ${data.ambiente.rumos[s.rumo]}`,x-20,y+20,'#2563eb',11);const a=[[1,0],[0,-1],[-1,0],[0,1]][s.rumo];line(x+22,y-39,x+22+a[0]*23,y-39+a[1]*23,'#2563eb',3)}else{ctx.save();ctx.globalAlpha=.22;map(s);ctx.restore();robot(400,455,2.08,visual,walk,phase,heading);text('ARTICULAÇÕES · POSE FRONTAL',32,505,'#64748b',12);text(`Direção no mapa: ${data.ambiente.rumos[s.rumo]}`,32,525,'#64748b',12)}requestAnimationFrame(draw)}
function manualControls(){
    $('manual').disabled=!online;
    $('manual').title=online?'Mover o robô pelas setas':'Inicie python servidor.py para usar o teclado';
    $('manual').classList.toggle('selected',manual);
    $('manual').setAttribute('aria-pressed',String(manual));
    $('manual').textContent=manual?'⌨ Sair do modo manual':'⌨ Modo manual';
    $('manualHelp').hidden=!manual;
    source.readOnly=manual;
    for(const [id,output,key] of [['rightAngle','rightValue','braco_direito'],['leftAngle','leftValue','braco_esquerdo'],['headAngle','headValue','cabeca']]){
        $(id).value=state().angulos[key];$(output).textContent=state().angulos[key]+'°';
    }
    for(const control of $('manualHelp').querySelectorAll('button,input'))control.disabled=manualBusy||transition;

    for(const id of ['compile','run','pause','resume','back','step','progress','examples','open','export']){
        if(manual)$(id).disabled=true;
    }
    if(!manual){$('progress').disabled=false;$('examples').disabled=false;$('open').disabled=false;}
    $('reset').disabled=manual&&manualBusy;
}
async function manualMove(tecla,valor=null){
    if(!manual||manualBusy||(transition&&tecla!=='inicio'))return;
    const version=manualVersion,previous=state();
    manualBusy=true;render();
    try{
        const response=await fetch('/api/controle',{method:'POST',headers:{'Content-Type':'application/json'},
            body:JSON.stringify({tecla,estado:previous,valor})});
        const result=await response.json();
        if(!response.ok)throw Error(result.mensagem||'Falha ao mover');
        if(!manual||version!==manualVersion)return;
        if(tecla==='inicio')events=[];
        const spoken=result.eventos.findLast(e=>e.instrucao==='SPEAK'&&e.estado.saida.length>e.anterior.saida.length);
        manualSpeech=spoken?spoken.estado.saida.at(-1):null;
        if(tecla==='sensores')tab='Saída';
        const incoming=result.eventos.filter(e=>tecla==='inicio'||e.tipo!=='inicio');
        for(const event of incoming){event.indice=events.length;events.push(event);}
        cursor=events.length-1;oldState=previous;newState=state();phase=0;
        transition=tecla!=='inicio';cleared=false;
        if(result.erro){tab='Erros';notice(result.erro.mensagens.join(' · '));}
        else if(state().pos.every((v,i)=>v===data.ambiente.meta[i]))notice('Objetivo alcançado!');
    }catch(error){if(manual&&version===manualVersion)notice('Controle manual: '+error.message+'. Reinicie python servidor.py se necessário.');}
    finally{if(version===manualVersion){manualBusy=false;render();}}
}
$('manual').onclick=async()=>{
    if(!online)return notice('Inicie python servidor.py para usar as setas.');
    manualVersion++;compilation++;
    if(manual){
        manual=false;manualBusy=false;manualSpeech=null;
        ({events,cursor,dirty}=savedPlayback);savedPlayback=null;
        transition=false;phase=0;playing=false;
        $('mode').textContent='SERVIDOR LOCAL';render();return;
    }
    savedPlayback={events,cursor,dirty};manual=true;playing=false;transition=false;dirty=false;
    events=[];cursor=0;phase=0;
    $('mode').textContent='SETAS · CONTROLE MANUAL';render();
    await manualMove('inicio');
    if(manual)canvas.focus({preventScroll:true});
};
$('robotActions').onclick=event=>{
    const button=event.target.closest('[data-action]');
    if(button)manualMove(button.dataset.action);
};
for(const [id,output] of [['rightAngle','rightValue'],['leftAngle','leftValue'],['headAngle','headValue']]){
    $(id).oninput=()=>$(output).textContent=$(id).value+'°';
    $(id).onchange=()=>manualMove($(id).dataset.joint,Number($(id).value));
}
$('speechForm').onsubmit=event=>{event.preventDefault();manualMove('falar',$('speechText').value);};
document.addEventListener('keydown',event=>{
    if(!manual||!['ArrowUp','ArrowDown','ArrowLeft','ArrowRight'].includes(event.key))return;
    if(event.altKey||event.ctrlKey||event.metaKey||event.shiftKey)return;
    if(event.target.closest('input,textarea,select,[contenteditable="true"]'))return;
    event.preventDefault();manualMove(event.key);
});
install(data);requestAnimationFrame(draw);

