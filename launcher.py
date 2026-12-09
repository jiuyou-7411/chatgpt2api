"""桌面客户端入口：后台起本地服务，前台用原生窗口打开控制台。

源码运行：python launcher.py
打包运行：ChatGPT2API.exe
"""

from __future__ import annotations

import ctypes
import json
import os
import secrets
import socket
import sys
import threading
import time
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path

APP_NAME = "ChatGPT2API"
HOST = "127.0.0.1"
DEFAULT_PORT = 3000
STARTUP_TIMEOUT_SECS = 90.0


def app_root() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


ROOT = app_root()


def _message_box(text: str, title: str = APP_NAME, flags: int = 0x40) -> None:
    try:
        ctypes.windll.user32.MessageBoxW(None, text, title, flags)
    except Exception:
        print(f"[{title}] {text}")


def _redirect_output_to_log(data_dir: Path) -> None:
    """窗口模式没有控制台，把 stdout/stderr 落到 data/logs/app.log。"""
    if sys.stdout is not None and sys.stderr is not None:
        return
    log_dir = data_dir / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    stream = open(log_dir / "app.log", "a", encoding="utf-8", buffering=1)
    sys.stdout = stream
    sys.stderr = stream


def prepare_environment() -> None:
    data_dir = ROOT / "data"
    data_dir.mkdir(parents=True, exist_ok=True)

    # tiktoken 词表默认要联网下载；打包时已缓存，这里指过去，断网也能用。
    for candidate in (
        ROOT / "_internal" / "tiktoken_cache",
        Path(getattr(sys, "_MEIPASS", ROOT)) / "tiktoken_cache",
    ):
        if candidate.is_dir():
            os.environ.setdefault("TIKTOKEN_CACHE_DIR", str(candidate))
            break

    _redirect_output_to_log(data_dir)


def ensure_config() -> tuple[str, bool]:
    """确保 config.json 里有管理密钥，返回 (密钥, 是否首次生成)。"""
    config_path = ROOT / "config.json"
    env_key = str(os.getenv("CHATGPT2API_AUTH_KEY", "") or "").strip()

    if config_path.exists():
        try:
            saved = json.loads(config_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            saved = {}
        key = str(saved.get("auth-key") or "").strip()
        if key:
            return key, False

    key = env_key or secrets.token_urlsafe(24)
    config_path.write_text(
        json.dumps({"auth-key": key}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return key, True


def write_key_file(key: str, port: int) -> None:
    """密钥文件里带上真实端口，端口自动顺延时地址不会写错。"""
    key_file = ROOT / "data" / "first-run-key.txt"
    content = (
        "ChatGPT2API 管理密钥（仅保存在本机，不要发给任何人）\n"
        f"管理密钥: {key}\n"
        f"控制台地址: http://{HOST}:{port}\n"
    )
    if key_file.exists() and key_file.read_text(encoding="utf-8") == content:
        return
    key_file.write_text(content, encoding="utf-8")


def pick_port(preferred: int) -> int:
    candidates = [preferred, *range(preferred + 1, preferred + 20)]
    for port in candidates:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                sock.bind((HOST, port))
            except OSError:
                continue
            return port
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind((HOST, 0))
        return int(sock.getsockname()[1])


def wait_until_ready(url: str, timeout: float = STARTUP_TIMEOUT_SECS) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(f"{url}/version", timeout=2) as response:
                if response.status == 200:
                    return True
        except (urllib.error.URLError, OSError, TimeoutError):
            time.sleep(0.25)
    return False


def run_server(app, port: int, holder: dict[str, object]) -> None:
    import uvicorn

    config = uvicorn.Config(
        app,
        host=HOST,
        port=port,
        log_level="info",
        access_log=False,
        lifespan="on",
    )
    server = uvicorn.Server(config)
    holder["server"] = server
    try:
        server.run()
    except BaseException as exc:  # 线程内异常必须记录，否则窗口会莫名卡住
        holder["error"] = exc
        raise


def parse_port(argv: list[str]) -> int:
    for index, item in enumerate(argv):
        if item == "--port" and index + 1 < len(argv):
            try:
                return int(argv[index + 1])
            except ValueError:
                break
        if item.startswith("--port="):
            try:
                return int(item.split("=", 1)[1])
            except ValueError:
                break
    try:
        return int(str(os.getenv("CHATGPT2API_PORT", DEFAULT_PORT) or DEFAULT_PORT))
    except ValueError:
        return DEFAULT_PORT


def wants_headless(argv: list[str]) -> bool:
    return "--headless" in argv or "--no-window" in argv


def main() -> int:
    prepare_environment()
    key, first_run = ensure_config()
    port = pick_port(parse_port(sys.argv[1:]))
    url = f"http://{HOST}:{port}"
    write_key_file(key, port)
    first_run_key = key if first_run else None

    from api import create_app

    app = create_app()
    holder: dict[str, object] = {}
    thread = threading.Thread(
        target=run_server,
        args=(app, port, holder),
        name="chatgpt2api-server",
        daemon=True,
    )
    thread.start()

    if not wait_until_ready(url):
        error = holder.get("error")
        detail = f"\n\n错误信息：{error}" if error else ""
        _message_box(
            f"服务启动失败，端口 {port} 未能就绪。{detail}\n\n"
            f"日志：{ROOT / 'data' / 'logs' / 'app.log'}",
            flags=0x10,
        )
        return 1

    headless = wants_headless(sys.argv[1:])

    if first_run_key and not headless:
        _message_box(
            "首次启动，已生成管理密钥：\n\n"
            f"{first_run_key}\n\n"
            "密钥只保存在本机，已写入 data\\first-run-key.txt。\n"
            "不要发给任何人，也不要截图上传。",
        )

    if headless:
        if first_run_key:
            print(f"首次启动管理密钥：{first_run_key}")
        print(f"{APP_NAME} 已启动：{url}")
        print(f"管理密钥文件：{ROOT / 'data' / 'first-run-key.txt'}")
        print("按 Ctrl+C 停止。")
        try:
            while thread.is_alive():
                time.sleep(0.5)
        except KeyboardInterrupt:
            pass
        finally:
            server = holder.get("server")
            if server is not None:
                server.should_exit = True
            thread.join(timeout=8.0)
        return 0

    exit_code = 0
    try:
        import webview

        webview.create_window(
            f"{APP_NAME}  ·  {url}",
            url,
            width=1440,
            height=920,
            min_size=(1000, 640),
        )
        webview.start(
            private_mode=False,
            storage_path=str(ROOT / "data" / "webview"),
        )
    except Exception as exc:
        webbrowser.open(url)
        _message_box(
            "内置窗口不可用（通常是缺少 WebView2 运行时），"
            "已改用系统浏览器打开控制台。\n\n"
            f"地址：{url}\n"
            f"原因：{exc}\n\n"
            "关闭本提示后服务继续在后台运行，结束程序请用任务管理器。",
            flags=0x30,
        )
        while thread.is_alive():
            time.sleep(1.0)
        exit_code = 1
    finally:
        server = holder.get("server")
        if server is not None:
            server.should_exit = True
        thread.join(timeout=8.0)
    return exit_code


if __name__ == "__main__":
    import multiprocessing

    multiprocessing.freeze_support()
    raise SystemExit(main())
