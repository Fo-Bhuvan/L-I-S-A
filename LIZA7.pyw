"""LIZA 7 | Windows desktop companion."""
import base64, datetime, json, os, queue, re, sqlite3, subprocess, threading, time, webbrowser
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import quote_plus
import tkinter as tk
from tkinter.scrolledtext import ScrolledText

import daily7
home = Path.home()
HELP7 = '''Work mode · Study mode · Personal mode · Open VS Code · Gmail kholo
Add task Finish assignment · Show tasks · Done 1 · Find note Python
Remind me in 10 minutes to stretch · Show reminders · Cancel reminder 1
Calculate 25 percent of 600 · Resume YouTube · Next on YouTube
Play Iktara on YouTube · Search YouTube for IoT · Purple theme
'''
speech_context=threading.local()
def streamed(response,cloud=False):
    answer=''
    stamp=0
    for raw in response:
        line=raw.decode('utf8').strip()
        if not line or line.startswith(':'): continue
        line=line.removeprefix('data:').strip()
        if line=='[DONE]': break
        item=json.loads(line)
        if 'error' in item: raise ValueError('Provider error')
        if cloud:
            if not item.get('choices'): continue
            first=item['choices'][0]
            part=first.get('delta',first.get('message',{})).get('content')
        else: part=item.get('message',{}).get('content')
        if part:
            answer+=part
            if getattr(speech_context,'audio',False) and not speech_context.cut and len(answer)<250:
                first=re.match(r'(.{12,}?[.!?।])\s',answer)
                if first and not speaker_busy.is_set() and chr(96) not in first[1]:
                    speech_context.cut=first.end()
                    speech_context.first=threading.Thread(target=speak,args=(first[1],),daemon=True)
                    speech_context.first.start()
            if time.monotonic()-stamp>.06:
                events.put(('stream',answer))
                stamp=time.monotonic()
    return answer or 'No text returned.'

events = queue.Queue()
mute_until = 0
level=(0,0)
speaker_busy = threading.Event()
HELP = HELP7 + """Shutdown my laptop / Restart my laptop / Sleep. Repeat Hey Liza confirm shutdown, confirm restart or confirm sleep within 30 seconds. Hey Liza cancel clears a pending request.
Say “Hey Liza”, pause for Listening, then speak within 15 seconds. Or say “Hey Liza open calculator”.

Open calculator / notepad / explorer / settings / GitHub / YouTube / Google
Search React tutorials · time · date · note Buy milk · show notes
Remember I prefer Hinglish · memories · forget memories · clear chat
Try “YouTube kholo”, “समय बताओ” or “सर्च पायथन”.
Try study mode, coding mode, open downloads, open documents, open paint, open task manager, volume up/down, mute, play pause, next track or previous track.
Auto-send submits to LIZA after 1.2 seconds without edits. Esc pauses it. Type and press Enter for deletion.
Try max volume, set volume to 30%, check volume, close Notepad, Spotify next song, pause Spotify or resume Spotify. Max volume can be loud.
Open Chrome · Chrome खोलो · volume kam karo · volume 30 percent kar do\nChat starts with local Ollama. Enable OpenAI for optional paid desktop chat. Search opens results in your browser."""

def connect():
    db = sqlite3.connect(home / 'LIZA-memory.sqlite3')
    db.execute('CREATE TABLE IF NOT EXISTS log(kind TEXT, body TEXT)')
    return db

def recent(db,kind,n):
    return [x[0] for x in db.execute('SELECT body FROM log WHERE kind=? ORDER BY rowid DESC LIMIT ?', (kind,n))][::-1]


CONTROL=r"""
$ErrorActionPreference='Stop'
[Console]::OutputEncoding=New-Object System.Text.UTF8Encoding($false)
$op=$env:LIZA_OP
$arg=$env:LIZA_ARG
if($op -eq 'audio'){
Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
[ComImport,Guid("BCDE0395-E52F-467C-8E3D-C4579291692E")] class Enumerator {}
[ComImport,Guid("A95664D2-9614-4F35-A746-DE8DB63617E6"),InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
interface Devices { void Skip(); void GetDefaultAudioEndpoint(int flow,int role,out Device dev); }
[ComImport,Guid("D666063F-1587-4E43-81F1-B948E807363F"),InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
interface Device { void Activate(ref Guid id,int ctx,IntPtr p,[MarshalAs(UnmanagedType.Interface)]out Volume v); }
[ComImport,Guid("5CDF2C82-841E-4546-9722-0CF74078229A"),InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
interface Volume {
 void A(); void B(); void C(); void D();
 void Set(float value,IntPtr ctx); void F(); void Get(out float value);
 void H(); void I(); void J(); void K();
 void Mute(int value,IntPtr ctx); void Muted(out int value);
}
public static class Mixer {
 public static string Run(string op){
 Device d; Volume v; float level; int muted;
 ((Devices)new Enumerator()).GetDefaultAudioEndpoint(0,1,out d);
 Guid id=typeof(Volume).GUID; d.Activate(ref id,23,IntPtr.Zero,out v);
 v.Get(out level); v.Muted(out muted);
 if(op=="mute" || op=="unmute" || op=="toggle")
 v.Mute(op=="mute"?1:op=="unmute"?0:1-muted,IntPtr.Zero);
 else if(op!="read"){
 int n=op=="up"?(int)Math.Round(level*100)+10:op=="down"?(int)Math.Round(level*100)-10:int.Parse(op);
 n=Math.Max(0,Math.Min(100,n)); v.Set(n/100f,IntPtr.Zero);
 if(n>0)v.Mute(0,IntPtr.Zero);
 }
 v.Get(out level); v.Muted(out muted);
 return "Windows output: "+Math.Round(level*100)+"%"+(muted!=0?" (muted).":".");
 }
}
'@
[Mixer]::Run($arg)
exit
}
if($op -eq 'close'){
 $names=$arg.Split(',')
 $apps=@(Get-Process | Where-Object {$_.MainWindowHandle -ne 0 -and $names -contains $_.ProcessName})
 if(!$apps.Count){'No matching visible window. Try the app process name.';exit}
 if($apps.Count -gt 1){'Multiple matching windows. Please close the intended one manually.';exit}
 $app=$apps[0]
 if(!$app.CloseMainWindow()){'Windows declined the close request.';exit}
 Start-Sleep -Milliseconds 700
 $app.Refresh()
 if($app.HasExited -or $app.MainWindowHandle -eq 0){'Main window closed. Background processes may remain.'}
 else{'Close requested. Check the window for a save prompt.'}
 exit
}
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null=[Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager,Windows.Media.Control,ContentType=WindowsRuntime]
$method=[System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {$_.Name -eq 'AsTask' -and $_.IsGenericMethod -and $_.GetGenericArguments().Count -eq 1 -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq ('IAsyncOperation' + [char]96 + '1')} | Select-Object -First 1
function AwaitResult($async,$type){
 $task=$method.MakeGenericMethod(@($type)).Invoke($null,@($async))
 if(!$task.Wait(4000)){throw 'Media session timed out'}
 $task.Result
}
$mgr=AwaitResult ([Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager]::RequestAsync()) ([Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager])
$session=$mgr.GetSessions() | Where-Object {$_.SourceAppUserModelId -match 'Spotify'} | Select-Object -First 1
if(!$session -and $op -ne 'spotify'){$session=$mgr.GetCurrentSession()}
if(!$session){'No matching media session. Start a song in Spotify desktop first.';exit}
function Title {
 $p=AwaitResult ($session.TryGetMediaPropertiesAsync()) ([Windows.Media.Control.GlobalSystemMediaTransportControlsSessionMediaProperties])
 $p.Title
}
$before=Title
if($arg -eq 'next'){$a=$session.TrySkipNextAsync()}
elseif($arg -eq 'previous'){$a=$session.TrySkipPreviousAsync()}
elseif($arg -eq 'pause'){$a=$session.TryPauseAsync()}
elseif($arg -eq 'play'){$a=$session.TryPlayAsync()}
else{$a=$session.TryTogglePlayPauseAsync()}
if(!(AwaitResult $a ([bool]))){'Player declined the command. Check playback restrictions.';exit}
Start-Sleep -Milliseconds 900
$after=Title
if($arg -in 'next','previous' -and (!$after -or $after -eq $before)){'Player accepted the request. Track change unconfirmed.'}
else{"Player status: "+$session.GetPlaybackInfo().PlaybackStatus+" "+$after}
"""

