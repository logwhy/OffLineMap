# map_display.py
import tkinter as tk
from tkinter import ttk
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from PIL import Image
import json
import geopandas as gpd
import os

class MapDisplay:
    def __init__(self, parent, main_app):
        self.frame = ttk.Frame(parent)
        self.main_app = main_app
        self.canvas = None
        self.text_display = None
        self.fig = None
        self.ax = None
        self.image = None
        self.scrollbar = None
        self.error_markers = []  # 存储错误标记对象

    def display_data(self, file_path):
        self.clear()
        file_ext = os.path.splitext(file_path)[1].lower()
        if file_ext in [".png", ".jpg", ".jpeg"]:
            self.display_image(file_path)
        elif file_ext in [".txt", ".json"]:
            self.display_text_or_json(file_path)
        elif file_ext == ".geojson":
            self.display_geojson(file_path)
        else:
            tk.messagebox.showerror("Error", "Unsupported file type!")

        # 显示完成后，通知主应用显示错误标记
        if hasattr(self, 'main_app'):
            self.main_app.display_errors()

    def display_image(self, file_path):
        self.image = Image.open(file_path)
        self.fig, self.ax = plt.subplots()
        self.ax.imshow(self.image)
        self.ax.axis("off")
        self.canvas = FigureCanvasTkAgg(self.fig, master=self.frame)
        self.canvas.draw()
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        self.canvas.mpl_connect("button_press_event", self.mark_callback)

    def display_text_or_json(self, file_path):
        self.text_display = tk.Text(self.frame, wrap=tk.WORD, font=('Courier', 10))
        self.scrollbar = ttk.Scrollbar(self.frame, orient="vertical", command=self.text_display.yview)
        self.text_display.configure(yscrollcommand=self.scrollbar.set)
        self.text_display.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        if file_path.endswith(".json"):
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                content = json.dumps(data, indent=4, ensure_ascii=False)
        else:
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()

        self.text_display.insert(tk.END, content)
        self.text_display.config(state="normal")
        self.text_display.bind("<Button-3>", self.mark_text_callback)

    def display_geojson(self, file_path):
        try:
            gdf = gpd.read_file(file_path)
            self.fig, self.ax = plt.subplots()
            gdf.plot(ax=self.ax, color='blue', edgecolor='black')
            self.ax.set_title("GeoJSON Map", fontdict={'fontsize': 12})
            self.canvas = FigureCanvasTkAgg(self.fig, master=self.frame)
            self.canvas.draw()
            self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
            self.canvas.mpl_connect("button_press_event", self.mark_callback)
        except Exception as e:
            tk.messagebox.showerror("Error", f"Failed to display GeoJSON: {str(e)}")

    def mark_callback(self, event):
        if event.inaxes != self.ax:
            return
        x, y = int(event.xdata), int(event.ydata)
        self.main_app.mark_position((x, y))

    def mark_text_callback(self, event):
        try:
            start = self.text_display.index("sel.first")
            end = self.text_display.index("sel.last")
            position = f"{start}-{end}"
            self.main_app.mark_position(position)
        except tk.TclError:
            tk.messagebox.showwarning("Warning", "Please select text to mark as error.")

    def mark_error(self, position, error_id):
        """标记错误位置"""
        print(f"Marking error {error_id} at position: {position}, type: {type(position)}")  # 详细调试信息

        # 处理位置格式：列表转元组
        if isinstance(position, list) and len(position) == 2:
            position = tuple(position)
            print(f"Converted position to tuple: {position}")

        if isinstance(position, tuple) and self.ax:
            # 图像或GeoJSON上的标记
            try:
                marker = self.ax.plot(position[0], position[1], "ro", markersize=8, alpha=0.7)[0]
                # 添加错误ID文本标签
                text = self.ax.text(position[0], position[1] + 10, str(error_id),
                                    fontsize=8, color='red', ha='center')
                self.error_markers.extend([marker, text])
                print(f"Added visual marker for error {error_id} at {position}")
            except Exception as e:
                print(f"Error plotting marker: {e}")

        elif isinstance(position, str) and self.text_display:
            # 文本文件中的标记
            try:
                start, end = position.split("-")
                tag = f"error_{error_id}"
                self.text_display.tag_add(tag, start, end)
                self.text_display.tag_configure(tag, background="lightcoral", foreground="black")
                print(f"Added text marker for error {error_id}")
            except Exception as e:
                print(f"Error marking text position: {e}")

    def display_errors(self, errors):
        """显示所有错误标记"""
        print(f"Displaying {len(errors)} errors on map")  # 调试信息

        # 先清除现有标记
        self.clear_errors()

        for error in errors:
            self.mark_error(error[3], error[0])

        # 如果是图像或GeoJSON，重绘画布
        if self.canvas and self.fig:
            self.canvas.draw()
            print("Canvas redrawn with error markers")  # 调试信息

    def highlight_error(self, position):
        # 高亮选中错误位置，例如改变颜色或闪烁
        # 暂简单实现：滚动到位置或打印
        if isinstance(position, str) and self.text_display:
            self.text_display.see(position.split("-")[0])
            # 可以添加临时高亮
        elif isinstance(position, tuple) and self.ax:
            # 可以缩放或添加箭头，暂pass
            pass

    def zoom_to_position(self, position):
        # 实现缩放到位置，暂简单
        if isinstance(position, tuple) and self.ax:
            self.ax.set_xlim(position[0]-50, position[0]+50)
            self.ax.set_ylim(position[1]-50, position[1]+50)
            self.canvas.draw()
        elif isinstance(position, str) and self.text_display:
            self.text_display.see(position.split("-")[0])

    def clear_errors(self):
        if self.canvas:
            for marker in self.error_markers:
                marker.remove()
            self.error_markers = []
            self.canvas.draw()
        if self.text_display:
            tags = self.text_display.tag_names()
            for tag in tags:
                if tag.startswith("error_") or tag.startswith("new_error_"):
                    self.text_display.tag_remove(tag, "1.0", tk.END)

    def clear(self):
        self.clear_errors()
        if self.canvas:
            self.canvas.get_tk_widget().destroy()
            plt.close()
            self.canvas = None
            self.fig = None
            self.ax = None
        if self.text_display:
            self.text_display.destroy()
            self.text_display = None
        if self.scrollbar:
            self.scrollbar.destroy()
            self.scrollbar = None