"""Shared Loom controls for standalone use and Jupiter Sound."""
if __package__:
    from . import loom_instruments
else:
    import loom_instruments

LOOM_STYLE = loom_instruments.STYLE + r"""  #loom {background:#181513;color:#fff0d6;width:min(720px,94vw);max-height:94vh;
    padding:0;border:1px solid #684532;border-radius:16px;box-shadow:0 22px 90px #000b}
  #loom::backdrop {background:#090707da}
  #loom img {display:block;width:100%;height:auto;object-fit:contain;background:#090706}
  #loomClose {position:absolute;top:12px;right:12px;background:#17110eee}
  #loom section {padding:16px 20px;display:grid;gap:12px}
  #loom .btn {padding:9px 13px;border-radius:7px}
  #loomBars,#memories {display:flex;gap:7px;flex-wrap:wrap}
  #loomBars span {flex:1;border-top:4px solid #564338;padding-top:5px;font-size:11px}
  #loomBars .lit {border-color:#ff7149;color:#ffaf78}
  #memories button {flex:1;min-width:140px;overflow-wrap:anywhere;text-align:left;
    background:#2c211c;color:#ffe3bf;white-space:pre-line;line-height:1.6}
  #memories button[aria-pressed=true] {border-color:#ff9166;background:#49271e}
  #loomSource {overflow-wrap:anywhere;white-space:pre-line;font:12px/1.6 monospace;color:#e8be9a}
  #loom button:disabled {opacity:.45;cursor:default}
  #loom [hidden] {display:none!important}
  #loom:has(#memories button) img {height:clamp(115px,18vh,185px);object-position:50% 50%}
  #loom canvas {display:block;width:100%;height:42px}
  #loom .bar-group {display:flex;gap:8px;align-items:center;flex-wrap:wrap}
  #loomSource:empty,#memories:empty {display:none}
  #loom button:focus-visible {outline:2px solid #ffbd76}
  #memories .btn {font:14px/1.4 "Segoe UI",sans-serif;display:flex;flex-direction:column;align-items:stretch;gap:6px;padding:15px}
  #memories small {color:#e0c8b3;font-size:13px}
  #memories strong {font:600 21px/1.15 Georgia,serif;color:#ffefd5}
  #memories .tape {font:700 12px/1.5 monospace;letter-spacing:.08em}
  #memories canvas {margin-top:auto}
  #loom details summary {cursor:pointer;color:#ffcf97;font-weight:600;padding:5px 0}
  #loom .archive {padding:8px 14px;border:1px solid #624331;border-radius:9px;background:#251e19}
  #loom .archive input {display:block;font:inherit;padding:7px;width:100%;margin:5px 0}
  #loom .archive label {flex:1;min-width:120px}
  #loom #loomSource {color:#ead6bf;font:15px/1.5 "Segoe UI",sans-serif}
  #loomSource strong {font:22px Georgia,serif;color:#ffdda0}
  #loomSource code {font-size:12px}
  #loom .cue {position:relative;height:14px;background:#534338;border-radius:4px;overflow:hidden;margin:8px 0}
  #loom .cue i,#loom .cue b {position:absolute;height:100%;background:#e78146}
  #loom .cue b {width:3px;background:#fff}
  #loom #loomContext {background:#e9be83;color:#27170e}
  #barLab {border:1px solid #805338;background:linear-gradient(115deg,#322119,#191614);border-radius:10px;padding:15px}
  #barLab h2 {font:24px Georgia,serif;color:#ffdfa9;margin:0}
  #barLab p {font-size:14px;line-height:1.5;margin:7px 0 12px;color:#f2dbc0}
  #barTape {display:grid;grid-template-columns:repeat(4,1fr);gap:5px;margin:12px 0}
  #barTape span {padding:9px 6px;background:#413329;border-radius:4px;color:#f4dfc6;font:600 13px/1.4 "Segoe UI",sans-serif}
  #barTape span.live {color:#21150f;background:#ffb460}
  #barTape span.live:nth-child(2) {background:#72e1d5}
  #barLab .btn {font-size:14px}
  #barLab #barMsg {color:#8fe7d7}
  #loom .btn {min-height:39px}
  #loom select {font:inherit;color:#fbe9ce;background:#2a2421;border:1px solid #59463d;border-radius:7px;padding:7px 10px}
  #loom #advice {line-height:1.55;margin-top:6px;display:grid;gap:10px}
  #loom #advice p {margin:0;color:#e0c8b3;font-size:13px}
  #loom button:focus-visible,#loom select:focus-visible,#loom input:focus-visible {outline:2px solid #ffbd76;outline-offset:1px}
  @media(max-width:640px){#memories .btn{min-width:100%}#loom .bar-group .btn{flex:auto}}
"""

LOOM_PANEL = r"""<dialog id="loom" aria-label="Jupiter Loom">
  <img src="/assets/jupiter_loom.png" alt="Jupiter Loom">
  <button class="btn" id="loomClose">Close</button>
  <section>
    """ + loom_instruments.PANEL + r"""
    <div class="bar-group">
      <button class="btn primary" id="loomRecord">● Record 4 bars</button>
      <button class="btn" id="loomTrack">Use armed track</button>
      <button class="btn" id="loomFile">Open audio</button>
      <button class="btn" id="loomDemo">Try a demo riff</button>
      <input hidden type="file" id="loomInput" accept="audio/*">
      <span id="loomTempo"></span>
    </div>
    <div id="loomBars"><span>01 · Riff</span><span>02</span><span>03</span><span>04</span></div>
    <div role="status" id="loomStatus"></div>
      <div id="riffTools" class="archive" hidden>
        <div class="bar-group">
          <button class="btn" id="quickSave">Keep this riff</button>
          <button class="btn primary" id="coach">Ask for feedback</button>
          <button class="btn" id="speak" disabled>Read aloud</button>
          <label><input style="display:inline;width:auto" id="autoSpeak" type="checkbox"> Speak feedback</label>
        </div>
        <p><label><input style="display:inline;width:auto" id="useAI" type="checkbox" checked> Local Qwen</label> ·
        <label><input style="display:inline;width:auto" id="useWeb" type="checkbox"> Check Guitar World online</label></p>
        <div id="advice" role="status"></div>
      </div>
    <div id="memories"></div>
    <button id="reprise" hidden style="background:transparent;border:0;border-left:3px solid #ffb061;padding:9px 14px;color:#ffe1a9;text-align:left;font:18px Georgia,serif;cursor:pointer"></button>
    <section id="barLab" hidden>
      <h2>Leave me a bar</h2>
      <p id="barIntro"></p>
      <div id="barTape"><span>01 · Listen</span><span>02 · Answer</span><span>03 · Listen</span><span>04 · Reveal</span></div>
      <div class="bar-group">
        <button class="btn primary" id="barRiff">Try with my riff</button>
        <button class="btn" id="barMic">● Record my answer</button>
        <button class="btn" id="barStop">Stop</button>
      </div>
      <p role="status" id="barMsg"></p>
      <div id="barResult" hidden>
        <div class="bar-group">
          <button class="btn" id="barReplay">Hear both endings</button>
          <button class="btn" id="barSave">Save comparison · WAV</button>
          <button class="btn" id="barSolo">Save my answer · WAV</button>
          <button class="btn" id="barKeep" hidden>Keep my ending in the archive</button>
        </div>
      </div>
    </section>
    <div id="loomSource"></div>
    <div class="bar-group" id="takeActions" hidden>
      <button class="btn" id="loomContext">Hear the surrounding take</button>
      <button class="btn" id="loomRepeat">Loop passage</button>
      <button class="btn" id="loomTogether">● Play along</button>
      <small>Use headphones to record a new part.</small>
    </div>
    <div class="bar-group">
      <button class="btn primary" id="loomPlay" disabled>Play weave</button>
      <button class="btn" id="loomDry" disabled>Riff alone</button>
      <button class="btn" id="loomStop">Stop</button>
      <button class="btn" id="loomReset">New take</button>
      <button class="btn" id="loomSave" disabled>Save WAV</button>
    </div>
    <div class="bar-group" id="duetActions" hidden>
      <button class="btn" id="listenDuet">Play both takes</button>
      <button class="btn" id="saveDuet">Save both · WAV</button>
      <button class="btn" id="saveNew">Save new part · WAV</button>
    </div>
  </section>
</dialog>
"""

