import errno
import socket
import time
from ctypes import windll
from threading import Thread
from urllib.parse import urlsplit
from urllib.request import ProxyHandler, build_opener

import uvicorn
import webview

from app.core.config import settings
from app.main import app
from app.services import kimi_credentials
from app.services.llm_client import public_kimi_error, test_kimi_connection

HOST = "127.0.0.1"
FIRST_PORT = 18080
STARTUP_TIMEOUT = 30


class KimiSettingsBridge:
    def __init__(self, base_url: str) -> None:
        self._origin = urlsplit(base_url).netloc
        self._window = None

    def _call(self, operation, *args):
        try:
            current = urlsplit(self._window.get_current_url() or "")
            if current.scheme != "http" or current.netloc != self._origin:
                return {"error": "请在 AmpScope AI 工作台内管理密钥。"}
            operation(*args)
            return {"status": kimi_credentials.status()}
        except Exception as exc:
            message = public_kimi_error(exc) if operation is test_kimi_connection else (
                "无法更新 Windows 凭据，请确认输入有效且凭据管理器可用。"
            )
            return {"error": message}

    def save_kimi_key(self, key: str):
        if not isinstance(key, str) or not 16 <= len(key.strip()) <= 512:
            return {"error": "请输入完整的 API Key。"}
        return self._call(kimi_credentials.save, key)

    def clear_kimi_key(self):
        return self._call(kimi_credentials.clear)

    def verify_kimi_key(self):
        return self._call(test_kimi_connection)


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


def main() -> None:
    if not (settings.static_dir / "index.html").is_file():
        raise RuntimeError("缺少界面文件。请先运行 scripts/build_exe.ps1。")
    from webview.platforms.winforms import is_chromium

    if not is_chromium:
        raise RuntimeError("请安装 Microsoft Edge WebView2 Runtime 后重新启动 AmpScope AI。")

    kimi_credentials.desktop_enabled = True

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
            bridge = KimiSettingsBridge(base_url)
            bridge._window = webview.create_window(
                "AmpScope AI", base_url, width=1440, height=900, min_size=(760, 520),
                background_color="#15191C", js_api=bridge,
            )
            webview.start(gui="edgechromium")
        except KeyboardInterrupt:
            pass
        finally:
            server.should_exit = True
            thread.join()


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        windll.user32.MessageBoxW(None, str(exc), "AmpScope AI", 0x10)
        raise SystemExit(1) from exc