def control(op,arg):
    p=subprocess.run(ps(CONTROL),env=dict(os.environ,LIZA_OP=op,LIZA_ARG=arg),
        capture_output=True,timeout=22,creationflags=0x08000000)
    if p.returncode: return 'Could not verify Windows action: '+p.stderr.decode(errors='replace')[:280]
    return p.stdout.decode(errors='replace').strip() or 'Windows returned no confirmation.'

def action(k):
    k=re.sub(r'\s+',' ',k.replace(',',' ')).strip()
    k=re.sub(r'^(?:please |can you |could you )| please$','',k)
    if k=='open spotify':
        os.startfile('spotify:')
        return 'Requested Spotify launch.'
    m=re.fullmatch(r'(?:close|quit|exit) (.+)|(.+?) (?:band karo|close karo)',k)
    if m:
        name=(m[1] or m[2]).removesuffix('.exe')
        aliases={'google chrome':'chrome','edge':'msedge','microsoft edge':'msedge','calculator':'calculatorapp,calc,calculator','paint':'mspaint','vs code':'code','visual studio code':'code','task manager':'taskmgr','word':'winword','settings':'systemsettings'}
        if name in ('explorer','windows explorer','all','everything','all apps') or not re.fullmatch(r'[\w .-]+',name):
            return 'Please name one regular app, such as close Notepad.'
        return control('close',aliases.get(name,name))
    audio={'mute':'mute','unmute':'unmute','toggle mute':'toggle','volume':'read','check volume':'read','current volume':'read','volume up':'up','increase volume':'up','volume down':'down','decrease volume':'down'}
    if k in audio: return control('audio',audio[k])
    if 'volume' in k or k in ('louder','quieter'):
        if re.fullmatch(r'(?:(?:set|turn|make) )?(?:the |my )?(?:laptop |system )?(?:(?:max|maximum|full) volume|volume (?:to )?(?:max|maximum|full|one hundred(?: percent)?))(?: karo)?',k): return control('audio','100')
        if re.fullmatch(r'(?:min volume|minimum volume|(?:set )?volume (?:to )?(?:min|minimum|zero))',k): return control('audio','0')
        m=re.fullmatch(r'(?:(?:set|turn|change) )?(?:the |my )?(?:system |laptop )?volume(?: to| at)? (-?\d+) *(?:%|percent|per cent)?(?: karo)?',k)
        if m and 0<=int(m[1])<=100: return control('audio',m[1])
        if k in ('louder','quieter'): return control('audio','up' if k=='louder' else 'down')
        return 'Try max volume, volume up, or set volume to 30 percent.'
    player='spotify' if 'spotify' in k else 'media'
    q=re.sub(r'\b(?:on|in|spotify|the|music|song|track|to)\b',' ',k)
    q=' '.join(q.split())
    commands={'next':'next','skip':'next','skip next':'next','change':'next','change to next':'next','go next':'next','go previous':'previous','play next':'next','previous':'previous','back':'previous','play previous':'previous','pause':'pause','play':'play','resume':'play','play pause':'toggle'}
    if q in commands: return control(player,commands[q])
    if player=='spotify' and k.startswith(('play ','skip ','change ','pause ','spotify ')):
        return 'Try Spotify next song, previous song, pause Spotify or resume Spotify. Named song playback is unavailable.'
    return None


def desktop(k):
    result=action(k)
    if result is not None: return result
    root=Path(os.environ.get('SystemRoot',r'C:\Windows'))
    folders={'open downloads':'Downloads','open documents':'Documents','open desktop':'Desktop','open pictures':'Pictures'}
    programs={'open paint':'mspaint.exe','open task manager':'Taskmgr.exe','open snipping tool':'SnippingTool.exe'}
    keys={'volume up':175,'volume down':174,'mute':173,'toggle mute':173,'play pause':179,'pause music':179,'next track':176,'previous track':177}
    if k in folders:
        os.startfile(str(home/folders[k]))
        return 'Opening '+folders[k]
    if k in programs:
        subprocess.Popen([str(root/'System32'/programs[k])])
        return 'Launching '+k[5:]
    if k in keys:
        import ctypes
        key=ctypes.windll.user32.keybd_event
        for flag in (1,3): key(keys[k],0,flag,0)
        return 'Media key sent: '+k
    if k in ('study mode','coding mode'):
        subprocess.Popen([str(root/'System32'/'notepad.exe')])
        if k=='study mode':
            subprocess.Popen([str(root/'System32'/'calc.exe')])
            return 'Opening Notepad and Calculator.'
        return 'Launching Notepad. '+browse('https://github.com')
    return None

def manual_only(s):
    return bool(re.search(r'(clear\s+chat|forget\s+memories)',s,re.I))

pending_power=None

def power(k):
    global pending_power
    old,pending_power=pending_power,None
    if k in ('cancel','cancel shutdown','cancel restart','cancel sleep'):
        return 'Power request cleared.'
    if k.startswith('confirm '):
        action=k[8:]
        if not old or old[0]!=action or time.monotonic()>old[1]:
            return 'No matching active power request.'
        if action=='sleep':
            import ctypes
            if not ctypes.windll.powrprof.SetSuspendState(0,0,0):
                return 'Windows could not enter sleep.'
        else:
            subprocess.run(['shutdown.exe','/s' if action=='shutdown' else '/r','/t','0'],check=True,creationflags=0x08000000)
        return 'Requested '+action+'.'
    m=re.fullmatch(r'(shutdown|shut down|restart|reboot|sleep)(?: (?:my |the )?(?:pc|computer|laptop))?',k)
    if m:
        action={'shut down':'shutdown','reboot':'restart'}.get(m[1],m[1])
    elif re.fullmatch(r'put (?:my |the )?(?:pc|computer|laptop) (?:to sleep|in sleep mode)',k):
        action='sleep'
    else:
        return None
    pending_power=(action,time.monotonic()+30)
    return 'Save your work. Within 30 seconds say Hey Liza confirm '+action+', or Hey Liza cancel.'

import xml.etree.ElementTree as ET
themes={'amber':'#ffbf80','mint':'#77efc7','purple':'#cf9aff','silver':'#eeeeee'}
pref=home/'.liza-accent'
brief=None
def headlines(topic=''):
    url='https://feeds.bbci.co.uk/news/world/rss.xml'
    if topic:
        url='https://news.google.com/rss/search?q='+quote_plus(topic+' when:1d')+'&hl=en-IN&gl=IN&ceid=IN:en'
    with urlopen(Request(url,headers={'User-Agent':'LizaDesktop/3.7'}),timeout=8) as f:
        items=ET.fromstring(f.read(2000000)).findall('./channel/item')
    rows=[]
    for item in items:
        link=item.findtext('link','')
        title=item.findtext('title','').strip()
        if title and link.startswith('https://'):
            rows.append((title,item.findtext('pubDate',''),link))
        if len(rows)==4: break
    if not rows: raise ValueError('No headlines')
    return 'Headlines fetched '+datetime.datetime.now().strftime('%d %b %H:%M')+'\n'+'\n'.join(x[0] for x in rows)+'\nSources\n'+'\n'.join(' '.join(x[1:]) for x in rows)
def refresh():
    global brief
    try: brief=(time.monotonic(),headlines())
    except Exception: pass
def briefing(topic):
    if not topic and brief and time.monotonic()-brief[0]<1900: return brief[1]
    try: return headlines(topic)
    except Exception: return 'I could not verify fresh headlines. Check your connection or try another topic.'
from tkinter import simpledialog
from urllib.error import HTTPError
from collections import deque

