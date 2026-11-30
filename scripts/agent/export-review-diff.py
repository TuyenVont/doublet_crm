#!/usr/bin/env python3
"""Export an explicit reviewed file manifest, without touching Git index/worktree."""
import os
import pathlib
import subprocess
import sys


def git(*args, ok=(0,)):
    p = subprocess.run(['git', '--literal-pathspecs', *args], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if p.returncode not in ok:
        raise RuntimeError(p.stderr.decode(errors='replace').strip() or f'git failed: {p.returncode}')
    return p.stdout


def main():
    if len(sys.argv) < 4:
        raise ValueError('Usage: export-review-diff.py BASE /tmp/review.diff PATH... (explicit file paths only)')
    root = pathlib.Path(os.fsdecode(git('rev-parse', '--show-toplevel').strip())).resolve()
    os.chdir(root)
    base = git('rev-parse', '--verify', '--end-of-options', sys.argv[1] + '^{commit}').decode().strip()
    out = pathlib.Path(sys.argv[2]).expanduser().resolve()
    if out == root or root in out.parents or out.exists():
        raise ValueError('Choose a new output file outside the repo; existing files are not overwritten')
    paths = list(dict.fromkeys(sys.argv[3:]))
    allowed_suffix = {'.py','.vue','.js','.mjs','.ts','.tsx','.jsx','.json','.md','.txt','.css','.scss','.html','.yaml','.yml','.sh','.toml','.cfg','.ini'}
    for p in paths:
        q = pathlib.PurePosixPath(p)
        if q.is_absolute() or '..' in q.parts or str(q) != p or p.startswith('-') or ':' in p or '\n' in p:
            raise ValueError(f'Invalid repo-relative file path: {p!r}')
        if any(x.lower() in {'.git','node_modules','graphify-out','dist','build','__pycache__','assets','sites','logs','.env','secrets','credentials'} for x in q.parts):
            raise ValueError(f'Excluded path: {p}')
        if q.name.lower() in {'site_config.json','common_site_config.json','package-lock.json','yarn.lock','pnpm-lock.yaml'} or q.name.startswith('.env'):
            raise ValueError(f'Excluded config/lock path (review separately): {p}')
        if q.suffix.lower() not in allowed_suffix and q.name not in {'.gitignore','AGENTS.md'}:
            raise ValueError(f'Non-source file (review separately): {p}')
        f = root / p
        if f.exists() and (not f.is_file() or f.is_symlink() or not f.resolve().is_relative_to(root) or f.stat().st_size > 2_000_000):
            raise ValueError(f'Unsafe or oversized path: {p}')
        if f.is_symlink():
            raise ValueError(f'Symlink not supported: {p}')
    changed = {os.fsdecode(x) for x in git('diff','--name-only','-z','--no-renames',base,'--').split(b'\0') if x}
    untracked = {os.fsdecode(x) for x in git('ls-files','--others','--exclude-standard','-z').split(b'\0') if x}
    missing = set(paths) - changed - untracked
    if missing:
        raise ValueError('Not changed or untracked: ' + ', '.join(sorted(missing)))
    tracked = [p for p in paths if p in changed]
    chunks = [git('diff','--no-ext-diff','--no-textconv','--no-renames',base,'--',*tracked)] if tracked else []
    for p in paths:
        if p in untracked and p not in changed:
            chunks.append(git('diff','--no-index','--no-ext-diff','--no-textconv','--','/dev/null',p,ok=(0,1)))
    data = b''.join(chunks)
    if not data or len(data) > 5_000_000 or b'Binary files ' in data or b'GIT binary patch' in data:
        raise ValueError('Empty, binary or oversized diff; narrow scope and review separately')
    with out.open('xb') as f:
        f.write(data)
    print(f'Exported {len(paths)} explicit paths, {len(data)} bytes: {out}')
    print('Excluded changed/untracked paths:', len((changed | untracked)-set(paths)))
    print('Review diff for secrets and unrelated hunks before sharing; this is not a secret scanner.')


if __name__ == '__main__':
    try:
        main()
    except (ValueError, RuntimeError, OSError) as e:
        print(f'ERROR: {e}', file=sys.stderr)
        sys.exit(2)
