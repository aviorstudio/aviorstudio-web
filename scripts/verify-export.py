"""Build and check the Astro export against the current checkout."""

import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile


OUTPUT = Path('dist')
EVIDENCE = Path('.artifacts/verification')


def sha256(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def input_identity():
    revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True, timeout=30).strip()
    names = subprocess.check_output(['git', 'ls-files', '-z', '--cached', '--others', '--exclude-standard'], timeout=30)
    inputs = {}
    for name in set(names.split(b'\0')) - {b''}:
        path = Path(os.fsdecode(name))
        if path.is_symlink():
            inputs[str(path)] = {'link': os.readlink(path)}
        elif path.is_file():
            inputs[str(path)] = {'sha256': sha256(path), 'executable': bool(path.stat().st_mode & 0o111)}
        else:
            inputs[str(path)] = None
    content = json.dumps(inputs, sort_keys=True, separators=(',', ':')).encode()
    return {'source_commit': revision, 'input_sha256': hashlib.sha256(content).hexdigest()}


def export_files():
    if OUTPUT.is_symlink() or not OUTPUT.is_dir():
        raise ValueError('Astro must produce a regular dist directory')
    files = {}
    for path in OUTPUT.rglob('*'):
        if path.is_symlink() or not (path.is_dir() or path.is_file()):
            raise ValueError(f'Unsupported export entry: {path}')
        if path.is_file():
            files[str(path.relative_to(OUTPUT))] = sha256(path)
    if not files:
        raise ValueError('Astro produced an empty export')
    return files


def record(path, value):
    with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=EVIDENCE, delete=False) as handle:
        temporary = Path(handle.name)
        try:
            json.dump(value, handle, indent=2, sort_keys=True)
            handle.write('\n')
            handle.close()
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)


def verify(operation):
    if operation == 'clean':
        subprocess.run(['akros', 'clean', str(OUTPUT), '.astro', str(EVIDENCE)], check=True)
        return
    if any(path.is_symlink() for path in (EVIDENCE, EVIDENCE.parent)):
        raise ValueError('Verification evidence must remain in this checkout')
    EVIDENCE.mkdir(mode=0o700, parents=True, exist_ok=True)
    build = EVIDENCE / 'build.json'
    tested = EVIDENCE / 'artifact-check.json'
    tested.unlink(missing_ok=True)
    source = input_identity()
    if operation == 'build':
        build.unlink(missing_ok=True)
        if os.environ.get('BUILD_VARIANT', 'production') != 'production':
            raise ValueError('The static export requires the production build variant')
        subprocess.run(['akros', 'clean', str(OUTPUT)], check=True)
        subprocess.run(['bun', 'run', 'build'], check=True)
        if input_identity() != source:
            raise ValueError('Astro build changed the source inputs')
        record(build, {**source, 'files': export_files()})
        return

    if build.is_symlink() or not build.is_file():
        raise ValueError('Run the current checkout build before testing the Astro export')
    expected = json.loads(build.read_text(encoding='utf-8'))
    if expected != {**source, 'files': export_files()}:
        raise ValueError('Astro export no longer matches the recorded build')
    subprocess.run([sys.executable, '-I', '-B', 'tests/check-output.py'], check=True)
    subprocess.run([sys.executable, '-I', '-B', 'scripts/site-contract.py', str(OUTPUT),
                    '--budget', 'scripts/site-budget.toml'], check=True)
    if input_identity() != source or export_files() != expected['files']:
        raise ValueError('Source or export changed during validation')
    record(tested, expected)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('operation', choices=('build', 'test', 'clean'))
    args = parser.parse_args()
    try:
        lease = subprocess.check_output(['git', 'rev-parse', '--git-path', 'studio-export.lock'],
                                        text=True, timeout=30).strip()
        fd = os.open(lease, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600)
        with os.fdopen(fd, 'a') as lock:
            info = os.fstat(lock.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
                raise ValueError('The build lease must be a private regular file owned by the checkout user')
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            verify(args.operation)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        parser.exit(1, str(error) + '\n')


if __name__ == '__main__':
    main()
