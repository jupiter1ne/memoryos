"""Self-contained browser instruments shared by Loom and Sound."""
PANEL = r"""
<div id="instruments">
  <div class="bar-group">
    <button class="btn primary" id="night">▶ Neon Hours · synth demo</button>
    <button class="btn" id="beat">▶ Play beat</button>
    <button class="btn" id="bandStop">Stop</button>
    <button class="btn" id="saveBand">Save loop · WAV</button>
    <output id="bandState" aria-live="polite">Four bars · ready to play</output>
  </div>
  <details id="drumPanel"><summary>Drum loop · Tap a square to change the beat</summary>
    <div class="bar-group"><select id="patterns" aria-label="Beat"><option>New wave</option><option>Disco</option><option>Half time</option><option>Clear</option></select>
    <button class="btn" id="saveBeat">Save drums · WAV</button></div>
    <div style="overflow:auto"><div id="steps"></div></div>
  </details>
  <details id="keysPanel"><summary>Guitar Keys · Plug in or tap the keys</summary>
    <div class="bar-group"><select id="tone" aria-label="Keyboard sound"><option>Electric piano</option><option>Glass synth</option><option>Warm organ</option></select>
    <select id="inputs" aria-label="Guitar input"><option value="">Default audio input</option></select>
    <button class="btn" id="plug">Enable guitar</button><output id="pitch">—</output></div>
    <p>Use headphones. Play one clean note at a time. Select Play beat to start a loop, then tap keys or play your guitar.</p>
    <div id="keys"></div>
    <div class="bar-group"><button class="btn" id="capture">● Record 4 bars</button>
    <button class="btn" id="hearBand" disabled>Play last take</button>
    <button class="btn" id="keepBand" disabled>Use take as riff</button></div>
  </details>
  <details id="soundShelf" hidden><summary>Sound Vault · Hear a clip</summary><div id="clips" class="bar-group"></div></details>
</div>
"""
STYLE = """
#instruments {background:#221e1b;border:1px solid #584336;border-radius:12px;padding:14px}
#instruments details {border-top:1px solid #483830;margin-top:10px;padding-top:6px}
#instruments output {font-size:13px;color:#80e3df}
#steps {display:grid;grid-template-columns:54px repeat(16,1fr);gap:4px;min-width:475px;align-items:center;margin-top:10px;font:12px monospace}
#steps button {background:#413733;border:0;border-radius:4px;height:28px;cursor:pointer}
#steps button[data-beat] {background:#59483e}
#steps button[aria-pressed=true] {background:var(--hit)}
#steps button.now {outline:2px solid white}
#keys {display:flex;gap:3px;margin:12px 0}
#keys button {cursor:pointer;flex:1;border:0;border-radius:4px;background:#f2dab4;color:#201916;height:70px;padding:0;min-width:0}
#keys button.black {background:#100f11;color:#ffdc9e;height:51px}
#keys button.live {background:#ff794b;color:black}
#loom #instruments p {font-size:14px}
"""
SCRIPT = r"""
  let beatTimer, tracking, guitar, guitarSource, connecting=false, captureTimer;
  let bandStart=0, cursor=0, mode="", lastMix=null, savedMode="demo", savedTempo=110;
  let events=[], busyInput=0;
  const state=byId("bandState"), voices=new Set(), rows=["Kick","Snare","Hat","Clap"];
  const patterns=[
    [0x4141,0x1010,0x5555,0x1000],[0x1111,0x1010,0x4444,0x1010],
    [0x1041,0x0100,0x5155,0x0100],[0,0,0,0]];
  const cells=[];
  let pattern=patterns[0].slice();
  function paint(){
    cells.forEach((b,i)=>b.setAttribute("aria-pressed",String(!!(pattern[i>>4] & (1<<(i%16))))));
  }
  rows.forEach((name,r)=>{
    const title=document.createElement("span");title.textContent=name;byId("steps").append(title);
    for(let i=0;i<16;i++){
      const b=document.createElement("button");b.setAttribute("aria-label",name+" "+(i+1));
      b.style.setProperty("--hit",["#fe774c","#e7bc68","#78d6cd","#d697d5"][r]);
      if(i%4===0)b.dataset.beat="yes";
      b.onclick=()=>{if(mode==="capture")return;pattern[r]^=1<<i;paint();};
      cells.push(b);byId("steps").append(b);
    }
  });
  paint();
  byId("patterns").onchange=e=>{pattern=patterns[e.target.selectedIndex].slice();paint();};
  function source(engine,node,start,end){
    if(engine===ctx){voices.add(node);node.onended=()=>voices.delete(node);}
    node.start(start);node.stop(end);
  }
  const kits=rows.map((_,r)=>{
    const buf=ctx.createBuffer(1,Math.ceil(ctx.sampleRate*[.42,.28,.095,.27][r]),ctx.sampleRate);
    const a=buf.getChannelData(0);let prev=0;
    for(let i=0;i<a.length;i++){
      const t=i/ctx.sampleRate,n=Math.random()*2-1,hi=n-prev;prev=n;
      a[i]=r===0?.36*Math.sin(6.283*(48*t+1.65*(1-Math.exp(-42*t))))*Math.exp(-9*t):
        r===1?.16*(n+.45*Math.sin(1180*t))*Math.exp(-16*t):
        r===2?.075*hi*Math.exp(-48*t):.115*hi*Math.exp(-13*t)*(t<.045&&t%.015>.006?.1:1);
    }
    return buf;
  });
  function key(e,n,t,len,tone,amp=.095){
    const f=440*2**((n-69)/12);
    const g=e.createGain();g.connect(e.destination);
    g.gain.setValueAtTime(0,t);g.gain.linearRampToValueAtTime(amp,t+.008);
    g.gain.exponentialRampToValueAtTime(amp*(tone===2?.76:.24),t+len);
    g.gain.linearRampToValueAtTime(0,t+len+.09);
    for(const mult of [[1,2.003],[1,3.002],[1,1.005]][tone]){
      const o=e.createOscillator();o.frequency.value=f*mult;o.type=tone===2?"triangle":"sine";
      o.connect(g);source(e,o,t,t+len+.1);
    }
  }
  function step(e,i,t,s,demo,pat){
    kits.forEach((buf,r)=>{
      if(!(pat[r]&(1<<(i%16))))return;
      const src=e.createBufferSource();src.buffer=buf;src.connect(e.destination);
      source(e,src,t,t+buf.duration);
    });
    if(!demo)return;
    const bar=(i>>4)%4, k=i%16, root=[38,34,41,36][bar];
    if([0,3,6,8,11,14].includes(k))key(e,root+(k===6||k===14?12:0),t,s*1.25,2,.105);
    if(k===0)[12,bar===0?15:16,19].forEach(n=>key(e,root+n,t,s*14,2,.026));
    const melody=[[69,72,76,74],[65,69,72,77],[72,76,81,79],[67,74,76,72]];
    if([0,5,8,12].includes(k)){
      const n=melody[bar][[0,5,8,12].indexOf(k)];
      key(e,n,t,s*2.6,1,.067);key(e,n,t+s*3,s,0,.024);
    }
  }
  function stopBand(){
    clearInterval(beatTimer);clearTimeout(captureTimer);
    for(const node of voices){try{node.stop();}catch{}}
    voices.clear();mode="";busyInput++;connecting=false;
    if(guitar)guitar.getTracks().forEach(t=>t.stop());
    guitar=null;guitarSource?.disconnect();guitarSource=null;cancelAnimationFrame(tracking);
    byId("plug").textContent="Enable guitar";byId("pitch").textContent="—";
    byId("patterns").disabled=false;byId("inputs").disabled=false;
    cells.forEach(b=>b.classList.remove("now"));state.textContent="Ready";
  }
  async function bounce(kind,bpm,pat,notes){
    const s=15/bpm,count=kind==="drums"?16:64;
    const e=new OfflineAudioContext(1,Math.round(44100*s*count),44100);
    for(let i=0;i<count;i++)step(e,i,i*s,s,kind==="demo",pat);
    notes.forEach(v=>key(e,v.n,v.time,.32,v.tone));
    return e.startRendering();
  }
  function playBand(kind){
    if(!guitar)haltLoom();else{
      clearInterval(beatTimer);clearTimeout(captureTimer);
      for(const v of voices)v.stop();
    }
    ctx.resume();mode=kind;events=[];cursor=0;
    savedTempo=Math.min(240,Math.max(40,Number(elBpm.value)||110));
    const s=15/savedTempo,pat=pattern.slice();
    const recording=kind==="capture";
    byId("patterns").disabled=recording;
    bandStart=ctx.currentTime+(recording?4*s:.06);
    function run(){
      const now=ctx.currentTime;
      while(bandStart+cursor*s<now+.09&&(!recording||cursor<64)){
        const t=bandStart+cursor*s;
        if(t>=now-.025)step(ctx,cursor,t,s,kind==="demo",pattern);
        cursor++;
      }
      const index=Math.floor((now-bandStart)/s);
      cells.forEach((b,i)=>b.classList.toggle("now",i%16===index%16));
      state.textContent=index<0?"Get ready":(recording?"● Recording":kind==="demo"?"Neon Hours":"Beat")+" · bar "+(1+(index>>4)%4);
    }
    run();beatTimer=setInterval(run,25);
    if(!recording)savedMode=kind;
    if(recording)captureTimer=setTimeout(async()=>{
      const take=events.slice(),tempo=savedTempo;
      stopBand();savedMode="capture";
      lastMix=await bounce("capture",tempo,pat,take);
      byId("hearBand").disabled=byId("keepBand").disabled=false;
      state.textContent="Take ready · "+take.length+" notes · Save loop";
    },(bandStart-ctx.currentTime+64*s)*1000);
  }
  byId("beat").onclick=()=>playBand("drums");
  byId("night").onclick=()=>playBand("demo");
  byId("capture").onclick=()=>playBand("capture");
  byId("bandStop").onclick=haltLoom;
  byId("saveBeat").onclick=async()=>downloadAudio(await bounce("drums",Math.min(240,Math.max(40,+elBpm.value||110)),pattern,[]),"Loom-drums");
  byId("saveBand").onclick=async()=>downloadAudio(savedMode==="capture"&&lastMix?lastMix:
    await bounce(savedMode,savedTempo,pattern,[]),"Loom-loop");
  byId("hearBand").onclick=()=>{haltLoom();ctx.resume();schedule(lastMix,ctx.currentTime,lastMix.duration,.9);};
  byId("keepBand").onclick=()=>{
    elBpm.value=String(240/lastMix.duration*4);barSeconds=lastMix.duration/4;
    weave(()=>lastMix);
  };
  const notes=["C","C♯","D","D♯","E","F","F♯","G","G♯","A","A♯","B"];
  function strike(n){
    if(cancelMic)return;
    ctx.resume();const t=ctx.currentTime,tone=byId("tone").selectedIndex;
    key(ctx,n,t,.32,tone);
    byId("pitch").textContent=notes[n%12]+(Math.floor(n/12)-1);
    const button=byId("keys").children[n%12];
    button.classList.add("live");setTimeout(()=>button.classList.remove("live"),190);
    if(mode==="capture"&&t>=bandStart)events.push({n,time:t-bandStart,tone});
  }
  notes.forEach((name,i)=>{
    const b=document.createElement("button");b.textContent=name;
    if(name.includes("♯"))b.className="black";
    b.onclick=()=>strike(60+i);byId("keys").append(b);
  });
  function detect(samples,rate){
    const stride=Math.max(1,Math.round(rate/12000)), size=Math.floor(samples.length/stride);
    let power=0;
    for(let i=0;i<size;i++)power+=samples[i*stride]**2;
    if(power/size<.00008)return -1;
    const max=Math.min(Math.floor(size*.55),Math.ceil(rate/(stride*76)));
    let best=0,winner=0,prev=0;
    for(let lag=Math.floor(rate/(stride*1200));lag<=max;lag++){
      let xy=0,xx=0,yy=0;
      for(let i=0;i<size-lag;i++){
        const a=samples[i*stride],b=samples[(i+lag)*stride];
        xy+=a*b;xx+=a*a;yy+=b*b;
      }
      const corr=2*xy/(xx+yy+1e-9);
      if(prev>.82&&corr<prev&&prev>best){best=prev;winner=lag-1;break;}
      prev=corr;
    }
    if(!winner)return -1;
    return Math.round(69+12*Math.log2(rate/(stride*winner*440)));
  }
  async function listInputs(){
    const sel=byId("inputs"),old=sel.value;sel.length=1;
    for(const device of await navigator.mediaDevices.enumerateDevices()){
      if(device.kind==="audioinput"&&device.deviceId&&device.deviceId!=="default")
        sel.add(new Option(device.label||"Audio input "+sel.length,device.deviceId));
    }
    sel.value=old;
  }
  byId("keysPanel").ontoggle=()=>{if(byId("keysPanel").open)listInputs().catch(()=>{});};
  byId("plug").onclick=async()=>{
    if(guitar||connecting){stopBand();return;}
    if(cancelMic)return;
    const request=++busyInput;connecting=true;
    try{
      await ctx.resume();
      const id=byId("inputs").value;
      const stream=await navigator.mediaDevices.getUserMedia({audio:{deviceId:id?{exact:id}:undefined,echoCancellation:false,noiseSuppression:false,autoGainControl:false}});
      if(request!==busyInput){stream.getTracks().forEach(t=>t.stop());return;}
      guitar=stream;guitarSource=ctx.createMediaStreamSource(stream);
      const analyser=ctx.createAnalyser();analyser.fftSize=ctx.sampleRate>54000?4096:2048;
      guitarSource.connect(analyser);
      byId("inputs").disabled=true;byId("plug").textContent="Disconnect guitar";
      const samples=new Float32Array(analyser.fftSize);
      let last=-1,prior=-1,stable=0;
      function track(){
        analyser.getFloatTimeDomainData(samples);
        const n=detect(samples,ctx.sampleRate);
        stable=n===prior?stable+1:1;prior=n;
        if(stable>=2&&last!==n){last=n;if(n>=0)strike(n);}
        tracking=requestAnimationFrame(track);
      }
      track();
    }catch(e){stopBand();state.textContent=e.message;}
    finally{connecting=false;}
  };
  window.addEventListener("pagehide",stopBand);
  document.addEventListener("keydown",e=>{if(e.key==="Escape"&&(mode||guitar||connecting))haltLoom();});
"""
