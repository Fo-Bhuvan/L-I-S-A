"""LIZA 3 | Windows desktop companion."""
import base64, datetime, json, os, queue, re, sqlite3, subprocess, threading, time, webbrowser
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.parse import quote_plus
import tkinter as tk
from tkinter.scrolledtext import ScrolledText

home = Path.home()
events = queue.Queue()
mute_until = 0
level=(0,0)
speaker_busy = threading.Event()
HELP = """Shutdown my laptop / Restart my laptop / Sleep. Repeat Hey Liza confirm shutdown, confirm restart or confirm sleep within 30 seconds. Hey Liza cancel clears a pending request.
Say “Hey Liza”, pause for Listening, then speak within 15 seconds. Or say “Hey Liza open calculator”.

Open calculator / notepad / explorer / settings / GitHub / YouTube / Google
Search React tutorials · time · date · note Buy milk · show notes
Remember I prefer Hinglish · memories · forget memories · clear chat
Try “YouTube kholo”, “समय बताओ” or “सर्च पायथन”.
Try study mode, coding mode, open downloads, open documents, open paint, open task manager, volume up/down, mute, play pause, next track or previous track.
Auto-send submits to LIZA after 1.2 seconds without edits. Esc pauses it. Type and press Enter for deletion.
Try max volume, set volume to 30%, check volume, close Notepad, Spotify next song, pause Spotify or resume Spotify. Max volume can be loud.
Other questions use local Ollama. Search opens results in your browser."""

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
    result=desktop(k)
    if result is not None: return result
    if k=='help': return HELP
    if k in ('time','what time is it','समय बताओ','time batao','कितने बजे हैं'): return datetime.datetime.now().strftime('%I:%M %p')
    if k in ('date','what is the date','तारीख बताओ','date batao'): return datetime.date.today().strftime('%A, %d %B %Y')
    if k.startswith('note '):
        with notes.open('a',encoding='utf8') as f: print(s[5:],file=f)
        return 'Note saved.'
    if k=='show notes': return notes.read_text(encoding='utf8')[-4000:] if notes.exists() else 'No notes yet.'
    m=re.fullmatch(r'(?:open |खोलो )(.+)|(.+?) (?:kholo|खोलो)',k)
    if m:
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
        system='You are LIZA, Bhuvan’s helpful desktop companion. '+rule+'. Answer the question directly. Use recent turns for follow-ups. Use natural Roman Hinglish when appropriate. Give a practical example for study questions. Admit uncertainty. For current events suggest the news about command. Never invent live facts or promise laptop actions. Chat cannot execute actions or read live web pages. Never claim you performed an action. Saved preferences: '+json.dumps(recent(db,'fact',20),ensure_ascii=False)
        messages=[dict(role='system',content=system)]
        for pair in recent(db,'chat',5):
            for role,body in zip(('user','assistant'),json.loads(pair)):
                messages.append(dict(role=role,content=body))
        messages.append(dict(role='user',content=s))
        data=dict(model=os.getenv('LIZA_MODEL','qwen2.5:1.5b'),messages=messages,stream=False)
        try:
            with urlopen(Request('http://127.0.0.1:11434/api/chat',json.dumps(data).encode(),{'Content-Type':'application/json'}),timeout=150) as f:
                answer=json.load(f)['message']['content']
        except Exception as e: return 'Check Ollama and the installed model. '+str(e)
        db.execute('INSERT INTO log VALUES (?,?)',('chat',json.dumps([s,answer])))
        db.execute("DELETE FROM log WHERE kind='chat' AND rowid NOT IN (SELECT rowid FROM log WHERE kind='chat' ORDER BY rowid DESC LIMIT 5)")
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
        mute_until=time.monotonic()+1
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
    try: answer=run(s,lang,spoken)
    except Exception as e: answer=str(e)
    events.put(('answer',answer))
    if audio and len(answer)<2000 and not answer.startswith('Windows output:'): speak(answer.split('\nSources\n')[0].replace('Chat only (no laptop action taken) — ', 'Chat only. '))
    events.put(('done',))

