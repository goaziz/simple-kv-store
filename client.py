import socket

HOST = "127.0.0.1"
PORT = 6380


def repl():
    try:
        with socket.create_connection((HOST, PORT)) as s:
            f = s.makefile("r", encoding="utf-8", newline="\n")
            while True:
                try:
                    line = input("> ")
                except EOFError:
                    print()
                    break
                if not line.strip():
                    continue
                s.sendall((line.strip() + "\n").encode("utf-8"))
                resp = f.readline()
                if not resp:
                    break
                out = resp.rstrip("\r\n")
                print(out)
                if line.strip().upper() in ("QUIT", "EXIT"):
                    break
    except ConnectionRefusedError:
        print("ERR cannot connect to server at 127.0.0.1:6380")


if __name__ == "__main__":
    repl()
