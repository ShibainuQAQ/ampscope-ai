import errno
import socket
import time
import webbrowser
from threading import Thread
from urllib.request import ProxyHandler, build_opener

import uvicorn

from app.main import app

HOST = "127.0.0.1"
FIRST_PORT = 18080
STARTUP_TIMEOUT = 30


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
    with bind_server_socket() as listener:
        port = listener.getsockname()[1]
        base_url = f"http://{HOST}:{port}"
        server = uvicorn.Server(
            uvicorn.Config(app, host=HOST, port=port, loop="asyncio", http="h11", ws="none")
        )
        thread = Thread(target=server.run, kwargs={"sockets": [listener]}, name="uvicorn")
        thread.start()
        try:
            wait_until_healthy(base_url, thread)
            print(f"AmpScope AI 已启动：{base_url}（按 Ctrl+C 退出）", flush=True)
            webbrowser.open(base_url)
            while thread.is_alive():
                time.sleep(0.2)
        except KeyboardInterrupt:
            pass
        finally:
            server.should_exit = True
            thread.join()


if __name__ == "__main__":
    main()
