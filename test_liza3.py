import runpy, tempfile, unittest, io, json
from pathlib import Path
from unittest.mock import patch

class Tests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.g=runpy.run_path(str(Path(__file__).with_name('LIZA3.pyw')))['run'].__globals__
        self.g['home']=Path(d.name)
        self.run_cmd=self.g['run']

    def test_wake(self):
        w=self.g['wake']
        self.assertEqual(w('Hey, Lisa.',0,10),('',25))
        self.assertEqual(w('open calculator',25,20),('open calculator',0))
        self.assertEqual(w('open calculator',25,26),('',0))
        self.assertEqual(w('Hey Liza search Python',0,10),('search Python',0))

    def test_memory(self):
        r=self.run_cmd
        r('remember Hindi')
        r('forget memories',spoken=True)
        self.assertEqual(r('memories'),'Hindi')
        r('forget memories')
        self.assertEqual(r('memories'),'No saved facts.')
        r('note नमस्ते')
        self.assertEqual(r('show notes').strip(),'नमस्ते')

    def test_web(self):
        with patch('webbrowser.open') as b:
            self.run_cmd('यूट्यूब खोलो')
            b.assert_called_with('https://youtube.com')
            self.run_cmd('search a & b')
            b.assert_called_with('https://www.google.com/search?q=a+%26+b')
            self.run_cmd('open arbitrary.exe')
            self.assertEqual(b.call_count,2)

    def test_voice(self):
        from types import SimpleNamespace
        with patch('subprocess.run',return_value=SimpleNamespace(returncode=2)) as p:
            self.g['speak']('Hello <world>')
            self.assertIn("Female",p.call_args.args[0][-1])
            self.assertIn('No compatible female',self.g['events'].get_nowait()[1])
            self.assertFalse(self.g['speaker_busy'].is_set())

    def test_chat(self):
        self.run_cmd('remember tea')
        def mock(req,timeout):
            self.assertIn('tea',json.loads(req.data)['messages'][0]['content'])
            return io.BytesIO(b'{"message":{"content":"hello"}}')
        self.g['urlopen']=mock
        for i in range(7): self.assertEqual(self.run_cmd('hi'),'hello')
        with self.g['connect']() as db:
            self.assertEqual(len(self.g['recent'](db,'chat',20)),5)
            self.run_cmd('clear chat')
            self.assertFalse(self.g['recent'](db,'chat',20))

if __name__=='__main__': unittest.main()

