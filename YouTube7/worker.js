const origin='https://www.youtube.com/';
const wait=ms=>new Promise(resolve=>setTimeout(resolve,ms));
async function control(action,query){
  if(!['play','pause','next','previous','search'].includes(action))return 'Unknown action.';
  let id;
  if(action==='search'){
    if(!query || query.length>240)return 'Try a shorter song name.';
    const url=origin+'results?search_query='+encodeURIComponent(query);
    id=(await chrome.tabs.create({url})).id;
    for(let i=0;i<24;i++){
      await wait(200);
      const [hit]=await chrome.scripting.executeScript({target:{tabId:id},func:()=>{
        const link=document.querySelector('ytd-video-renderer a#video-title[href^="/watch?"]');
        return link?.getAttribute('href') || null;
      }});
      if(hit.result?.startsWith('/watch?')){
        await chrome.tabs.update(id,{url:origin+hit.result.slice(1)});
        action='play';break;
      }
    }
    if(action==='search')return 'Search opened. Choose a video in YouTube.';
    await wait(700);
  }else{
    const tabs=await chrome.tabs.query({url:[origin+'watch*',origin+'shorts/*']});
    if(!tabs.length)return 'No YouTube video tab found.';
    const active=tabs.filter(t=>t.active);
    const selected=tabs.length===1?tabs[0]:active.length===1?active[0]:null;
    if(!selected)return 'Select the YouTube tab you want first.';
    id=selected.id;
  }
  for(let n=0;n<12;n++){
    const [res]=await chrome.scripting.executeScript({target:{tabId:id},args:[action],func:async action=>{
      const video=document.querySelector('video.html5-main-video')||document.querySelector('video');
      if(!video)return null;
      if(action==='pause'){video.pause();return video.paused?'YouTube paused.':'Pause unconfirmed.'}
      if(action==='play'){
        try{await video.play();return video.paused?'Playback unconfirmed.':'YouTube playing.'}
        catch{return 'Press play once in YouTube to allow playback.'}
      }
      const button=document.querySelector(action==='next'?'.ytp-next-button':'.ytp-prev-button');
      if(!button || !button.getClientRects().length)return 'This video has no available skip button.';
      button.click();return 'YouTube skip requested.';
    }});
    if(res.result)return res.result;
    await wait(200);
  }
  return 'YouTube player not ready.';
}
let socket;
function connect(){
  if(socket && socket.readyState<2)return;
  const ws=socket=new WebSocket('ws://127.0.0.1:48767');
  ws.onmessage=async ({data})=>{
    if(data==='ping'){ws.send('pong');return;}
    let reply;
    try{const m=JSON.parse(data);reply=await control(m.action,m.query)}
    catch{reply='Check the YouTube tab and extension permissions.'}
    if(ws.readyState===1)ws.send(reply);
  };
}
chrome.action.onClicked.addListener(connect);
chrome.runtime.onStartup.addListener(connect);
chrome.runtime.onInstalled.addListener(connect);
chrome.alarms.onAlarm.addListener(connect);
chrome.alarms.create('liza',{periodInMinutes:1});
connect();