AUDIO_UTILS = r"""  function fmtTime(s) {
    const m = Math.floor(s / 60);
    return `${String(m).padStart(2, "0")}:${(s % 60).toFixed(1).padStart(4, "0")}`;
  }

  function audioBufferToWavBytes(buf) {
    const numCh = Math.min(2, buf.numberOfChannels), sr = buf.sampleRate, len = buf.length;
    const dataBytes = len * numCh * 2, ab = new ArrayBuffer(44 + dataBytes), v = new DataView(ab);
    const ws = (o, s) => { for (let i = 0; i < s.length; i++) v.setUint8(o + i, s.charCodeAt(i)); };
    ws(0, "RIFF"); v.setUint32(4, 36 + dataBytes, true); ws(8, "WAVE");
    ws(12, "fmt "); v.setUint32(16, 16, true); v.setUint16(20, 1, true);
    v.setUint16(22, numCh, true); v.setUint32(24, sr, true);
    v.setUint32(28, sr * numCh * 2, true); v.setUint16(32, numCh * 2, true); v.setUint16(34, 16, true);
    ws(36, "data"); v.setUint32(40, dataBytes, true);
    const chData = Array.from({ length: numCh }, (_, c) => buf.getChannelData(c));
    let off = 44;
    for (let i = 0; i < len; i++) {
      for (let c = 0; c < numCh; c++) {
        const s = Math.max(-1, Math.min(1, chData[c][i]));
        v.setInt16(off, s < 0 ? s * 0x8000 : s * 0x7FFF, true);
        off += 2;
      }
    }
    return new Uint8Array(ab);
  }

  function bytesToBase64(u8) {
    let bin = "";
    for (let i = 0; i < u8.length; i += 0x8000) bin += String.fromCharCode(...u8.subarray(i, i + 0x8000));
    return btoa(bin);
  }

  function base64ToArrayBuffer(b64) {
    const bin = atob(b64), u8 = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) u8[i] = bin.charCodeAt(i);
    return u8.buffer;
  }

"""

