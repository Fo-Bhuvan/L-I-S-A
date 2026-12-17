"""LIZA 7 local command handlers. Never execute model output."""
import ast, operator, math, re, subprocess, os, time, threading, json, secrets
from pathlib import Path
from urllib.parse import quote_plus

def calculate(t):
    expr = re.sub(r'^(calculate|what is|solve|kitna hai|कैलकुलेट) ', '', t)
    for words, symbol in [('plus|प्लस','+'),('minus|माइनस','-'),('into|times|multiplied by|गुणा|x','*'),('divided by|divide by|भाग','/')]:
        expr = re.sub(r'\b(?:'+words+r')\b',symbol,expr)
    expr=expr.replace('×','*').replace('÷','/').strip()
    match=re.fullmatch(r'([\d.]+) *(?:percent|%|प्रतिशत) (?:of )?([\d.]+)',expr)
    if match: expr=match[1]+' / 100 * '+match[2]
    if not re.fullmatch(r'[\d ().+*/-]+',expr) or not any(c.isdigit() for c in expr):
        if t.startswith(('calculate ','solve ')): return 'Use numbers, +, -, *, / or percent of.'
        return
    ops={ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,ast.Div:operator.truediv}
    def value(n):
        if isinstance(n,ast.Constant) and type(n.value) in (int,float): return n.value
        if isinstance(n,ast.UnaryOp) and isinstance(n.op,(ast.USub,ast.UAdd)):
            return value(n.operand)*(-1 if isinstance(n.op,ast.USub) else 1)
        if isinstance(n,ast.BinOp) and type(n.op) in ops:
            return ops[type(n.op)](value(n.left),value(n.right))
        raise ValueError
    try:
        if len(expr)>120: raise ValueError
        result=value(ast.parse(expr,mode='eval').body)
        if not math.isfinite(result): raise ValueError
        return str(result) if type(result)==int else format(result,'.12g')
    except ZeroDivisionError: return 'Cannot divide by zero.'
    except (ValueError,SyntaxError,OverflowError): return 'Check the calculation.'

def launch(name,ps):
    aliases={'vs code':'Visual Studio Code','vscode':'Visual Studio Code','visual studio code':'Visual Studio Code','edge':'Microsoft Edge','word':'Word','brave browser':'Brave'}
    name=aliases.get(name,name)
    if not re.fullmatch(r'[\w .+()&-]{1,80}',name): return 'Use the app name from Start.'
    script=r"""
$ErrorActionPreference='Stop'
[Console]::OutputEncoding=[Text.Encoding]::UTF8
$apps=@(Get-StartApps | Where-Object { $_.Name -eq $env:LIZA_APP })
if ($apps.Count -ne 1) { 'Use a unique app name from the Windows Start menu.'; exit }
$id=$apps[0].AppID
Start-Process -FilePath "$env:SystemRoot\explorer.exe" -ArgumentList ('"shell:AppsFolder\'+$id+'"')
'Launch requested for '+$apps[0].Name
"""
    p=subprocess.run(ps(script),env=dict(os.environ,LIZA_APP=name),capture_output=True,timeout=12,creationflags=0x08000000)
    return p.stdout.decode('utf8','replace').strip() if not p.returncode else 'Windows could not launch that app.'

def schedule(db,minutes,label):
    if not 1<=minutes<=10080: return 'Choose 1 to 10080 minutes.'
    with db() as c:
        c.execute('INSERT INTO alarms VALUES (?,?)',(time.time()+60*minutes,label))
    return f'Reminder set for {minutes} min. Keep LIZA running.'

def init(db):
    with db() as c: c.execute('CREATE TABLE IF NOT EXISTS alarms(due REAL, label TEXT)')

def due(db):
    with db() as c:
        c.execute('BEGIN IMMEDIATE')
        rows=c.execute('DELETE FROM alarms WHERE due<=? RETURNING label',(time.time(),)).fetchall()
    return [x[0] for x in rows]

import queue
outbox=queue.Queue()
online=threading.Event()
owner=threading.Lock()
def bridge():
    try:
        from websockets.sync.server import serve
    except ImportError: return
    def handle(ws):
        if not owner.acquire(False): return
        try:
            online.set()
            while True:
                try: expiry,data,response=outbox.get(timeout=12)
                except queue.Empty:
                    ws.send('ping')
                    if ws.recv(timeout=4)!='pong': break
                    continue
                if time.monotonic()>expiry: continue
                try:
                    ws.send(data)
                    ans=ws.recv(timeout=11)
                    response.put(str(ans)[:180])
                except Exception:
                    response.put('YouTube disconnected. Click the extension to reconnect.')
                    break
        except Exception: pass
        finally:
            online.clear()
            owner.release()
    try:
        with serve(handle,'127.0.0.1',48767,origins=['chrome-extension://afpagfocidgcegejokkjjkiopedgjopi'],max_size=1024,close_timeout=1) as server:
            server.serve_forever()
    except OSError: return

def media(action,query=''):
    if not online.is_set(): return 'Connect YouTube7. Install the requirements, then click the extension in Chrome.'
    reply=queue.Queue()
    outbox.put((time.monotonic()+2,json.dumps(dict(action=action,query=query)),reply))
    try: return reply.get(timeout=12)
    except queue.Empty: return 'Playback unconfirmed. Check YouTube.'

