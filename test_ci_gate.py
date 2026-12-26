import unittest
from ci_gate import choose, relevant

H = "1" * 40
P = "2" * 40

def run(result="success", event="schedule"):
    return {"event":event,"conclusion":result,"head_sha":P,"id":42}

class GateTests(unittest.TestCase):
    def test_identical_and_documentation_only_reuse(self):
        for files in ([],["TODO.md","reports/findings.md"]):
            self.assertEqual(choose([run()],H,lambda *_:files),(False,"unchanged test-relevant content; reuse verified run",42))
    def test_changes_in_code_config_data_or_fixture(self):
        for path in ("audit.py","ci_gate.py",".github/workflows/research.yml","requirements.txt","reports/pin.json","tests/fixture.md"):
            self.assertTrue(choose([run()],H,lambda *_:[path])[0])
    def test_fail_closed_and_explicit(self):
        for runs in ([],[run("failure"),run()],[run("cancelled")],[run(event="pull_request")]):
            self.assertTrue(choose(runs,H,lambda *_:[])[0])
        self.assertTrue(choose([run()],H,lambda *_:None)[0])
        self.assertTrue(choose([run()],H,lambda *_:[],force=True)[0])
        self.assertTrue(choose([run()],H,lambda *_:[],event="pull_request")[0])
