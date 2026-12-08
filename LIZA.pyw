"""LIZA desktop assistant. Python 3.10+, standard library only."""
import tkinter as tk
from tkinter import scrolledtext
import datetime, json, subprocess, threading, queue, webbrowser
from pathlib import Path
from urllib.parse import quote_plus
from urllib.request import Request, urlopen

notes = Path.home() / 'LIZA-notes.txt'
history = []
results = queue.Queue()
apps = {'notepad':'notepad.exe','calculator':'calc.exe','explorer':'explorer.exe'}
sites = {'github':'https://github.com','youtube':'https://youtube.com','google':'https://google.com'}
help_text = ('Try “open calculator”, “open notepad”, “open explorer”, “open GitHub”, '
             '“open YouTube”, “open Google”, “search Python tutorials”, “time”, “date”, '
             '“note Buy milk”, “show notes”, or “clear chat”. Other questions go to local Ollama if installed.')

def reply(s):
    s = s.strip()
    if s.lower().startswith(('liza ', 'lisa ')):
        s = s[5:].strip()
    k = s.lower().rstrip('.?!')
    if k == 'help': return help_text
    if k == 'clear chat':
        history.clear()
        return 'Conversation cleared.'
    if k in ('time','what time is it'): return datetime.datetime.now().strftime('%I:%M %p')
    if k in ('date','what is the date'): return datetime.date.today().strftime('%A, %d %B %Y')
    if k.startswith('note ') and s[5:].strip():
        with notes.open('a', encoding='utf8') as f: print(s[5:].strip(), file=f)
        return 'Saved in '+str(notes)
    if k == 'show notes': return notes.read_text(encoding='utf8')[-4000:] if notes.exists() else 'No notes yet.'
    if k.startswith('open ') and k[5:] in apps:
        subprocess.Popen([str(Path(__import__('os').environ['SystemRoot']) / ('System32' if k[5:]!='explorer' else '') / apps[k[5:]])])
        return 'Launching '+k[5:]
    url = sites.get(k[5:]) if k.startswith('open ') else None
    if k.startswith('search '): url = 'https://www.google.com/search?q='+quote_plus(s[7:])
    if url: return 'Opening browser.' if webbrowser.open(url) else 'Could not open browser.'
    msg = {'role':'user','content':s}
    body = dict(model='qwen2.5:1.5b',stream=False,messages=[{'role':'system','content':'You are LIZA. Answer conversationally. You cannot perform actions through chat.'}]+history[-10:]+[msg])
    try:
        with urlopen(Request('http://127.0.0.1:11434/api/chat',json.dumps(body).encode(),{'Content-Type':'application/json'}), timeout=120) as f:
            answer = json.load(f)['message']['content']
        history.extend([msg,dict(role='assistant',content=answer)])
        return answer
    except Exception as exc:
        return f'Local chat unavailable ({exc}). Start Ollama and install qwen2.5:1.5b. Type help for built-in commands.'

def work(s, speak):
    try: answer = reply(s)
    except Exception as exc: answer = str(exc)
    results.put(answer)
    if speak:
        try:
            subprocess.run(['powershell.exe','-NoProfile','-Command','Add-Type -AssemblyName System.Speech; $v=New-Object System.Speech.Synthesis.SpeechSynthesizer; $v.Speak([Console]::In.ReadToEnd())'],input=answer[:600],text=True,creationflags=subprocess.CREATE_NO_WINDOW)
        except OSError: pass

def display(name,s):
    log.config(state='normal')
    if s=='Conversation cleared.': log.delete('1.0','end')
    log.insert('end',name+'\n','label')
    log.insert('end',s+'\n\n')
    log.config(state='disabled')
    log.see('end')

def send(event=None):
    s=entry.get().strip()
    if not s or button['state']=='disabled': return
    display('YOU',s)
    entry.delete(0,'end')
    button.config(state='disabled',text='Working…')
    threading.Thread(target=work,args=(s,voice.get()),daemon=True).start()
    poll()

def poll():
    try: display('LIZA',results.get_nowait())
    except queue.Empty:
        root.after(100,poll)
        return
    button.config(state='normal',text='Send')
    entry.focus_set()

if __name__=='__main__':
    root=tk.Tk()
    root.title('LIZA  /  Personal assistant')
    root.geometry('700x570')
    root.minsize(420,360)
    bg='#101425'
    mint='#80ead1'
    root.configure(bg=bg,padx=22,pady=18)
    tk.Label(root,text='L I Z A',font=('Segoe UI',24,'bold'),bg=bg,fg=mint).pack(anchor='w')
    tk.Label(root,text='Click the input and press Win + H to dictate. Press Enter to send.',wraplength=370,justify='left',bg=bg,fg='white').pack(anchor='w')
    voice=tk.BooleanVar()
    tk.Checkbutton(root,text='Speak replies',variable=voice,bg=bg,fg=mint,selectcolor=bg).pack(anchor='w')
    bar=tk.Frame(root,bg=bg)
    bar.pack(side='bottom',fill='x',pady=8)
    button=tk.Button(bar,text='Send',command=send,bg=mint,width=10)
    button.pack(side='right')
    entry=tk.Entry(bar,font=('Segoe UI',13))
    entry.pack(fill='x',ipady=5)
    entry.bind('<Return>',send)
    entry.focus_set()
    log=scrolledtext.ScrolledText(root,bg='#1b2136',fg='white',wrap='word',font=('Segoe UI',12),padx=15,pady=15,relief='flat')
    log.pack(fill='both',expand=True)
    log.tag_config('label',foreground=mint)
    display('LIZA',help_text)
    root.mainloop()
