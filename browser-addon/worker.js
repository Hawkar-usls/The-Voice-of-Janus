const offscreenUrl = chrome.runtime.getURL("audio.html");
let locked = false;
const findOffscreen = () => chrome.runtime.getContexts({
  contextTypes:["OFFSCREEN_DOCUMENT"], documentUrls:[offscreenUrl]
});
chrome.action.onClicked.addListener(async tab => {
  if (locked || !tab.id) return;
  locked = true;
  let created = false;
  try {
    const active = (await chrome.tabCapture.getCapturedTabs()).find(x => x.status === "active" || x.status === "pending");
    if (active) {
      if (active.tabId !== tab.id) return;
      await chrome.runtime.sendMessage({target:"audio",type:"stop"});
      return;
    }
    if (!["https://chatgpt.com","https://chat.openai.com"].includes(new URL(tab.url).origin)) {
      await chrome.action.setBadgeText({tabId:tab.id,text:"WEB"});
      return;
    }
    if (!(await findOffscreen()).length) {
      await chrome.offscreen.createDocument({url:"audio.html", reasons:["USER_MEDIA"], justification:"Play only the ChatGPT tab audio the user explicitly selects."});
      created = true;
    }
    const streamId = await chrome.tabCapture.getMediaStreamId({targetTabId:tab.id});
    const result = await chrome.runtime.sendMessage({target:"audio",type:"start",streamId,tabId:tab.id});
    if (!result?.ok) throw Error(result?.error || "Audio start failed");
    await chrome.action.setBadgeText({tabId:tab.id,text:"ON"});
  } catch (err) {
    if (created && (await findOffscreen()).length) await chrome.offscreen.closeDocument().catch(()=>{});
    await chrome.action.setBadgeText({tabId:tab.id,text:"ERR"}).catch(()=>{});
    await chrome.action.setTitle({tabId:tab.id,title:"JANUS: "+String(err.message).slice(0,110)}).catch(()=>{});
  } finally { locked=false; }
});
chrome.runtime.onMessage.addListener((msg,sender,send)=>{
  if (sender.id!==chrome.runtime.id || msg?.target!=="worker" || msg.type!=="ended") return;
  chrome.action.setBadgeText({tabId:msg.tabId,text:""}).catch(()=>{});
  send({ok:true});
});