LOOM_SCRIPT = r"""  // Loom auditions stay separate from project stems and never overwrite the armed track.
  const byId = id => document.getElementById(id);
  const loom = byId("loom"), status = byId("loomStatus"), cards = byId("memories");
  const bars = [...byId("loomBars").children];
  let barSeconds, riff, memories = [], generation = 0, cancelMic, meter;
""" + loom_instruments.SCRIPT + r"""
  async function postLoom(path,body) {
    const r=await fetch(path,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)});
    const data=await r.json();
    if(!r.ok)throw Error(data.error || "Loom couldn’t load this recording.");
    return data;
  }
  let coaching=0;
  byId("coach").onclick=async()=>{
    const audio=riff,id=++coaching,out=byId("advice"),version=generation;
    byId("speak").disabled=true;out.textContent="Listening to the riff…";
    const online=byId("useWeb").checked,ai=byId("useAI").checked;
    try {
      const data=await postLoom("/api/loom/coach",{wav_base64:bytesToBase64(audioBufferToWavBytes(audio)),online,ai});
      if(id!==coaching||audio!==riff)return;
      const words=data.observation+" "+data.exercise;
      out.textContent=words;
      const sections=document.createElement("div");sections.className="bar-group";
      for(const part of data.parts){
        const btn=document.createElement("button");btn.className="btn";
        btn.textContent="▶ Section "+part.section+" · "+part.db+" dBFS";
        btn.title=fmtTime(part.start)+" to "+fmtTime(part.end);
        btn.onclick=()=>{haltLoom();ctx.resume();const clip=sliceAudio(audio,part.start,part.end-part.start);
          schedule(clip,ctx.currentTime+.04,clip.duration,.9);
          status.textContent="Section "+part.section+" · "+btn.title;};
        sections.append(btn);
      }
      out.append(sections);
      const line=document.createElement("p"),link=document.createElement("a");
      link.href=data.url;link.rel="noopener noreferrer";link.target="_blank";link.style.color="#ffbd76";
      link.textContent="Guitar World · "+data.artist;
      line.textContent=(data.ai?"Local Qwen":ai?"Built-in exercise · AI unavailable":"Built-in exercise")+
        (data.live?" · Lesson checked online":online?" · Offline reference":" · Saved reference")+" · ";
      line.append(link);out.append(line);
      byId("speak").disabled=false;
      byId("speak").onclick=()=>{
        haltLoom();
        const voice=window.speechSynthesis?.getVoices().find(v=>v.localService&&v.lang.startsWith("en"));
        if(!voice){status.textContent="No local English voice found. The written feedback is above.";return;}
        const u=new SpeechSynthesisUtterance(words);u.voice=voice;u.rate=.94;speechSynthesis.speak(u);
      };
      if (byId("autoSpeak").checked && version===generation && loom.open) byId("speak").click();
    }catch(e){if(id===coaching)out.textContent=e.message;}
  };
  window.speechSynthesis?.getVoices();
  function haltLoom() {
    stopBand();
    if (window.speechSynthesis?.speaking) speechSynthesis.cancel();
    generation++;
    if (cancelMic) { cancelMic(); cancelMic = null; }
    clearInterval(meter);
    for (const part of byId("barTape").children) part.classList.remove("live");
    byId("barMsg").textContent = "";
    stopPlayback();
    bars.forEach(b => b.classList.remove("lit"));
    for (const id of ["loomRecord","loomTrack","loomFile","loomDemo"]) byId(id).disabled = false;
    elBpm.disabled = false;
    byId("loomPlay").disabled = !memories.length;
    byId("loomSave").disabled = !riff;
    byId("loomDry").disabled = !riff;
  }
  function progress(start) {
    const tick = () => {
      const n = Math.floor((ctx.currentTime - start) / barSeconds);
      bars.forEach((b,i) => b.classList.toggle("lit", i === n));
      if (cancelMic && n >= 0 && n < 4) {
        const beat = Math.floor((ctx.currentTime - start) * 4 / barSeconds) % 4;
        status.textContent = "Recording · bar " + (n+1) + " of 4   " + "● ".repeat(beat+1) + "○ ".repeat(3-beat);
      }
    };
    tick(); meter = setInterval(tick, 40);
  }
  byId("openLoom").onclick = () => {
    if (mediaRec?.state === "recording") return alert("Finish your Sound recording first.");
    stopPlayback();
    const bpm = Math.max(40, Math.min(240, Number(elBpm.value) || 110));
    if (barSeconds !== 240 / bpm) resetLoom();
    barSeconds = 240 / bpm;
    byId("loomTempo").textContent = (byId("loomTempoLabel") ? "" : bpm + " BPM · ") + "4/4";
    status.textContent = memories.length ? "Choose a memory to hear where it came from." :
      "Play a riff or open a recording. Your audio stays on this computer.";
    if (!loom.open) loom.showModal();
  };
  byId("loomClose").onclick = () => loom.close();
  loom.onclose = haltLoom;
  byId("loomStop").onclick = () => { haltLoom(); status.textContent = "Stopped."; };
  byId("loomReset").onclick = () => { resetLoom(); status.textContent = "Ready for a new take."; };
  function resetLoom() {
    byId("reprise").hidden=true;byId("reprise").onclick=null;
    if (byId("rescueStage")) byId("rescueStage").hidden=true;
    if (byId("riffTools")) {byId("riffTools").hidden=true;byId("advice").replaceChildren();}
    byId("barLab").hidden = byId("barResult").hidden = true;
    bars.forEach((b,i) => b.textContent = i === 0 ? "01 · Riff" : "0" + (i+1));
    byId("takeActions").hidden = byId("duetActions").hidden = true;
    memories = []; riff = null; cards.replaceChildren(); byId("loomSource").textContent = "";
    haltLoom();
  }
  function schedule(buffer, when, length, volume, engine = ctx, loop = false) {
    const src = engine.createBufferSource(), gain = engine.createGain();
    src.buffer = buffer;
    const end = when + Math.min(buffer.duration, length);
    gain.gain.setValueAtTime(0, when);
    gain.gain.linearRampToValueAtTime(volume, when + .005);
    if (!loop) {
      gain.gain.setValueAtTime(volume, end - .025);
      gain.gain.linearRampToValueAtTime(0, end);
    }
    src.connect(gain).connect(engine.destination);
    src.loop = loop;
    src.start(when);
    if (!loop) src.stop(end);
    if (engine === ctx) activeSources.push(src);
    return src;
  }
  const stamp = s => fmtTime(s).replace(/\.0$/, "");
  function downloadAudio(buffer, name) {
    const link = document.createElement("a");
    link.href = URL.createObjectURL(new Blob([audioBufferToWavBytes(buffer)], {type:"audio/wav"}));
    link.download = name + "-" + Date.now() + ".wav"; link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 10000);
  }
  function selectChallenge(m) {
    byId("barRiff").disabled=!riff;
    const lab = byId("barLab");
    lab.hidden = false;
    const bpm = m.project_bpm || Math.round(240/barSeconds);
    byId("barIntro").textContent = m.title+" · "+bpm+" BPM · "+
      (m.parent_thread ? "Saved tempo" : m.project_bpm ? "Project tempo" : "Session tempo")+
      ". Hear a bar, answer it, then hear what came next on the recording. Use headphones for the mic.";
    byId("barStop").onclick = () => {haltLoom(); status.textContent="Stopped.";};
    byId("barRiff").onclick = () => challenge(m, bpm, false);
    byId("barMic").onclick = () => challenge(m, bpm, true);
  }

  function sliceAudio(input, from, seconds) {
    const rate = input.sampleRate, offset = Math.round(from*rate);
    const buf = ctx.createBuffer(input.numberOfChannels, Math.round(seconds*rate), rate);
    for (let c=0;c<input.numberOfChannels;c++)
      buf.copyToChannel(input.getChannelData(c).subarray(offset,offset+buf.length),c);
    return buf;
  }

  function markBars(start, duration, live) {
    const labels = ["Listen to the take", live ? "● Your turn — play now" : "Your answer",
      "Same opening…", "The original answer"];
    let previous = -1;
    meter = setInterval(() => {
      const i = Math.floor((ctx.currentTime-start)/duration);
      if (previous === i || i < 0 || i > 3) return;
      previous=i;
      [...byId("barTape").children].forEach((part,n)=>part.classList.toggle("live",n===i));
      byId("barMsg").textContent=labels[i];
    },25);
  }

  async function challenge(m, bpm, live) {
    haltLoom();
    const token = generation, msg = byId("barMsg"), seconds = 240/bpm;
    let stream;
    try {
      await ctx.resume();
      msg.textContent="Cueing the original…";
      const res = await fetch("/api/sound/threads/context",{method:"POST",headers:{"Content-Type":"application/json"},
        body:JSON.stringify({thread_id:m.thread_id})});
      const data = await res.json();
      if (!res.ok) throw Error(data.error);
      const audio = await ctx.decodeAudioData(base64ToArrayBuffer(data.wav_base64));
      if (token !== generation) return;
      const first = Math.ceil((data.context_start-.0001)/seconds);
      const last = Math.floor((data.context_end+.0001)/seconds)-2;
      if (last<first && audio.duration+.001<seconds*2)
        throw Error("This clip is too short for two bars at this tempo. Choose a longer recording.");
      const anchor = last<first ? data.context_start :
        Math.max(first,Math.min(last,Math.round(m.start_s/seconds)-1))*seconds;
      const offset=Math.max(0,anchor-data.context_start);
      const call=sliceAudio(audio,offset,seconds), original=sliceAudio(audio,offset+seconds,seconds);
      let answer;
      if (live) {
        msg.textContent="Waiting for your microphone…";
        stream=await navigator.mediaDevices.getUserMedia({audio:{echoCancellation:false,noiseSuppression:false,autoGainControl:false}});
        if(token!==generation)return;
        const recorder=new MediaRecorder(stream), chunks=[];
        const blob=await new Promise((resolve,reject)=>{
          recorder.ondataavailable=e=>chunks.push(e.data);
          recorder.onstop=()=>resolve(new Blob(chunks));
          recorder.onerror=()=>reject(Error("Recording failed. Try again."));
          recorder.start();
          const start=ctx.currentTime+.5;
          schedule(call,start,seconds,.85);
          schedule(call,start+2*seconds,seconds,.85);
          schedule(original,start+3*seconds,seconds,.85);
          msg.textContent="Get ready…";
          markBars(start,seconds,true);
          const timer=setTimeout(()=>{if(recorder.state!=="inactive")recorder.stop();},(4*seconds+.55)*1000);
          cancelMic=()=>{clearTimeout(timer);if(recorder.state!=="inactive")recorder.stop();};
        });
        if(token!==generation)return;
        stream.getTracks().forEach(t=>t.stop());
        cancelMic=null;clearInterval(meter);
        answer=sliceAudio(await ctx.decodeAudioData(await blob.arrayBuffer()),.5+seconds,seconds);
      } else {
        const convert=new OfflineAudioContext(1,call.length,call.sampleRate);
        const seed=convert.createBufferSource();
        seed.buffer=riff;seed.connect(convert.destination);seed.start();
        answer=await convert.startRendering();
      }
      if(token!==generation)return;
      // Decoding uses the same AudioContext sample rate for all sources.
      // Join at integer frame offsets so both calls are bit-identical.
      const comparison=ctx.createBuffer(2,4*call.length,call.sampleRate);
      [call,answer,call,original].forEach((buf,i)=>{
        for(let channel=0;channel<2;channel++){
          const input=buf.getChannelData(Math.min(channel,buf.numberOfChannels-1));
          const output=comparison.getChannelData(channel);
          const fade=Math.round(.005*call.sampleRate);
          for(let j=0;j<call.length;j++)
            output[i*call.length+j]=.9*input[j]*Math.min(1,j/fade,(call.length-1-j)/fade);
        }
      });
      if(token!==generation)return;
      const name=m.title.replace(/[^a-z0-9 -]/gi,"_");
      const note=m.title+" · "+stamp(anchor)+" → "+stamp(anchor+2*seconds)+" · "+bpm+" BPM";
      function replay() {
        haltLoom();ctx.resume();
        const version=generation, start=ctx.currentTime+.08;
        const src=schedule(comparison,start,comparison.duration,1);
        markBars(start,seconds,false);
        src.onended=()=>{
          if(version!==generation)return;
          clearInterval(meter);
          for(const part of byId("barTape").children)part.classList.remove("live");
          msg.textContent=note;
        };
      }
      byId("barReplay").onclick=replay;
      byId("barSave").onclick=()=>downloadAudio(comparison,name+" - Then and now");
      byId("barSolo").onclick=()=>downloadAudio(answer,name+" - My answer");
      const keep=byId("barKeep");
      keep.hidden=byId("archiveTools")?.hidden !== false;
      keep.disabled=false;
      keep.onclick=async()=>{
        keep.disabled=true;
        const version=generation;
        try {
          const renderCopy=new OfflineAudioContext(1,Math.round(22050*call.duration*2),22050);
          const part=renderCopy.createBufferSource();
          part.buffer=comparison; part.connect(renderCopy.destination); part.start();
          const wav=audioBufferToWavBytes(await renderCopy.startRendering());
          const date=new Date();
          const labels={title:("Answer to "+m.title).slice(0,100),name:"Leave me a bar",
            year:String(date.getFullYear()),parent:m.thread_id,bpm,anchor,
            story:"Opening from "+note+". New ending made "+date.toLocaleDateString("en-GB")+
              (live?" on microphone.":" with the current riff.")};
          const res=await fetch("/api/loom/recordings",{method:"POST",
            headers:{"Content-Type":"audio/wav","X-Loom-Labels":bytesToBase64(new TextEncoder().encode(JSON.stringify(labels)))},body:wav});
          const data=await res.json();
          if (!res.ok) throw Error(data.error);
          await refreshArchive();
          if(version===generation) status.textContent="Saved “"+data.title+"”. Your ending can come back in a future session.";
        } catch(e) {keep.disabled=false;status.textContent=e.message;}
      };
      byId("barResult").hidden=false;
      if(!live) replay();
      else {
        for(const part of byId("barTape").children)part.classList.remove("live");
        msg.textContent="Answer captured · "+note+" · Hear both endings or save your take.";
      }
    } catch(e) {
      if(token===generation){haltLoom();msg.textContent=e.message;}
    } finally {stream?.getTracks().forEach(t=>t.stop());}
  }
  async function recordAlong(audio, token, m) {
    status.textContent = "Use headphones. Your new part will be recorded separately.";
    const stream = await navigator.mediaDevices.getUserMedia({audio:{echoCancellation:false,
      noiseSuppression:false,autoGainControl:false}});
    try {
      if (token !== generation) return;
      byId("duetActions").hidden = true;
      const rec = new MediaRecorder(stream), chunks = [];
      for (let n=3;n>0;n--) {
        status.textContent = "Headphones on · Play along in " + n;
        await new Promise(resolve => {
          const timer = setTimeout(resolve, 800);
          cancelMic = () => { clearTimeout(timer); resolve(); };
        });
        if (token !== generation) return;
      }
      const blob = await new Promise((resolve,reject) => {
        rec.ondataavailable = e => chunks.push(e.data);
        rec.onerror = () => reject(Error("Couldn't record this take."));
        rec.onstop = () => resolve(new Blob(chunks));
        rec.start();
        const start = ctx.currentTime;
        schedule(audio,start,audio.duration,.75);
        const timer = setTimeout(() => {if (rec.state !== "inactive") rec.stop();}, audio.duration*1000);
        cancelMic = () => {clearTimeout(timer); if(rec.state !== "inactive") rec.stop();};
        meter = setInterval(() => {
          status.textContent = "● Playing together · " + fmtTime(ctx.currentTime-start) + " / " + fmtTime(audio.duration);
        },100);
      });
      if (token !== generation) return;
      clearInterval(meter);
      const fresh = await ctx.decodeAudioData(await blob.arrayBuffer());
      const render = new OfflineAudioContext(2, audio.length, audio.sampleRate);
      schedule(audio,0,audio.duration,.5,render);
      schedule(fresh,0,audio.duration,.5,render);
      const mix = await render.startRendering();
      if (token !== generation) return;
      const name = m.title.replace(/[^a-z0-9 -]/gi,"_");
      byId("duetActions").hidden = false;
      byId("listenDuet").onclick = () => {
        haltLoom(); ctx.resume(); schedule(mix,ctx.currentTime,mix.duration,1);
        status.textContent = name + " · both takes";
      };
      byId("saveDuet").onclick = () => downloadAudio(mix,name+" - Together");
      byId("saveNew").onclick = () => downloadAudio(fresh,name+" - New part");
      status.textContent = "One more take · "+name+" · Save your new part before starting over.";
    } finally {
      stream.getTracks().forEach(t=>t.stop());
      if (token === generation) {cancelMic=null;clearInterval(meter);}
    }
  }
  async function hearContext(m, loop=false, together=false) {
    haltLoom(); ctx.resume();
    const token = generation;
    status.textContent = "Checking the original recording…";
    try {
      const res = await fetch("/api/sound/threads/context", {method:"POST",
        headers:{"Content-Type":"application/json"}, body:JSON.stringify({thread_id:m.thread_id})});
      const data = await res.json();
      if (!res.ok) throw Error(data.error);
      const audio = await ctx.decodeAudioData(base64ToArrayBuffer(data.wav_base64));
      if (token !== generation) return;
      if (together) return await recordAlong(audio, token, m);
      const start = ctx.currentTime + .05;
      const src = schedule(audio, start, audio.duration, .85, ctx, loop);
      if (typeof logPlay==="function" && shelf.some(t=>t.sha===m.source_sha)) logPlay({sha:m.source_sha});
      const marker = byId("memoryWindow");
      marker.style.left = 100*(m.start_s-data.context_start)/audio.duration+"%";
      marker.style.width = 100*(m.end_s-m.start_s)/audio.duration+"%";
      byId("takeCue").hidden = false;
      meter = setInterval(() => {
        const offset = Math.max(0, ctx.currentTime - start)%audio.duration;
        const pos = data.context_start + offset;
        byId("takeHead").style.left = 100*offset/audio.duration+"%";
        const inside = pos >= m.start_s && pos < m.end_s;
        status.textContent = (loop ? "Loop · " : "") + (inside ? "◆ Your memory  " : "Original take  ") + fmtTime(pos);
      }, 60);
      src.onended = () => {
        if (token === generation) { clearInterval(meter); status.textContent = "End of preview."; }
      };
    } catch (e) { if (token === generation) status.textContent = e.message; }
  }
  function audition(mode, index, earlier=null) {
    haltLoom(); ctx.resume();
    const start = ctx.currentTime + .06;
    let last;
    if (mode === "solo") {
      const m = earlier || memories[index];
      if (typeof logPlay==="function" && shelf.some(t=>t.sha===m.source_sha)) logPlay({sha:m.source_sha});
      byId("barResult").hidden=true;
      selectChallenge(m);
      [...cards.children].forEach((b,i) => b.setAttribute("aria-pressed", String(i === index)));
      const source = byId("loomSource");
      source.replaceChildren();
      const label = document.createElement("strong");
      label.textContent = [m.year,m.title].filter(Boolean).join(" · ");
      source.append(label, "  ·  " + stamp(m.start_s) + " → " + stamp(m.end_s));
      if (m.story) source.append("\n"+m.story);
      const cue = document.createElement("div"); cue.id="takeCue"; cue.className="cue"; cue.hidden=true;
      cue.innerHTML='<i id="memoryWindow"></i><b id="takeHead"></b>';
      const details = document.createElement("details");
      details.innerHTML="<summary>Recording details</summary><code></code>";
      details.querySelector("code").textContent = m.source_file+"\nSHA-256 "+m.source_sha;
      if (m.parent_thread) details.querySelector("code").textContent+="\nFrom "+m.parent_thread+" at "+stamp(m.parent_start);
      source.append(cue,details);
      byId("takeActions").hidden = false;
      byId("loomContext").onclick = () => hearContext(m);
      byId("loomRepeat").onclick = () => hearContext(m,true);
      byId("loomTogether").onclick = () => hearContext(m,false,true);
      last = schedule(m.buffer, start, m.buffer.duration, .85);
      status.textContent = earlier ? "Reprise · "+m.year+" · "+m.title : "Listening to memory " + (index + 1);
    } else {
      progress(start);
      last = schedule(riff, start, barSeconds * 4, .65);
      if (mode === "weave") memories.forEach((m,i) => {
        last = schedule(m.buffer, start + (i+1)*barSeconds, barSeconds, .35);
        const version=generation;
        if (typeof logPlay==="function" && shelf.some(t=>t.sha===m.source_sha))
          setTimeout(()=>{if(version===generation)logPlay({sha:m.source_sha});},1000*((i+1)*barSeconds+.1));
      });
      status.textContent = mode === "weave" ? "Riff + memories · one enters each bar" : "Riff alone";
    }
    const token = generation;
    const done = () => {
      if (generation !== token) return;
      clearInterval(meter); bars.forEach(b => b.classList.remove("lit"));
      status.textContent = "Ready to play again.";
    };
    if (mode === "solo") last.onended = done;
    else setTimeout(done, (barSeconds * 4 + .08) * 1000);
  }
  byId("loomPlay").onclick = () => audition("weave");
  byId("loomDry").onclick = () => audition("dry");
  byId("loomSave").onclick = async () => {
    const render = new OfflineAudioContext(1, Math.round(barSeconds * 4 * 44100), 44100);
    schedule(riff, 0, barSeconds * 4, .65, render);
    memories.forEach((m,i) => schedule(m.buffer, (i+1)*barSeconds, barSeconds, .35, render));
    downloadAudio(await render.startRendering(), "Jupiter-Loom");
  };

  async function weave(getBuffer) {
    resetLoom();
    const token = generation;
    for (const id of ["loomRecord","loomTrack","loomFile","loomDemo"]) byId(id).disabled = true;
    elBpm.disabled = true;
    try {
      await ctx.resume();
      if (token !== generation) return;
      const input = await getBuffer(token);
      if (token !== generation) return;
      if (!input || input.duration < .5) throw Error("Use at least half a second of audio.");
      const render = new OfflineAudioContext(1, Math.round(Math.min(input.duration, 4*barSeconds)*22050), 22050);
      const src = render.createBufferSource(); src.buffer = input; src.connect(render.destination); src.start();
      const clip = await render.startRendering();
      if (token !== generation) return;
      riff = clip;
      byId("riffTools").hidden=false;
      byId("speak").disabled=true;
      byId("quickSave").hidden=!byId("archiveTools") || byId("archiveTools").hidden;
      status.textContent = "Finding memories in your vault…";
      const res = await fetch("/api/sound/threads/match", {method:"POST",
        headers:{"Content-Type":"application/json"},
        body:JSON.stringify({wav_base64:bytesToBase64(audioBufferToWavBytes(clip)),personal:!!byId("personalOnly")?.checked})});
      const data = await res.json();
      if (!res.ok) throw Error(data.error || "Could not match audio.");
      const found = await Promise.all(data.matches.map(async m => ({
        ...m, buffer:await ctx.decodeAudioData(base64ToArrayBuffer(m.wav_base64))
      })));
      const earlier=data.reprise;
      if (earlier) earlier.buffer=await ctx.decodeAudioData(base64ToArrayBuffer(earlier.wav_base64));
      if (token !== generation) return;
      if (earlier) {
        const button=byId("reprise");
        button.textContent="↶ Reprise · Earliest dated match: "+earlier.year+" · "+earlier.title+"   ▶ Hear it";
        button.hidden=false;
        button.onclick=()=>audition("solo",found.findIndex(m=>m.thread_id===earlier.thread_id),earlier);
      }
      memories = found;
      if (found.length) selectChallenge(found[0]);
      memories.forEach((m,i) => {
        bars[i+1].textContent = "0" + (i+2) + " · Memory " + (i+1);
        const btn = document.createElement("button"); btn.className = "btn";
        const accent = ["#ff9166","#ffcb75","#80e3df"][i];
        const text = (tag, value) => {
          const el=document.createElement(tag); el.textContent=value; btn.append(el); return el;
        };
        const tape = text("span","▶ MEMORY 0"+(i+1)+(m.year ? "  /  "+m.year : ""));
        tape.className="tape"; tape.style.color=accent;
        text("strong",m.title || m.source_file.split("/").pop());
        text("small",m.collection || "");
        const wave = document.createElement("canvas");
        wave.width = 360; wave.height = 84; wave.setAttribute("aria-hidden","true");
        const pen = wave.getContext("2d"), samples = m.buffer.getChannelData(0);
        pen.fillStyle = ["#ff774f","#ffba51","#62d6d3"][i];
        for (let x=0;x<120;x++) {
          let peak = 0;
          for (let j=Math.floor(x*samples.length/120);j<(x+1)*samples.length/120;j++)
            peak = Math.max(peak, Math.abs(samples[j]));
          const h = Math.max(1, 39*Math.sqrt(peak));
          pen.fillRect(x*3,42-h,2,2*h);
        }
        btn.append(wave);
        text("small",stamp(m.start_s)+" → "+stamp(m.end_s)+" · "+(m.reason || "Related sound"));
        btn.onclick = () => audition("solo", i); cards.append(btn);
      });
      status.textContent = found.length ? "Your archive remembered these… Choose a memory to hear where it came from." :
        "No playable memories. Check your vault and rebuild the index.";
    } catch (err) {
      if (token === generation) status.textContent = err.message;
    } finally {
      if (token === generation) haltLoom();
    }
  }
  byId("loomTrack").onclick = () => weave(() => {
    const buf = tracks.find(t => t.id === armedTrackId)?.buffer;
    if (!buf) throw Error("Arm a track with audio first.");
    return buf;
  });
  byId("loomFile").onclick = () => byId("loomInput").click();
  byId("loomDemo").onclick = () => weave(() => {
    const buf = ctx.createBuffer(1, Math.round(4*barSeconds*ctx.sampleRate), ctx.sampleRate);
    const y = buf.getChannelData(0), notes = [48,55,60,63,58,55,51,55,48,55,60,67,63,60,58,55];
    const beat = barSeconds/4;
    for (let i=0;i<y.length;i++) {
      const t = i/ctx.sampleRate, pos = t%beat;
      const phase = 2*Math.PI*440*2**((notes[Math.floor(t/beat)%16]-69)/12)*pos;
      y[i] = .32*(Math.sin(phase)+.34*Math.sin(phase*2)+.14*Math.sin(phase*3))*
        Math.exp(-5*pos/beat)*Math.min(1,pos*300,(beat-pos)*300);
    }
    return buf;
  });
  byId("loomInput").onchange = e => {
    const file = e.target.files[0]; e.target.value = "";
    if (file) weave(async () => ctx.decodeAudioData(await file.arrayBuffer()));
  };
  byId("loomRecord").onclick = () => weave(async token => {
    status.textContent = "Waiting for microphone…";
    const stream = await navigator.mediaDevices.getUserMedia({audio:true});
    try {
      if (token !== generation) return;
      const rec = new MediaRecorder(stream), chunks = [];
      // A silent visual count-in avoids leaking metronome clicks into the microphone.
      for (let beat = 4; beat > 0; beat--) {
        status.textContent = "Get ready · " + beat;
        await new Promise(resolve => {
          const timer = setTimeout(resolve, barSeconds * 250);
          cancelMic = () => { clearTimeout(timer); resolve(); };
        });
        if (token !== generation) return;
      }
      const blob = await new Promise((resolve, reject) => {
        rec.ondataavailable = e => chunks.push(e.data);
        rec.onstop = () => resolve(new Blob(chunks));
        rec.onerror = () => reject(Error("Recording failed."));
        rec.start();
        status.textContent = "Recording four bars…";
        progress(ctx.currentTime);
        const timer = setTimeout(() => rec.stop(), 4000 * barSeconds);
        cancelMic = () => { clearTimeout(timer); if (rec.state !== "inactive") rec.stop(); };
      });
      if (token === generation) return ctx.decodeAudioData(await blob.arrayBuffer());
    } finally {
      stream.getTracks().forEach(t => t.stop());
      if (token === generation) { cancelMic = null; clearInterval(meter); }
    }
  });

"""

