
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
        self._mode_var = None
        self._sound_var = None
        self._time_limit_var = None
        self._pass_percent_var = None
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
        
        # ===== Mode selection (NEW) =====
        ttk.Label(config_frame, text="Chế độ:", font=("Segoe UI", 12, "bold")).grid(row=0, column=0, sticky="w", pady=10, padx=10)
        
        self._mode_var = tk.StringVar(value=self.app.settings.data.get('exam_mode', 'exam'))
        
        mode_frame = ttk.Frame(config_frame)
        mode_frame.grid(row=0, column=1, sticky="w", pady=10)
        
        practice_rb = ttk.Radiobutton(
            mode_frame, 
            text="📖 Luyện tập", 
            variable=self._mode_var, 
            value="practice",
            command=self._on_mode_change
        )
        practice_rb.grid(row=0, column=0, padx=10, sticky="w")
        Tooltip(practice_rb, "Không giới hạn thời gian, hiển thị đáp án ngay sau khi chọn")
        
        exam_rb = ttk.Radiobutton(
            mode_frame, 
            text="📝 Thi thử", 
            variable=self._mode_var, 
            value="exam",
            command=self._on_mode_change
        )
        exam_rb.grid(row=0, column=1, padx=10, sticky="w")
        Tooltip(exam_rb, "Có giới hạn thời gian, hiển thị kết quả sau khi nộp bài")
        
        # Bank selection
        ttk.Label(config_frame, text="Chọn chứng chỉ:", font=("Segoe UI", 12, "bold")).grid(row=1, column=0, sticky="w", pady=10, padx=10)
        
        self._bank_var = tk.StringVar(value="associate")
        
        bank_frame = ttk.Frame(config_frame)
        bank_frame.grid(row=1, column=1, sticky="w", pady=10)
        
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
        ttk.Label(config_frame, text="Số lượng câu hỏi:", font=("Segoe UI", 12, "bold")).grid(row=2, column=0, sticky="w", pady=10, padx=10)
        
        num_frame = ttk.Frame(config_frame)
        num_frame.grid(row=2, column=1, sticky="w", pady=10)
        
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
        
        # ===== Exam mode settings (time limit, pass percent) =====
        self._exam_settings_frame = ttk.Frame(config_frame)
        self._exam_settings_frame.grid(row=3, column=0, columnspan=2, sticky="ew", pady=5)
        self._exam_settings_frame.columnconfigure(1, weight=1)
        
        # Time limit
        ttk.Label(self._exam_settings_frame, text="Thời gian (phút):", font=("Segoe UI", 12, "bold")).grid(row=0, column=0, sticky="w", pady=10, padx=10)
        
        time_frame = ttk.Frame(self._exam_settings_frame)
        time_frame.grid(row=0, column=1, sticky="w", pady=10)
        
        self._time_limit_var = tk.StringVar(value=str(self.app.settings.data.get('time_limit_minutes', 90)))
        
        self._time_spinbox = ttk.Spinbox(
            time_frame, 
            from_=5, 
            to=180, 
            width=10, 
            textvariable=self._time_limit_var,
            font=("Segoe UI", 12)
        )
        self._time_spinbox.grid(row=0, column=0, padx=10)
        Tooltip(self._time_spinbox, "Giới hạn thời gian làm bài (5-180 phút)")
        
        # Pass percent
        ttk.Label(self._exam_settings_frame, text="Điểm đạt (%):", font=("Segoe UI", 12, "bold")).grid(row=1, column=0, sticky="w", pady=10, padx=10)
        
        pass_frame = ttk.Frame(self._exam_settings_frame)
        pass_frame.grid(row=1, column=1, sticky="w", pady=10)
        
        self._pass_percent_var = tk.StringVar(value=str(self.app.settings.data.get('pass_percent', 70)))
        
        self._pass_spinbox = ttk.Spinbox(
            pass_frame, 
            from_=1, 
            to=100, 
            width=10, 
            textvariable=self._pass_percent_var,
            font=("Segoe UI", 12)
        )
        self._pass_spinbox.grid(row=0, column=0, padx=10)
        Tooltip(self._pass_spinbox, "Phần trăm điểm cần đạt để qua bài thi (1-100%)")
        
        # ===== Sound toggle (NEW) =====
        ttk.Label(config_frame, text="Âm thanh:", font=("Segoe UI", 12, "bold")).grid(row=4, column=0, sticky="w", pady=10, padx=10)
        
        sound_frame = ttk.Frame(config_frame)
        sound_frame.grid(row=4, column=1, sticky="w", pady=10)
        
        self._sound_var = tk.BooleanVar(value=self.app.settings.data.get('sound_enabled', True))
        
        sound_cb = ttk.Checkbutton(
            sound_frame,
            text="🔊 Bật âm thanh và hiệu ứng",
            variable=self._sound_var,
            command=self._on_sound_toggle
        )
        sound_cb.grid(row=0, column=0, padx=10, sticky="w")
        Tooltip(sound_cb, "Bật/tắt âm thanh và icon hiệu ứng khi trả lời")
        
        # Info label
        self._info_label = ttk.Label(
            config_frame, 
            text="💡 Các câu hỏi sẽ được trộn ngẫu nhiên từ bộ đề", 
            font=("Segoe UI", 10, "italic"),
            foreground="gray"
        )
        self._info_label.grid(row=5, column=0, columnspan=2, pady=(10, 0), sticky="w", padx=10)
        
        # Buttons Frame
        btn_frame = ttk.Frame(container)
        btn_frame.grid(row=3, column=0, pady=40)
        
        start_btn = ttk.Button(
            btn_frame, 
            text="🚀 Bắt đầu", 
            command=self._start_exam,
            style="Accent.TButton"
        )
        start_btn.grid(row=0, column=0, padx=20, pady=10, ipadx=20, ipady=10)
        Tooltip(start_btn, "Bắt đầu với cấu hình đã chọn")
        
        quit_btn = ttk.Button(btn_frame, text="❌ Thoát", command=self.app.quit)
        quit_btn.grid(row=0, column=1, padx=20, pady=10, ipadx=10, ipady=10)
        Tooltip(quit_btn, "Thoát chương trình")
        
        # Update max questions on load
        self.after(100, self._update_max_questions)
        self.after(100, self._on_mode_change)

    def _on_mode_change(self):
        """Show/hide exam-specific settings based on mode."""
        mode = self._mode_var.get()
        if mode == "practice":
            # Hide exam settings
            self._exam_settings_frame.grid_remove()
            self._info_label.configure(text="💡 Chế độ Luyện tập: Hiển thị đáp án ngay sau khi chọn, không giới hạn thời gian")
        else:
            # Show exam settings
            self._exam_settings_frame.grid()
            self._info_label.configure(text="💡 Chế độ Thi thử: Có giới hạn thời gian, hiển thị kết quả sau khi nộp bài")
    
    def _on_sound_toggle(self):
        """Handle sound toggle change."""
        self.app.settings.data['sound_enabled'] = self._sound_var.get()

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
        
        # Get exam mode settings
        mode = self._mode_var.get()
        
        # Validate exam mode settings
        if mode == "exam":
            try:
                time_limit = int(self._time_limit_var.get())
                if time_limit < 5 or time_limit > 180:
                    messagebox.showwarning("Lỗi", "Thời gian phải từ 5 đến 180 phút")
                    return
            except ValueError:
                messagebox.showwarning("Lỗi", "Vui lòng nhập thời gian hợp lệ")
                return
            
            try:
                pass_percent = int(self._pass_percent_var.get())
                if pass_percent < 1 or pass_percent > 100:
                    messagebox.showwarning("Lỗi", "Điểm đạt phải từ 1 đến 100%")
                    return
            except ValueError:
                messagebox.showwarning("Lỗi", "Vui lòng nhập điểm đạt hợp lệ")
                return
            
            self.app.settings.data['time_limit_minutes'] = time_limit
            self.app.settings.data['pass_percent'] = pass_percent
        
        # Update settings and start exam
        self.app.settings.data['bank_path'] = str(bank_path)
        self.app.settings.data['num_questions'] = num_questions
        self.app.settings.data['exam_mode'] = mode
        self.app.settings.data['sound_enabled'] = self._sound_var.get()
        self.app.start_exam()
