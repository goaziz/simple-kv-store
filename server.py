import signal
import socket
import threading

from store import KVStore

DATA_FILE = "data.csv"
HOST = "127.0.0.1"
PORT = 6380


class KVServer:
    def __init__(self, host=HOST, port=PORT, data_file=DATA_FILE):
        self.host = host
        self.port = port
        self.kv = KVStore(data_file)
        self.lock = threading.Lock()
        self.stop_event = threading.Event()

    def start(self):
        signal.signal(signal.SIGINT, self._signal_stop)
        signal.signal(signal.SIGTERM, self._signal_stop)

        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as srv:
            srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            srv.bind((self.host, self.port))
            srv.listen(128)
            print(f"[server] listening on {self.host}:{self.port}")
            # check stop_event periodically
            srv.settimeout(1.0)

            # threads = []
            try:
                while not self.stop_event.is_set():
                    try:
                        conn, addr = srv.accept()
                    except socket.timeout:
                        continue
                    t = threading.Thread(target=self._handle_client, args=(conn, addr), daemon=True)
                    t.start()
                    # threads.append(t)
            finally:
                self.stop_event.set()
                print("[server] shutting down...")

    def _signal_stop(self, signum, frame):
        print(f"[server] received signal {signum}, stopping...")
        self.stop_event.set()

    def _handle_client(self, conn, addr):
        peer = f"{addr[0]}:{addr[1]}"
        print(f"[server] client connected: {peer}")
        try:
            f = conn.makefile("r", encoding="utf-8", newline="\n")
            while not self.stop_event.is_set():
                line = f.readline()
                if not line:
                    break
                line = line.rstrip("\r\n")
                if not line:
                    # ignore empty lines
                    continue
                resp, should_close = self._process_command(line)
                try:
                    conn.sendall((resp + "\n").encode("utf-8"))
                except BrokenPipeError:
                    break
                if should_close:
                    break
        except Exception as e:
            try:
                conn.sendall((f"ERR {e}\n").encode("utf-8"))
            except Exception:
                pass
        finally:
            try:
                conn.close()
            except Exception:
                pass
            print(f"[server] client disconnected: {peer}")

    def _process_command(self, line: str) -> (str, bool):
        # Split into at most 3 parts to preserve spaces in value for SET
        parts = line.split(" ", 2)
        cmd = parts[0].upper()

        if cmd == "PING":
            return "PONG", False

        if cmd == "SET":
            if len(parts) < 3:
                return "ERR wrong number of arguments for 'SET'", False
            key = parts[1]
            value = parts[2]
            with self.lock:
                self.kv.set(key, value)
            return "OK", False

        if cmd == "GET":
            if len(parts) != 2:
                return "ERR wrong number of arguments for 'GET'", False
            key = parts[1]
            with self.lock:
                value = self.kv.get(key)
            return ("(nil)" if value is None else value), False

        if cmd == "DEL":
            if len(parts) != 2:
                return "ERR wrong number of arguments for 'DEL'", False
            key = parts[1]
            with self.lock:
                existed = self.kv.get(key) is not None
                self.kv.delete(key)
            return ("1" if existed else "0"), False

        if cmd == "KEYS":
            with self.lock:
                keys = self.kv.keys()
            if not keys:
                return "(empty)", False
            return " ".join(keys), False

        if cmd == "COMPACT":
            with self.lock:
                self.kv.compact()
            return "OK", False

        if cmd in ("QUIT", "EXIT"):
            return "BYE", True

        if cmd == "HELP":
            return (
                "OK commands: PING | SET key value | GET key | DEL key | KEYS | COMPACT | QUIT",
                False,
            )

        return "ERR unknown command", False


if __name__ == "__main__":
    server = KVServer(HOST, PORT, DATA_FILE)
    server.start()
