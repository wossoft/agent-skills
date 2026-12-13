"""Regression tests for scripts/acpx-dispatch using a fake acpx; no model calls."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / 'scripts' / 'acpx-dispatch'

# Fake acpx: logs argv, answers sessions new / set with JSON actions, and for prompts runs
# $FAKE_BODY in --cwd and emits an ACP event stream (preamble, tool call, final report, stopReason).
FAKE_ACPX = r'''#!/usr/bin/env python3
import json, os, subprocess, sys
args = sys.argv[1:]
log = os.environ['FAKE_LOG']
with open(os.path.join(log, 'calls.jsonl'), 'a') as f:
    f.write(json.dumps(args) + '\n')
with open(os.path.join(log, 'env.jsonl'), 'a') as f:
    f.write(json.dumps(os.environ.get('ACPX_CLAUDE_INCLUDE_USER_SETTINGS')) + '\n')
cwd = args[args.index('--cwd') + 1]
if 'sessions' in args and 'new' in args:
    if os.environ.get('FAKE_FAIL_NEW'):
        print(json.dumps({'jsonrpc': '2.0', 'id': None, 'error': {'message': 'Cannot apply --model'}}))
        sys.exit(1)
    print('[acpx] created session x')
    print(json.dumps({'action': 'session_ensured', 'created': True, 'name': 'x'}))
    sys.exit(0)
if 'sessions' in args and 'close' in args:
    print(json.dumps({'action': 'session_closed', 'name': args[-1]}))
    sys.exit(0)
if 'set' in args:
    if os.environ.get('FAKE_FAIL_SET'):
        print(json.dumps({'jsonrpc': '2.0', 'id': None, 'error': {'message': 'Invalid config value'}}))
        sys.exit(1)
    print(json.dumps({'action': 'config_set', 'configId': args[-4], 'value': args[-3]}))
    sys.exit(0)
body = os.environ.get('FAKE_BODY', '')
if body:
    subprocess.run(['bash', '-c', body], cwd=cwd, check=False)
def upd(u):
    print(json.dumps({'jsonrpc': '2.0', 'method': 'session/update', 'params': {'update': u}}))
upd({'sessionUpdate': 'plan', 'entries': [{'content': 'old step', 'status': 'pending'}]})
upd({'sessionUpdate': 'plan', 'entries': [{'content': 'write code', 'status': 'completed'},
                                          {'content': 'run tests', 'status': 'in_progress'}]})
upd({'sessionUpdate': 'agent_message_chunk', 'content': {'type': 'text', 'text': 'preamble'}})
upd({'sessionUpdate': 'tool_call', 'title': 'edit', 'kind': 'edit'})
upd({'sessionUpdate': 'agent_message_chunk', 'content': {'type': 'text', 'text': '## 改动文件\n'}})
upd({'sessionUpdate': 'agent_message_chunk', 'content': {'type': 'text', 'text': 'ok'}})
print(json.dumps({'jsonrpc': '2.0', 'id': 3, 'result': {'stopReason': 'end_turn'}}))
sys.exit(int(os.environ.get('FAKE_RC', '0')))
'''


class DispatchTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.repo = self.root / 'repo'
        self.repo.mkdir()
        self.bin = self.root / 'bin'
        self.bin.mkdir()
        self.log = self.root / 'log'
        self.log.mkdir()
        fake = self.bin / 'acpx'
        fake.write_text(FAKE_ACPX)
        fake.chmod(0o755)
        self.env = dict(os.environ, PATH=f'{self.bin}:{os.environ["PATH"]}', FAKE_LOG=str(self.log),
                        ACPX_DISPATCH_HOME=str(self.root / 'runs'))
        self.git('init', '-q')
        self.git('config', 'user.email', 'test@example.invalid')
        self.git('config', 'user.name', 'Test')
        (self.repo / 'base').write_text('base\n')
        self.git('add', 'base')
        self.git('commit', '-qm', 'fixture')
        self.task = self.root / 'task.md'
        self.task.write_text('mock task')

    def git(self, *args):
        return subprocess.run(['git', '-C', str(self.repo), *args], check=True, capture_output=True, text=True)

    def dispatch(self, *args, **env):
        return subprocess.run(['bash', str(SCRIPT), *args], cwd=self.root, env=dict(self.env, **env),
                              capture_output=True, text=True, timeout=30)

    def calls(self):
        path = self.log / 'calls.jsonl'
        return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []

    def run_dir(self, name):
        return self.root / 'runs' / 'repo' / name

    def test_worktree_run_sets_options_and_extracts_final_report(self):
        r = self.dispatch('run', 'codex', 't1', str(self.task), '--repo', str(self.repo),
                          '--model', 'm1', '--effort', 'high', FAKE_BODY='echo hi > new.txt')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        wt = self.root / 'repo-wt' / 't1'
        self.assertTrue((wt / 'new.txt').exists())
        self.assertFalse((self.repo / 'new.txt').exists())
        new, set_effort, prompt = self.calls()
        self.assertIn('--model', new)
        self.assertEqual(set_effort[-4:], ['reasoning_effort', 'high', '-s', 't1'])
        self.assertNotIn('--model', prompt)
        for flag in ('--approve-all', '--format', '--ttl', '--suppress-reads'):
            self.assertIn(flag, prompt)
        self.assertEqual(prompt[prompt.index('--ttl') + 1], '3600')
        self.assertEqual((self.run_dir('t1') / 'final.md').read_text(), '## 改动文件\nok')
        self.assertIn('stopReason=end_turn', r.stdout)
        self.assertIn('?? new.txt', r.stdout)

    def test_revise_reuses_session_and_increments_round(self):
        self.dispatch('run', 'claude', 't1', str(self.task), '--repo', str(self.repo))
        r = self.dispatch('revise', 't1', str(self.task), '--repo', str(self.repo))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        last = self.calls()[-1]
        self.assertEqual(last[last.index('-s') + 1], 't1')
        self.assertIn('--approve-all', last)
        self.assertTrue((self.run_dir('t1') / 'events-2.jsonl').exists())
        self.assertIn('第 2 轮', r.stdout)

    def test_read_only_uses_exec_with_adapter_read_only_mode(self):
        for worker, mode in (('codex', 'mode=read-only'), ('claude', 'mode=default'), ('agy', 'mode=plan')):
            r = self.dispatch('run', worker, f'ro-{worker}', str(self.task), '--repo', str(self.repo),
                              '--mode', 'read-only')
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            call = self.calls()[-1]
            self.assertIn('exec', call)
            self.assertEqual(call[call.index('--config-option') + 1], mode)
            self.assertIn('--no-terminal', call)

    def test_read_only_violation_exits_6(self):
        (self.repo / 'base').write_text('dirty\n')
        r = self.dispatch('run', 'codex', 'ro', str(self.task), '--repo', str(self.repo), '--mode', 'read-only',
                          FAKE_BODY='echo again >> base')
        self.assertEqual(r.returncode, 6, r.stdout + r.stderr)
        self.assertIn('违规', r.stdout)

    def test_in_place_sets_claude_default_mode_and_rejects_agy(self):
        r = self.dispatch('run', 'claude', 'ip', str(self.task), '--repo', str(self.repo), '--mode', 'in-place')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        new, set_mode, prompt = self.calls()
        self.assertEqual(set_mode[-4:], ['mode', 'default', '-s', 'ip'])
        self.assertIn('--no-fs', new)
        self.assertIn('--no-fs', prompt)
        r = self.dispatch('run', 'agy', 'ip2', str(self.task), '--repo', str(self.repo), '--mode', 'in-place')
        self.assertEqual(r.returncode, 2)

    def test_failed_session_creation_rolls_back_worktree(self):
        r = self.dispatch('run', 'codex', 't1', str(self.task), '--repo', str(self.repo), '--model', 'bad',
                          FAKE_FAIL_NEW='1')
        self.assertEqual(r.returncode, 2)
        self.assertIn('已回滚', r.stderr)
        self.assertFalse((self.root / 'repo-wt' / 't1').exists())
        self.assertFalse(self.run_dir('t1').exists())
        self.assertNotIn('agent/t1', self.git('branch').stdout)

    def test_claude_includes_user_settings_by_default(self):
        self.env.pop('ACPX_CLAUDE_INCLUDE_USER_SETTINGS', None)
        r = self.dispatch('run', 'claude', 'c1', str(self.task), '--repo', str(self.repo))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.dispatch('revise', 'c1', str(self.task), '--repo', str(self.repo))
        self.dispatch('run', 'codex', 'x1', str(self.task), '--repo', str(self.repo), '--mode', 'read-only')
        envs = [json.loads(l) for l in (self.log / 'env.jsonl').read_text().splitlines()]
        self.assertEqual(envs[:-1], ['1'] * (len(envs) - 1))
        self.assertIsNone(envs[-1])
        self.dispatch('run', 'claude', 'c2', str(self.task), '--repo', str(self.repo), '--mode', 'read-only',
                      ACPX_CLAUDE_INCLUDE_USER_SETTINGS='0')
        self.assertEqual(json.loads((self.log / 'env.jsonl').read_text().splitlines()[-1]), '0')

    def test_rejects_retired_cc_api_worker(self):
        r = self.dispatch('run', 'cc-api', 't1', str(self.task), '--repo', str(self.repo))
        self.assertEqual(r.returncode, 2)
        self.assertIn('不支持的 worker', r.stderr)

    def test_progress_reports_running_round_and_finished_state(self):
        self.dispatch('run', 'codex', 't1', str(self.task), '--repo', str(self.repo), FAKE_BODY='echo hi > new.txt')
        r = self.dispatch('progress', 't1', '--repo', str(self.repo))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn('已结束', r.stdout)
        # 模拟运行中：去掉本轮最终汇报
        (self.run_dir('t1') / 'final-1.md').unlink()
        r = self.dispatch('progress', 't1', '--repo', str(self.repo))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn('第 1 轮：运行中', r.stdout)
        self.assertIn('[in_progress] run tests', r.stdout)
        self.assertNotIn('old step', r.stdout)
        self.assertIn('共 1 次', r.stdout)
        self.assertIn('  edit edit', r.stdout)
        self.assertIn('## 改动文件\nok', r.stdout)
        self.assertIn('?? new.txt', r.stdout)

    def test_failed_set_option_rolls_back_worktree_and_session(self):
        r = self.dispatch('run', 'codex', 't1', str(self.task), '--repo', str(self.repo), '--effort', 'bad',
                          FAKE_FAIL_SET='1')
        self.assertEqual(r.returncode, 2)
        self.assertIn('已回滚', r.stderr)
        self.assertFalse((self.root / 'repo-wt' / 't1').exists())
        self.assertFalse(self.run_dir('t1').exists())
        self.assertNotIn('agent/t1', self.git('branch').stdout)
        self.assertTrue(any('sessions' in c and 'close' in c for c in self.calls()))

    def test_report_is_read_only_and_preserves_running_state(self):
        self.dispatch('run', 'codex', 't1', str(self.task), '--repo', str(self.repo))
        final_path = self.run_dir('t1') / 'final-1.md'
        final_path.write_text('preserved-final')
        r = self.dispatch('report', 't1', '--repo', str(self.repo))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn('preserved-final', r.stdout)
        self.assertEqual(final_path.read_text(), 'preserved-final')
        # 模拟运行中：删掉 final-1.md 后调用 report 不应重新生成该文件
        final_path.unlink()
        r = self.dispatch('report', 't1', '--repo', str(self.repo))
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn('## 改动文件\nok', r.stdout)
        self.assertFalse(final_path.exists())

    def test_report_replays_final_status_and_elapsed_time(self):
        repo = ('--repo', str(self.repo))
        self.dispatch('run', 'claude', 'job', str(self.task), *repo)
        self.dispatch('revise', 'job', str(self.task), *repo, FAKE_RC='3')
        run = self.run_dir('job')
        start = int((run / 'started-2').read_text())
        (run / 'end-2').write_text(f'{start + 42} 3\n')
        report = self.dispatch('report', 'job', *repo)
        self.assertIn('第 2 轮: rc=3 stopReason=end_turn (42s)', report.stdout)
        (run / 'end-2').unlink()
        legacy = self.dispatch('report', 'job', *repo)
        self.assertIn('rc=?', legacy.stdout)
        self.assertIn('## 改动文件', legacy.stdout)

    def test_index_only_change_is_recorded_as_read_only_violation(self):
        (self.repo / 'base').write_text('user edit\n')
        repo = ('--repo', str(self.repo))
        result = self.dispatch('run', 'claude', 'check', str(self.task), *repo,
                               '--mode', 'read-only', FAKE_BODY='git add base')
        self.assertEqual(result.returncode, 6, result.stdout)
        self.assertIn('rc=6', self.dispatch('report', 'check', *repo).stdout)

    def test_accept_applies_only_to_reviewed_round(self):
        repo = ('--repo', str(self.repo))
        self.dispatch('run', 'claude', 'job', str(self.task), *repo)
        for _ in range(2):
            result = self.dispatch('accept', 'job', *repo)
            self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('已验收', self.dispatch('list', *repo).stdout)
        (self.run_dir('job') / 'final-1.md').unlink()
        self.assertNotEqual(self.dispatch('accept', 'job', *repo).returncode, 0)
        self.assertIn('待核实', self.dispatch('list', *repo).stdout)
        self.dispatch('revise', 'job', str(self.task), *repo)
        output = self.dispatch('list', *repo).stdout
        self.assertIn('待验收', output)
        self.assertNotIn('已验收', output)
        self.dispatch('revise', 'job', str(self.task), *repo, FAKE_RC='3')
        self.assertNotEqual(self.dispatch('accept', 'job', *repo).returncode, 0)
        self.assertIn('超时', self.dispatch('list', *repo).stdout)

    def test_accept_requires_complete_evidence_from_matching_repository(self):
        repo = ('--repo', str(self.repo))
        self.dispatch('run', 'agy', 'job', str(self.task), *repo)
        other = self.root / 'other' / 'repo'
        other.mkdir(parents=True)
        subprocess.run(['git', 'init', '-q', str(other)], check=True)
        self.assertNotEqual(self.dispatch('accept', 'job', '--repo', str(other)).returncode, 0)
        run = self.run_dir('job')
        for name in ('end-1', 'events-1.jsonl', 'final-1.md'):
            with self.subTest(name=name):
                path = run / name
                original = path.read_bytes()
                path.unlink()
                self.assertNotEqual(self.dispatch('accept', 'job', *repo).returncode, 0)
                path.write_bytes(original)
        self.assertIn('待验收', self.dispatch('list', *repo).stdout)

    def test_monitor_tracks_revisions_and_filters_history_and_other_repositories(self):
        repo = ('--repo', str(self.repo))
        self.dispatch('run', 'claude', 'ui', str(self.task), *repo, '--title', '套餐页面')
        result = self.dispatch('list', *repo)
        self.assertIn('套餐页面 · 待验收', result.stdout)
        self.dispatch('revise', 'ui', str(self.task), *repo, FAKE_RC='3')
        result = self.dispatch('list', *repo)
        self.assertIn('超时', result.stdout)
        self.assertNotIn('待验收', result.stdout)
        (self.run_dir('ui') / 'end-2').write_text('123 3')
        self.assertNotIn('套餐页面', self.dispatch('list', *repo).stdout)
        self.assertIn('套餐页面', self.dispatch('list', '--all', *repo).stdout)
        other = self.root / 'other' / 'repo'
        other.mkdir(parents=True)
        subprocess.run(['git', 'init', '-q', str(other)], check=True)
        self.assertNotIn('套餐页面', self.dispatch('list', '--all', '--repo', str(other)).stdout)

    def test_monitor_handles_legacy_model_failure_and_interrupted_dispatch(self):
        repo = ('--repo', str(self.repo))
        self.dispatch('run', 'codex', 'api', str(self.task), *repo, '--mode', 'read-only')
        run = self.run_dir('api')
        (run / 'end-1').unlink()
        (run / 'pid-1').unlink()
        (run / 'events-1.jsonl').write_text('{"result":{"stopReason":"end_turn"}}\n')
        (run / 'final-1.md').write_text(
            "Warning: Model metadata for `x` not found. Defaulting to fallback metadata.\n\n"
            "The 'x' model is not supported when using Codex with a ChatGPT account.")
        self.assertIn('账号不支持该模型', self.dispatch('list', *repo).stdout)
        (run / 'final-1.md').unlink()
        (run / 'pid-1').write_text(str(os.getpid()))
        (run / 'process-1').write_text('not this process')
        result = self.dispatch('list', *repo)
        self.assertIn('待核实', result.stdout)
        self.assertNotIn('运行中', result.stdout)

    def test_review_quoting_model_error_is_not_a_failed_dispatch(self):
        repo = ('--repo', str(self.repo))
        diagnostic = "The 'x' model is not supported when using Codex with a ChatGPT account."
        stop = '{"result":{"stopReason":"end_turn"}}\n'
        for worker in ('claude', 'agy', 'codex'):
            result = self.dispatch('run', worker, worker, str(self.task), *repo, '--mode', 'read-only')
            self.assertEqual(result.returncode, 0, result.stderr)
            run = self.run_dir(worker)
            (run / 'events-1.jsonl').write_text(stop)
            (run / 'final-1.md').write_text(diagnostic if worker != 'codex' else '审查引用：\n' + diagnostic)
        self.assertEqual(self.dispatch('list', *repo).stdout.count('待验收'), 3)

        (run / 'final-1.md').write_text(diagnostic)
        self.assertIn('账号不支持该模型', self.dispatch('list', *repo).stdout)
        (run / 'events-1.jsonl').write_text(
            '{"params":{"update":{"sessionUpdate":"tool_call"}}}\n' + ' ' * 70000 + '\n' + stop)
        self.assertEqual(self.dispatch('list', *repo).stdout.count('待验收'), 3)

    def test_watch_discovers_running_workers_and_interrupt_only_stops_monitor(self):
        import signal
        import time
        repo = ['--repo', str(self.repo)]
        def launch(*args):
            proc = subprocess.Popen(['bash', str(SCRIPT), *args, *repo], env=dict(
                self.env, FAKE_BODY='while [ ! -f "$FAKE_LOG/release" ]; do sleep 0.1; done'),
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            self.addCleanup(proc.communicate, timeout=10)
            return proc
        watch = launch('watch', '--interval', '1')
        self.addCleanup(watch.terminate)
        output = watch.stdout.readline()
        self.assertIn('0 个任务', output)
        workers = [launch('run', worker, worker + '-task', str(self.task), '--mode', 'read-only')
                   for worker in ('claude', 'agy')]
        self.addCleanup((self.log / 'release').touch)
        deadline = time.monotonic() + 8
        while time.monotonic() < deadline:
            line = watch.stdout.readline()
            if not line:
                break
            output += line
            if 'claude-task' in output and 'agy-task' in output:
                break
        watch.send_signal(signal.SIGINT)
        self.assertEqual(watch.wait(timeout=5), 0)
        self.assertIn('claude-task', output)
        self.assertIn('agy-task', output)
        self.assertIn('运行中 2', self.dispatch('list', *repo).stdout)
        (self.log / 'release').touch()
        for worker in workers:
            self.assertEqual(worker.wait(timeout=10), 0)
        self.assertEqual(self.dispatch('list', *repo).stdout.count('待验收'), 2)

    def test_propagates_acpx_exit_code(self):
        r = self.dispatch('run', 'codex', 't1', str(self.task), '--repo', str(self.repo), FAKE_RC='3')
        self.assertEqual(r.returncode, 3)


if __name__ == '__main__':
    unittest.main()