ARCHIVE_PANEL = r"""
    <div id="archiveTools" hidden>
      <div class="bar-group" style="margin-bottom:12px">
        <strong style="font:24px Georgia,serif">Riff Rescue</strong>
        <span>Don’t lose your best riffs twice.</span>
        <button class="btn" id="mystery">▶ Mystery Tape</button>
      </div>
      <div id="rescueStage" hidden class="archive">
        <p id="rescueTitle"></p>
        <div class="bar-group">
          <button class="btn" id="blindAnswer">● Answer before the reveal</button>
          <button class="btn primary" id="reveal">Reveal the tape</button>
          <button class="btn" id="rescueStop">Stop</button>
        </div>
      </div>
      <details class="archive" id="rescueDrawer">
        <summary id="rescueCount">Unfinished riffs</summary>
        <p>Days since you played the riff in Loom, or saved it if you haven’t played it yet.</p>
        <select id="ageFilter" aria-label="Time since last play">
          <option value="open">All unfinished</option><option value="0">Under 30 days</option>
          <option value="30">30–89 days</option><option value="90">90–179 days</option>
          <option value="180">180–364 days</option><option value="365">365+ days</option>
          <option value="unknown">Date unknown</option><option value="finished">Finished</option>
        </select>
        <div id="rescueRows"></div>
      </details>
      <details class="archive" id="archiveForm">
        <summary>Add a recording to your archive</summary>
        <p>Choose a rehearsal, a demo or a gig. Loom saves a mono listening copy on this computer. The original stays untouched. Up to 10 minutes.</p>
        <input type="file" accept="audio/*" id="archiveFile" aria-label="Recording">
        <div class="bar-group">
          <label>Title<input id="archiveTitle" maxlength="100" placeholder="The last rehearsal"></label>
          <label>Year, if known<input id="archiveYear" maxlength="4" inputmode="numeric" placeholder="1998"></label>
        </div>
        <label>What do you remember?<input id="archiveStory" maxlength="400" placeholder="Who was there? Where did you play?"></label>
        <button id="archiveAdd" class="btn">Keep in my archive</button>
        <span role="status" id="archiveStatus"></span>
      </details>
      <label id="personalLabel" hidden><input type="checkbox" id="personalOnly"> My recordings only</label>
      <span id="personalCount"></span>
    </div>
"""

