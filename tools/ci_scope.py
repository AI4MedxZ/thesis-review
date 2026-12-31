"""Classify the full diff, including deletions and both sides of renames."""
import os
from pathlib import PurePosixPath
import subprocess


def classify(event, paths):
    if event == 'release':
        return 'release'
    if event not in ('push', 'pull_request') or not paths:
        return 'code'
    for name in paths:
        p = PurePosixPath(name)
        if p.parts[0] == 'thesis-review':
            return 'code'  # SKILL.md and references affect reviewer behavior.
        if (p.suffix == '.md' or
                (p.parts[:2] == ('docs', 'media') and p.suffix in {'.svg', '.png', '.gif'})):
            continue
        return 'code'
    return 'docs'


def diff(event, before, head):
    if event not in ('push', 'pull_request') or not before.strip('0'):
        return []
    rev = before + ('...' if event == 'pull_request' else '..') + head
    try:
        files = subprocess.check_output(['git', 'diff', '--name-only', '--no-renames',
                                         '-z', rev, '--'])
    except subprocess.CalledProcessError:
        return []  # Missing history or force push. Run the full suite.
    return [os.fsdecode(p) for p in files.split(b'\0') if p]


if __name__ == '__main__':
    event = os.environ['GITHUB_EVENT_NAME']
    kind = classify(event, diff(event, os.getenv('BEFORE', ''), os.environ['HEAD_SHA']))
    print('Checks:', kind)
    with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as output:
        print('kind=' + kind, file=output)
