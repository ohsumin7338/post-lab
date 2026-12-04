"""로컬 실행용 서버. python tools/serve.py [포트]  → http://localhost:4173

python -m http.server 로도 열리지만 파일마다 새 연결을 맺는다. 개발한 컴퓨터에서는 로컬 연결이
가끔 끊겨(원인 미확인) 파일 하나가 빠지는 일이 있었다. 여기서는 연결을 재사용해 그 횟수를 줄인다.
"""
import functools
import http.server
import pathlib
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent


class Handler(http.server.SimpleHTTPRequestHandler):
    protocol_version = "HTTP/1.1"  # 연결 재사용
    timeout = 30
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map,
                      ".js": "text/javascript", ".woff2": "font/woff2", ".svg": "image/svg+xml"}

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, *args):
        pass


class Server(http.server.ThreadingHTTPServer):
    request_queue_size = 128
    daemon_threads = True


def make_server(port):
    for left in range(4, -1, -1):
        try:
            return Server(("127.0.0.1", port), functools.partial(Handler, directory=str(ROOT)))
        except OSError as e:
            # 개발한 컴퓨터에서 Windows 소켓이 가끔 10014를 낸다. 다시 시도하면 열린다.
            if getattr(e, "winerror", None) != 10014 or not left:
                raise
            time.sleep(0.3)


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 4173
    print(f"POST LAB: http://localhost:{port}  (끝내려면 Ctrl+C)")
    try:
        make_server(port).serve_forever()
    except KeyboardInterrupt:
        pass
