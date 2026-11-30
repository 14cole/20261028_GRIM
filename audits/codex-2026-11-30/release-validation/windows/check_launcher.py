"""Observe a visible GRIM window started by the distribution's Windows batch launcher."""
import argparse
import ctypes
from ctypes import wintypes
import json
import os
from pathlib import Path
import sys
import time
import traceback
import uuid


def run(repo, record):
    import psutil
    import win32api
    import win32con
    import win32event
    import win32gui
    import win32job
    import win32process

    launcher = repo / 'Launch_GRIM.bat'
    entry = repo / 'GRIM_Backend' / 'run_gui.py'
    pythonw = repo / '.venv' / 'Scripts' / 'pythonw.exe'
    for required in (launcher, entry, pythonw):
        if not required.is_file():
            raise FileNotFoundError(required)

    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.IsProcessInJob.argtypes = [wintypes.HANDLE, wintypes.HANDLE, ctypes.POINTER(wintypes.BOOL)]
    kernel.IsProcessInJob.restype = wintypes.BOOL
    record['stage'] = 'create private Win32 job'
    job_name = 'GRIM-launcher-' + uuid.uuid4().hex
    job = win32job.CreateJobObject(None, job_name)
    try:
        record['stage'] = 'set job limits'
        limits = win32job.QueryInformationJobObject(job, win32job.JobObjectExtendedLimitInformation)
        limits['BasicLimitInformation']['LimitFlags'] |= win32job.JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        win32job.SetInformationJobObject(job, win32job.JobObjectExtendedLimitInformation, limits)
        env = dict(os.environ, QT_QPA_PLATFORM='windows')
        shell = env['COMSPEC']
        # The suspended cmd cannot start its children until it belongs to our private job.
        # Use the known filename with the checkout as cwd so repo paths need no cmd escaping.
        flags = 0x4 | 0x08000000  # CREATE_SUSPENDED | CREATE_NO_WINDOW
        record['stage'] = 'create batch process'
        process, thread, launcher_pid, _ = win32process.CreateProcess(
            shell, 'cmd.exe /d /c Launch_GRIM.bat', None, None, False, flags,
            env, str(repo), win32process.STARTUPINFO())
        try:
            record['launcher_pid'] = launcher_pid
            record['stage'] = 'assign suspended launcher to job'
            try:
                win32job.AssignProcessToJobObject(job, process)
            except Exception:
                win32api.TerminateProcess(process, 1)
                raise
            record['stage'] = 'discover native main window'
            started = time.monotonic()
            win32process.ResumeThread(thread)
            window = None
            matched = None

            def examine(hwnd, found):
                if not win32gui.IsWindowVisible(hwnd) or win32gui.GetWindowText(hwnd) != 'GRIM':
                    return True
                _, pid = win32process.GetWindowThreadProcessId(hwnd)
                try:
                    owner_handle = win32api.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
                except OSError:
                    return True
                try:
                    member = wintypes.BOOL()
                    if not kernel.IsProcessInJob(int(owner_handle), int(job), ctypes.byref(member)) or not member.value:
                        return True
                finally:
                    owner_handle.Close()
                try:
                    owner = psutil.Process(pid)
                    args = owner.cmdline()
                    if owner.name().lower() == 'pythonw.exe' and any(Path(arg) == entry for arg in args[1:]):
                        found.append((hwnd, owner))
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass
                return True

            while time.monotonic() - started < 120:
                found = []
                win32gui.EnumWindows(examine, found)
                if found:
                    window, matched = found[0]
                    break
                if win32event.WaitForSingleObject(process, 0) == win32event.WAIT_OBJECT_0:
                    result = win32process.GetExitCodeProcess(process)
                    if result:
                        raise RuntimeError(f'Launch_GRIM.bat exited with {result}')
                time.sleep(0.15)
            if window is None:
                raise TimeoutError('No top-level visible GRIM window belonging to this launch appeared in 120 s')
            if win32event.WaitForSingleObject(process, 10000) != win32event.WAIT_OBJECT_0:
                raise RuntimeError('Batch launcher stayed running')
            record.update(launcher_exit_code=win32process.GetExitCodeProcess(process),
                          gui_pid=matched.pid, gui_command=matched.cmdline(), window_title=win32gui.GetWindowText(window),
                          window_class=win32gui.GetClassName(window), window_rect=list(win32gui.GetWindowRect(window)),
                          time_to_visible_s=time.monotonic() - started)
            if record['launcher_exit_code'] != 0:
                raise RuntimeError(f"Batch launcher exited with {record['launcher_exit_code']}")
            record['stage'] = 'close main window'
            # Let the four-second shipping splash finish before closing the main window.
            time.sleep(4.5)
            if not win32gui.IsWindowVisible(window) or win32process.GetWindowThreadProcessId(window)[1] != matched.pid:
                raise RuntimeError('Main window disappeared before close')
            owner_handle = win32api.OpenProcess(0x00101000, False, matched.pid)  # SYNCHRONIZE | QUERY_LIMITED_INFORMATION
            try:
                win32gui.PostMessage(window, win32con.WM_CLOSE, 0, 0)
                if win32event.WaitForSingleObject(owner_handle, 30000) != win32event.WAIT_OBJECT_0:
                    raise TimeoutError('GRIM did not exit after WM_CLOSE')
                record['gui_exit_code'] = win32process.GetExitCodeProcess(owner_handle)
                record['passed'] = record['gui_exit_code'] == 0
                record['stage'] = 'done'
            finally:
                owner_handle.Close()
        finally:
            thread.Close()
            process.Close()
    finally:
        # On failure or timeout this only cleans up descendants of our suspended launcher.
        job.Close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path, help='Result JSON path')
    args = parser.parse_args()
    if sys.platform != 'win32':
        parser.error('Windows is required to observe a native Win32 window.')
    result = {'passed': False, 'launcher': 'Launch_GRIM.bat', 'qt_platform': 'windows'}
    try:
        run(args.repo.resolve(), result)
    except Exception as exc:
        result['error'] = repr(exc)
        result['traceback'] = traceback.format_exc()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result, indent=2))
    sys.exit(0 if result['passed'] else 1)
