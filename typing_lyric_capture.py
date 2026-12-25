import tkinter as tk
from tkinter import ttk, messagebox
import threading
import time
import queue
import ctypes
import sys

try:
    import mss
    import numpy as np
    import easyocr
    from PIL import Image, ImageEnhance, ImageFilter
except ImportError as e:
    raise SystemExit(
        "필요한 패키지가 없습니다.\n"
        "이 폴더의 install_and_run.bat을 먼저 실행해 주세요.\n\n" + str(e)
    )

APP_TITLE = "가사 문장 인식기"
SCAN_INTERVAL = 0.65
MIN_CONFIDENCE = 0.30

class RegionSelector:
    def __init__(self, root, callback):
        self.root = root
        self.callback = callback
        self.start_x = self.start_y = None
        self.rect = None
        self.monitor = None

        with mss.mss() as sct:
            monitors = sct.monitors
            # Use the primary monitor for region selection.
            self.monitor = monitors[1]

        self.top = tk.Toplevel(root)
        self.top.overrideredirect(True)
        self.top.attributes("-topmost", True)
        self.top.attributes("-alpha", 0.28)
        self.top.geometry(
            f"{self.monitor['width']}x{self.monitor['height']}"
            f"+{self.monitor['left']}+{self.monitor['top']}"
        )
        self.canvas = tk.Canvas(self.top, bg="black", cursor="crosshair",
                                highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.create_text(
            25, 25, anchor="nw", fill="white",
            text="인식할 게임 영역을 마우스로 드래그하세요. 취소: ESC",
            font=("Malgun Gothic", 16, "bold")
        )
        self.canvas.bind("<ButtonPress-1>", self.on_down)
        self.canvas.bind("<B1-Motion>", self.on_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_up)
        self.top.bind("<Escape>", lambda e: self.cancel())
        self.top.focus_force()

    def on_down(self, event):
        self.start_x, self.start_y = event.x, event.y
        if self.rect:
            self.canvas.delete(self.rect)
        self.rect = self.canvas.create_rectangle(
            event.x, event.y, event.x, event.y,
            outline="#00ff88", width=3, fill=""
        )

    def on_drag(self, event):
        if self.rect:
            self.canvas.coords(self.rect, self.start_x, self.start_y,
                               event.x, event.y)

    def on_up(self, event):
        if self.start_x is None:
            return
        x1, x2 = sorted((self.start_x, event.x))
        y1, y2 = sorted((self.start_y, event.y))
        if x2 - x1 < 30 or y2 - y1 < 20:
            messagebox.showinfo("영역 선택", "조금 더 넓은 영역을 선택해 주세요.")
            return
        region = {
            "left": self.monitor["left"] + x1,
            "top": self.monitor["top"] + y1,
            "width": x2 - x1,
            "height": y2 - y1
        }
        self.top.destroy()
        self.callback(region)

    def cancel(self):
        self.top.destroy()


class TypingLyricCapture:
    def __init__(self, root):
        self.root = root
        self.root.title(APP_TITLE)
        self.root.geometry("390x540")
        self.root.minsize(320, 360)
        self.root.attributes("-topmost", True)

        self.region = None
        self.running = False
        self.worker = None
        self.events = queue.Queue()
        self.reader = None
        self.seen_now = []
        self.last_ocr = ""
        self.keep_on_top = tk.BooleanVar(value=True)

        self.build_ui()
        self.root.after(120, self.process_events)
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self.set_status("준비됨 · 먼저 게임 화면의 인식 영역을 지정하세요.")

    def build_ui(self):
        outer = ttk.Frame(self.root, padding=12)
        outer.pack(fill="both", expand=True)

        title = ttk.Label(outer, text="가사 문장 인식기",
                          font=("Malgun Gothic", 16, "bold"))
        title.pack(anchor="w")
        ttk.Label(
            outer, text="화면에 현재 보이는 문장을 인식합니다. 문장을 클릭하면 복사됩니다.",
            wraplength=350
        ).pack(anchor="w", pady=(4, 10))

        controls = ttk.Frame(outer)
        controls.pack(fill="x")
        self.region_btn = ttk.Button(controls, text="인식 영역 지정",
                                     command=self.select_region)
        self.region_btn.pack(side="left", fill="x", expand=True)
        self.start_btn = ttk.Button(controls, text="인식 시작",
                                    command=self.start)
        self.start_btn.pack(side="left", padx=(6, 0))
        self.stop_btn = ttk.Button(controls, text="정지",
                                   command=self.stop, state="disabled")
        self.stop_btn.pack(side="left", padx=(6, 0))

        self.status = ttk.Label(outer, text="", foreground="#287a45",
                                wraplength=350)
        self.status.pack(anchor="w", pady=(10, 6))

        ttk.Label(outer, text="현재 화면에서 인식된 문장",
                  font=("Malgun Gothic", 10, "bold")).pack(anchor="w")

        frame = ttk.Frame(outer)
        frame.pack(fill="both", expand=True, pady=(5, 8))
        self.listbox = tk.Listbox(frame, font=("Malgun Gothic", 11),
                                  activestyle="dotbox", selectmode="browse")
        scrollbar = ttk.Scrollbar(frame, orient="vertical",
                                  command=self.listbox.yview)
        self.listbox.configure(yscrollcommand=scrollbar.set)
        self.listbox.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        self.listbox.bind("<ButtonRelease-1>", self.copy_selected)

        bottom = ttk.Frame(outer)
        bottom.pack(fill="x")
        ttk.Checkbutton(bottom, text="항상 위에 표시",
                        variable=self.keep_on_top,
                        command=self.toggle_topmost).pack(side="left")
        ttk.Button(bottom, text="목록 비우기",
                   command=self.clear_list).pack(side="right")

        ttk.Label(
            outer,
            text="팁: 문장 영역만 좁게 지정하면 인식 속도와 정확도가 좋아집니다.",
            foreground="gray", wraplength=350
        ).pack(anchor="w", pady=(8, 0))

    def toggle_topmost(self):
        self.root.attributes("-topmost", self.keep_on_top.get())

    def set_status(self, text):
        self.status.configure(text=text)

    def select_region(self):
        self.stop()
        self.root.withdraw()
        self.root.after(250, lambda: RegionSelector(self.root, self.region_selected))

    def region_selected(self, region):
        self.region = region
        self.root.deiconify()
        self.root.lift()
        self.set_status(
            f"영역 지정 완료 · {region['width']} × {region['height']} px"
        )

    def start(self):
        if not self.region:
            messagebox.showinfo("안내", "먼저 '인식 영역 지정'을 눌러 게임 문장 영역을 선택하세요.")
            return
        if self.running:
            return
        self.running = True
        self.start_btn.configure(state="disabled")
        self.stop_btn.configure(state="normal")
        self.set_status("OCR 엔진 준비 중… 첫 실행은 한국어 모델 다운로드로 시간이 걸릴 수 있습니다.")
        self.worker = threading.Thread(target=self.ocr_loop, daemon=True)
        self.worker.start()

    def stop(self):
        self.running = False
        self.start_btn.configure(state="normal")
        self.stop_btn.configure(state="disabled")
        if hasattr(self, "status"):
            self.set_status("인식 정지됨.")

    def get_reader(self):
        if self.reader is None:
            self.reader = easyocr.Reader(["ko", "en"], gpu=False, verbose=False)
        return self.reader

    def normalize(self, text):
        return " ".join(text.split()).strip()

    def ocr_loop(self):
        try:
            reader = self.get_reader()
            self.events.put(("status", "인식 중 · 화면에 보이는 문장을 추적하고 있습니다."))
            with mss.mss() as sct:
                while self.running:
                    started = time.time()
                    shot = sct.grab(self.region)
                    img = Image.frombytes("RGB", shot.size, shot.rgb)
                    # Mild contrast enhancement helps text detection on varied backgrounds.
                    img = ImageEnhance.Contrast(img).enhance(1.35)
                    img = img.filter(ImageFilter.SHARPEN)
                    arr = np.array(img)
                    results = reader.readtext(
                        arr, detail=1, paragraph=False,
                        text_threshold=0.55, low_text=0.30,
                        link_threshold=0.35, mag_ratio=1.5
                    )
                    lines = []
                    for bbox, text, confidence in results:
                        cleaned = self.normalize(text)
                        if cleaned and confidence >= MIN_CONFIDENCE:
                            # Ignore very short OCR fragments.
                            if len(cleaned) >= 2:
                                lines.append(cleaned)
                    # Keep only unique strings in the current frame.
                    current = []
                    for line in lines:
                        if line not in current:
                            current.append(line)
                    self.events.put(("items", current))
                    elapsed = time.time() - started
                    time.sleep(max(0.05, SCAN_INTERVAL - elapsed))
        except Exception as exc:
            self.events.put(("error", str(exc)))

    def process_events(self):
        try:
            while True:
                kind, payload = self.events.get_nowait()
                if kind == "status":
                    self.set_status(payload)
                elif kind == "items":
                    self.update_items(payload)
                elif kind == "error":
                    self.stop()
                    messagebox.showerror("인식 오류", payload)
        except queue.Empty:
            pass
        self.root.after(120, self.process_events)

    def update_items(self, items):
        self.seen_now = items
        self.listbox.delete(0, tk.END)
        for item in items:
            self.listbox.insert(tk.END, item)
        self.set_status(f"인식 중 · 현재 {len(items)}개 문장")

    def copy_selected(self, event=None):
        selection = self.listbox.curselection()
        if not selection:
            return
        text = self.listbox.get(selection[0])
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        self.root.update()
        self.set_status("클립보드에 복사됨: " + text)

    def clear_list(self):
        self.listbox.delete(0, tk.END)
        self.seen_now = []

    def close(self):
        self.running = False
        self.root.destroy()


def main():
    # Improve DPI scaling on Windows.
    if sys.platform == "win32":
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except Exception:
            try:
                ctypes.windll.user32.SetProcessDPIAware()
            except Exception:
                pass
    root = tk.Tk()
    try:
        style = ttk.Style()
        style.theme_use("vista")
    except Exception:
        pass
    TypingLyricCapture(root)
    root.mainloop()


if __name__ == "__main__":
    main()
