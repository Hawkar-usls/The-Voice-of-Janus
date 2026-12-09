let state;
let generation = 0;
async function stop(){
  generation++;
  const previous=state;
  state=null;
  if (!previous) return;
  previous.clip?.stop();
  previous.stream.getTracks().forEach(t=>t.stop());
  await previous.context.close();
  await chrome.runtime.sendMessage({target:"worker",type:"ended",tabId:previous.tabId});
}
async function start(msg){
  await stop();
  const token=generation;
  const stream=await navigator.mediaDevices.getUserMedia({audio:{mandatory:{chromeMediaSource:"tab",chromeMediaSourceId:msg.streamId}},video:false});
  let context;
  try {
    if(token!==generation) throw Error("Capture was stopped");
    context=new AudioContext();
    const source=context.createMediaStreamSource(stream);
    const dry=context.createGain();
    const wet=context.createGain();
    const filter=context.createBiquadFilter();
    filter.type="peaking"; filter.frequency.value=119; filter.Q.value=12; filter.gain.value=5;
    dry.gain.value=1; wet.gain.value=0;
    source.connect(dry).connect(context.destination);
    source.connect(filter).connect(wet).connect(context.destination);
    state={tabId:msg.tabId,context,stream,dry,wet,clip:null};
    for(const t of stream.getAudioTracks()) t.addEventListener("ended",()=>{ if(state?.stream===stream) void stop(); });
    await context.resume();
    if (context.state!=="running" || token!==generation) throw Error("AudioContext did not start");
  } catch(e){
    stream.getTracks().forEach(t=>t.stop());
    if(context && context.state!=="closed") await context.close().catch(()=>{});
    if(state?.stream===stream) state=null;
    throw e;
  }
}
function mode(name){
  if(!state) throw Error("Start JANUS on a ChatGPT tab first");
  if(!["normal","resonance","replace"].includes(name)) throw Error("Unsupported mode");
  const now=state.context.currentTime;
  state.dry.gain.setTargetAtTime(name==="normal"?1:0,now,0.015);
  state.wet.gain.setTargetAtTime(name==="resonance"?0.72:0,now,0.015);
}
async function play(data){
  const s=state;
  if(!s) throw Error("Start JANUS on a ChatGPT tab first");
  if(typeof data!=="string" || data.length>6990512) throw Error("File limit is 5 MB");
  const bytes=Uint8Array.from(atob(data),c=>c.charCodeAt(0)).buffer;
  if(!bytes.byteLength || bytes.byteLength>5*1024*1024) throw Error("File limit is 5 MB");
  const buffer=await s.context.decodeAudioData(bytes);
  if(state!==s || buffer.duration<=0 || buffer.duration>60) throw Error("Clip limit is 60 seconds");
  if(s.clip) { s.clip.onended=null; s.clip.stop(); }
  const clip=s.context.createBufferSource();
  const level=s.context.createGain();
  level.gain.value=0.65;
  clip.buffer=buffer;
  clip.connect(level).connect(s.context.destination);
  s.clip=clip;
  clip.onended=()=>{if(s.clip===clip)s.clip=null;};
  clip.start();
}
chrome.runtime.onMessage.addListener((msg,sender,send)=>{
  if(sender.id!==chrome.runtime.id || msg?.target!=="audio") return;
  if(msg.type==="start" && sender.url?.endsWith("/panel.html")) return;
  const run=async()=>{
    if(msg.type==="start") await start(msg);
    else if(msg.type==="stop") await stop();
    else if(msg.type==="mode") mode(msg.mode);
    else if(msg.type==="play") await play(msg.data);
    else throw Error("Unknown command");
    return {ok:true};
  };
  run().then(send,e=>send({ok:false,error:e.message})); return true;
});
