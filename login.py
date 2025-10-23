# login.py
import tkinter as tk
from tkinter import ttk, messagebox
import requests
import hashlib

SERVER_URL = 'http://127.0.0.1:5000'  # 修改为实际服务器URL
#这里设置的是本地端口，如果是局域网的话要改
class LoginWindow:
    def __init__(self, on_login_success):
        self.root = tk.Tk()
        self.root.title("Login")
        self.root.geometry("300x250")
        self.on_login_success = on_login_success

        # 创建主框架并居中放置
        main_frame = ttk.Frame(self.root)
        main_frame.pack(expand=True, fill='both')

        # 创建内容框架并居中
        content_frame = ttk.Frame(main_frame)
        content_frame.pack(expand=True)

        # 在内容框架中添加组件
        ttk.Label(content_frame, text="Username:").pack(pady=5)
        self.username_entry = ttk.Entry(content_frame)
        self.username_entry.pack(pady=5)

        ttk.Label(content_frame, text="Password:").pack(pady=5)
        self.password_entry = ttk.Entry(content_frame, show="*")
        self.password_entry.pack(pady=5)

        ttk.Button(content_frame, text="Login", command=self.login).pack(pady=10)
        ttk.Button(content_frame, text="Register", command=self.register).pack(pady=5)

        self.root.mainloop()

    # login.py
    def login(self):
        username = self.username_entry.get()
        password = self.password_entry.get()
        try:
            response = requests.post(f"{SERVER_URL}/login", json={'username': username, 'password': password})
            if response.status_code == 200:
                result = response.json()
                user_id = result['user_id']
                session_token = result['session_token']  # 获取会话令牌
                self.root.destroy()
                self.on_login_success(user_id, session_token)  # 传递会话令牌
            elif response.status_code == 403:
                messagebox.showerror("Error", "This account is already logged in from another device.")
            else:
                error_msg = response.json().get('error', 'Server error')
                messagebox.showerror("Error", error_msg)
        except Exception as e:
            messagebox.showerror("Error", f"Server error: {str(e)}")

    def register(self):
        username = self.username_entry.get()
        password = self.password_entry.get()
        try:
            response = requests.post(f"{SERVER_URL}/register", json={'username': username, 'password': password})
            if response.status_code == 201:
                messagebox.showinfo("Success", "User registered")
            else:
                messagebox.showerror("Error", response.json()['error'])
        except Exception as e:
            messagebox.showerror("Error", f"Server error: {str(e)}")
