"""Regression checks for the actual Windows sharing failure in stage 4."""
import ctypes
from ctypes import wintypes
import json
import os
from pathlib import Path
import sys
import tempfile
import threading
import traceback
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import f13_context
from media_tools import atomic_write_json


class DossierSharingTests(unittest.TestCase):
    @unittest.skipUnless(os.name == 'nt', 'Windows sharing semantics')
    def test_real_windows_sharing_violation_is_retried_without_defaulting(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary)/'expediente.json'
            atomic_write_json(str(path), {'preserved': 'narration/audio/budget'})
            kernel = ctypes.WinDLL('kernel32', use_last_error=True)
            kernel.CreateFileW.argtypes = [wintypes.LPCWSTR,wintypes.DWORD,wintypes.DWORD,
                ctypes.c_void_p,wintypes.DWORD,wintypes.DWORD,wintypes.HANDLE]
            kernel.CreateFileW.restype = wintypes.HANDLE
            kernel.CloseHandle.argtypes = [wintypes.HANDLE]
            handle = kernel.CreateFileW(str(path), 0x80000000, 0, None, 3, 0x80, None)
            self.assertNotEqual(handle, ctypes.c_void_p(-1).value)
            try:
                try:
                    path.read_text(encoding='utf-8')  # the old reader, under a real conflicting handle
                    self.fail('Expected actual Windows PermissionError')
                except PermissionError as exc:
                    self.assertEqual(exc.errno, 13)
                    output = Path(__file__).resolve().parents[1]/'work/f13_permission_recovery_232714'
                    output.mkdir(exist_ok=True)
                    (output/'reproduced_sharing_traceback.txt').write_text(traceback.format_exc(),encoding='utf-8')
                timer = threading.Timer(.15, lambda: kernel.CloseHandle(handle))
                timer.start()
                self.assertEqual(f13_context.read(path), {'preserved': 'narration/audio/budget'})
                timer.join()
                handle = None
            finally:
                if handle:
                    kernel.CloseHandle(handle)

    def test_readers_and_atomic_writers_share_dossier_ownership(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary)/'expediente.json'
            atomic_write_json(str(path), {'revision': 0})
            errors = []
            def writer():
                try:
                    for i in range(100):
                        atomic_write_json(str(path), {'revision': i})
                except Exception as exc:
                    errors.append(exc)
            worker = threading.Thread(target=writer)
            worker.start()
            for _ in range(200):
                self.assertIn('revision', f13_context.read(path))
            worker.join()
            self.assertFalse(errors)
            self.assertEqual(json.loads(path.read_text())['revision'], 99)


if __name__ == '__main__':
    unittest.main()
