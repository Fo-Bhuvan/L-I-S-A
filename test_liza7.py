import unittest,runpy,tempfile,json,io
from pathlib import Path
from unittest.mock import Mock

class Preview(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.g=runpy.run_path(str(Path(__file__).with_name('LIZA7.pyw')))['run'].__globals__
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

    def test_math(self):
        for phrase,out in [('Hey Liza, calculate 15 percent of 800','120'),('12 plus 5 times 2','22'),('9 / 0','Cannot divide by zero.'),('5**500','Check the calculation.')]:
            self.assertEqual(self.run_cmd(phrase),out)
        self.assertFalse(self.calls)
    def test_tasks(self):
        self.run_cmd('add task Study IoT')
        self.assertIn('study iot',self.run_cmd('show tasks'))
        self.run_cmd('done 1')
        self.assertEqual(self.run_cmd('show tasks'),'No pending tasks.')
    def test_reminder(self):
        import daily7
        from unittest.mock import patch
        db=self.g['connect']
        daily7.init(db)
        with patch('daily7.time.time',return_value=10):
            self.run_cmd('remind me in 10 minutes to stretch')
            self.assertFalse(daily7.due(db))
        self.assertEqual(daily7.due(db),['stretch'])
        self.assertFalse(daily7.due(db))
    def test_media(self):
        from unittest.mock import patch
        with patch('daily7.media',return_value='ok') as m:
            self.run_cmd('Hey Liza resume YouTube')
            m.assert_called_once_with('play')
            self.phone('YouTube pause')
            m.assert_called_with('pause')
            self.run_cmd('YouTube pe Iktara chala do')
            m.assert_called_with('search','iktara')
            self.run_cmd('play Iktara')
            m.assert_called_with('search','iktara')
    def test_apps(self):
        from unittest.mock import patch
        with patch('daily7.launch',return_value='ok') as app:
            self.run_cmd('VS Code kholo')
            app.assert_called_once_with('vs code',self.g['ps'])
            self.run_cmd('VS Code kaise kholo')
            app.assert_called_once()
    def test_stream(self):
        def data():
            yield b'{"message":{"content":"Hi"}}\n'
            self.assertEqual(self.g['events'].get_nowait(),('stream','Hi'))
            yield b'{"message":{"content":" there"}}\n'
        self.assertEqual(self.g['streamed'](data()),'Hi there')
        self.assertEqual(self.g['streamed']([b'data: {"choices":[{"delta":{"content":"Hi"}}]}\n',b'data: [DONE]\n'],True),'Hi')
    def test_power(self):
        self.run_cmd('shutdown')
        self.assertIn('No matching',self.run_cmd('confirm restart'))
    def test_wake(self):
        self.assertEqual(self.g['wake']('Hey Liza',0,12),('',27))
        self.assertEqual(self.g['wake']('open chrome',27,20),('open chrome',0))
if __name__=='__main__': unittest.main()