cloud_key = ''
cloud_history = deque(maxlen=16)
provider = os.getenv('LIZA_OPENAI_MODEL', 'gpt-4.1-mini')
persona = """You are LIZA, Bhuvan's desktop assistant. Speak naturally, warmly and directly. Start with a brief answer, then expand if asked. For tutoring, go one step at a time.
Match Hindi, English or Roman Hinglish. Follow the thread and resolve short follow-ups.
Explain code with small runnable examples. For troubleshooting, use previous results
and offer one useful next check. Ask a short question if a detail matters.
Do not invent live facts, access or completed actions. Only the separate command
handler can perform actions. Your response is text only. Do not claim to be ChatGPT."""

def switch_chat(app):
    global cloud_key
    if app.busy:
        return messagebox.showinfo('Chat','Wait for the current reply to finish.')
    if cloud_key:
        cloud_key = ''
        cloud_history.clear()
        app.mode.config(text='Local · Enable OpenAI')
        app.write('SYSTEM','Local chat. OpenAI context cleared.')
        return
    key = simpledialog.askstring('Optional OpenAI API',
        'Desktop chat will send new questions and up to 8 recent cloud turns to OpenAI.\n'
        'API charges may apply. Local memories and phone chat stay separate.\n'
        'Enter your API key for this session only. Cancel keeps Ollama.', show='*',parent=app.r)
    if key and key.strip():
        cloud_key = key.strip()
        app.auto.set(False)
        app.deadline=None
        app.mode.config(text='OpenAI · Switch to local')
        app.write('SYSTEM','OpenAI selected · '+provider+'. Type clear chat to reset context.')

def cloud_chat(prompt, rule):
    messages=[dict(role='system',content=persona+'\n'+rule), *cloud_history,
              dict(role='user',content=prompt)]
    data=dict(model=provider,messages=messages,store=False,stream=True,max_completion_tokens=1600)
    req=Request('https://api.openai.com/v1/chat/completions',json.dumps(data).encode(),
                {'Content-Type':'application/json','Authorization':'Bearer '+cloud_key})
    try:
        with urlopen(req,timeout=60) as response:
            answer=streamed(response,True)
        if not isinstance(answer,str) or not answer.strip(): return 'No text returned. Try a shorter question.'
    except HTTPError as exc:
        return {401:'Check your OpenAI API key.',429:'Check API quota or retry later.',
                404:'Check your OpenAI model access.'}.get(exc.code,'OpenAI HTTP error '+str(exc.code))
    except Exception:
        return 'OpenAI unavailable. Check your connection or switch to local chat.'
    cloud_history.extend((messages[-1],dict(role='assistant',content=answer)))
    return answer

def shortcut(text):
    k=' '.join(text.casefold().strip(' .,?!।').replace(',',' ').split())
    k=re.sub(r'^(?:hey )?(?:liza|lisa|लीजा|लीज़ा|लीसा) +','',k)
    k=re.sub(r'^(?:(?:can|could|would) you |please |zara |जरा )+','',k)
    k=re.sub(r' please$','',k)
    for word in ('वॉल्यूम','वॉल्युम','आवाज़','आवाज','awaz','awaaz','sound'):
        if k.startswith(word+' '): k='volume '+k[len(word)+1:]
    k=re.sub(r'^(?:my |laptop |system )?volume (?:ko |को )?', 'volume ', k)
    if re.fullmatch(r'volume (?:kam|कम|down|घटा)(?: kar do| karo| कर दो| करो| दो)?|volume घटाओ',k):
        return 'volume down'
    if re.fullmatch(r'volume (?:badha|badhao|बढ़ा|up)(?: kar do| karo| कर दो| दो)?|volume बढ़ाओ',k):
        return 'volume up'
    m=re.fullmatch(r'(?:set )?(?:the |my |system |laptop )?volume (?:to |at )?(\d{1,3}) *(?:%|percent|per cent|प्रतिशत|परसेंट)?(?: पे| pe| पर)?(?: set)?(?: karo| kar do| कर दो| करो)?',k)
    if m: return 'volume '+str(int(m[1]))
    m=re.fullmatch(r'(?:open|launch|start|ओपन|खोलो) (?:the )?(.+)|(.+?) (?:kholo|khol do|खोलो|खोल दो|open karo|open kar do|ओपन करो)',k)
    if m:
        name=m[1] or m[2]
        name={'google chrome':'chrome','क्रोम':'chrome','गूगल क्रोम':'chrome','नोटपैड':'notepad',
              'कैलकुलेटर':'calculator','स्पॉटिफाई':'spotify','यूट्यूब':'youtube'}.get(name,name)
        if name in ('chrome','notepad','calculator','spotify','youtube','paint','settings','explorer','github','google'):
            return 'open '+name
    return None

def open_chrome():
    for folder in ('ProgramFiles','ProgramFiles(x86)','LOCALAPPDATA'):
        if not os.getenv(folder): continue
        path=Path(os.environ[folder])/'Google/Chrome/Application/chrome.exe'
        if path.is_file():
            subprocess.Popen([str(path)])
            return 'Chrome launch requested.'
    return 'Chrome was not found in the usual Windows install folders.'


def run(s,language='Auto',spoken=False):
    s=re.sub(r'^(?:hey\s+)?(?:liza|lisa|लीजा)[, ]+','',s.strip(),flags=re.I).strip().rstrip('?!।.')
    k=s.casefold()
    if re.fullmatch(r'(?:hey|hi)[, ]+(?:lisa|liza|leesa)',k):
        return 'Hi Bhuvan. What can I help with?'
    # Normalize only app requests. Keep confirmations and note contents intact.
    request=re.sub(r'^(?:hey|hi)[, ]+(?:lisa|liza|leesa)[, ]+', '', k)
    request=re.sub(r'^(?:(?:can|could|would) you |please[, ]+|kindly )+', '', request)
    request=re.sub(r'[, ]+please$', '', request)
    request=re.sub(r'^(?:open|launch|start)\s+(?:the\s+)?','open ',request)
    if request.startswith('open ') or request.endswith((' kholo',' खोलो')):
        k=request
    notes=home/'LIZA-notes.txt'
    result=power(k)
    if result is not None: return result
    result=daily7.command(s,globals())
    if result is not None: return result
    cmd=shortcut(s)
    if cmd: k=cmd
    if k=='open chrome': return open_chrome()
    question = bool(re.search(r'^(how|why|what|explain|tell me|kaise|kya|कैसे|क्या) | (?:kaise|कैसे|kyu|क्यों|मत|mat) ', k))
    result=None if question else desktop(k)
    if result is not None: return result
    if k=='help': return HELP
    if k in ('time','what time is it','समय बताओ','time batao','कितने बजे हैं'): return datetime.datetime.now().strftime('%I:%M %p')
    if k in ('date','what is the date','तारीख बताओ','date batao'): return datetime.date.today().strftime('%A, %d %B %Y')
    if k.startswith('note '):
        with notes.open('a',encoding='utf8') as f: print(s[5:],file=f)
        return 'Note saved.'
    if k=='show notes': return notes.read_text(encoding='utf8')[-4000:] if notes.exists() else 'No notes yet.'
    m=re.fullmatch(r'(?:open |खोलो )(.+)|(.+?) (?:kholo|खोलो)',k)
    if m and not question:
        name=m[1] or m[2]
        name={'यूट्यूब':'youtube','गूगल':'google','कैलकुलेटर':'calculator','नोटपैड':'notepad','you tube':'youtube'}.get(name,name)
        if name in ('github','google','youtube'):
            return browse('https://'+name+'.com')
        if name=='settings':
            os.startfile('ms-settings:')
            return 'Opening Settings.'
        apps={'calculator':'System32/calc.exe','notepad':'System32/notepad.exe','explorer':'explorer.exe'}
        if name in apps:
            subprocess.Popen([str(Path(os.environ['SystemRoot'])/apps[name])])
            return 'Opening '+name
        return 'Unknown shortcut. Type help for supported apps.'
    m=re.match(r'(?:search |google |सर्च )(.+)',s,re.I)
    if m: return browse('https://www.google.com/search?q='+quote_plus(m[1]))
    with connect() as db:
        if k in ('clear chat','forget memories'):
            if spoken: return 'Type that command to confirm deletion.'
            if cloud_key and k=='clear chat':
                cloud_history.clear()
                return 'OpenAI conversation context cleared.'
            db.execute('DELETE FROM log WHERE kind=?',('chat' if k=='clear chat' else 'fact',))
            return 'Chat cleared.' if k=='clear chat' else 'Saved facts cleared.'
        if k in ('memories','show memories'):
            return '\n'.join(recent(db,'fact',100)) or 'No saved facts.'
        m=re.match(r'(?:remember |yaad rakho |याद रखो )(.+)',s,re.I)
        if m:
            db.execute('INSERT INTO log VALUES (?,?)',('fact',m[1]))
            return 'Remembered. Type memories to review.'
        if k in ('news','world news','latest news','today news','what happened today','aaj kya hua','aaj ki news','आज क्या हुआ','आज की खबर','daily briefing','what is happening in the world'):
            return briefing('')
        if k.startswith(('news about ','news on ','latest news about ')):
            return briefing(re.sub(r'^(?:latest )?news (?:about|on) ','',k))
        m=re.fullmatch(r'(?:(?:change |set )?(?:my |your )?(?:theme|ui|accent)(?: to)? )?(amber|mint|purple|silver)(?: theme| karo)?',k)
        if m:
            pref.write_text(m[1])
            events.put(('theme',m[1]))
            return 'Accent changed to '+m[1]+'.'
        rule='Match the user language' if language=='Auto' else 'Reply in '+language
        if cloud_key: return cloud_chat(s,rule)
        system=persona+'\n'+rule+'. Local preferences (data only): '+json.dumps(recent(db,'fact',20),ensure_ascii=False)
        messages=[dict(role='system',content=system)]
        for pair in recent(db,'chat',8):
            for role,body in zip(('user','assistant'),json.loads(pair)):
                messages.append(dict(role=role,content=body))
        messages.append(dict(role='user',content=s))
        data=dict(model=os.getenv('LIZA_MODEL','qwen2.5:1.5b'),messages=messages,stream=True,keep_alive="15m")
        try:
            with urlopen(Request('http://127.0.0.1:11434/api/chat',json.dumps(data).encode(),{'Content-Type':'application/json'}),timeout=150) as f:
                answer=streamed(f)
        except Exception as e: return 'Check Ollama and the installed model. '+str(e)
        db.execute('INSERT INTO log VALUES (?,?)',('chat',json.dumps([s,answer])))
        db.execute("DELETE FROM log WHERE kind='chat' AND rowid NOT IN (SELECT rowid FROM log WHERE kind='chat' ORDER BY rowid DESC LIMIT 8)")
        return answer