LOOM_PAGE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Jupiter Loom</title><link rel="icon" href="/assets/jupiter_loom.png">
<style>
* {box-sizing:border-box}
body {margin:0;background:radial-gradient(ellipse at 50% 0,#421f18,#100e0d 68%);
  min-height:100vh;color:#fbe9ce;font:15px/1.45 "Segoe UI",sans-serif}
.btn,input {font:inherit;color:inherit;border:1px solid #59463d;background:#2a2421;border-radius:7px}
.btn {cursor:pointer;font-weight:600;font-size:14px}
.btn:hover:enabled {border-color:#ffab74;color:#ffddab}
.btn.primary {background:#fd754b;color:#21130b;border-color:#fd754b}
.btn.primary:hover:enabled {background:#ffa077;color:#25140b}
""" + LOOM_STYLE + r"""
body #loom {position:relative;margin:clamp(8px,3vh,36px) auto;width:min(940px,96vw);
  padding:0;max-height:none;overflow:hidden}
body #loom img {height:auto;max-height:60vh;object-fit:contain}
body #loom section {padding:clamp(14px,3vw,28px);gap:16px}
#loomStatus {color:#e8cdb7}
#loomTempo {margin-left:auto;font-size:13px}
#inpBpm {width:65px;padding:6px;text-align:center}
#loomSource {padding:10px 14px;border-left:3px solid coral;background:#231b17}
#loomClose,#loomTrack,#openLoom {display:none}
#loomBars .lit {background:linear-gradient(#ff632428,transparent)}
#loomBars span {padding-left:5px}
#loomContext {justify-self:start}
</style></head><body>
<nav style="display:flex;flex-wrap:wrap;gap:12px 22px;justify-content:center;padding-top:14px;font-size:13px">
<span style="color:#ffbe8d;font-weight:600">Jupiter Loom v0.1.0-beta.1</span>
<a style="color:#ffc398" href="/#apps" target="_blank" rel="noopener">Jupiter One · Apps ↗</a>
<a style="color:#ffc398" href="/sound" target="_blank" rel="noopener">Jupiter Sound ↗</a>
</nav>
<button hidden id="openLoom"></button>
""" + LOOM_PANEL.replace('<dialog ', '<dialog open ').replace('<section>', '<section>'+ARCHIVE_PANEL).replace(
    '<span id="loomTempo"></span>',
    '<label id="loomTempoLabel">BPM <input id="inpBpm" type="number" min="40" max="240" value="110"></label><span id="loomTempo"></span>'
) + r"""
<script>
(() => {
  const ctx = new AudioContext(), elBpm = document.getElementById("inpBpm");
  const mediaRec = null, tracks = [], armedTrackId = null;
  let activeSources = [];
  function stopPlayback() {
    for (const src of activeSources) { try { src.stop(); } catch {} }
    activeSources = [];
  }
""" + AUDIO_UTILS + LOOM_SCRIPT + r"""
  byId("openLoom").click();
  document.addEventListener("keydown", e => {
    if (e.key === "Escape" && (cancelMic || activeSources.length)) {
      haltLoom();
      status.textContent = "Stopped.";
    }
  });
  let shelf=[], currentTape=null;
  function paintShelf() {
    const open=shelf.filter(t=>!t.finished);
    byId("rescueCount").textContent=open.length+" unfinished · "+(shelf.length-open.length)+" finished";
    byId("mystery").disabled=!open.length;
    byId("mystery").title=open.length?"Play an unidentified passage":"Save a riff to start";
    const list=byId("rescueRows"), filter=byId("ageFilter").value;
    list.replaceChildren();
    for(const t of shelf.filter(t=>filter==="open"?!t.finished:t.bucket===filter)){
      const row=document.createElement("div");row.style="padding:12px 0;border-bottom:1px solid #574333";
      const title=document.createElement("strong");title.textContent=[t.year,t.title].filter(Boolean).join(" · ");
      const detail=document.createElement("p");
      detail.textContent=(t.days==null?"Date unknown":t.days===0?"Today":t.days+" days ago")+
        (t.played?" · Last played "+t.played:" · No play logged")+(t.saved?" · Saved "+t.saved:"");
      row.append(title,detail);
      const group=document.createElement("div");group.className="bar-group";row.append(group);
      function button(label,run) {
        const btn=document.createElement("button");btn.className="btn";btn.textContent=label;
        btn.onclick=()=>Promise.resolve(run()).catch(e=>status.textContent=e.message);group.append(btn);
      }
      button("▶ Continue",()=>openTape(t,false));
      const family=familyOf(t);
      if(family.length>1)button("Hear "+family.length+" versions",()=>listenFamily(family));
      button(t.finished?"Reopen":"Mark finished",async()=>{
        await postLoom("/api/loom/rescue",{sha:t.sha,action:t.finished?"reopen":"finish"});
        await refreshArchive();
      });
      list.append(row);
    }
    if(!list.children.length)list.textContent="No riffs here yet. Record a riff and choose Keep this riff.";
  }
  function familyOf(t){
    const ids=new Set([t.sha]);
    let size;
    do {
      size=ids.size;
      for(const r of shelf)if(r.parent && (ids.has(r.sha)||ids.has(r.parent))){ids.add(r.parent);ids.add(r.sha);}
    }while(ids.size!==size);
    return shelf.filter(r=>ids.has(r.sha)).sort((a,b)=>(a.saved||"").localeCompare(b.saved||""));
  }
  async function logPlay(t) {
    try {await postLoom("/api/loom/rescue",{sha:t.sha,action:"played"});await refreshArchive();}
    catch {status.textContent="Playback history could not be saved.";}
  }
  async function excerpt(t) {
    const data=await postLoom("/api/sound/threads/context",{thread_id:t.thread_id});
    return ctx.decodeAudioData(base64ToArrayBuffer(data.wav_base64));
  }
  async function listenFamily(items){
    haltLoom();await ctx.resume();const token=generation;
    byId("rescueDrawer").open=false;byId("rescueStage").hidden=false;
    byId("blindAnswer").hidden=byId("reveal").hidden=true;
    let i=0;
    async function next(){
      if(token!==generation||i>=items.length)return;
      const t=items[i++];
      try {
        const audio=await excerpt(t);if(token!==generation)return;
        byId("rescueTitle").textContent=i+" / "+items.length+" · "+t.title+" · "+(t.saved||"Date unknown");
        schedule(audio,ctx.currentTime+.05,audio.duration,.75).onended=next;
        logPlay(t);
      }catch(e){byId("rescueTitle").textContent=e.message;}
    }
    await next();
  }
  function revealTape(){
    const t=currentTape;if(!t)return;
    byId("rescueTitle").textContent=[t.year,t.title,t.story].filter(Boolean).join(" · ");
    byId("reveal").hidden=true;
    byId("blindAnswer").textContent="● Continue this riff";
    byId("barLab").hidden=false;
    selectChallenge(t);
    byId("barRiff").disabled=!riff;
  }
  async function openTape(t,blind){
    haltLoom();const token=generation;currentTape=t;
    byId("rescueStage").hidden=false;byId("rescueDrawer").open=false;
    byId("barLab").hidden=byId("barResult").hidden=true;
    byId("loomSource").replaceChildren();byId("takeActions").hidden=true;
    byId("reveal").hidden=byId("blindAnswer").hidden=false;
    byId("blindAnswer").textContent="● Answer before the reveal";
    byId("rescueTitle").textContent="Mystery Tape · Do you remember where this goes?";
    if(!blind) revealTape();
    try {
      await ctx.resume();const audio=await excerpt(t);
      if(token!==generation)return;
      schedule(audio,ctx.currentTime+.05,blind?Math.min(audio.duration,240/(t.bpm||240/barSeconds)):audio.duration,.8);
      logPlay(t);
    }catch(e){byId("rescueTitle").textContent=e.message;}
  }
  byId("ageFilter").onchange=paintShelf;
  byId("rescueStop").onclick=haltLoom;
  byId("reveal").onclick=revealTape;
  byId("blindAnswer").onclick=async()=>{
    const t=currentTape;
    byId("barLab").hidden=false;
    byId("barIntro").textContent="Headphones on. Answer the first bar when the second light comes on.";
    byId("barRiff").hidden=byId("barMic").hidden=true;
    byId("barLab").scrollIntoView({block:"center"});
    await challenge(t,t.bpm||240/barSeconds,true);
    byId("barRiff").hidden=byId("barMic").hidden=false;
    if(currentTape===t && !byId("barResult").hidden) revealTape();
  };
  byId("mystery").onclick=()=>{
    const choices=shelf.filter(t=>!t.finished&&t.thread_id);
    const pool=choices.filter(r=>r.sha!==currentTape?.sha).slice(0,5);
    const t=pool[Math.floor(Math.random()*pool.length)]||choices[0];
    if(t)openTape(t,true);
  };
  byId("quickSave").onclick=async()=>{
    if(!riff)return;
    const title=prompt("What would you call this riff?","Riff "+new Date().toLocaleString("en-GB"));
    if(!title?.trim())return;
    try {
      const labels={title,name:"Four-bar sketch",story:"Saved from Loom at "+Math.round(240/barSeconds)+" BPM"};
      const res=await fetch("/api/loom/recordings",{method:"POST",headers:{"Content-Type":"audio/wav",
        "X-Loom-Labels":bytesToBase64(new TextEncoder().encode(JSON.stringify(labels)))},body:audioBufferToWavBytes(riff)});
      const data=await res.json();if(!res.ok)throw Error(data.error);
      await refreshArchive();status.textContent="Kept in Riff Rescue · "+data.title;
    }catch(e){status.textContent=e.message;}
  };
  async function refreshArchive() {
    const res = await fetch("/api/loom/recordings");
    if (!res.ok) return;
    const {recordings} = await res.json();
    byId("archiveTools").hidden=false;
    byId("personalLabel").hidden=!recordings.length;
    byId("personalCount").textContent=recordings.length ? " · "+recordings.length+" saved" : "";
    const history=await fetch("/api/loom/rescue");
    shelf=(await history.json()).items.map(t=>({...t,source_sha:t.sha,project_bpm:t.bpm}))
      .sort((a,b)=>(b.days??-1)-(a.days??-1));
    paintShelf();
  }
  if (location.pathname === "/" || document.body.dataset.standalone) {
    refreshArchive().catch(()=>{});
    byId("soundShelf").hidden=false;
    byId("soundShelf").ontoggle=async()=>{
      if(!byId("soundShelf").open)return;
      const clips=byId("clips");clips.textContent="Opening your vault…";
      try{
        const res=await fetch("/api/loom/vault");
        const data=await res.json();clips.replaceChildren();
        for(const t of data.clips){
          const b=document.createElement("button");b.className="btn";b.textContent="▶ "+t.title;
          b.onclick=async()=>{
            haltLoom();ctx.resume();const token=generation;
            try{
              const audio=await excerpt(t);if(token!==generation)return;
              schedule(audio,ctx.currentTime+.05,audio.duration,.8);
              status.textContent=t.title+" · Vault preview";
              if(t.personal)logPlay(t);
            }catch(e){status.textContent=e.message;}
          };
          clips.append(b);
        }
        if(!data.clips.length)clips.textContent="Add a recording to your archive to begin.";
      }catch(e){clips.textContent="Couldn’t open the vault.";}
    };
  }
  byId("archiveFile").onchange = e => {
    const f=e.target.files[0];
    if (!f) return;
    byId("archiveTitle").value=f.name.replace(/\.[^.]+$/,"").replace(/[_-]+/g," ").slice(0,100);
    byId("archiveYear").value=""; byId("archiveStory").value="";
    byId("archiveStatus").textContent="";
  };
  byId("archiveAdd").onclick = async () => {
    const f=byId("archiveFile").files[0], note=byId("archiveStatus");
    if (!f) {note.textContent=" Choose a recording first.";return;}
    const labels={name:f.name,title:byId("archiveTitle").value,year:byId("archiveYear").value,story:byId("archiveStory").value};
    byId("archiveAdd").disabled=true;
    try {
      note.textContent=" Preparing your listening copy…";
      const input=await ctx.decodeAudioData(await f.arrayBuffer());
      if(input.duration>600 || input.duration<.5) throw Error("Choose a recording between 0.5 seconds and 10 minutes.");
      const render=new OfflineAudioContext(1,Math.round(input.duration*22050),22050);
      const src=render.createBufferSource();src.buffer=input;src.connect(render.destination);src.start();
      const wav=audioBufferToWavBytes(await render.startRendering());
      note.textContent=" Listening for matching passages…";
      const res=await fetch("/api/loom/recordings",{method:"POST",headers:{"Content-Type":"audio/wav",
        "X-Loom-Labels":bytesToBase64(new TextEncoder().encode(JSON.stringify(labels)))},body:wav});
      const data=await res.json();
      if(!res.ok) throw Error(data.error);
      await refreshArchive();
      byId("personalOnly").checked=true;byId("archiveForm").open=false;
      status.textContent="Saved “"+data.title+"”. Play a riff or try the demo to hear it come back.";
      byId("archiveFile").value="";byId("archiveStatus").textContent="";
    } catch(e) {note.textContent=" "+e.message;}
    finally {byId("archiveAdd").disabled=false;}
  };
  elBpm.onchange = () => {
    elBpm.value = Math.max(40,Math.min(240,Math.round(Number(elBpm.value)||110)));
    if (riff || cancelMic) {
      elBpm.value = Math.round(240/barSeconds);
      status.textContent = "Start a new take to change tempo.";
      return;
    }
    byId("openLoom").click();
  };
})();
</script></body></html>"""
