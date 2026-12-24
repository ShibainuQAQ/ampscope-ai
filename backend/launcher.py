import errno
import socket
import time
import sys
from threading import Thread
from urllib.parse import urlsplit
from urllib.request import ProxyHandler, build_opener

import uvicorn
import webview

from app.core.config import settings
from app.main import app
from app.services import ai_credentials
from app.services.scope import scope
from app.services.llm_client import public_ai_error, verify_connection

HOST = "127.0.0.1"
FIRST_PORT = 18080
STARTUP_TIMEOUT = 30


class AiSettingsBridge:
    def __init__(self, base_url: str) -> None:
        self._origin = urlsplit(base_url).netloc
        self._window = None

    def instrument(self, action, args):
        url = urlsplit(self._window.get_current_url() or "")
        if settings.cloud_demo or url.scheme != "http" or url.netloc != self._origin:
            return {"error": "仅限本地桌面工作台"}
        return scope.call(action, args)

    def _call(self, operation, profile, *args):
        try:
            current = urlsplit(self._window.get_current_url() or "")
            if current.scheme != "http" or current.netloc != self._origin:
                return {"error": "请在 AmpScope AI 工作台内管理密钥。"}
            operation(profile, *args)
            return {"status": ai_credentials.status(profile)}
        except ai_credentials.ConfigurationError as exc:
            return {"error": str(exc)}
        except Exception as exc:
            message = public_ai_error(exc) if operation is verify_connection else (
                "无法更新系统凭据，请确认输入有效且钥匙串或凭据管理器可用。"
            )
            return {"error": message}

    def configure_ai(
        self,
        profile: str,
        model: str,
        key: str,
        base_url: str | None = None,
        protocol: str | None = None,
    ):
        return self._call(ai_credentials.configure, profile, model, key, base_url, protocol)

    def clear_ai_key(self, profile: str):
        return self._call(ai_credentials.clear, profile)

    def verify_ai_model(self, profile: str):
        return self._call(verify_connection, profile)


def bind_server_socket() -> socket.socket:
    listener = socket.socket()
    try:
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            listener.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        for port in range(FIRST_PORT, 65536):
            try:
                listener.bind((HOST, port))
            except OSError as exc:
                if exc.errno != errno.EADDRINUSE and getattr(exc, "winerror", None) not in (
                    10013,
                    10048,
                ):
                    raise
            else:
                return listener
        raise OSError("找不到可用的本地端口。")
    except BaseException:
        listener.close()
        raise


def wait_until_healthy(base_url: str, thread: Thread) -> None:
    opener = build_opener(ProxyHandler({}))
    deadline = time.monotonic() + STARTUP_TIMEOUT
    while thread.is_alive() and time.monotonic() < deadline:
        try:
            with opener.open(f"{base_url}/api/health", timeout=0.5) as response:
                if response.status == 200:
                    return
        except OSError:
            time.sleep(0.1)
    raise RuntimeError(f"服务启动失败或未通过健康检查：{base_url}/api/health")


def _check_window(bridge):
    window = bridge._window
    try:
        for attempt in range(100):
            if attempt in (3, 40, 95):
                print(window.evaluate_js("[document.readyState, document.body.innerText.slice(0, 150), typeof window.pywebview?.api?.instrument]"), flush=True)
            if window.evaluate_js("!!document.querySelector('.scope-title') && typeof window.pywebview?.api?.instrument === 'function'"):
                if bridge.instrument("connect", {"id": -1}).get("model") == "模拟":
                    frame = bridge.instrument("read", {"dual": True, "kind": "正弦", "scale": 0.001})
                    if len(frame.get("y", [])) == 1200:
                        print("AMPSCOPE_SMOKE_OK", flush=True)
                return
            time.sleep(0.25)
    finally:
        window.destroy()


def main() -> None:
    if not (settings.static_dir / "index.html").is_file():
        raise RuntimeError("缺少界面文件。请先运行 scripts/build_exe.ps1。")
    if sys.platform == "win32":
        from webview.platforms.winforms import is_chromium

        if not is_chromium:
            raise RuntimeError("请安装 Microsoft Edge WebView2 Runtime 后重新启动 AmpScope AI。")

    ai_credentials.desktop_enabled = True

    with bind_server_socket() as listener:
        port = listener.getsockname()[1]
        base_url = f"http://{HOST}:{port}"
        server = uvicorn.Server(
            uvicorn.Config(
                app, host=HOST, port=port, loop="asyncio", http="h11", ws="none", log_config=None
            )
        )
        thread = Thread(target=server.run, kwargs={"sockets": [listener]}, name="uvicorn")
        thread.start()
        try:
            wait_until_healthy(base_url, thread)
            webview.settings["ALLOW_DOWNLOADS"] = True
            bridge = AiSettingsBridge(base_url)
            bridge._window = webview.create_window(
                "AmpScope AI", base_url, width=1440, height=900, min_size=(760, 520),
                background_color="#F7F5F0", js_api=bridge,
            )
            if sys.platform.startswith("linux") and getattr(sys, "frozen", False):
                # Ubuntu 24.04 supplies the matching CPython 3.12 GI bindings.
                sys.path.append("/usr/lib/python3/dist-packages")
            gui = {"darwin": "cocoa", "win32": "edgechromium"}.get(sys.platform, "gtk")
            if "--smoke-test" in sys.argv:
                webview.start(_check_window, bridge, gui=gui)
            else:
                webview.start(gui=gui)
        except KeyboardInterrupt:
            pass
        finally:
            scope.call("close", {})
            server.should_exit = True
            thread.join()


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        if sys.platform != "win32":
            raise
        from ctypes import windll
        windll.user32.MessageBoxW(None, str(exc), "AmpScope AI", 0x10)
        raise SystemExit(1) from exc

