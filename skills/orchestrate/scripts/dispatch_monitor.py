"""Dashboard for acpx-dispatch plus the accept command. No adapter or session connection."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import time
import unicodedata


def tail(path, size=65536):
    try:
        with path.open('rb') as stream:
            stream.seek(max(0, stream.seek(0, 2) - size))
            return stream.read().decode(errors='replace').strip()
    except FileNotFoundError:
        return ''


def activity(events):
    plan = tool = stop = error = ''
    for line in tail(events).splitlines():
        try:
            event = json.loads(line)
            update = event.get('params', {}).get('update', {})
            if update.get('sessionUpdate') == 'plan':
                plan = next((e.get('content') for e in update['entries']
                             if e.get('status') == 'in_progress'), '')
            if update.get('sessionUpdate') == 'tool_call':
                tool = update.get('title') or update.get('kind')
            if event.get('error'):
                error = event['error'].get('message', 'ACP 错误')
            stop = event.get('result', {}).get('stopReason') or stop
        except (ValueError, KeyError, AttributeError, TypeError):
            continue  # truncated or in-flight event
    return plan or tool, stop, error


def unsupported_model(worker, report, events):
    # Codex can return end_turn and exit 0 with only this diagnostic. Reviews
    # may quote the same message, including in reports from other adapters.
    if worker != 'codex' or not re.fullmatch(
        r'(?:Warning: Model metadata for [^\n]+ not found\.[^\n]*\s+)?'
        r"The '[^'\n]+' model is not supported when using Codex with a ChatGPT account\.",
        report,
    ):
        return False
    # Only scan the full stream for a matching diagnostic. The activity tail
    # can miss earlier tools in long-running sessions.
    if not events.is_file():
        return False
    with events.open('rb') as stream:
        return not any(re.search(rb'"sessionUpdate"\s*:\s*"tool_call"', line) for line in stream)


def read_state(run, repo, now, history):
    """判定最新一轮的状态，dashboard 与 accept 共用；history=True 时不按新近度过滤。"""
    # meta.env uses bash %q. Never source files discovered in a temporary directory.
    meta = dict(line.split('=', 1) for line in tail(run / 'meta.env').splitlines() if '=' in line)
    if shlex.split(meta.get('REPO', '')) != [str(repo)]:
        return
    n = max((int(p.name[8:]) for p in run.glob('started-*') if p.name[8:].isdigit()), default=0)
    if not n:
        return
    start = int(tail(run / f'started-{n}'))
    end = tail(run / f'end-{n}')
    pid = tail(run / f'pid-{n}')
    final = run / f'final-{n}.md'
    events = run / f'events-{n}.jsonl'
    rc = None
    if end:
        finished, rc = map(int, end.split())
    elif not pid and final.exists():  # legacy runs have no exit record
        finished = int(final.stat().st_mtime)
    else:
        finished = None
    live = False
    if not finished and pid.isdigit() and int(pid) > 0:
        try:
            os.kill(int(pid), 0)
            # Exclude PID reuse after an interrupted dispatch.
            birth = tail(run / f'process-{n}')
            actual = subprocess.run(['ps', '-p', pid, '-o', 'lstart='], text=True,
                                    capture_output=True, env=dict(os.environ, LC_ALL='C'))
            live = bool(birth and birth == actual.stdout.strip())
        except ProcessLookupError:
            pass
    last = finished or int((events if events.exists() else run / f'started-{n}').stat().st_mtime)
    if not history and not live and now - last > 300:
        return

    action, stop, error = activity(events)
    report = tail(final)
    if live:
        state, detail = '运行中', action or '等待输出'
    elif not finished:
        state, detail = '待核实', '无结束记录，请检查进程'
    elif rc:
        state, detail = '失败', {3: '超时', 6: '只读违规', 130: '中断'}.get(rc, f'退出码 {rc}')
    elif unsupported_model(meta['WORKER'], report, events):
        state, detail = '失败', '账号不支持该模型'
    elif str(error).startswith('Timed out after '):
        state, detail = '失败', '超时'
    elif error or stop != 'end_turn' or not report:
        state, detail = '待核实', error or (stop if stop != 'end_turn' else '缺少报告') or '无终态'
    else:
        state, detail = '已结束', '待验收' if rc == 0 else '旧记录，退出码未知'
    return {'n': n, 'rc': rc, 'live': live, 'finished': finished, 'last': last,
            'start': start, 'worker': meta['WORKER'], 'state': state, 'detail': detail}


def snapshot(run, repo, now, history):
    s = read_state(run, repo, now, history)
    if not s:
        return
    # 仅最新一轮且退出码 0 的验收标记生效；修订产生新轮次后自动回到待验收。
    marker = run / f"accepted-{s['n']}"
    if s['state'] == '已结束' and s['rc'] == 0 and not marker.is_symlink() and marker.is_file():
        s['state'], s['detail'] = '已验收', f'第 {s["n"]} 轮已验收'
    title = tail(run / 'title', 512)
    elapsed = max(0, (s['finished'] or (now if s['live'] else s['last'])) - s['start'])
    fields = (s['worker'], run.name, s['state'], f'{elapsed // 60:02}:{elapsed % 60:02}',
              f'{title} · {s["detail"]}' if title else str(s['detail']))
    return (not s['live'], -s['last'], fields)


def fit(text, width):
    result = ''
    for c in text:
        if not c.isprintable():
            c = ' '
        size = 2 if unicodedata.east_asian_width(c) in 'WF' else 1
        if size > width:
            break
        result += c
        width -= size
    return result + ' ' * width


def render(home, repo, history, interval):
    now = int(time.time())
    rows = []
    for run in (home / repo.name).glob('*'):
        if run.is_symlink() or not run.is_dir():
            continue
        try:
            row = snapshot(run, repo, now, history)
            if row:
                rows.append(row)
        except (OSError, ValueError, KeyError, OverflowError):
            continue  # a task may be created or rolled back during a scan
    cols = shutil.get_terminal_size().columns if sys.stdout.isatty() else 120
    task_width = max([12] + [len(r[2][1]) for r in rows])
    widths = [7, min(task_width, max(12, cols // 3)), 7, 7]
    widths.append(max(10, cols - sum(widths) - 9))
    header = ('WORKER', 'TASK', 'STATUS', 'ELAPSED', 'ACTIVITY')
    lines = [f'{repo.name}  ·  {time.strftime("%H:%M:%S")}  ·  {len(rows)} 个任务']
    if rows:
        counts = Counter(r[2][2] for r in rows)
        lines.append('  ·  '.join(f'{key} {counts[key]}' for key in
                                 ('运行中', '已验收', '已结束', '失败', '待核实') if counts[key]))
    for row in [header] + [r[2] for r in sorted(rows)]:
        if len(row[1]) > widths[1]:
            suffix = widths[1] // 3
            short = row[1][:widths[1] - suffix - 3] + '...' + row[1][-suffix:]
            row = (row[0], short, *row[2:])
        lines.append('  '.join(fit(v, w) for v, w in zip(row, widths)).rstrip())
    if not rows:
        lines.append('暂无任务' if history else '暂无活动或最近结束的任务，使用 --all 查看历史')
    if interval:
        lines.append(f'每 {interval} 秒刷新 · Ctrl+C 退出查看')
    return '\n'.join(lines)


def die(msg, code=2):
    print(f'dispatch_monitor: {msg}', file=sys.stderr)
    raise SystemExit(code)


def accept(home, repo, task):
    # 与 acpx-dispatch run 的任务名规则一致；先于任何路径拼接，杜绝 .. 等路径穿越。
    if not re.fullmatch(r'[a-z0-9][a-z0-9._-]*', task):
        die(f'非法任务名: {task}（只能用小写字母、数字、. _ -）')
    run = home / repo.name / task
    if run.is_symlink() or not run.is_dir():
        die(f'找不到任务记录: {run}')
    try:
        state = read_state(run, repo, int(time.time()), True)
        if not state:
            die(f'任务 {task} 不属于当前仓库或尚未开始')
        n = state['n']
        if state['state'] != '已结束' or state['rc'] != 0:
            die(f'不能验收 {task} 第 {n} 轮，{state["detail"]}', 1)
        marker = run / f'accepted-{n}'
        try:
            marker.touch(exist_ok=False)
        except FileExistsError:
            if marker.is_symlink() or not marker.is_file():
                die(f'非法验收标记: {marker}')
    except (OSError, ValueError, KeyError, OverflowError) as exc:
        die(f'验收记录异常: {exc}')
    print(f'已验收 {task} 第 {n} 轮: {marker}')


def main():
    home, command = sys.argv[1:3]
    parser = argparse.ArgumentParser(prog=f'acpx-dispatch {command}')
    parser.add_argument('--repo', default='.')
    if command == 'accept':
        parser.add_argument('task', help='任务名')
    else:
        parser.add_argument('--all', action='store_true', help='包含历史任务')
    if command == 'watch':
        parser.add_argument('--interval', type=int, default=3, help='刷新间隔（正整数秒）')
    args = parser.parse_args(sys.argv[3:])
    interval = getattr(args, 'interval', None)
    if interval is not None and interval < 1:
        parser.error('--interval 必须为正整数')
    git = subprocess.run(['git', '-C', args.repo, 'rev-parse', '--show-toplevel'],
                         capture_output=True, text=True)
    if git.returncode:
        parser.error(f'不是 git 仓库: {args.repo}')
    repo = Path(git.stdout.rstrip('\n'))
    if command == 'accept':
        accept(Path(home), repo, args.task)
        return
    refresh = '\033[H\033[2J' if interval and sys.stdout.isatty() else ''
    while True:
        print(refresh + render(Path(home), repo, args.all, interval), flush=True)
        if not interval:
            break
        time.sleep(interval)


if __name__ == '__main__':
    try:
        main()
    except (KeyboardInterrupt, BrokenPipeError):
        pass
