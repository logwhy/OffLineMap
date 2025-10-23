# main.py
import tkinter as tk
from tkinter import ttk, messagebox
from map_display import MapDisplay
from file_loader import FileLoader
from error_input import ErrorInput
from toolbar import Toolbar
from login import LoginWindow, SERVER_URL
import os
import requests

class SpatialQualityChecker:
    def __init__(self, root, user_id,session_token):
        self.root = root
        self.user_id = user_id
        self.root.title("局域网地图数据质量工具")
        self.session_token = session_token
        self.root.geometry("900x700")

        # 使用ttk主题美化
        style = ttk.Style()
        style.theme_use('clam')
        style.configure('TLabel', font=('Helvetica', 10), foreground='black')
        style.configure('TButton', font=('Helvetica', 10), padding=6, background='#4CAF50', foreground='white')
        style.map('TButton', background=[('active', '#45a049')])
        style.configure('TEntry', padding=5)
        style.configure('TFrame', background='lightgray')

        # 菜单栏：文件、视图、帮助
        menubar = tk.Menu(self.root)
        filemenu = tk.Menu(menubar, tearoff=0)
        filemenu.add_command(label="Load Map Data", command=self.load_map_data)
        filemenu.add_command(label="Load Error File", command=self.load_error_file)
        filemenu.add_separator()
        filemenu.add_command(label="Exit", command=self.root.quit)
        menubar.add_cascade(label="文件", menu=filemenu)

        viewmenu = tk.Menu(menubar, tearoff=0)
        # 可以添加视图选项，暂空
        menubar.add_cascade(label="视图", menu=viewmenu)

        helpmenu = tk.Menu(menubar, tearoff=0)
        helpmenu.add_command(label="About", command=lambda: messagebox.showinfo("About", "空间数据质量检查工具 v1.0"))
        menubar.add_cascade(label="帮助", menu=helpmenu)

        self.root.config(menu=menubar)

        # 信息栏：数据文件和文档类型
        self.info_frame = ttk.Frame(self.root)
        self.info_frame.pack(fill=tk.X, padx=10, pady=5)

        ttk.Label(self.info_frame, text="数据文件：").pack(side=tk.LEFT)
        self.data_file_label = ttk.Label(self.info_frame, text="")
        self.data_file_label.pack(side=tk.LEFT, padx=5)

        ttk.Label(self.info_frame, text="文档类型：").pack(side=tk.LEFT, padx=20)
        self.doc_type_label = ttk.Label(self.info_frame, text="")
        self.doc_type_label.pack(side=tk.LEFT, padx=5)

        # 工具栏（搜索等）
        self.toolbar = Toolbar(self.root, self.search_errors, self.clear_display)
        self.toolbar.frame.pack(fill=tk.X, padx=10, pady=5)

        # 主内容区
        self.content_frame = ttk.Frame(self.root)
        self.content_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # 左侧：地图显示
        self.map_display = MapDisplay(self.content_frame, self)
        self.map_display.frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # 右侧：错误输入和列表
        self.error_input = ErrorInput(self.content_frame, self)
        self.error_input.frame.pack(side=tk.RIGHT, fill=tk.Y, padx=10)

        # 文件加载器
        self.file_loader = FileLoader()

        # 初始化变量
        self.current_file = None
        self.current_errors = []  # 从服务器加载
        self.errors = []  # 新增错误
        self.error_counter = 1
        self.is_error_loaded = False
        self.current_position = None
        self.selected_error_index = None  # 当前选中的错误索引

    def load_map_data(self):
        file_path = self.file_loader.load_map_data()
        if not file_path:
            return
        self.current_file = file_path
        self.clear_display()
        self.errors = []
        self.map_display.display_data(file_path)
        # 更新信息栏
        self.data_file_label.config(text=os.path.basename(file_path))
        file_ext = os.path.splitext(file_path)[1].upper()[1:]
        self.doc_type_label.config(text=file_ext if file_ext else "未知")

        # 记录日志：加载地图
        self.log_action("loaded map", f"Loaded {file_path}")

        # 从服务器加载对应错误
        self.load_errors_from_server()

        # 延迟显示错误标记
        self.delayed_display_errors(100)  # 200ms延迟

    def load_errors_from_server(self):
        try:
            print("Loading errors for map_file:", self.current_file)
            response = requests.get(f"{SERVER_URL}/load_errors", params={
                'user_id': self.user_id,
                'session_token': self.session_token,
                'map_file': self.current_file
            })
            if response.status_code == 401:  # 会话无效
                messagebox.showerror("Error", "Session expired. Please login again.")
                self.root.destroy()
                return
            print("Response status:", response.status_code, "Content:", response.text)
            if response.status_code == 200:
                raw_errors = response.json()['errors']
                # 确保位置数据格式正确
                self.current_errors = []
                for error in raw_errors:
                    error_id, error_type, error_desc, position = error
                    # 如果位置是列表，转换为元组
                    if isinstance(position, list) and len(position) == 2:
                        position = tuple(position)
                    self.current_errors.append((error_id, error_type, error_desc, position))

                print("Processed errors:", self.current_errors)
                self.update_error_counter()
                self.is_error_loaded = True
                self.error_input.update_error_list(self.current_errors + self.errors)

                # 确保地图显示组件已初始化，然后显示错误
                if self.map_display.canvas or self.map_display.text_display:
                    # 清除现有标记，然后重新显示所有错误
                    self.map_display.clear_errors()
                    self.display_errors()
                else:
                    print("Warning: No display available, attempting to reinitialize...")
                    # 如果显示组件未初始化，重新显示地图数据
                    if self.current_file:
                        self.map_display.display_data(self.current_file)
                        # 延迟一下确保显示组件完全初始化
                        self.root.after(100, lambda: self.display_errors())
            else:
                self.error_counter = 1
        except Exception as e:
            print("Load error:", str(e))
            messagebox.showerror("Error", f"Failed to load errors from server: {str(e)}")
            self.error_counter = 1

    def update_error_counter(self):
        """更新error_counter为现有最大ID + 1"""
        if self.current_errors:
            max_id = max(error[0] for error in self.current_errors)
            self.error_counter = max_id + 1
        else:
            self.error_counter = 1

    def mark_position(self, position):
        self.current_position = position
        self.error_input.set_position(position)

    def save_error(self, is_modify=False):
        global all_errors
        error_type, error_desc = self.error_input.get_error_info()
        position = self.current_position or self.error_input.get_position()  # 支持手动输入位置
        if not error_type or not error_desc or not position:
            messagebox.showwarning("Warning", "Please fill in all fields and mark a position.")
            return
        if is_modify and self.selected_error_index is not None:
            # 修改现有错误
            all_errors = self.current_errors + self.errors
            all_errors[self.selected_error_index] = (all_errors[self.selected_error_index][0], error_type, error_desc, position)
            if self.selected_error_index < len(self.current_errors):
                self.current_errors = all_errors[:len(self.current_errors)]
                self.errors = all_errors[len(self.current_errors):]
            else:
                self.errors = all_errors[len(self.current_errors):]
        else:
            # 新增
            error_id = self.error_counter
            self.errors.append((error_id, error_type, error_desc, position))
            self.error_counter += 1
        self.map_display.mark_error(position, self.error_counter - 1 if not is_modify else all_errors[self.selected_error_index][0])
        self.save_errors_to_server()
        self.error_input.update_error_list(self.current_errors + self.errors)
        self.error_input.clear_entries()
        self.current_position = None
        self.selected_error_index = None
        # 记录日志：保存错误
        self.log_action("saved error", f"Saved/Modified error for {self.current_file}")

    def delete_error(self):
        if self.selected_error_index is not None:
            all_errors = self.current_errors + self.errors
            del all_errors[self.selected_error_index]
            self.current_errors = all_errors[:len(self.current_errors) if len(all_errors) >= len(self.current_errors) else len(all_errors)]
            self.errors = all_errors[len(self.current_errors):]
            self.save_errors_to_server()
            self.error_input.update_error_list(self.current_errors + self.errors)
            self.map_display.clear_errors()  # 清空标记并重新显示
            self.display_errors()
            self.error_input.clear_entries()
            self.selected_error_index = None
            # 删除后，更新counter（但不重置，以保持连续）
            self.update_error_counter()
            # 记录日志
            self.log_action("deleted error", f"Deleted error for {self.current_file}")

    def select_error(self, index):
        self.selected_error_index = index
        all_errors = self.current_errors + self.errors
        if index < len(all_errors):
            error = all_errors[index]
            self.error_input.set_position(error[3])
            self.error_input.set_type(error[1])
            self.error_input.set_desc(error[2])
            # 高亮地图上的位置
            self.map_display.highlight_error(error[3])

    def prev_error(self):
        if self.selected_error_index is not None and self.selected_error_index > 0:
            self.select_error(self.selected_error_index - 1)

    def next_error(self):
        all_errors = self.current_errors + self.errors
        if self.selected_error_index is not None and self.selected_error_index < len(all_errors) - 1:
            self.select_error(self.selected_error_index + 1)

    def view_error(self):
        if self.selected_error_index is not None:
            all_errors = self.current_errors + self.errors
            position = all_errors[self.selected_error_index][3]
            self.map_display.zoom_to_position(position)  # 假设实现缩放功能

    def display_errors(self):
        self.map_display.display_errors(self.current_errors + self.errors)  # 显示所有

    def search_errors(self, search_mode):
        if not self.current_errors + self.errors:
            messagebox.showwarning("Warning", "No errors loaded!")
            return

        keyword = self.toolbar.get_search_keyword()
        if not keyword:
            messagebox.showwarning("Warning", "Please enter a keyword!")
            return

        all_errors = self.current_errors + self.errors
        matched_errors = []

        if search_mode == "ID搜索":
            try:
                error_id = int(keyword)
                matched_errors = [error for error in all_errors if error[0] == error_id]
            except ValueError:
                messagebox.showwarning("Warning", "ID must be a number!")
                return
        else:  # 关键字搜索 (类型/描述)
            matched_errors = [error for error in all_errors if keyword.lower() in error[1].lower() or keyword.lower() in error[2].lower()]

        if not matched_errors:
            messagebox.showinfo("Search Result", "No matching errors found.")
            return
        self.toolbar.show_search_results(matched_errors)

    def save_errors_to_server(self):
        all_errors = self.current_errors + self.errors
        errors_data = []
        for error_id, error_type, error_desc, position in all_errors:
            if isinstance(position, tuple):
                position_data = [position[0], position[1]]
            else:
                position_data = position
            errors_data.append({
                'error_id': error_id,
                'error_type': error_type,
                'error_desc': error_desc,
                'position': position_data
            })
        try:
            response = requests.post(f"{SERVER_URL}/save_errors", json={
                'user_id': self.user_id,
                'session_token': self.session_token,  # 新增
                'map_file': self.current_file,
                'errors': errors_data
            })
            if response.status_code == 401:  # 会话无效
                messagebox.showerror("Error", "Session expired. Please login again.")
                self.root.destroy()
            elif response.status_code != 200:
                messagebox.showerror("Error", f"Failed to save to server: {response.text}")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save to server: {str(e)}")

    def log_action(self, action, details):
        try:
            requests.post(f"{SERVER_URL}/log_action", json={
                'user_id': self.user_id,
                'map_file': self.current_file or 'unknown',
                'action': action,
                'details': details
            })
        except:
            pass  # 静默忽略日志错误

    def clear_display(self):
        self.map_display.clear()
        self.data_file_label.config(text="")
        self.doc_type_label.config(text="")
        self.error_input.clear_entries()
        self.error_input.update_error_list([])
        self.current_errors = []
        self.errors = []
        self.error_counter = 1  # 清空时重置
        self.selected_error_index = None

    def load_error_file(self):
        messagebox.showinfo("Info", "Error files are now loaded from server automatically.")

    def delayed_display_errors(self, delay=100):
        """延迟显示错误，确保地图组件完全初始化"""
        def display():
            self.display_errors()
        self.root.after(delay, display)

    def on_closing(self):
        try:
            requests.post(f"{SERVER_URL}/logout", json={
                'user_id': self.user_id,
                'session_token': self.session_token
            })
        except:
            pass  # 静默处理退出错误
        self.root.destroy()

if __name__ == "__main__":
    def start_app(user_id, session_token):
        root = tk.Tk()
        app = SpatialQualityChecker(root, user_id, session_token)
        root.protocol("WM_DELETE_WINDOW", app.on_closing)
        root.mainloop()

    LoginWindow(start_app)