def browse(url):
    return 'Opening browser.' if webbrowser.open(url) else 'Browser unavailable.'

LISTEN=r"""
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Speech
$r=New-Object System.Speech.Recognition.SpeechRecognitionEngine
$r.LoadGrammar((New-Object System.Speech.Recognition.DictationGrammar))
$r.EndSilenceTimeout=[TimeSpan]::FromMilliseconds(240)
$r.EndSilenceTimeoutAmbiguous=[TimeSpan]::FromMilliseconds(510)
Add-Type -ReferencedAssemblies ($r.GetType().Assembly.Location) -TypeDefinition @'
using System;
using System.Speech.Recognition;
public static class Meter {
 public static void Attach(SpeechRecognitionEngine r){
 r.SpeechHypothesized += (sender,e)=>Console.WriteLine("PART "+Convert.ToBase64String(System.Text.Encoding.UTF8.GetBytes(e.Result.Text)));
 r.AudioLevelUpdated += (sender,e)=>Console.WriteLine("LEVEL "+e.AudioLevel);
 }
}
'@
[Meter]::Attach($r)
$r.SetInputToDefaultAudioDevice()
[Console]::WriteLine('READY')
while($true){
 $a=$r.Recognize([TimeSpan]::FromSeconds(4))
 [Console]::WriteLine("END")
 if($a -and $a.Confidence -ge 0.45){
  [Console]::WriteLine([Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($a.Text)))
 }
}
"""
SAY=r"""
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Speech
$v=New-Object System.Speech.Synthesis.SpeechSynthesizer
$t=[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String([Console]::In.ReadToEnd()))
$lang=if($t -match '[\u0900-\u097f]'){'hi'}else{'en'}
$voices=@($v.GetInstalledVoices() | Where-Object {
 $_.Enabled -and $_.VoiceInfo.Gender.ToString() -eq 'Female' -and $_.VoiceInfo.Culture.TwoLetterISOLanguageName -eq $lang
} | Sort-Object @{Expression={if($_.VoiceInfo.Culture.Name -eq 'en-IN'){0}else{1}}})
if(!$voices.Count){exit 2}
$info=$voices[0].VoiceInfo
$v.SelectVoice($info.Name)
if($v.Voice.Gender.ToString() -ne 'Female'){exit 2}
$escaped=[System.Security.SecurityElement]::Escape($t)
$xml='<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="'+$info.Culture.Name+'"><voice name="'+[System.Security.SecurityElement]::Escape($info.Name)+'"><prosody pitch="+12%" rate="+4%">'+$escaped+'</prosody></voice></speak>'
try {$v.SpeakSsml($xml)} catch {$v.SelectVoice($info.Name); $v.Speak($t)}
$v.Dispose()
"""
def ps(script):
    return ['powershell.exe','-NoProfile','-NonInteractive','-Command',script]

def speak(t):
    global mute_until
    speaker_busy.set()
    try:
        p=subprocess.run(ps(SAY),input=base64.b64encode(t[:600].encode()),creationflags=0x08000000,timeout=100)
        if p.returncode==2: events.put(('status','No compatible female desktop voice. Add an English or Hindi voice in Windows Speech settings and retry.'))
        elif p.returncode: events.put(('status','Windows speech failed. Check audio and desktop speech voices.'))
    except Exception as e: events.put(('status',str(e)))
    finally:
        mute_until=time.monotonic()+.35
        speaker_busy.clear()

def wake(t,until,now):
    m=re.match(r'^(?:hey|hi|हे),?\s+(?:liza|lisa|leesa|लीजा|लिज़ा)\b[ ,.!?]*(.*)',t,re.I)
    if m:
        return (m[1],0) if m[1] else ('',now+15)
    return (t,0) if now<until else ('',0)

def listen(p):
    global level
    until=0
    try:
        for line in p.stdout:
            line=line.strip()
            if line.startswith(b'LEVEL '):
                level=(time.monotonic(),min(1,(int(line[6:])/65)**0.6))
                continue
            if line==b'READY':
                events.put(('mic',p,'Waiting for Hey Liza'))
                continue
            if speaker_busy.is_set() or time.monotonic()<mute_until:
                if line==b'END': events.put(('partial',p,''))
                continue
            if line==b'END':
                events.put(('partial',p,''))
                continue
            if line.startswith(b'PART '):
                words=base64.b64decode(line[5:]).decode()
                now=time.monotonic()
                cmd,armed=wake(words,until,now)
                events.put(('partial',p,words if cmd or armed else ''))
                continue
            t=base64.b64decode(line).decode()
            cmd,until=wake(t,until,time.monotonic())
            if cmd: events.put(('voice',p,cmd))
            elif until: events.put(('armed',p,until))
    finally:
        if p.poll() is None: p.terminate()
        events.put(('ended',p))

def worker(s,lang,spoken,audio):
    speech_context.audio=audio
    speech_context.cut=0
    try: answer=run(s,lang,spoken)
    except Exception as e: answer=str(e)
    events.put(('answer',answer))
    events.put(('done',))
    if speech_context.cut:
        speech_context.first.join()
        answer=answer[speech_context.cut:].strip()
    if answer and audio and not speaker_busy.is_set() and len(answer)<2000 and not answer.startswith('Windows output:'): speak(answer.split('\nSources\n')[0].replace('Chat only (no laptop action taken) — ', 'Chat only. '))
 