def command(s,g,phone=False):
    k=' '.join(s.casefold().strip(' ,?!।').split())
    k=re.sub(r'^(?:hey |hi )?(?:liza|lisa|लीजा)[, ]+','',k)
    k=re.sub(r'^(?:please |zara |can you |could you )','',k)
    k=k.replace('you tube','youtube').replace('यूट्यूब','youtube')
    result=calculate(k)
    if result is not None: return result
    for action,words in [('play','play|resume|chala do|chalao|चलाओ|चला दो'),('pause','pause|stop|roko|रोको'),('next','next|next song|next video'),('previous','previous|previous song|previous video')]:
        if re.fullmatch(f'(?:{words}) (?:on )?youtube|youtube (?:{words})',k):
            return media(action)
    if phone: return
    if re.fullmatch(r'play .+',k) and k not in ('play music','play pause','play spotify','play song','play youtube') and not k.endswith((' on youtube',' on spotify')):
        return media('search',k[5:])
    if k in ('play song','play music','gaana chalao','गाना चलाओ'): return media('play')
    m=re.fullmatch(r'(?:search youtube for |youtube search |search on youtube )(.+)|youtube (?:pe|par|पर) (.+?) (?:search karo|सर्च करो)',k)
    if m: return g['browse']('https://www.youtube.com/results?search_query='+quote_plus(m[1] or m[2]))
    m=re.fullmatch(r'play (.+?) on youtube|youtube (?:pe|par|पर) (.+?) (?:chalao|chala do|चलाओ|चला दो)|youtube play (.+)',k)
    if m: return media('search',next(x for x in m.groups() if x))
    if k in ('start work','work mode','work mode on'):
        return launch('vs code',g['ps'])+' '+g['browse']('https://github.com/')
    if k in ('study mode','start study'):
        return g['desktop']('study mode')+' '+schedule(g['connect'],25,'Focus session complete. Take a break.')
    if k=='personal mode': return g['desktop']('open spotify')+' '+command('show tasks',g)
    m=re.fullmatch(r'(?:remind me in |timer |focus |set timer for )(\d{1,5}) *(min|mins|minutes?|hours?|मिनट)(?: (?:to )?(.+))?',k)
    if m: return schedule(g['connect'],int(m[1])*(60 if m[2].startswith('hour') else 1),m[3] or 'Timer finished.')
    if k in ('show reminders','show timers') or re.fullmatch(r'cancel reminder \d{1,9}',k):
        with g['connect']() as db:
            if k.startswith('cancel'):
                return 'Cancelled.' if db.execute('DELETE FROM alarms WHERE rowid=?',(int(k.split()[-1]),)).rowcount else 'No such reminder.'
            return '\n'.join(f'#{i} {time.strftime("%d %b %H:%M",time.localtime(d))} {a}' for i,d,a in db.execute('SELECT rowid,* FROM alarms ORDER BY due')) or 'No reminders.'
    if k.startswith(('add task ','todo ')) or k in ('show tasks','my tasks') or re.fullmatch(r'(?:done|complete task) \d{1,9}',k):
        with g['connect']() as db:
            if k.startswith(('add task ','todo ')):
                n=db.execute("INSERT INTO log VALUES ('task',?)",(re.sub('^(add task |todo )','',k),)).lastrowid
                return f'Task #{n} saved.'
            if k.startswith(('done ','complete task ')):
                return 'Task completed.' if db.execute("UPDATE log SET kind='done' WHERE kind='task' AND rowid=?",(int(k.split()[-1]),)).rowcount else 'No such task.'
            return '\n'.join(f'#{i} {body}' for i,body in db.execute("SELECT rowid,body FROM log WHERE kind='task' ORDER BY rowid")) or 'No pending tasks.'
    if k.startswith('find note '):
        path=g['home']/'LIZA-notes.txt'
        lines=path.read_text(encoding='utf8').splitlines() if path.exists() else []
        return '\n'.join([x for x in lines if k[10:] in x.casefold()][-10:]) or 'No matching notes.'
    m=re.fullmatch(r'(?:open|launch|start|ओपन) (.+)|(.+?) (?:kholo|khol do|खोलो|खोल दो)',k)
    if m:
        name=m[1] or m[2]
        if re.search(r"\b(kaise|mat|why|how|not)\b|कैसे|मत ",name): return
        sites={'gmail':'mail.google.com','calendar':'calendar.google.com','whatsapp web':'web.whatsapp.com','chatgpt':'chatgpt.com','youtube music':'music.youtube.com','drive':'drive.google.com','canva':'www.canva.com','vercel':'vercel.com'}
        if name in sites: return g['browse']('https://'+sites[name]+'/')
        if re.fullmatch(r'(?:[a-z0-9-]+\.)+[a-z]{2,24}',name): return g['browse']('https://'+name+'/')
        if g['shortcut'](k) or name in ('downloads','documents','pictures','desktop','task manager','snipping tool','liza'): return
        return launch(name,g['ps'])
