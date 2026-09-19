"""Persistent, allowlisted background synchronization for the local workbench.

The runner survives API reloads. An exclusive file lock covers web-launched
jobs across API processes. CLI invocations do not participate in this lock.
"""
import json
import os
import subprocess
import sys
import threading
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
JOB_DIR = ROOT / "logs" / "sync_jobs"
LOCK = JOB_DIR / "active.lock"
GUARD = threading.Lock()
COMMANDS = {
    "daily": ["--daily"],
    "full": ["--stock_basic", "--stock_company", "--industry", "--index_member", "--daily", "--finance", "--fina_indicator", "--dividend", "--fina_audit", "--fina_mainbz", "--mainbz_types", "P,D,I", "--workers", "1"],
}


@contextmanager
def launch_mutex():
    # OS locks are released on crashes. Support both Windows and POSIX.
    JOB_DIR.mkdir(parents=True, exist_ok=True)
    with GUARD, (JOB_DIR / "launch.lock").open("a+b") as handle:
        if os.name == "nt":
            import msvcrt
            handle.seek(0)
            if not handle.read(1):
                handle.write(b"0")
                handle.flush()
            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
        try:
            yield
        finally:
            if os.name == "nt":
                handle.seek(0)
                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)

def now():
    return datetime.now(timezone.utc).isoformat()

def write_state(state):
    target = JOB_DIR / f"{state['id']}.json"
    temp = target.with_suffix(f".{os.getpid()}.tmp")
    temp.write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")
    temp.replace(target)

def alive(pid):
    if os.name == "nt":
        # os.kill(pid, 0) is not a harmless existence probe on Windows.
        import ctypes
        from ctypes import wintypes
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        kernel.OpenProcess.restype = wintypes.HANDLE
        kernel.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
        kernel.CloseHandle.argtypes = [wintypes.HANDLE]
        handle = kernel.OpenProcess(0x1000, False, pid)
        if not handle:
            return ctypes.get_last_error() == 5
        try:
            code = wintypes.DWORD()
            return bool(kernel.GetExitCodeProcess(handle, ctypes.byref(code))) and code.value == 259
        finally:
            kernel.CloseHandle(handle)
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True

def get_jobs():
    if not JOB_DIR.exists():
        return []
    jobs = []
    for p in sorted(JOB_DIR.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True)[:20]:
        state = json.loads(p.read_text(encoding="utf-8"))
        if state["status"] in {"starting", "running"} and state["pid"] and not alive(state["pid"]):
            state.update(status="interrupted", finishedAt=now())
        log = JOB_DIR / f"{state['id']}.log"
        state["log"] = ""
        if log.exists():
            with log.open("rb") as f:
                f.seek(max(0, log.stat().st_size - 24000))
                state["log"] = f.read().decode("utf-8", errors="replace")
        jobs.append(state)
    return jobs

def reap_job(process, job_id):
    # Reap the detached runner while the API is alive so a crashed runner
    # cannot stay a zombie PID and permanently block subsequent jobs.
    code = process.wait()
    with launch_mutex():
        target = JOB_DIR / f"{job_id}.json"
        state = json.loads(target.read_text())
        if state["status"] in {"starting", "running"}:
            state.update(status="interrupted", exitCode=code, finishedAt=now())
            write_state(state)
        if LOCK.exists() and json.loads(LOCK.read_text())["id"] == job_id:
            LOCK.unlink()

def start_job(mode):
    if mode not in COMMANDS:
        raise ValueError("Unsupported sync mode")
    JOB_DIR.mkdir(parents=True, exist_ok=True)
    with launch_mutex():
        # Acquiring O_EXCL is the cross-process boundary. A live owner's lock
        # cannot be removed by another API process.
        for attempt in range(2):
            try:
                fd = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
                break
            except FileExistsError:
                try:
                    owner = json.loads(LOCK.read_text())
                except (ValueError, FileNotFoundError):
                    raise RuntimeError("同步任务正在启动，请稍后刷新")
                if alive(owner["pid"]):
                    raise RuntimeError("已有同步任务运行中")
                # All launchers serialize this recovery under launch_mutex.
                LOCK.unlink(missing_ok=True)
        else:
            raise RuntimeError("同步任务正在启动")
        job_id = uuid.uuid4().hex
        with os.fdopen(fd, "w") as f:
            json.dump({"id": job_id, "pid": os.getpid()}, f)
        state = {"id": job_id, "mode": mode, "status": "starting", "startedAt": now(), "finishedAt": None, "exitCode": None, "pid": None}
        write_state(state)
        try:
            with (JOB_DIR / f"{job_id}.log").open("ab") as log:
                process = subprocess.Popen([sys.executable, "-u", "-m", "app.service.sync_jobs", job_id], cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
            state["pid"] = process.pid
            write_state(state)
            LOCK.write_text(json.dumps({"id": job_id, "pid": process.pid}))
            threading.Thread(target=reap_job, args=(process, job_id), daemon=True).start()
            return state
        except Exception:
            state.update(status="failed", finishedAt=now())
            write_state(state)
            LOCK.unlink(missing_ok=True)
            raise

def run_job(job_id):
    state = json.loads((JOB_DIR / f"{job_id}.json").read_text())
    state.update(status="running", pid=os.getpid())
    with launch_mutex():
        LOCK.write_text(json.dumps({"id": job_id, "pid": os.getpid()}))
        write_state(state)
    try:
        env = dict(os.environ, PYTHONUNBUFFERED="1")
        # The desktop/API process may have been started from a shell carrying an
        # old token. Pydantic gives process variables precedence over `.env`, so
        # remove only this credential and let each fresh worker load the project
        # configuration from ROOT/.env.
        env.pop("TUSHARE_TOKEN", None)
        result = subprocess.run([sys.executable, "-u", "-m", "app.worker.sync", *COMMANDS[state["mode"]]], cwd=ROOT, env=env)
        # Existing workers catch some per-stock failures, so zero exit status
        # only confirms process completion, not complete dataset coverage.
        state.update(status="completed" if result.returncode == 0 else "failed", exitCode=result.returncode)
        if result.returncode != 0:
            log_path = JOB_DIR / f"{job_id}.log"
            tail = log_path.read_text(encoding="utf-8", errors="replace")[-8000:]
            if "您的token不对" in tail:
                print(
                    "\n同步诊断：Tushare 服务端拒绝了当前 TUSHARE_TOKEN。"
                    "请在项目 .env 更新凭据后重新启动任务；网页任务会新建进程读取配置。"
                    "请勿把 token 粘贴到日志或页面。",
                    flush=True,
                )
    except Exception as exc:
        print(f"同步进程无法运行: {type(exc).__name__}", flush=True)
        state.update(status="failed")
    finally:
        state["finishedAt"] = now()
        with launch_mutex():
            write_state(state)
            if LOCK.exists() and json.loads(LOCK.read_text())["id"] == job_id:
                LOCK.unlink()

if __name__ == "__main__":
    run_job(sys.argv[1])
