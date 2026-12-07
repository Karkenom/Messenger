import socket
import threading
import time

class ChatClient:
    def __init__(self, on_message_callback, on_users_update_callback, on_status_change_callback):
        self.on_message = on_message_callback
        self.on_users_update = on_users_update_callback
        self.on_status_change = on_status_change_callback

        self.tcp_socket = None
        self.connected = False
        self.server_ip = ""
        self.server_port = 0
        self.nickname = ""

    def connect(self, ip, port, nickname):
        if self.connected:
            return False, "Вы уже подключены к серверу."

        ip = ip.strip()
        nickname = nickname.strip()

        if not ip or not nickname:
            return False, "Укажите IP-адрес и имя пользователя."

        try:
            port = int(port)
            if not (1 <= port <= 65535):
                raise ValueError
        except ValueError:
            return False, "Неверно указан порт (должно быть число от 1 до 65535)."

        try:
            self.tcp_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.tcp_socket.settimeout(5.0)  # Таймаут на попытку подключения
            self.tcp_socket.connect((ip, port))
            self.tcp_socket.settimeout(1.0)  # Рабочий таймаут для цикла чтения

            self.server_ip = ip
            self.server_port = port
            self.nickname = nickname
            self.connected = True

            self.on_status_change(True, f"Подключено к {ip}:{port}")

            threading.Thread(target=self._receive_loop, daemon=True).start()
            threading.Thread(target=self._alive_loop, daemon=True).start()

            self.send_raw(f"Система: {self.nickname} присоединился к чату.\n")
            return True, "Успешное подключение."

        except socket.timeout:
            self._cleanup()
            return False, "Ошибка: Сервер недоступен (превышено время ожидания)."
        except ConnectionRefusedError:
            self._cleanup()
            return False, "Ошибка: Сервер недоступен или отклонил подключение."
        except socket.gaierror:
            self._cleanup()
            return False, "Ошибка: Неверно указан IP-адрес сервера."
        except Exception as e:
            self._cleanup()
            return False, f"Ошибка подключения: {e}"

    def disconnect(self, notify_server=True):
        if not self.connected:
            return

        if notify_server and self.tcp_socket:
            try:
                self.send_raw(f"Система: {self.nickname} покинул чат.\n")
            except Exception:
                pass

        self._cleanup()
        self.on_status_change(False, "Отключено")
        self.on_users_update([])
        self.on_message("Система: Вы отключились от сервера.")

    def _cleanup(self):
        self.connected = False
        if self.tcp_socket:
            try:
                self.tcp_socket.close()
            except Exception:
                pass
            self.tcp_socket = None

    def send_message(self, text):
        text = text.strip()
        if not text:
            return

        if not self.connected:
            self.on_message("Система: Нет подключения к серверу.")
            return

        if text.lower() == "/ping":
            threading.Thread(target=self._send_udp_ping, daemon=True).start()
            return

        formatted = f"{self.nickname}: {text}\n"
        self.send_raw(formatted)

    def send_raw(self, data_str):
        if not self.connected or not self.tcp_socket:
            return
        try:
            self.tcp_socket.sendall(data_str.encode("utf-8"))
        except Exception as e:
            self.on_message(f"Система: Ошибка при отправке сообщения ({e}).")
            self.disconnect(notify_server=False)

    def _receive_loop(self):
        buffer = ""
        while self.connected:
            try:
                data = self.tcp_socket.recv(4096)
                if not data:
                    if self.connected:
                        self.on_message("Система: Соединение с сервером потеряно.")
                        self.disconnect(notify_server=False)
                    break

                buffer += data.decode("utf-8", errors="replace")

                while "\n" in buffer:
                    line, buffer = buffer.split("\n", 1)
                    line = line.strip()
                    if not line:
                        continue

                    if line.startswith("ONLINE_LIST:"):
                        raw_users = line.split(":", 1)[1]
                        users = [u for u in raw_users.split(",") if u]
                        self.on_users_update(users)
                    else:
                        self.on_message(line)

            except socket.timeout:
                continue
            except (ConnectionResetError, ConnectionAbortedError, OSError):
                if self.connected:
                    self.on_message("Система: Соединение с сервером потеряно.")
                    self.disconnect(notify_server=False)
                break
            except Exception as e:
                if self.connected:
                    self.on_message(f"Система: Ошибка при получении сообщения ({e}).")
                    self.disconnect(notify_server=False)
                break

    def _send_udp_ping(self):
        udp_sock = None
        try:
            udp_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            udp_sock.settimeout(2.0)

            start_time = time.perf_counter()
            udp_sock.sendto(b"PING", (self.server_ip, self.server_port))
            data, _ = udp_sock.recvfrom(1024)
            end_time = time.perf_counter()

            if data.decode("utf-8").strip() == "PONG":
                ping_ms = round((end_time - start_time) * 1000)
                self.on_message(f"Система: Ответ получен. Пинг: {ping_ms} мс.")
            else:
                self.on_message("Система: Получен некорректный ответ от сервера.")

        except socket.timeout:
            self.on_message("Система: Превышено время ожидания UDP-ответа (таймаут).")
        except Exception as e:
            self.on_message(f"Система: Ошибка проверки пинга ({e}).")
        finally:
            if udp_sock:
                udp_sock.close()

    def _alive_loop(self):
        udp_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            while self.connected:
                try:
                    msg = f"ALIVE:{self.nickname}".encode("utf-8")
                    udp_sock.sendto(msg, (self.server_ip, self.server_port))
                except Exception:
                    pass

                for _ in range(10):
                    if not self.connected:
                        break
                    time.sleep(0.5)
        finally:
            udp_sock.close()