class App:
    def __init__(self,r):
        self.r=r
        self.p=None
        self.busy=False
        self.until=0
        bg='#111010'
        cyan='#ffbf80'
        r.title('LIZA  /  3.7 Assistant')
        r.geometry('780x780')
        r.minsize(540,680)
        r.configure(bg=bg,padx=20,pady=14)
        self.orb=tk.Canvas(r,height=224,bg=bg,highlightthickness=0)
        self.orb.pack(fill='x')
        self.glass=tk.PhotoImage(data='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')
        self.history=[0]*25
        r.option_add('*Font','{Segoe UI} 10')
        for key,value in [('background','#39312d'),('foreground','#fff4e9'),('relief','flat'),('padX',12),('padY',6)]:
            r.option_add('*Button.'+key,value)
        self.animate()
        self.live=tk.StringVar()
        tk.Label(r,textvariable=self.live,bg=bg,fg='#fff1df',font=('Segoe UI',14),height=1).pack(fill='x')
        self.status=tk.StringVar(value='Ready  /  Microphone off')
        tk.Label(r,textvariable=self.status,bg=bg,fg=cyan,wraplength=480).pack()
        bar=tk.Frame(r,bg=bg)
        bar.pack(pady=10)
        self.mic=tk.Button(bar,text='Enable Hey Liza',command=self.toggle)
        self.mic.pack(side='left')
        tk.Button(r,text='Preview female voice',command=self.preview).pack(pady=3)
        self.audio=tk.BooleanVar(value=True)
        tk.Checkbutton(bar,text='Speak replies',variable=self.audio,bg=bg,fg='white',selectcolor=bg).pack(side='left')
        self.lang=tk.StringVar(value='Auto')
        menu=tk.OptionMenu(bar,self.lang,'Auto','English','Hindi','Hinglish')
        menu.configure(bg='#39312d',fg='white',highlightthickness=0,relief='flat')
        menu.pack(side='left')
        bottom=tk.Frame(r,bg=bg)
        bottom.pack(side='bottom',fill='x',pady=8)
        tk.Button(bottom,text='Send',fg=bg,bg=cyan,width=10,command=self.send).pack(side='right')
        self.auto=tk.BooleanVar(value=True)
        self.deadline=None
        self.draft=tk.StringVar()
        self.hint=tk.StringVar()
        tk.Checkbutton(r,text='Auto-send to LIZA after 1.2 seconds • Esc to pause',variable=self.auto,command=self.edit,bg=bg,fg=cyan,selectcolor=bg).pack(side='bottom')
        tk.Label(r,textvariable=self.hint,bg=bg,fg=cyan).pack(side='bottom')
        self.draft.trace_add('write',self.edit)
        r.bind('<Escape>',self.pause)
        self.entry=tk.Entry(bottom,bg='#302b27',fg='white',insertbackground=cyan,relief='flat',textvariable=self.draft,font=('Segoe UI',14))
        self.entry.pack(fill='x',ipady=4)
        self.entry.bind('<Return>',lambda e:self.send())
        self.entry.focus_set()
        self.log=ScrolledText(r,bg='#211e1c',fg='#f7eee6',font=('Segoe UI',12),wrap='word',relief='flat',padx=18,pady=14)
        self.log.pack(fill='both',expand=True)

        self.log.tag_config('name',foreground=cyan)
        self.write('LIZA','Enable Hey Liza for live captions. Say Hey Liza followed by your command. Only final speech is submitted. For Hindi dictation, click below and press Win + H. Pause for 1.2 seconds to send.\n\n'+HELP)
        r.protocol('WM_DELETE_WINDOW',self.close)
        try: self.accent=pref.read_text().strip()
        except OSError: self.accent='amber'
        self.tint(self.accent)
        self.refresh_news()
        self.poll()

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
        c=self.orb
        x=c.winfo_width()/2
        if getattr(self,'center',None)!=x:
            self.center=x
            c.delete('all')
            c.create_image(x,112,image=self.glass)
            c.create_text(x,51,text='L I Z A',fill='#fff5e9',font=('Segoe UI',17,'bold'))
            c.create_text(x,180,text='V O I C E    /    3.7',fill='#f4d9bf',font=('Segoe UI',9))
            self.bars=[]
            for i in range(-24,25):
                color='#ff%02x%02x'%(225-4*abs(i),166-4*abs(i))
                self.bars.append(c.create_line(0,0,1,1,width=5,fill=color,capstyle='round'))
            if hasattr(self,'accent'): self.tint(self.accent)
        stamp,v=level
        if not self.p or time.monotonic()-stamp>.18: v=0
        h=self.history
        h.insert(0,max(v,h[0]*.78))
        h.pop()
        for i,item in enumerate(self.bars,-24):
            d=abs(i)
            y=1+48*h[d]*(1-d/31)
            px=x+i*min(11,x/28)
            c.coords(item,px,115-y,px,115+y)
        self.r.after(40,self.animate)

    def write(self,name,t):
        self.log.config(state='normal')
        if t=='Chat cleared.': self.log.delete('1.0','end')
        self.log.insert('end',name+'\n','name')
        self.log.insert('end',t+'\n\n')
        self.log.config(state='disabled')
        self.log.see('end')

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
        if self.p: self.p.terminate()
        self.r.destroy()

    def pause(self,event=None):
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
            if e[0]=='theme': self.tint(e[1])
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
        self.r.after(25,self.poll)

if __name__=='__main__':
    root=tk.Tk()
    App(root)
    root.mainloop()