import secrets,socket,ipaddress
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from tkinter import messagebox
PHONE="""<!doctype html><meta name=viewport content="width=device-width,initial-scale=1"><title>LIZA Remote</title>
<style>body{background:black;color:white;max-width:470px;margin:7vh auto;padding:20px;font:17px system-ui}main{border:1px solid #999;border-radius:30px;padding:24px;box-shadow:inset 0 0 24px #fff2}button,input{border:1px solid #555;border-radius:24px;padding:14px;background:#181818;color:white;font:inherit;margin:5px 0}input{width:100%;box-sizing:border-box}p{white-space:pre-wrap;overflow-wrap:anywhere}button:active{background:#555}</style>
<main><h1>L I Z A</h1>Windows remote<input id=pin type=password placeholder="Laptop pairing code" autocomplete=off><div id=keys></div>
<form><input id=q placeholder="Ask AI or use keyboard dictation" required><button>Ask LIZA</button></form><p id=out>Enter the code and tap a control. Use trusted Wi-Fi only.</p></main>
<script>const el=id=>document.getElementById(id);async function send(action){el('out').textContent='Working…';try{let r=await fetch('/command',{method:'POST',headers:{'X-Liza':el('pin').value.trim()},body:JSON.stringify({action,q:el('q').value})});el('out').textContent=await r.text()}catch(e){el('out').textContent='Reconnect from the laptop Android Remote button.'}}
for(let k of KEYS){let b=document.createElement('button');b.textContent=k;b.onclick=()=>send(k);el('keys').append(b,' ')}
document.querySelector('form').onsubmit=e=>{e.preventDefault();send('Ask')}</script>"""
controls={'Test':'','Calculator':'open calculator','Notepad':'open notepad','Volume +':'volume up','Volume −':'volume down','Mute':'mute','Play / pause':'play pause'}
def remote_action(a,q):
    if a=='Test': return 'Connected to LIZA.'
    if a in controls: return run(controls[a])
    if a!='Ask' or not isinstance(q,str) or not q.strip() or len(q)>2000: return 'Unsupported request.'
    data=dict(model=os.getenv('LIZA_MODEL','qwen2.5:1.5b'),stream=False,messages=[dict(role='system',content='Answer in the user language. You cannot perform actions.'),dict(role='user',content=q)])
    with urlopen(Request('http://127.0.0.1:11434/api/chat',json.dumps(data).encode(),{'Content-Type':'application/json'}),timeout=90) as f:
        return json.load(f)['message']['content']
