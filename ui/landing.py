
import tkinter as tk
from tkinter import ttk, messagebox
from pathlib import Path
from ui.widgets import Tooltip

class LandingScreen(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app
        self._bank_var = None
        self._num_questions_var = None
        self._build()

    def _build(self):
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)
        
        container = ttk.Frame(self)
        container.grid(row=0, column=0, sticky="nsew", padx=20, pady=20)
        container.columnconfigure(0, weight=1)
        
        # Title
        title = ttk.Label(container, text="🎓 Databricks Certification Practice", font=("Segoe UI", 28, "bold"))
        title.grid(row=0, column=0, pady=(40, 20))
        
        subtitle = ttk.Label(container, text="Chọn cấu hình bài kiểm tra của bạn", font=("Segoe UI", 14))
        subtitle.grid(row=1, column=0, pady=(0, 30))
        
        # Config Frame
        config_frame = ttk.LabelFrame(container, text="📋 Cấu hình bài thi", padding=20)
        config_frame.grid(row=2, column=0, pady=20, padx=100, sticky="ew")
        config_frame.columnconfigure(1, weight=1)
        
        # Bank selection
        ttk.Label(config_frame, text="Chọn chứng chỉ:", font=("Segoe UI", 12, "bold")).grid(row=0, column=0, sticky="w", pady=10, padx=10)
        
        self._bank_var = tk.StringVar(value="associate")
        
        bank_frame = ttk.Frame(config_frame)
        bank_frame.grid(row=0, column=1, sticky="w", pady=10)
        
        associate_rb = ttk.Radiobutton(
            bank_frame, 
            text="📘 Databricks Associate", 
            variable=self._bank_var, 
            value="associate",
            command=self._update_max_questions
        )
        associate_rb.grid(row=0, column=0, padx=10, sticky="w")
        Tooltip(associate_rb, "Bộ đề Databricks Data Engineer Associate")
        
        professional_rb = ttk.Radiobutton(
            bank_frame, 
            text="📕 Databricks Professional", 
            variable=self._bank_var, 
            value="professional",
            command=self._update_max_questions
        )
        professional_rb.grid(row=0, column=1, padx=10, sticky="w")
        Tooltip(professional_rb, "Bộ đề Databricks Data Engineer Professional")
        
        # Number of questions
        ttk.Label(config_frame, text="Số lượng câu hỏi:", font=("Segoe UI", 12, "bold")).grid(row=1, column=0, sticky="w", pady=10, padx=10)
        
        num_frame = ttk.Frame(config_frame)
        num_frame.grid(row=1, column=1, sticky="w", pady=10)
        
        self._num_questions_var = tk.StringVar(value="10")
        
        self._num_spinbox = ttk.Spinbox(
            num_frame, 
            from_=1, 
            to=100, 
            width=10, 
            textvariable=self._num_questions_var,
            font=("Segoe UI", 12)
        )
        self._num_spinbox.grid(row=0, column=0, padx=10)
        
        self._max_label = ttk.Label(num_frame, text="(Tối đa: đang tải...)", font=("Segoe UI", 10))
        self._max_label.grid(row=0, column=1, padx=5)
        
        # Info label
        info_label = ttk.Label(
            config_frame, 
            text="💡 Các câu hỏi sẽ được trộn ngẫu nhiên từ bộ đề", 
            font=("Segoe UI", 10, "italic"),
            foreground="gray"
        )
        info_label.grid(row=2, column=0, columnspan=2, pady=(10, 0), sticky="w", padx=10)
        
        # Buttons Frame
        btn_frame = ttk.Frame(container)
        btn_frame.grid(row=3, column=0, pady=40)
        
        start_btn = ttk.Button(
            btn_frame, 
            text="🚀 Bắt đầu thi", 
            command=self._start_exam,
            style="Accent.TButton"
        )
        start_btn.grid(row=0, column=0, padx=20, pady=10, ipadx=20, ipady=10)
        Tooltip(start_btn, "Bắt đầu bài kiểm tra với cấu hình đã chọn")
        
        quit_btn = ttk.Button(btn_frame, text="❌ Thoát", command=self.app.quit)
        quit_btn.grid(row=0, column=1, padx=20, pady=10, ipadx=10, ipady=10)
        Tooltip(quit_btn, "Thoát chương trình")
        
        # Update max questions on load
        self.after(100, self._update_max_questions)

    def _get_bank_path(self) -> Path:
        """Get the path to the selected question bank."""
        base_path = Path(__file__).parent.parent / "assets" / "sample_banks"
        if self._bank_var.get() == "associate":
            return base_path / "databricks_associate.json"
        else:
            return base_path / "databricks_professional.json"

    def _update_max_questions(self):
        """Update the max questions label based on selected bank."""
        try:
            import json
            bank_path = self._get_bank_path()
            if bank_path.exists():
                with open(bank_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    max_q = len(data) if isinstance(data, list) else 0
                    self._max_label.configure(text=f"(Tối đa: {max_q} câu)")
                    self._num_spinbox.configure(to=max_q)
            else:
                self._max_label.configure(text="(File không tồn tại)")
        except Exception as e:
            self._max_label.configure(text=f"(Lỗi: {e})")

    def _start_exam(self):
        """Start the exam with selected configuration."""
        try:
            num_questions = int(self._num_questions_var.get())
            if num_questions < 1:
                messagebox.showwarning("Lỗi", "Số lượng câu hỏi phải ít nhất là 1")
                return
        except ValueError:
            messagebox.showwarning("Lỗi", "Vui lòng nhập số lượng câu hỏi hợp lệ")
            return
        
        bank_path = self._get_bank_path()
        if not bank_path.exists():
            messagebox.showwarning("Lỗi", f"Không tìm thấy file bộ đề:\n{bank_path}")
            return
        
        # Update settings and start exam
        self.app.settings.data['bank_path'] = str(bank_path)
        self.app.settings.data['num_questions'] = num_questions
        self.app.start_exam()
