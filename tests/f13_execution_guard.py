"""Fail-closed Python acceptance boundary. Activate BEFORE importing the factory.

The audit hook survives monkeypatches and refuses production writes at the attempted
operation, rather than relying on cleanup. This is a test boundary, not an OS sandbox
for untrusted native programs. Only explicitly listed local child programs may run.
"""
from contextlib import contextmanager
import ipaddress
import os
from pathlib import Path
import sys
import shlex
import stat
import tempfile

_policy = None


def _inside(path, root):
    return Path(os.fsdecode(path)).absolute().resolve().is_relative_to(root)


def _audit(event, args):
    policy = _policy
    if policy is None:
        return
    roots, commands, violations = policy
    def write(path):
        if isinstance(path, int):
            if stat.S_ISFIFO(os.fstat(path).st_mode):
                return  # subprocess stdin/stdout pipes, never a disk file
            raise PermissionError('Unattributed writable descriptor in acceptance suite')
        if os.fsdecode(path).lower() in ('nul', r'\\.\nul', '/dev/null'):
            return
        if not any(_inside(path, root) for root in roots):
            violations.append({'event': event, 'path': os.fsdecode(path)})
            raise PermissionError('Acceptance write outside isolated roots: ' + os.fsdecode(path))
    if event == 'open':
        path, mode, flags = args
        if (mode and any(c in mode for c in 'wax+')) or flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND):
            write(path)
    elif event in ('os.remove', 'os.rmdir', 'os.mkdir', 'os.chmod', 'os.utime', 'os.truncate'):
        write(args[0])
    elif event in ('os.rename', 'os.link', 'os.symlink'):
        # Moving/hardlinking production files into a fixture is also a mutation.
        write(args[0]); write(args[1])
    elif event == 'socket.connect':
        address = args[1]
        try:
            allowed = ipaddress.ip_address(address[0]).is_loopback and address[1] not in (3900, 5050, 5055, 5056, 5058, 8787)
        except (ValueError, TypeError, IndexError):
            allowed = False
        if not allowed:
            frames = []
            frame = sys._getframe(1)
            while frame and len(frames) < 5:
                if 'yt-fabrica' in frame.f_code.co_filename:
                    frames.append(Path(frame.f_code.co_filename).name + ':' + str(frame.f_lineno))
                frame = frame.f_back
            violations.append({'event': event, 'reason': 'non-fixture network', 'address': str(address), 'callers': frames})
            raise PermissionError('Acceptance network outside ephemeral loopback fixture')
    elif event == 'socket.getaddrinfo':
        host = args[0]
        if host not in ('localhost', '127.0.0.1', '::1', None):
            try:
                allowed = ipaddress.ip_address(host).is_loopback
            except ValueError:
                allowed = False
            if not allowed:
                raise PermissionError('External DNS disabled in acceptance suite')
    elif event == 'subprocess.Popen':
        executable, argv, cwd, env = args
        if isinstance(argv, str):
            argv = [part.strip('"') for part in shlex.split(argv, posix=False)]
        argv = tuple(str(x) for x in argv)
        if not any(check(argv, cwd) for check in commands):
            violations.append({'event': event, 'executable': str(executable)})
            raise PermissionError('Child process not explicitly authorized by acceptance runner')
    elif event in ('os.system', 'os.exec', 'os.posix_spawn'):
        raise PermissionError('Shell execution disabled in acceptance suite')


sys.addaudithook(_audit)


@contextmanager
def execution_guard(root, *, child_commands=()):
    global _policy
    if _policy is not None:
        raise RuntimeError('Execution guard cannot be weakened by nesting')
    root = Path(root).resolve()
    root.mkdir(parents=True, exist_ok=True)
    previous = {key: os.environ.get(key) for key in ('TMP', 'TEMP', 'TMPDIR', 'PYTHONDONTWRITEBYTECODE', 'REINICIA_STUDIO_TOKEN')}
    old_temp = tempfile.tempdir
    for key in ('TMP', 'TEMP', 'TMPDIR'):
        os.environ[key] = str(root)
    os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
    os.environ['REINICIA_STUDIO_TOKEN'] = 'f13-acceptance-isolated-token-0000000000000000'
    tempfile.tempdir = str(root)
    violations = []
    _policy = ([root], tuple(child_commands), violations)
    try:
        yield violations
    finally:
        _policy = None
        tempfile.tempdir = old_temp
        for key, value in previous.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