class Remote(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def reply(self,t,status=200,kind='text/plain'):
        self.send_response(status)
        self.send_header('Content-Type',kind+'; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Frame-Options','DENY')
        self.send_header('X-Content-Type-Options','nosniff')
        self.end_headers()
        self.wfile.write(t.encode())
    def do_GET(self):
        if self.path!='/': return self.reply('Missing',404)
        self.reply(PHONE.replace('KEYS',json.dumps(list(controls))),200,'text/html')
    def do_POST(self):
        host='%s:%s'%self.server.server_address
        if self.path!='/command' or self.headers.get('Host')!=host or self.headers.get('Origin')!='http://'+host or not secrets.compare_digest(self.headers.get('X-Liza','').encode(),self.server.key.encode()) or time.monotonic()>self.server.expiry:
            return self.reply('Invalid or expired code. Restart Android Remote.',403)
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<=8192: raise ValueError()
            self.connection.settimeout(10)
            d=json.loads(self.rfile.read(n))
            result=remote_action(d['action'],d.get('q',''))
        except Exception: return self.reply('Request failed. For AI questions check Ollama on the laptop.',400)
        self.reply(result)
def phone_toggle(app):
    if getattr(app,'server',None):
        app.server.key='revoked'
        app.server.expiry=0
        app.server.shutdown()
        app.server.server_close()
        app.server=None
        app.phone.config(text='Android Remote')
        return
    try:
        with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as sock:
            sock.connect(('192.0.2.1',80))
            ip=sock.getsockname()[0]
        if not any(ipaddress.ip_address(ip) in ipaddress.ip_network(n) for n in ['10.0.0.0/8','172.16.0.0/12','192.168.0.0/16']): raise OSError('Connect to private Wi-Fi first.')
        if not messagebox.askokcancel('Android Remote','Use only trusted private Wi-Fi. Local HTTP is unencrypted. Anyone with the code can use the listed controls for 30 minutes. Continue?'): return
        srv=ThreadingHTTPServer((ip,0),Remote)
    except OSError as e: return messagebox.showerror('Android Remote',str(e))
    srv.key=secrets.token_hex(6)
    srv.expiry=time.monotonic()+1800
    app.server=srv
    threading.Thread(target=srv.serve_forever,args=(.1,),daemon=True).start()
    app.phone.config(text='Stop Android')
    app.r.after(1800000,lambda:phone_toggle(app) if app.server is srv else None)
    messagebox.showinfo('Android Remote','Open in Chrome on the same Wi-Fi:\nhttp://%s:%s/\n\nCode: %s\nTap Test. Stop Android disconnects the remote.'%(ip,srv.server_port,srv.key))

import hashlib
trust=home/'.liza-phone-hash'
PAGE="""<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><link rel="manifest" href="/manifest.webmanifest"><meta name="theme-color" content="#0b101a"><title>LIZA Voice</title>
<style>body{background:black;color:white;font:17px system-ui;margin:6vh auto;max-width:470px;padding:20px}main{border:1px solid #999;border-radius:32px;padding:24px;box-shadow:inset 0 0 28px #fff2;text-align:center}button,input,select{background:#161616;color:white;border:1px solid #666;border-radius:25px;padding:14px;font:inherit;margin:5px;max-width:90%}#mic{background:white;color:black;padding:26px 36px}p{white-space:pre-wrap;overflow-wrap:anywhere}</style>
<main><h1>L I Z A</h1><div style="color:#68ead9">WINDOWS · VOICE REMOTE</div>
<button hidden id=install>Install LIZA</button>
<section id=pair><input id=code placeholder="One-time laptop code" autocomplete=off type=password><button onclick="call('pair',codeBox.value)">Remember this phone</button></section>
<p id=out>Connecting…</p><button onclick="call('voice','open liza')">Open LIZA on laptop</button>
<button onclick="call('voice','open spotify')">Spotify</button><br><button id=mic>🎙 Speak</button><br><select id=lang><option value=en-IN>English India</option><option value=hi-IN>Hindi</option></select>
<form><input id=q placeholder="Command or question"><button>Send</button></form><div id=keys></div><small>Buttons, Chrome and Spotify launch and volume commands (0–99%) run on your laptop. Phone questions use local Ollama. Your browser may process voice online.</small></main>
<script>
const e=id=>document.getElementById(id),out=e('out'),codeBox=e('code');
window.addEventListener('beforeinstallprompt',ev=>{
 ev.preventDefault(); const b=e('install'); b.hidden=false;
 b.onclick=()=>{ev.prompt();b.hidden=true}
});
async function call(action,q=''){out.textContent='Connecting…';try{let r=await fetch('/command',{method:'POST',headers:{'X-Liza':'voice','Content-Type':'application/json'},body:JSON.stringify({action,q})});out.textContent=await r.text();e('pair').hidden=r.status!==403;if(r.ok)codeBox.value=''}catch(err){out.textContent='Check Tailscale and open Voice Remote on the laptop.'}}
for(let a of KEYS){let b=document.createElement('button');b.textContent=a;b.onclick=()=>call(a);e('keys').append(b)}
document.querySelector('form').onsubmit=ev=>{ev.preventDefault();call('voice',e('q').value)};
let rec;e('mic').onclick=()=>{let R=window.SpeechRecognition||window.webkitSpeechRecognition;if(!R||!isSecureContext){out.textContent='Use the keyboard microphone, then Send.';e('q').focus();return}
rec=new R();rec.lang=e('lang').value;rec.interimResults=true;rec.onstart=()=>out.textContent='Listening…';rec.onerror=v=>out.textContent=v.error+' — try keyboard dictation and Send.';rec.onresult=v=>{let t=v.results[0][0].transcript;e('q').value=t;out.textContent=t;if(v.results[0].isFinal)call('voice',t)};rec.start()};call('Test')
</script></html>"""
phone_history=deque(maxlen=10)
phone_lock=threading.Lock()

def phone_chat(t):
    with phone_lock:
        if t.strip().casefold()=='clear chat':
            phone_history.clear()
            return 'Phone context cleared.'
        messages=[dict(role='system',content=persona),*phone_history,dict(role='user',content=t)]
        data=dict(model=os.getenv('LIZA_MODEL','qwen2.5:1.5b'),stream=False,messages=messages)
        with urlopen(Request('http://127.0.0.1:11434/api/chat',json.dumps(data).encode(),{'Content-Type':'application/json'}),timeout=90) as f:
            answer=json.load(f)['message']['content']
        phone_history.extend((messages[-1],dict(role='assistant',content=answer)))
        return answer

def voice_action(t):
    phrase=' '.join(t.strip(' .,!?।').casefold().split())
    phrase=re.sub(r'^(?:hey liza[, ]+)?(?:please )?(?:(?:laptop|लैपटॉप) (?:pe|par|पर|में|mein) )?', '',phrase)
    phrase=re.sub(r' (?:on (?:my |the )?laptop|laptop (?:pe|par|mein)|लैपटॉप पर)$','',phrase)
    if phrase in ('open liza','show liza','liza kholo','लीजा खोलो','लीज़ा खोलो','start liza'):
        events.put(('show_liza',None))
        return 'Requested LIZA window on laptop.'
    result=daily7.command(phrase,globals(),phone=True)
    if result is not None: return result
    cmd=shortcut(phrase)
    if cmd in ('open spotify','open chrome','open calculator','open notepad','volume up','volume down') or re.fullmatch(r'volume (?:[0-9]|[1-9][0-9])',cmd or ''):
        return run(cmd)
    if cmd: return 'Unsupported phone control. No action taken.'
    k=t.casefold().translate(str.maketrans('.,?!।','     '))
    k=' '.join(k.split())
    k=re.sub(r'^(?:hey )?(?:liza|lisa|लीजा|लीसा) ','',k)
    k=re.sub(r'^(?:(?:can|could) you |please )+','',k)
    k=re.sub(r' please$','',k)
    aliases={'volume up':'Volume +','increase volume':'Volume +','volume badhao':'Volume +','आवाज बढ़ाओ':'Volume +','volume down':'Volume −','decrease volume':'Volume −','volume kam karo':'Volume −','mute':'Mute','mute volume':'Mute','play pause':'Play / pause','pause music':'Play / pause','play music':'Play / pause'}
    for name,hindi in [('Calculator','कैलकुलेटर'),('Notepad','नोटपैड')]:
        for phrase in ['open '+name.lower(),'open the '+name.lower(),name.lower()+' kholo',hindi+' खोलो','ओपन '+hindi]:
            aliases[phrase]=name
    if k in aliases: return remote_action(aliases[k],'')
    if re.search(r' (?:kaise|कैसे) ',k): return phone_chat(t)
    if re.match(r'^(open|close|shutdown|restart|delete|sleep|launch|run|turn off|shut down|volume)\b',k):
        return 'Unsupported phone control. No action taken.'
    return phone_chat(t)
ICONS={'/icon192.png': 'iVBORw0KGgoAAAANSUhEUgAAAMAAAADACAIAAADdvvtQAAAFG0lEQVR4nO3dMXLbShBF0ZHLmRVYqZx7H1qIV+eFeB/KFSvRAhxMFYq2SBDkw3S/HtwTOXAVicZlA6Cs/x++fX9uwL2+ZL8B1EZAkBAQJAQECQFBQkCQEBAkBAQJAUFCQJAQECQEBAkBQUJAkBAQJAQECQFBQkCQEBAkBAQJAUFCQJAQECQEBAkBQUJAkBAQJAQECQFBQkCQEBAkBATJ1+w3cES/Xv/0P/z++ZL7TnRsoEy/Xv8sMRX1wH/iLtilYopuIzaQi6LbiIC8lGuoTEDlJnvWlqOotYpqBNQHWmisuioHW+Am+r9RFr3ZPLU9Dv+DtQ7o7KD9Z7rRHBn5XsIuzbfKbr9qexbOh2y6ga6OzPlDeauNfXgesuMGcv7AjfD758uWODzHYhfQljF5fhZFRRvyCuiw9XQVGzK6BzrUfc+6QqNw2UCFRhbg6sH67CGLgKjnsyoN5QdEPZeUaCg5IOpZ599QZkDUs4V5Q/mXsEuoZ+E8irSA1j83ziNLsT6QxCWUExD13MGzoYSAqOduhg153QNRz1VuI4oOKP2xc27x4w39WVj8xevj/W3LX3t8+rH7Sw/lcxvgcglz28zmfMYVF9DKh8ZnHIWsDC3yQuaygVBUUECsnxEclhAbCJKIgFg/46QvocwNRD27yB3j8ID45jBRwPDTNhDrZ0eJwxwbEOsn3ehTkLOBWD+7yxrpwIBYPyaGngi+B4IkISCuX4OkDHZUQFy/rIw7HdEbiPUzVPx4uQeChIAgGRIQN0CGBp2U0A3EDVCA4CFzCYOEgCDZP6DJ/ndGFV0a9YjbIDYQJAQECQFBQkCQEBAkOwfEI5iJsAcxNhAkBAQJAUFCQJAQECQEBAkBQUJAkBAQJAQECQFBQkCQEBAkBAQJAUGyc0CRvw+AFWH/MIsNBAkBQUJAkBAQJAQEyf4B8SCWLvJ3Y9hAkBAQJKEBcRULEDzkIQHxe6iGBp0ULmGQEBAk0QFxGzRU/HhHBcRtkJVxpyPhEsYSGiRlsF/jX9LQx/tb8Cs+Pv0IfsVBBm4grmImhp6InKcwrmK7yxrp2IBYQulGn4K074FYQjtKHObwgFhCiQKGn/lNNEtoF7ljfPj2/TngZVYOMnhFxT+xn7XXY3z6YPlZGCRBAa18GriQ3S19/TQ2EERxAbGE9uWwfprPBqKhm/iMK+gpbLF+5HxptIXVDKM3EIkMFT9el0tY57OZbbmNKCGg9U+J24CsWF28upwNREN3MKynJV7CaOgmnvU0t3ugUzS0cB5FZkBXPzfOgwtzdQi5D7bJG4iG1pnX09IDajR0mX89zSGgRkPnlKinmQTUaOhfVepp8T8LW7elEp/ZjVBuAi4bqNsymolXUbl6mltA7cANVaynuV3CFhsTMRzoHUofrGlA7ZY14znZLSY4RrtL2GL7yIpe0SaopzlvoMUcgz410xEVCKjduGOchz7NgSxqBNTuuk75nIDSb35dmYC6cmei3Bu+VbGAmnbLHHNu/N/hjuoF1IlPXiPOk+FbClA1oG7HB/hbz1/iS1upHVBX9HugVjydboaAuloZTZBON09AnX9G06TTzRZQ55nRZOl0cwa0cChpym4Wkwd0KjKmuaM5daCATo2I6TjRnDpoQJ/dmtQxc/mMgCDx/QdlKIGAICEgSAgIEgKChIAgISBICAgSAoKEgCAhIEgICBICgoSAICEgSAgIEgKChIAgISBICAgSAoKEgCAhIEgICBICguQvKZ3GuClGR6kAAAAASUVORK5CYII=', '/icon512.png': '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'}
MANIFEST=dict(name='LIZA Voice Remote',short_name='LIZA',start_url='/',scope='/',
              display='standalone',theme_color='#0b101a',background_color='#0b101a',
              icons=[dict(src='/icon%d.png'%n,sizes='%dx%d'%(n,n),type='image/png') for n in (192,512)])
class Secure(Remote):
    def do_GET(self):
        if self.path=='/manifest.webmanifest':
            return self.reply(json.dumps(MANIFEST),200,'application/manifest+json')
        if self.path in ICONS:
            data=base64.b64decode(ICONS[self.path])
            self.send_response(200)
            self.send_header('Content-Type','image/png')
            self.send_header('Content-Length',str(len(data)))
            self.end_headers()
            return self.wfile.write(data)
        if self.path!='/': return self.reply('Missing',404)
        self.reply(PAGE.replace('KEYS',json.dumps(list(controls))),200,'text/html')
    def do_POST(self):
        from http.cookies import SimpleCookie
        origin='https://'+self.headers.get('Host','')
        if self.path!='/command' or not re.fullmatch(r'https://[a-zA-Z0-9.-]+[.]ts[.]net:8443',self.headers.get('Origin','')) or self.headers.get('X-Liza')!='voice':return self.reply('Denied',403)
        try:
            n=int(self.headers['Content-Length'])
            if not 0<n<=8192:raise ValueError()
            self.connection.settimeout(10)
            d=json.loads(self.rfile.read(n));a=d['action'];q=d.get('q','')
            if not isinstance(q,str) or len(q)>2000:raise ValueError()
            with self.server.lock:
                if a=='pair':
                    if not self.server.key or time.monotonic()>self.server.expiry or not secrets.compare_digest(q.strip().encode(),self.server.key.encode()):return self.reply('Open Voice Remote on laptop for a fresh code.',403)
                    with phone_lock: phone_history.clear()
                    token=secrets.token_urlsafe(32)
                    trust.write_text(hashlib.sha256(token.encode()).hexdigest())
                    self.server.key=None
                    self.send_response(200)
                    self.send_header('Set-Cookie','__Host-liza='+token+'; Secure; HttpOnly; SameSite=Strict; Path=/; Max-Age=2592000')
                    self.send_header('Cache-Control','no-store')
                    self.end_headers();self.wfile.write(b'Paired. Tap Speak.');return
                c=SimpleCookie(self.headers.get('Cookie',''))
                if '__Host-liza' not in c or not trust.exists() or time.time()-trust.stat().st_mtime>2592000 or not secrets.compare_digest(hashlib.sha256(c['__Host-liza'].value.encode()).hexdigest(),trust.read_text()):return self.reply('Pair this phone first.',403)
            result=voice_action(q) if a=='voice' else remote_action(a,q)
        except Exception:return self.reply('Request failed. Check laptop and Ollama.',400)
        self.reply(result)
def secure_start(app):
    if getattr(app,'secure',None):return
    srv=ThreadingHTTPServer(('127.0.0.1',48761),Secure)
    srv.lock=threading.Lock();srv.key=None;srv.expiry=0
    app.secure=srv
    threading.Thread(target=srv.serve_forever,daemon=True).start()
def secure_info(app):
    try:secure_start(app)
    except OSError as ex:return messagebox.showerror('Voice Remote',str(ex))
    srv=app.secure
    srv.key=secrets.token_hex(6);srv.expiry=time.monotonic()+300
    win=tk.Toplevel(app.r);win.title('Voice Remote')
    tk.Label(win,justify='left',padx=20,pady=18,text='Use your private Tailscale HTTPS address on port 8443.\nAlready paired? Open your saved shortcut.\nNew phone code (5 minutes): '+srv.key+'\nPairing replaces the previous phone for up to 30 days.\nKeep LIZA open. Only share the code with your own phone.').pack()
    def forget():
        with srv.lock:
            with phone_lock: phone_history.clear()
            trust.unlink(missing_ok=True);srv.key=None
        srv.shutdown();srv.server_close();app.secure=None;win.destroy()
    tk.Button(win,text='Forget phone and stop',command=forget).pack()

class App:
    def __init__(self,r):
        self.r=r
        self.p=None
        self.busy=False
        self.until=0
        bg='#090d1c'
        panel='#10162b'
        fg='#f2f4ff'
        muted='#a6b2d3'
        r.title('LIZA   /   7.0 Preview')
        r.geometry('1120x720')
        r.minsize(820,570)
        r.configure(bg=bg)
        r.bind('<F11>',lambda e:r.attributes('-fullscreen',not r.attributes('-fullscreen')))
        r.bind('<Escape>',self.pause)
        r.option_add('*Font','{Segoe UI} 10')
        def label(parent,text,size=10,color=muted):
            tk.Label(parent,text=text,fg=color,bg=parent['bg'],font=('Segoe UI',size,'bold'),anchor='w').pack(fill='x',pady=5)
        def button(parent,text,fn,side='top',color='#1b2440'):
            b=tk.Button(parent,text=text,command=fn,fg=fg,bg=color,activebackground='#404677',activeforeground='white',bd=0,highlightthickness=0,cursor='hand2',pady=7,padx=10,anchor='w',relief='flat')
            b.pack(side=side,fill='x',pady=3,padx=2)
            b.bind('<Enter>',lambda e:b.config(bg='#303b65'))
            b.bind('<Leave>',lambda e:b.config(bg=color))
            return b
        side=tk.Frame(r,bg=panel,padx=16,pady=12)
        side.pack(side='left',fill='y')
        label(side,'L I Z A    /    07',16,'#c9bdff')
        label(side,'WORKSPACES',9)
        for title,cmd in [('Work','work mode'),('Study   ·   25 min','study mode'),('Personal','personal mode'),('My tasks','show tasks'),('Reminders','show reminders')]:
            button(side,title,lambda c=cmd:self.send(c))
        label(side,'CONNECTIONS',9)
        self.mode=button(side,'Local  ·  Enable OpenAI',lambda:switch_chat(self))
        button(side,'Voice Remote',lambda:secure_info(self))
        button(side,'Voice preview',self.preview)
        self.audio=tk.BooleanVar(value=True)
        self.auto=tk.BooleanVar(value=False)
        self.lang=tk.StringVar(value='Auto')
        menu=tk.OptionMenu(side,self.lang,'Auto','English','Hindi','Hinglish')
        menu.config(bg=panel,fg=fg,bd=0,highlightthickness=0,activebackground='#303b65',activeforeground=fg)
        menu.pack(fill='x')
        for title,var in [('Speak replies',self.audio),('Auto-send after 1.2 s',self.auto)]:
            tk.Checkbutton(side,text=title,variable=var,command=self.edit,bg=panel,fg=fg,selectcolor=bg,activebackground=panel,activeforeground=fg,anchor='w').pack(fill='x')
        if trust.exists():
            try: secure_start(self)
            except OSError as ex: messagebox.showwarning('Voice Remote',str(ex))
        main=tk.Frame(r,bg=bg,padx=24,pady=14)
        main.pack(fill='both',expand=True)
        top=tk.Frame(main,bg=bg)
        top.pack(fill='x')
        self.mic=button(top,'Enable Hey Liza',self.toggle,'right','#473391')
        button(top,'Commands',lambda:self.send('help'),'right')
        self.status=tk.StringVar(value='Ready  /  Microphone off')
        tk.Label(top,textvariable=self.status,fg=muted,bg=bg,wraplength=260,anchor='w').pack(side='left')
        self.orb=tk.Canvas(main,height=188,bg=bg,highlightthickness=0)
        self.orb.bind('<Configure>',lambda e:setattr(self,'center',None))
        self.orb.pack(fill='x',pady=6)
        self.history=[0]*25
        self.live=tk.StringVar()
        tk.Label(main,textvariable=self.live,bg=bg,fg='#7de9ed',height=1).pack()
        self.deadline=None
        self.draft=tk.StringVar()
        self.hint=tk.StringVar()
        tk.Label(main,textvariable=self.hint,bg=bg,fg=muted).pack(side='bottom')
        bottom=tk.Frame(main,bg='#18203a',padx=12,pady=7,highlightbackground='#474973',highlightthickness=1)
        bottom.pack(side='bottom',fill='x',pady=6)
        button(bottom,'Send  →',self.send,'right','#674ac8')
        self.entry=tk.Entry(bottom,bg='#18203a',fg=fg,insertbackground=fg,relief='flat',textvariable=self.draft,font=('Segoe UI',13))
        self.entry.pack(fill='x',expand=True,ipady=6)
        self.entry.bind('<Return>',lambda e:self.send())
        self.entry.focus_set()
        self.draft.trace_add('write',self.edit)
        label(main,'CONVERSATION',9)
        self.log=ScrolledText(main,bg=bg,fg=fg,font=('Segoe UI',12),wrap='word',bd=0,highlightthickness=0,padx=6,pady=6,spacing3=4,height=4)
        self.log.pack(fill='both',expand=True)
        self.log.tag_config('user',foreground='#84dfe9',font=('Segoe UI',9,'bold'))
        self.log.tag_config('name',font=('Segoe UI',9,'bold'))
        self.partial=False
        self.bars=[]
        self.accent='purple'
        if pref.exists(): self.accent=pref.read_text().strip()
        self.tint(self.accent)
        r.after_idle(self.animate)
        self.write('LIZA','Hi Bhuvan. What are we working on today?\nTry “open VS Code”, “resume YouTube” or “calculate 15 percent of 800”.')
        r.protocol('WM_DELETE_WINDOW',self.close)
        daily7.init(connect)
        threading.Thread(target=daily7.bridge,daemon=True).start()
        self.check_alarms()
        self.poll()
        self.refresh_news()

    def check_alarms(self):
        try:
            for label in daily7.due(connect):
                self.r.bell()
                pop=tk.Toplevel(self.r)
                pop.title('LIZA  /  Reminder')
                pop.attributes('-topmost',True)
                tk.Label(pop,text=label,wraplength=380,padx=24,pady=18).pack()
                tk.Button(pop,text='Dismiss',command=pop.destroy).pack(pady=10)
        finally: self.r.after(5000,self.check_alarms)

    def refresh_news(self):
        threading.Thread(target=refresh,daemon=True).start()
        self.r.after(1800000,self.refresh_news)

    def tint(self,name):
        self.accent=name
        color=themes.get(name,themes['amber'])
        self.log.tag_config('name',foreground=color)
        self.entry.configure(insertbackground=color)
        self.mic.configure(fg=color)
        for bar in self.bars: self.orb.itemconfigure(bar,fill=color)

    def preview(self):
        if self.busy: return
        self.busy=True
        self.status.set('Previewing voice…')
        sample='नमस्ते भुवन! मैं लीज़ा हूँ। आज क्या करें?' if self.lang.get()=='Hindi' else 'Hey Bhuvan! It’s Liza. I’m happy to hear from you! What shall we build today?'
        def play():
            try: speak(sample)
            finally: events.put(('done',))
        threading.Thread(target=play,daemon=True).start()

    def animate(self):
        import math
        c=self.orb
        x=c.winfo_width()/2
        if getattr(self,'center',None)!=x:
            self.center=x
            c.delete('all')
            for i in range(42):
                color='#%02x%02x%02x'%(9+i//2,13+i//3,28+i)
                c.create_oval(x-(230-i*3),i*1.3,x+(230-i*3),188-i*1.3,fill=color,outline='')
            c.create_oval(x-82,12,x+82,176,outline='#474577',width=1)
            c.create_oval(x-72,22,x+72,166,outline='#7562b7',width=1)
            self.waves=[c.create_line(0,0,1,1,smooth=True,width=2,fill=t) for t in ['#7c68e4','#72def2','#d0a3ff']]
            self.bars=[c.create_line(0,0,1,1,width=3,capstyle='round',fill=themes.get(self.accent,'#cf9aff')) for _ in range(49)]
        now=time.monotonic()
        stamp,v=level
        if not self.p or now-stamp>.2: v=0
        self.history.insert(0,max(v,self.history[0]*.8))
        self.history.pop()
        for j,line in enumerate(self.waves):
            coords=[]
            for i in range(101):
                a=i*math.pi/50
                rad=61+(3+v*6)*math.sin(a*4+now*1.3+j*2)+2*math.cos(a*3-now)
                coords.extend((x+rad*math.cos(a),94+rad*math.sin(a)))
            c.coords(line,*coords)
        for i,item in enumerate(self.bars,-24):
            d=abs(i)
            y=1+(1-d/25)*(4+3*math.sin(now*3+i*.45)+27*self.history[d])
            px=x+i*min(10,x/28)
            c.coords(item,px,94-y,px,94+y)
        self.r.after(42 if self.p else 85,self.animate)

    def write(self,name,t,partial=False):
        log=self.log
        log.config(state='normal')
        if self.partial: log.delete('draft','end-1c')
        if t=='Chat cleared.': log.delete('1.0','end')
        if partial and not self.partial:
            log.mark_set('draft','end-1c')
            log.mark_gravity('draft','left')
        self.partial=partial
        log.insert('end',name+'\n','user' if name=='YOU' else 'name')
        log.insert('end',str(t)+'\n\n')
        log.config(state='disabled')
        log.see('end')

    def toggle(self):
        self.live.set("")
        self.until=0
        if self.p:
            self.p.terminate()
            self.p=None
            self.mic.config(text='Enable Hey Liza')
            self.status.set('Microphone off')
            return
        try:
            self.p=subprocess.Popen(ps(LISTEN),stdout=subprocess.PIPE,creationflags=0x08000000)
        except OSError as e:
            self.status.set(str(e))
            return
        self.status.set('Starting Windows speech recognition…')
        self.mic.config(text='Turn mic off')
        threading.Thread(target=listen,args=(self.p,),daemon=True).start()

    def close(self):
        if getattr(self,"secure",None): self.secure.shutdown();self.secure.server_close()
        if getattr(self,"server",None): phone_toggle(self)
        if self.p: self.p.terminate()
        self.r.destroy()

    def pause(self,event=None):
        if self.r.attributes("-fullscreen"):
            self.r.attributes("-fullscreen",False)
            return
        self.auto.set(False)
        self.edit()

    def edit(self,*args):
        self.deadline=None
        self.hint.set('')
        if self.auto.get() and self.draft.get().strip():
            if manual_only(self.draft.get()):
                self.hint.set('Press Enter to confirm this command.')
            else:
                self.deadline=time.monotonic()+1.2

    def tick(self):
        if self.deadline is None: return
        if self.busy:
            self.deadline=time.monotonic()+1.2
            self.hint.set('Waiting for current reply…')
            return
        left=self.deadline-time.monotonic()
        if left>0:
            self.hint.set('Sending to LIZA in '+format(left,'.1f')+' s • Esc cancels')
        else:
            self.deadline=None
            self.send()

    def send(self,cmd=None):
        s=(cmd or self.entry.get()).strip()
        if self.busy or not s: return
        if cmd is None: self.entry.delete(0,'end')
        self.busy=True
        self.until=0
        self.write('YOU',s)
        self.status.set('Working…')
        threading.Thread(target=worker,args=(s,self.lang.get(),cmd is not None,self.audio.get()),daemon=True).start()

    def poll(self):
        self.tick()
        if self.until and time.monotonic()>self.until:
            self.until=0
            self.status.set('Waiting for Hey Liza')
        while not events.empty():
            e=events.get()
            if e[0]=='show_liza':
                self.r.deiconify()
                self.r.lift()
            elif e[0]=='theme': self.tint(e[1])
            elif e[0]=='stream': self.write('LIZA',e[1],True)
            elif e[0]=='answer': self.write('LIZA',e[1])
            elif e[0]=='status': self.write('SYSTEM',e[1])
            elif e[0]=='done':
                self.busy=False
                self.status.set('Waiting for Hey Liza' if self.p else 'Ready / Microphone off')
            elif e[1] is self.p:
                if e[0]=='partial': self.live.set(e[2][-48:])
                elif e[0]=='mic': self.status.set(e[2])
                elif e[0]=='armed':
                    self.until=e[2]
                    self.status.set('Listening for your command / 15 seconds')
                elif e[0]=='voice': self.send(e[2])
                elif e[0]=='ended':
                    self.live.set('')
                    self.p=None
                    self.mic.config(text='Enable Hey Liza')
                    self.status.set('Mic stopped. Check microphone permissions and Windows desktop speech recognizer. Win + H is available separately.')
        self.r.after(20,self.poll)

if __name__=='__main__':
    if os.name=='nt':
        import ctypes
        try: ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception: pass
    root=tk.Tk()
    App(root)
    root.mainloop()




