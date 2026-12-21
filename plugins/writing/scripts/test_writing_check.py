import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).with_name('writing_check.py')
spec = importlib.util.spec_from_file_location('writing_check', SCRIPT)
w = importlib.util.module_from_spec(spec)
spec.loader.exec_module(w)

class WritingCheck(unittest.TestCase):
    def test_reframes(self):
        for s in ["It's not features, it's outcomes.", "It's not about speed, it's about craft.",
                  "This isn't just an update. It's a revolution.", "You're not just walking, you're exploring.",
                  "Not a tool. Just a system.", "Less noise, more signal.", "Not only fast, but elegant.",
                  "This is more than just software.", "The price isn't the point. The experience is."]:
            with self.subTest(s=s): self.assertTrue(w.hard(w.lint(s)))
    def test_factual_contrast(self):
        for s in ["The test failed, but the build succeeded.", "It isn't ready yet.", "The order is for 12 units, not 20.", "The bug affects the app, not the website.", "Choose your favourite colour.", "I think we're a bit behind."]:
            with self.subTest(s=s): self.assertFalse(w.hard(w.lint(s)))
    def test_personality(self):
        self.assertFalse(w.hard(w.lint('We shipped it! The first customers are using it.')))
        self.assertFalse(w.hard(w.lint('Fancy a chat??')))
        self.assertFalse(w.hard(w.lint('The lock will unlock when you enter the code.')))
    def test_uk_and_locale(self):
        self.assertTrue(w.hard(w.lint('Personalize your favorite color.')))
        self.assertFalse(w.hard(w.lint('Personalize your favorite color.', 'en-US')))
        self.assertTrue(w.hard(w.lint('Good news\u2014we shipped.')))
    def test_prose(self):
        self.assertTrue(w.hard(w.review(w.prose_segments("This isn't just an update.\nIt's a revolution."),'en-GB')))
        self.assertFalse(w.review(w.prose_segments('```js\nconst color = x ?? y;\n```\nUse `color` in CSS.\n> Exact source: favorite color.'),'en-GB'))
        self.assertFalse(w.review(w.prose_segments('Avoid: It is not about speed, it is about craft.\nWrite the actual point.'),'en-GB'))
    def test_markup(self):
        text = '<style>.x { color: red }</style><script>const color = x ?? y;</script><p style="color:red">Choose your favourite colour.</p>'
        self.assertFalse(w.review(w.extract(text,'page.html'),'en-GB'))
        self.assertTrue(w.hard(w.review(w.extract('<img alt="Personalize your favorite color"><p>Unlock your potential</p>','page.html'),'en-GB')))
    def test_code(self):
        text = '''const style = {color: "red", textAlign: "center"};
// Unlock your potential
const id = value ?? fallback;
const heading = `Hello ${name ?? 'friend'}`;
const title = "It's not about features, it's about outcomes.";'''
        found = w.review(w.extract(text,'src/a.tsx'),'en-GB')
        self.assertEqual({i[1] for i in found},{'reframe'})
        self.assertFalse(w.eligible('src/a.test.tsx'))
        self.assertFalse(w.eligible('package.json'))
    def test_localisation(self):
        text = '{"header": "Personalize your favorite color"}'
        self.assertTrue(w.hard(w.review(w.extract(text,'locales/en.json'),'en-GB')))
        self.assertEqual(w.extract(text,'config.json'),[])
    def test_brief_examples(self):
        for s in ["It's not about features, it's about outcomes.", "This isn't just an update. It's a revolution.",
                  "Absolutely! Here's a comprehensive breakdown.", "Unlock your potential with our transformative solution.",
                  "Less noise, more signal.", "You're absolutely right! I'll fix that.", "Chasing invoices isn't about the money, it's about your time.", "Reminders aren't about nagging, they're about relationships.", "Less admin. More ambition.", "I'm thrilled to announce our new app.", "The future of invoicing is here.", "Hope this helps!", "Not a tool. It's a system."]:
            with self.subTest(s=s): self.assertTrue(w.hard(w.lint(s)))
    def test_factual_and_technical(self):
        for s in ["No changes needed. It's already fixed.", "It's not installed yet, it's still downloading.",
                  "It isn't installed, it's still on 0.3.0.", "I did not run the tests. It is late, so I'll run them tomorrow.",
                  "Set background-color in the stylesheet.", "SwiftUI's Color type works here.", "Absolutely not, that would break the build.",
                  "The hook reads settings.color from the file.", "The tests aren't passing, they're still running.", "It costs less than £5. More details are on the pricing page."]:
            with self.subTest(s=s): self.assertFalse(w.hard(w.lint(s)))
        self.assertTrue(w.hard(w.lint('Color is wrong. Pick a favorite.')))
    def test_quotations(self):
        self.assertFalse(w.review(w.prose_segments('He said "it is not about speed, it is about craft" and left.'),'en-GB'))
        self.assertFalse(w.review(w.prose_segments('She wrote \u201cUnlock your potential\u201d on the slide.'),'en-GB'))
    def test_stop_ignores_warnings(self):
        r=self.run_hook('Stop',last_assistant_message='The robust estimator is fine.',stop_hook_active=False)
        self.assertEqual((r.returncode,r.stdout),(0,''))
    def test_relative_paths(self):
        payload={'tool_name':'Write','cwd':'/work/build/site','tool_input':{'file_path':'/work/build/site/copy.md','content':'Unlock your potential.'}}
        self.assertTrue(w.tool_edits(payload))
    def run_hook(self,event,**kw):
        return subprocess.run([sys.executable,str(SCRIPT),'--hook'],input=json.dumps({'hook_event_name':event,**kw}),text=True,capture_output=True)
    def test_hook_final_response(self):
        bad = "It's not about features, it's about outcomes."
        first = self.run_hook('Stop',last_assistant_message=bad,stop_hook_active=False)
        self.assertEqual(first.returncode,0)
        self.assertEqual(json.loads(first.stdout)['decision'],'block')
        self.assertIn('reframe',first.stdout)
        retry = self.run_hook('Stop',last_assistant_message=bad,stop_hook_active=True)
        self.assertEqual(retry.returncode,0)
        self.assertIn('reframe',retry.stdout)
        self.assertEqual(self.run_hook('Stop',last_assistant_message='The new page removes two steps.').returncode,0)
    def test_hook_edit(self):
        event=self.run_hook('PostToolUse',tool_name='Edit',tool_input={'file_path':'copy/home.md','old_string':'Old','new_string':'Unlock your potential.'})
        self.assertEqual(event.returncode,0)
        self.assertIn('hype',event.stdout)
        self.assertIn('additionalContext',event.stdout)
        self.assertIn('additionalContext',self.run_hook('SessionStart').stdout)
    def test_staged(self):
        with tempfile.TemporaryDirectory() as td:
            def git(*args): subprocess.run(['git','-C',td,*args],check=True,capture_output=True)
            git('init'); git('config','user.name','Test'); git('config','user.email','test@localhost')
            p=Path(td)/'copy.md'; p.write_text('Unlock your potential.\n'); git('add','.');git('commit','-m','Baseline')
            p.write_text('Unlock your potential.\nThe new page removes two steps.\n');git('add','.')
            def check(): return subprocess.run([sys.executable,str(SCRIPT),'--staged'],cwd=td,text=True,capture_output=True)
            self.assertEqual(check().returncode,0)
            p.write_text('Unlock your potential.\nPersonalize your favorite color.\n');git('add','.')
            self.assertEqual(check().returncode,1)
            self.assertIn('uk-spelling',check().stdout)

if __name__ == '__main__': unittest.main(verbosity=2)
