import socket
import threading
import time


class ChatServer:
    def __init__(self, host="0.0.0.0", port=5000, log_callback=None):
        self.host = host
        self.port = int(port)
        self.log_callback = log_callback

        self.running = False
        self.tcp_socket = None
        self.udp_socket = None

        self.clients = []
        self.clients_lock = threading.Lock()

        self.online_users = {}
        self.users_lock = threading.Lock()

    def log(self, message):
        if self.log_callback:
            self.log_callback(f"[Сервер] {message}")
        else:
            print(f"[Сервер] {message}")

    def start(self):
        if self.running:
            return False, "Сервер уже запущен."

        try:
            self.tcp_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.tcp_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.tcp_socket.bind((self.host, self.port))
            self.tcp_socket.listen(10)
            self.tcp_socket.settimeout(1.0)

            self.udp_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            self.udp_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.udp_socket.bind((self.host, self.port))
            self.udp_socket.settimeout(1.0)

            self.running = True

            threading.Thread(target=self._accept_tcp_clients, daemon=True).start()
            threading.Thread(target=self._handle_udp, daemon=True).start()
            threading.Thread(target=self._cleanup_offline_users, daemon=True).start()

            self.log(f"Запущен на порту {self.port} (TCP + UDP)")
            return True, f"Сервер успешно запущен на порту {self.port}"

        except Exception as e:
            self.stop()
            return False, f"Ошибка запуска сервера: {e}"

    def stop(self):
        if not self.running and not self.tcp_socket and not self.udp_socket:
            return

        self.running = False
        self.log("Остановка сервера...")

        with self.clients_lock:
            for client_sock in self.clients:
                try:
                    client_sock.close()
                except Exception:
                    pass
            self.clients.clear()

        with self.users_lock:
            self.online_users.clear()

        for sock in (self.tcp_socket, self.udp_socket):
            if sock:
                try:
                    sock.close()
                except Exception:
                    pass

        self.tcp_socket = None
        self.udp_socket = None
        self.log("Сервер остановлен.")

    def _accept_tcp_clients(self):
        while self.running:
            try:
                client_sock, addr = self.tcp_socket.accept()
                with self.clients_lock:
                    self.clients.append(client_sock)
                self.log(f"Новое подключение: {addr[0]}:{addr[1]}")

                threading.Thread(
                    target=self._handle_tcp_client,
                    args=(client_sock, addr),
                    daemon=True
                ).start()
            except socket.timeout:
                continue
            except Exception as e:
                if self.running:
                    self.log(f"Ошибка при приеме подключения: {e}")

    def _handle_tcp_client(self, client_sock, addr):
        while self.running:
            try:
                data = client_sock.recv(4096)
                if not data:
                    break

                message = data.decode("utf-8", errors="replace")
                if not message.endswith("\n"):
                    message += "\n"
                self.broadcast_tcp(message, exclude_sock=None)

            except (ConnectionResetError, ConnectionAbortedError, OSError):
                break
            except Exception as e:
                if self.running:
                    self.log(f"Ошибка чтения от {addr}: {e}")
                break

        with self.clients_lock:
            if client_sock in self.clients:
                self.clients.remove(client_sock)
        try:
            client_sock.close()
        except Exception:
            pass
        self.log(f"Клиент отключился: {addr[0]}:{addr[1]}")

    def broadcast_tcp(self, message, exclude_sock=None):
        encoded = message.encode("utf-8")
        dead_clients = []

        with self.clients_lock:
            for client in self.clients:
                if client is exclude_sock:
                    continue
                try:
                    client.sendall(encoded)
                except Exception:
                    dead_clients.append(client)

            for dead in dead_clients:
                if dead in self.clients:
                    self.clients.remove(dead)
                try:
                    dead.close()
                except Exception:
                    pass

    def _handle_udp(self):
        while self.running:
            try:
                data, addr = self.udp_socket.recvfrom(1024)
                text = data.decode("utf-8").strip()

                if text == "PING":
                    self.udp_socket.sendto(b"PONG", addr)

                elif text.startswith("ALIVE:"):
                    nick = text.split(":", 1)[1].strip()
                    if nick:
                        with self.users_lock:
                            self.online_users[nick] = time.time()

            except socket.timeout:
                continue
            except Exception as e:
                if self.running:
                    self.log(f"Ошибка UDP: {e}")

    def _cleanup_offline_users(self):
        while self.running:
            time.sleep(3)
            now = time.time()
            with self.users_lock:
                expired = [nick for nick, last_seen in self.online_users.items() if now - last_seen > 12]
                for nick in expired:
                    del self.online_users[nick]
                users_str = ",".join(self.online_users.keys())

            if self.clients:
                self.broadcast_tcp(f"ONLINE_LIST:{users_str}\n")

    def get_online_users(self):
        with self.users_lock:
            return list(self.online_users.keys())
