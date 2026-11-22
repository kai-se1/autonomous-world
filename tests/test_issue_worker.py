import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from automation import issue_worker as worker


class WorkerTests(unittest.TestCase):
    def test_profile_denies_git_and_limits_scope(self):
        scope = Path("C:/agent/scope")
        profile = worker.profile_for(scope / "project", scope)
        self.assertIn("':minimal' = 'read'", profile)
        self.assertIn("'C:/agent/scope' = 'write'", profile)
        self.assertIn("'C:/agent/scope/project/.git' = 'deny'", profile)
        self.assertIn("'C:/agent/scope/runtime' = 'read'", profile)

    def test_profile_rejects_unsafe_path(self):
        with self.assertRaises(RuntimeError):
            worker.profile_for(Path("C:/agent/o'ne/project"), Path("C:/agent/o'ne"))

    def test_credentials_removed_from_child_environment(self):
        with patch.dict(os.environ, {"GH_TOKEN": "test", "GITHUB_TOKEN": "test",
                                    "GIT_CONFIG_VALUE_0": "secret"}, clear=False):
            env = worker.clean_env()
        self.assertNotIn("GH_TOKEN", env)
        self.assertNotIn("GITHUB_TOKEN", env)
        self.assertNotIn("GIT_CONFIG_VALUE_0", env)

    def test_session_refuses_recovery_with_running_job(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            session = root / "session.json"
            session.write_text(json.dumps({"running": 42}), encoding="utf-8")
            with patch.object(worker, "ROOT", root), patch.object(worker, "SESSION", session):
                with self.assertRaisesRegex(RuntimeError, "manual recovery"):
                    worker.start_session()

    def test_session_starts_manually(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            session = root / "session.json"
            with patch.object(worker, "ROOT", root), patch.object(worker, "SESSION", session):
                worker.start_session()
            state = json.loads(session.read_text(encoding="utf-8"))
            self.assertEqual(state["issues"], [])
            self.assertIsNone(state["running"])

    def test_approved_issue_runs_through_isolated_pipeline(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            session=root/'session.json'
            runtime=root/'python'
            runtime.mkdir()
            (runtime/'python.exe').write_bytes(b'fixture')
            session.write_text(json.dumps({"started":worker.time.time(),"issues":[],
                                           "running":None,"attempts":{}}),encoding="utf-8")
            event={"issue":{"number":7,"state":"open","body":"Add a feature"},
                   "sender":{"login":"kai-se1"},"label":{"name":"codex-ready"}}
            event_path=root/'event.json'
            event_path.write_text(json.dumps(event),encoding='utf-8')
            calls=[]
            def fake_call(args, **kwargs):
                calls.append(args)
                if args[:2]==['git','clone']:
                    Path(args[-1]).mkdir()
                if args[:4]==['git','diff','--cached','--name-only']:
                    return 'autonomous_world/new.py\\0'
                return ''
            def fake_gh(*args):
                if args[:2]==('pr','list'):
                    return '[]'
                if args[:2]==('pr','create'):
                    return 'https://github.com/kai-se1/autonomous-world/pull/99'
                return ''
            environment={"GITHUB_EVENT_PATH":str(event_path),"GITHUB_REPOSITORY":worker.REPO,
                         "AUTONOMOUS_WORLD_PYTHON_HOME":str(runtime),"GH_TOKEN":"fixture"}
            with patch.object(worker,'ROOT',root), patch.object(worker,'SESSION',session), \
                 patch.object(worker,'call',side_effect=fake_call), \
                 patch.object(worker,'gh',side_effect=fake_gh), \
                 patch.object(worker,'verify_sandbox'), \
                 patch.object(worker,'codex_command',return_value='done'), \
                 patch.object(worker,'set_status') as status, \
                 patch.object(worker,'comment') as comment, \
                 patch.dict(os.environ,environment,clear=False):
                worker.process()
            state=json.loads(session.read_text(encoding='utf-8'))
            self.assertEqual(state['issues'],[7])
            self.assertIsNone(state['running'])
            self.assertEqual(state['attempts'],{'7':1})
            self.assertEqual(status.call_args_list[0].args,(7,'agent:running'))
            self.assertEqual(status.call_args_list[-1].args,(7,'agent:review'))
            self.assertIn('/pull/99',comment.call_args.args[1])
            self.assertTrue(any(args[:2]==['git','push'] for args in calls))
            self.assertFalse(any('main' in args[2:] for args in calls if args[:2]==['git','push']))

    def test_unapproved_actor_is_rejected_before_session_access(self):
        event = {"issue": {"number": 7, "state": "open"},
                 "sender": {"login": "someone-else"},
                 "label": {"name": "codex-ready"}}
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "event.json"
            path.write_text(json.dumps(event), encoding="utf-8")
            with patch.dict(os.environ, {"GITHUB_EVENT_PATH": str(path),
                                        "GITHUB_REPOSITORY": worker.REPO}):
                with self.assertRaisesRegex(RuntimeError, "not authorized"):
                    worker.process()


if __name__ == "__main__":
    unittest.main()