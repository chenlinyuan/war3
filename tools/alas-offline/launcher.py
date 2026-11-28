from __future__ import annotations

import os
import runpy
import subprocess
import sys
import traceback
from pathlib import Path


_LAUNCH_ARGS = tuple(sys.argv[1:])
_LAUNCH_EXE = Path(sys.executable).stem.casefold()
_WORKER_LAUNCH = bool(_LAUNCH_ARGS) or _LAUNCH_EXE.endswith(
    ("-worker", "-cli")
)
_ORIGINAL_POPEN = subprocess.Popen
_HIDDEN_SUBPROCESSES_INSTALLED = False


def ensure_console_streams() -> list[object]:
    """Provide text streams for windowed builds with no console handles."""
    streams = []
    for name in ("stdout", "stderr"):
        if getattr(sys, name) is not None:
            continue
        stream = open(
            os.devnull,
            "w",
            encoding="utf-8",
            errors="replace",
            buffering=1,
        )
        setattr(sys, name, stream)
        streams.append(stream)
    return streams


def bundle_root() -> Path:
    if hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS)
    return Path(__file__).resolve().parents[2]


def show_fatal(message: str) -> None:
    try:
        import ctypes
        ctypes.windll.user32.MessageBoxW(0, message, "ALAS 离线工具", 0x10)
    except Exception:
        pass
    if sys.stderr is not None:
        sys.stderr.write(message + "\n")


def hidden_process_options() -> dict[str, object]:
    """Return Windows options that suppress console windows for children."""
    if sys.platform != "win32":
        return {}
    startupinfo = subprocess.STARTUPINFO()
    startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    startupinfo.wShowWindow = subprocess.SW_HIDE
    return {
        "creationflags": getattr(subprocess, "CREATE_NO_WINDOW", 0),
        "startupinfo": startupinfo,
    }


def install_hidden_subprocess_defaults() -> None:
    """Make every descendant process of the tool silent by default."""
    global _HIDDEN_SUBPROCESSES_INSTALLED
    if sys.platform != "win32" or _HIDDEN_SUBPROCESSES_INSTALLED:
        return

    def hidden_popen(*args, **kwargs):
        creationflags = int(kwargs.get("creationflags") or 0)
        creationflags |= getattr(subprocess, "CREATE_NO_WINDOW", 0)
        kwargs["creationflags"] = creationflags
        startupinfo = kwargs.get("startupinfo")
        if startupinfo is None:
            startupinfo = subprocess.STARTUPINFO()
            kwargs["startupinfo"] = startupinfo
        startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        startupinfo.wShowWindow = subprocess.SW_HIDE
        return _ORIGINAL_POPEN(*args, **kwargs)

    subprocess.Popen = hidden_popen
    _HIDDEN_SUBPROCESSES_INSTALLED = True


def main() -> int:
    ensure_console_streams()
    install_hidden_subprocess_defaults()
    root = bundle_root()
    worker_args = sys.argv[1:]
    worker_mode = None
    if worker_args and worker_args[0].lower().endswith(".py"):
        worker_mode = "script"
        script = Path(worker_args[0]).resolve()
        script_args = worker_args
    elif worker_args and worker_args[0] == "-c" and len(worker_args) > 1:
        worker_mode = "code"
        script = root / "tools" / "alas-offline" / "alas_offline.py"
        script_args = ["-c", *worker_args[2:]]
        worker_code = worker_args[1]
    elif worker_args and worker_args[0] == "-m" and len(worker_args) > 1:
        worker_mode = "module"
        script = root / "tools" / "alas-offline" / "alas_offline.py"
        script_args = ["-m", *worker_args[1:]]
        worker_module = worker_args[1]
        worker_module_args = worker_args[2:]
    else:
        script = root / "tools" / "alas-offline" / "alas_offline.py"
        script_args = [str(script), *worker_args]
    if not script.is_file():
        raise FileNotFoundError(script)
    os.environ["ALAS_OFFLINE_HOME"] = str(script.parent)
    if getattr(sys, "frozen", False) and worker_mode is None:
        for folder in (root, root.parent):
            worker = folder / "ALAS-Offline-Worker.exe"
            if worker.is_file():
                os.environ["ALAS_WORKER_EXE"] = str(worker)
                break
    runtime_import_paths = []
    generated_config_dir = os.environ.get("ALAS_UNITIDS_DIR")
    if generated_config_dir:
        runtime_import_paths.append(generated_config_dir)
    sys.path[:0] = [
        *runtime_import_paths,
        str(script.parent),
        str(root / "tools" / "war3map-injector"),
        str(root / "tools" / "_devos-map-doctor" / "devos-map-doctor-main"),
    ]
    sys.argv = script_args
    if worker_mode == "code":
        exec(compile(worker_code, "<alas-worker-c>", "exec"),
             {"__name__": "__main__", "__file__": "<alas-worker-c>"})
        return 0
    if worker_mode == "module":
        sys.argv = [worker_module, *worker_module_args]
        runpy.run_module(worker_module, run_name="__main__", alter_sys=True)
        return 0
    runpy.run_path(str(script), run_name="__main__")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SystemExit:
        raise
    except Exception:
        detail = traceback.format_exc()
        if _WORKER_LAUNCH:
            # Worker/CLI failures must be reported by the parent process or
            # terminal. A GUI modal here can block subprocess completion and
            # is misleading because the GUI itself did start successfully.
            if sys.stderr is not None:
                sys.stderr.write(detail + "\n")
                sys.stderr.flush()
        else:
            show_fatal(
                "离线工具启动失败：\n\n"
                + detail
                + "\n请把此窗口内容反馈给我。"
            )
        raise SystemExit(1)
