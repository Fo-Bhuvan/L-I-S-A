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
Auto-send submits to LIZA after 4 seconds without edits. Esc pauses it. Type and press Enter for deletion.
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

def run(s,language='Auto',spoken=False):
    s=re.sub(r'^(?:hey\s+)?(?:liza|lisa|लीजा)[, ]+','',s.strip(),flags=re.I).strip().rstrip('?!।.')
    k=s.casefold()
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
        rule='Match the user language' if language=='Auto' else 'Reply in '+language
        system='You are LIZA, Bhuvan’s helpful desktop companion. '+rule+'. Be conversational and concise. Chat cannot execute actions or read live web pages. Never claim you performed an action. Saved preferences: '+json.dumps(recent(db,'fact',20),ensure_ascii=False)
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
        return "Chat only (no laptop action taken) — "+answer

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
 r.AudioLevelUpdated += (sender,e)=>Console.WriteLine("LEVEL "+e.AudioLevel);
 }
}
'@
[Meter]::Attach($r)
$r.SetInputToDefaultAudioDevice()
[Console]::WriteLine('READY')
while($true){
 $a=$r.Recognize([TimeSpan]::FromSeconds(4))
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
            if speaker_busy.is_set() or time.monotonic()<mute_until: continue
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
    if audio and len(answer)<2000 and not answer.startswith('Windows output:'): speak(answer.replace('Chat only (no laptop action taken) — ', 'Chat only. '))
    events.put(('done',))

class App:
    def __init__(self,r):
        self.r=r
        self.p=None
        self.busy=False
        self.until=0
        bg='#090f20'
        cyan='#69f4de'
        r.title('LIZA  /  3.5 preview')
        r.geometry('780x700')
        r.minsize(540,520)
        r.configure(bg=bg,padx=20,pady=14)
        self.orb=tk.Canvas(r,height=158,bg=bg,highlightthickness=0)
        self.orb.pack(fill='x')
        self.history=[0]*25
        r.option_add('*Font','{Segoe UI} 10')
        for key,value in [('background','#26334e'),('foreground','#f2f6ff'),('relief','flat'),('padX',12),('padY',6)]:
            r.option_add('*Button.'+key,value)
        self.animate()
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
        tk.OptionMenu(bar,self.lang,'Auto','English','Hindi','Hinglish').pack(side='left')
        bottom=tk.Frame(r,bg=bg)
        bottom.pack(side='bottom',fill='x',pady=8)
        tk.Button(bottom,text='Send',fg=bg,bg=cyan,width=10,command=self.send).pack(side='right')
        self.auto=tk.BooleanVar(value=True)
        self.deadline=None
        self.draft=tk.StringVar()
        self.hint=tk.StringVar()
        tk.Checkbutton(r,text='Auto-send to LIZA after 4 seconds • Esc to pause',variable=self.auto,command=self.edit,bg=bg,fg=cyan,selectcolor=bg).pack(side='bottom')
        tk.Label(r,textvariable=self.hint,bg=bg,fg=cyan).pack(side='bottom')
        self.draft.trace_add('write',self.edit)
        r.bind('<Escape>',self.pause)
        self.entry=tk.Entry(bottom,textvariable=self.draft,font=('Segoe UI',14))
        self.entry.pack(fill='x',ipady=4)
        self.entry.bind('<Return>',lambda e:self.send())
        self.entry.focus_set()
        self.log=ScrolledText(r,bg='#121d34',fg='#eef6ff',font=('Segoe UI',12),wrap='word',relief='flat',padx=18,pady=14)
        self.log.pack(fill='both',expand=True)
        self.log.tag_config('name',foreground=cyan)
        self.write('LIZA','Welcome back, Bhuvan. For Hindi dictation, click below and press Win + H. Pause for 4 seconds to send.\n\n'+HELP)
        r.protocol('WM_DELETE_WINDOW',self.close)
        self.poll()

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
        c.delete('all')
        x=c.winfo_width()/2
        w=2*x
        c.create_rectangle(1,1,w-1,156,fill='#11192e',outline='#445270')
        c.create_line(12,2,w-12,2,fill='#647697')
        c.create_text(x,27,text='L I Z A     /     3.5',fill='#edf5ff',font=('Segoe UI',13,'bold'))
        stamp,v=level
        if not self.p or time.monotonic()-stamp>.16: v=0
        h=self.history
        h.insert(0,max(v,h[0]*.74))
        h.pop()
        for i in range(-24,25):
            d=abs(i)
            y=2+42*h[d]*(1-d/31)
            px=x+i*min(10,w/56)
            color='#%02x%02xff'%(95+3*d,237-4*d)
            for width,tint in [(9,'#243452'),(4,color)]:
                c.create_line(px,89-y,px,89+y,width=width,fill=tint,capstyle='round')
        c.create_text(x,142,text='VOICE INPUT',fill='#a6bad7',font=('Segoe UI',8))
        self.r.after(40,self.animate)

    def write(self,name,t):
        self.log.config(state='normal')
        if t=='Chat cleared.': self.log.delete('1.0','end')
        self.log.insert('end',name+'\n','name')
        self.log.insert('end',t+'\n\n')
        self.log.config(state='disabled')
        self.log.see('end')

    def toggle(self):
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
                self.deadline=time.monotonic()+4

    def tick(self):
        if self.deadline is None: return
        if self.busy:
            self.deadline=time.monotonic()+4
            self.hint.set('Waiting for current reply…')
            return
        left=self.deadline-time.monotonic()
        if left>0:
            self.hint.set('Sending to LIZA in '+str(int(left)+1)+' s • Esc cancels')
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
            if e[0]=='answer': self.write('LIZA',e[1])
            elif e[0]=='status': self.write('SYSTEM',e[1])
            elif e[0]=='done':
                self.busy=False
                self.status.set('Waiting for Hey Liza' if self.p else 'Ready / Microphone off')
            elif e[1] is self.p:
                if e[0]=='mic': self.status.set(e[2])
                elif e[0]=='armed':
                    self.until=e[2]
                    self.status.set('Listening for your command / 15 seconds')
                elif e[0]=='voice': self.send(e[2])
                elif e[0]=='ended':
                    self.p=None
                    self.mic.config(text='Enable Hey Liza')
                    self.status.set('Mic stopped. Check microphone permissions and Windows desktop speech recognizer. Win + H is available separately.')
        self.r.after(25,self.poll)

if __name__=='__main__':
    root=tk.Tk()
    App(root)
    root.mainloop()


