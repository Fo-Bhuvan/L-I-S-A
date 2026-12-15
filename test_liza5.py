import unittest,runpy,tempfile,json,io
from pathlib import Path
from unittest.mock import Mock

class Preview(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.g=runpy.run_path(str(Path(__file__).with_name('LIZA5.pyw')))['run'].__globals__
        self.calls=[]
        def respond(req,timeout):
            self.calls.append(json.loads(req.data))
            return io.BytesIO(b'{"choices":[{"message":{"content":"open chrome"}}],"message":{"content":"local"}}')
        self.g.update(home=Path(self.tmp.name),urlopen=respond,control=lambda op,arg:(op,arg),open_chrome=Mock(return_value='launch'))
        self.run_cmd=self.g['run']
        self.phone=self.g['voice_action']
    def test_desktop(self):
        for s in ('Hey Liza, open Chrome','Chrome kholo','क्रोम खोल दो','please open Google Chrome'):
            self.assertEqual(self.run_cmd(s),'launch')
        for s,v in [('volume kam karo','down'),('आवाज़ कम कर दो','down'),('set volume to 50%','50'),('volume 30 percent kar do','30')]:
            self.assertEqual(self.run_cmd(s),('audio',v))
        self.assertFalse(self.calls)
    def test_conversation(self):
        for s in ('volume कैसे कम करूँ','Chrome kaise kholo','How do I open Chrome?'):
            self.assertEqual(self.run_cmd(s),'local')
        self.assertEqual(len(self.calls[-1]['messages']),6)
        self.g['open_chrome'].assert_not_called()
    def test_cloud(self):
        self.run_cmd('remember private fact')
        self.run_cmd('local question')
        self.g['cloud_key']='mock'
        self.assertEqual(self.run_cmd('Hi'),'open chrome')
        self.g['open_chrome'].assert_not_called()
        self.run_cmd('follow up')
        self.assertEqual(len(self.calls[-1]['messages']),4)
        self.assertNotIn('private fact',str(self.calls[-1]))
        self.assertNotIn('local question',str(self.calls[-1]))
        self.run_cmd('clear chat')
        self.assertFalse(self.g['cloud_history'])
    def test_launch(self):
        self.g['run']=Mock(return_value='requested')
        for q in ['open Spotify on my laptop','laptop pe spotify kholo','लैपटॉप पर स्पॉटिफाई खोलो']:
            self.assertEqual(self.phone(q),'requested')
            self.g['run'].assert_called_with('open spotify')
        self.phone('open LIZA')
        self.assertEqual(self.g['events'].get_nowait()[0],'show_liza')
    def test_phone(self):
        self.assertEqual(self.phone('Chrome kholo'),'launch')
        self.assertEqual(self.phone('volume 50% kar do'),('audio','50'))
        for s in ('shutdown','open powershell','volume 110','open powershell.exe'):
            self.assertIn('Unsupported',self.phone(s))
        self.g['cloud_key']='mock'
        self.assertEqual(self.phone('Hi'),'local')
        self.phone('tell me more')
        self.assertEqual(len(self.calls[-1]['messages']),4)
        self.assertFalse(self.g['cloud_history'])
if __name__=='__main__': unittest.main()
