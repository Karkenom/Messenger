import os
import sys

_tcl_path = os.path.join(sys.base_prefix, "tcl", "tcl8.6")
_tk_path = os.path.join(sys.base_prefix, "tcl", "tk8.6")
if os.path.exists(_tcl_path):
    os.environ["TCL_LIBRARY"] = _tcl_path
if os.path.exists(_tk_path):
    os.environ["TK_LIBRARY"] = _tk_path

import socket
import tkinter as tk
from tkinter import messagebox, scrolledtext

from server_core import ChatServer
from client_core import ChatClient


class MessengerApp:
    BG_SIDEBAR = "#1e1f22"
    BG_CARD = "#2b2d31"
    BG_CHAT = "#313338"
    BG_INPUT = "#383a40"
    FG_TEXT = "#f2f3f5"
    FG_MUTED = "#949ba4"
    ACCENT_BLUE = "#5865f2"
    ACCENT_GREEN = "#23a55a"
    ACCENT_RED = "#da373c"

    def __init__(self, root):
        self.root = root
        self.root.title("Мессенджер")
        self.root.geometry("920x600")
        self.root.minsize(780, 520)
        self.root.configure(bg=self.BG_CHAT)

        self.server = None
        self.client = ChatClient(
            on_message_callback=self.append_chat_safe,
            on_users_update_callback=self.update_online_users_safe,
            on_status_change_callback=self.update_connection_status_safe,
        )

        self._build_ui()
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

    def _get_local_ip(self):
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            s.close()
            return ip
        except Exception:
            return "127.0.0.1"

    def _make_entry(self, parent, default_text="", width=18):
        entry = tk.Entry(
            parent,
            width=width,
            bg=self.BG_INPUT,
            fg=self.FG_TEXT,
            insertbackground=self.FG_TEXT,
            relief=tk.FLAT,
            font=("Segoe UI", 10),
        )
        if default_text:
            entry.insert(0, default_text)
        return entry

    def _make_btn(self, parent, text, bg_color, command, state=tk.NORMAL):
        return tk.Button(
            parent,
            text=text,
            bg=bg_color,
            fg="#ffffff",
            activebackground=bg_color,
            activeforeground="#ffffff",
            disabledforeground="#b5bac1",
            relief=tk.FLAT,
            cursor="hand2",
            font=("Segoe UI", 9, "bold"),
            pady=5,
            command=command,
            state=state,
        )

    def _build_ui(self):
        sidebar = tk.Frame(self.root, bg=self.BG_SIDEBAR, width=280)
        sidebar.pack(side=tk.LEFT, fill=tk.Y)
        sidebar.pack_propagate(False)

        header_box = tk.Frame(sidebar, bg=self.BG_SIDEBAR, pady=12, padx=14)
        header_box.pack(fill=tk.X)
        tk.Label(
            header_box,
            text="Messenger",
            bg=self.BG_SIDEBAR,
            fg=self.FG_TEXT,
            font=("Segoe UI", 12, "bold"),
        ).pack(anchor="w")

        local_ip = self._get_local_ip()
        tk.Label(
            header_box,
            text=f"Локальный IP: {local_ip}",
            bg=self.BG_SIDEBAR,
            fg=self.FG_MUTED,
            font=("Segoe UI", 9),
        ).pack(anchor="w")

        srv_card = tk.Frame(sidebar, bg=self.BG_CARD, padx=12, pady=10)
        srv_card.pack(fill=tk.X, padx=10, pady=(0, 8))

        tk.Label(
            srv_card, text="МОЙ СЕРВЕР", bg=self.BG_CARD, fg=self.FG_MUTED, font=("Segoe UI", 8, "bold")
        ).pack(anchor="w", pady=(0, 6))

        port_row = tk.Frame(srv_card, bg=self.BG_CARD)
        port_row.pack(fill=tk.X, pady=(0, 8))
        tk.Label(port_row, text="Порт:", bg=self.BG_CARD, fg=self.FG_TEXT, font=("Segoe UI", 9)).pack(side=tk.LEFT)
        self.server_port_entry = self._make_entry(port_row, "5000", width=10)
        self.server_port_entry.pack(side=tk.RIGHT, ipady=3)

        srv_btns = tk.Frame(srv_card, bg=self.BG_CARD)
        srv_btns.pack(fill=tk.X)
        self.btn_start_server = self._make_btn(srv_btns, "Запустить", self.ACCENT_GREEN, self.start_server)
        self.btn_start_server.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 4))

        self.btn_stop_server = self._make_btn(
            srv_btns, "Остановить", self.ACCENT_RED, self.stop_server, state=tk.DISABLED
        )
        self.btn_stop_server.pack(side=tk.RIGHT, fill=tk.X, expand=True, padx=(4, 0))

        self.server_status_label = tk.Label(
            srv_card, text="Статус: остановлен", bg=self.BG_CARD, fg=self.FG_MUTED, font=("Segoe UI", 8)
        )
        self.server_status_label.pack(anchor="w", pady=(6, 0))

        conn_card = tk.Frame(sidebar, bg=self.BG_CARD, padx=12, pady=10)
        conn_card.pack(fill=tk.X, padx=10, pady=(0, 8))

        tk.Label(
            conn_card, text="ПОДКЛЮЧЕНИЕ К ЧАТУ", bg=self.BG_CARD, fg=self.FG_MUTED, font=("Segoe UI", 8, "bold")
        ).pack(anchor="w", pady=(0, 6))

        r1 = tk.Frame(conn_card, bg=self.BG_CARD)
        r1.pack(fill=tk.X, pady=2)
        tk.Label(r1, text="Ник:", bg=self.BG_CARD, fg=self.FG_TEXT, font=("Segoe UI", 9)).pack(side=tk.LEFT)
        self.nick_entry = self._make_entry(r1, "Student1", width=18)
        self.nick_entry.pack(side=tk.RIGHT, ipady=3)

        r2 = tk.Frame(conn_card, bg=self.BG_CARD)
        r2.pack(fill=tk.X, pady=2)
        tk.Label(r2, text="IP адрес:", bg=self.BG_CARD, fg=self.FG_TEXT, font=("Segoe UI", 9)).pack(side=tk.LEFT)
        self.ip_entry = self._make_entry(r2, "127.0.0.1", width=18)
        self.ip_entry.pack(side=tk.RIGHT, ipady=3)

        r3 = tk.Frame(conn_card, bg=self.BG_CARD)
        r3.pack(fill=tk.X, pady=(2, 8))
        tk.Label(r3, text="Порт:", bg=self.BG_CARD, fg=self.FG_TEXT, font=("Segoe UI", 9)).pack(side=tk.LEFT)
        self.port_entry = self._make_entry(r3, "5000", width=18)
        self.port_entry.pack(side=tk.RIGHT, ipady=3)

        conn_btns = tk.Frame(conn_card, bg=self.BG_CARD)
        conn_btns.pack(fill=tk.X)
        self.btn_connect = self._make_btn(conn_btns, "Войти в чат", self.ACCENT_BLUE, self.connect_to_chat)
        self.btn_connect.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 4))

        self.btn_disconnect = self._make_btn(
            conn_btns, "Выйти", "#4e5058", self.disconnect_from_chat, state=tk.DISABLED
        )
        self.btn_disconnect.pack(side=tk.RIGHT, fill=tk.X, expand=True, padx=(4, 0))

        online_card = tk.Frame(sidebar, bg=self.BG_CARD, padx=12, pady=10)
        online_card.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))

        self.online_header = tk.Label(
            online_card,
            text="УЧАСТНИКИ ОНЛАЙН (0)",
            bg=self.BG_CARD,
            fg=self.FG_MUTED,
            font=("Segoe UI", 8, "bold"),
        )
        self.online_header.pack(anchor="w", pady=(0, 6))

        self.users_listbox = tk.Listbox(
            online_card,
            bg=self.BG_CARD,
            fg=self.FG_TEXT,
            selectbackground=self.BG_INPUT,
            highlightthickness=0,
            bd=0,
            font=("Segoe UI", 10),
        )
        self.users_listbox.pack(fill=tk.BOTH, expand=True)

        right_area = tk.Frame(self.root, bg=self.BG_CHAT)
        right_area.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        top_bar = tk.Frame(right_area, bg=self.BG_CARD, height=46, padx=15)
        top_bar.pack(side=tk.TOP, fill=tk.X)
        top_bar.pack_propagate(False)

        self.status_indicator = tk.Label(
            top_bar,
            text="● Не подключено к серверу",
            bg=self.BG_CARD,
            fg="#f23f43",
            font=("Segoe UI", 10, "bold"),
        )
        self.status_indicator.pack(side=tk.LEFT)

        self.btn_ping = self._make_btn(
            top_bar, "⚡ UDP Ping", "#4e5058", lambda: self.client.send_message("/ping")
        )
        self.btn_ping.config(padx=10, pady=2)
        self.btn_ping.pack(side=tk.RIGHT, pady=8)

        bottom_bar = tk.Frame(right_area, bg=self.BG_CHAT, padx=15, pady=12)
        bottom_bar.pack(side=tk.BOTTOM, fill=tk.X)

        self.msg_entry = tk.Entry(
            bottom_bar,
            bg=self.BG_INPUT,
            fg=self.FG_TEXT,
            insertbackground=self.FG_TEXT,
            relief=tk.FLAT,
            font=("Segoe UI", 11),
        )
        self.msg_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=8, padx=(0, 10))
        self.msg_entry.bind("<Return>", self.send_message_event)

        self.btn_send = self._make_btn(bottom_bar, "Отправить ➤", self.ACCENT_BLUE, self.send_message)
        self.btn_send.config(width=14, pady=8)
        self.btn_send.pack(side=tk.RIGHT)

        chat_container = tk.Frame(right_area, bg=self.BG_CHAT, padx=15, pady=10)
        chat_container.pack(fill=tk.BOTH, expand=True)

        self.chat_area = scrolledtext.ScrolledText(
            chat_container,
            wrap=tk.WORD,
            state=tk.DISABLED,
            bg=self.BG_CHAT,
            fg=self.FG_TEXT,
            bd=0,
            highlightthickness=0,
            font=("Segoe UI", 10),
        )
        self.chat_area.pack(fill=tk.BOTH, expand=True)

        self.chat_area.tag_config("system", foreground="#f0b232", font=("Segoe UI", 9, "italic"))
        self.chat_area.tag_config("server_log", foreground="#00a8fc", font=("Segoe UI", 9))
        self.chat_area.tag_config("nick", foreground="#ffffff", font=("Segoe UI", 10, "bold"))

    def append_chat_safe(self, text):
        self.root.after(0, self._append_chat, text)

    def _append_chat(self, text):
        self.chat_area.config(state=tk.NORMAL)
        if text.startswith("Система:"):
            self.chat_area.insert(tk.END, text + "\n", "system")
        elif text.startswith("[Сервер]"):
            self.chat_area.insert(tk.END, text + "\n", "server_log")
        elif ":" in text:
            nick, msg = text.split(":", 1)
            self.chat_area.insert(tk.END, nick + ":", "nick")
            self.chat_area.insert(tk.END, msg + "\n")
        else:
            self.chat_area.insert(tk.END, text + "\n")

        self.chat_area.see(tk.END)
        self.chat_area.config(state=tk.DISABLED)

    def update_online_users_safe(self, users):
        self.root.after(0, self._update_online_users, users)

    def _update_online_users(self, users):
        self.users_listbox.delete(0, tk.END)
        self.online_header.config(text=f"УЧАСТНИКИ ОНЛАЙН ({len(users)})")
        for user in sorted(users):
            self.users_listbox.insert(tk.END, f"  ●  {user}")

    def update_connection_status_safe(self, is_connected, status_text):
        self.root.after(0, self._update_connection_status, is_connected, status_text)

    def _update_connection_status(self, is_connected, status_text):
        if is_connected:
            self.status_indicator.config(text=f"● {status_text}", fg=self.ACCENT_GREEN)
            self.btn_connect.config(state=tk.DISABLED)
            self.btn_disconnect.config(state=tk.NORMAL, bg=self.ACCENT_RED)
            self.nick_entry.config(state=tk.DISABLED)
            self.ip_entry.config(state=tk.DISABLED)
            self.port_entry.config(state=tk.DISABLED)
        else:
            self.status_indicator.config(text=f"● {status_text}", fg="#f23f43")
            self.btn_connect.config(state=tk.NORMAL)
            self.btn_disconnect.config(state=tk.DISABLED, bg="#4e5058")
            self.nick_entry.config(state=tk.NORMAL)
            self.ip_entry.config(state=tk.NORMAL)
            self.port_entry.config(state=tk.NORMAL)

    def start_server(self):
        port_str = self.server_port_entry.get().strip()
        try:
            port = int(port_str)
            if not (1 <= port <= 65535):
                raise ValueError
        except ValueError:
            messagebox.showerror("Ошибка", "Укажите корректный порт сервера (1–65535).")
            return

        self.server = ChatServer(port=port, log_callback=self.append_chat_safe)
        success, msg = self.server.start()
        if success:
            self.server_status_label.config(text=f"Статус: активен (порт {port})", fg=self.ACCENT_GREEN)
            self.btn_start_server.config(state=tk.DISABLED)
            self.btn_stop_server.config(state=tk.NORMAL)
            self.server_port_entry.config(state=tk.DISABLED)

            self.port_entry.delete(0, tk.END)
            self.port_entry.insert(0, str(port))
        else:
            self.server = None
            messagebox.showerror("Ошибка запуска сервера", msg)

    def stop_server(self):
        if self.server:
            if self.client.connected and self.client.server_ip in ("127.0.0.1", "localhost", self._get_local_ip()):
                self.client.disconnect(notify_server=False)

            self.server.stop()
            self.server = None

        self.server_status_label.config(text="Статус: остановлен", fg=self.FG_MUTED)
        self.btn_start_server.config(state=tk.NORMAL)
        self.btn_stop_server.config(state=tk.DISABLED)
        self.server_port_entry.config(state=tk.NORMAL)

    def connect_to_chat(self):
        nick = self.nick_entry.get()
        ip = self.ip_entry.get()
        port = self.port_entry.get()

        success, msg = self.client.connect(ip, port, nick)
        if not success:
            messagebox.showerror("Ошибка подключения", msg)

    def disconnect_from_chat(self):
        self.client.disconnect(notify_server=True)

    def send_message_event(self, event):
        self.send_message()

    def send_message(self):
        text = self.msg_entry.get()
        if not text.strip():
            return
        self.client.send_message(text)
        self.msg_entry.delete(0, tk.END)

    def on_closing(self):
        if self.client.connected:
            self.client.disconnect(notify_server=True)
        if self.server:
            self.server.stop()
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = MessengerApp(root)
    root.mainloop()