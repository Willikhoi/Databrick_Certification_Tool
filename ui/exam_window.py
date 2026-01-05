import tkinter as tk
from tkinter import ttk, messagebox
from pathlib import Path
import random
import sys
import os

from ui.widgets import Tooltip, ScrollableFrame

# Import sound manager - add parent directory to path
_parent_dir = str(Path(__file__).parent.parent)
if _parent_dir not in sys.path:
    sys.path.insert(0, _parent_dir)

try:
    from sound_manager import play_random_sound, get_icon_for_sound, get_outro_delay
except ImportError as e:
    print(f"Warning: Could not import sound_manager: {e}")
    # Fallback functions
    def play_random_sound(category):
        return None, "🔊"
    def get_icon_for_sound(path):
        return "🔊"
    def get_outro_delay(path):
        return 2000


class ExamScreen(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app
        self._question_message = None
        self._answers_vars = []
        self._pause_overlay = None
        self._prev_btn = None
        self._next_btn = None
        self._pause_btn = None
        self._status_labels = {}
        self._timer_running = False
        self._has_scrolled_to_bottom = False
        self._scroll_is_needed = False
        self._scroll_hint = None
        
        # Answer feedback tracking
        self._answer_submitted = {}  # Track if answer was submitted for each question
        self._feedback_frame = None
        self._icon_overlay = None
        
        self._build()
        self.bind("<Configure>", self._on_resize)
        # Keyboard navigation
        self.bind_all('<Left>', lambda e: self._prev())
        self.bind_all('<Right>', lambda e: self._next())

    def on_show(self):
        # Called by App.show_screen when this screen is raised
        if getattr(self.app, 'session', None) is None:
            messagebox.showwarning("No Exam", "No exam session found. Please start an exam from the main menu.")
            return
        # Reset tracking for new exam
        self._answer_submitted = {}
        self._refresh_content()
        if not self._timer_running:
            self._timer_running = True
            self._tick_timer()

    def _build(self):
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)
        
        # Top bar
        top = ttk.Frame(self)
        top.grid(row=0, column=0, sticky="ew", padx=10, pady=10)
        for i in range(3):
            top.columnconfigure(i, weight=1)
        
        self._prev_btn = ttk.Button(top, text="⬅️ Câu trước", command=self._prev)
        self._prev_btn.grid(row=0, column=0, sticky="w")
        Tooltip(self._prev_btn, "Quay lại câu hỏi trước (phím mũi tên trái)")
        
        status = ttk.Frame(top)
        status.grid(row=0, column=1)
        self._status_labels = {
            'pos': ttk.Label(status, text="", font=("Segoe UI", 12, "bold")),
            'timer': ttk.Label(status, text="", font=("Segoe UI", 12)),
            'bank': ttk.Label(status, text="", font=("Segoe UI", 10)),
            'category': ttk.Label(status, text="", font=("Segoe UI", 10)),
            'id': ttk.Label(status, text="", font=("Segoe UI", 10)),
            'difficulty': ttk.Label(status, text="", font=("Segoe UI", 10)),
        }
        self._status_labels['pos'].grid(row=0, column=0, sticky='w')
        self._status_labels['timer'].grid(row=1, column=0, sticky='w')
        self._status_labels['bank'].grid(row=2, column=0, sticky='w')
        self._status_labels['category'].grid(row=3, column=0, sticky='w')
        self._status_labels['id'].grid(row=4, column=0, sticky='w')
        self._status_labels['difficulty'].grid(row=5, column=0, sticky='w')

        self._next_btn = ttk.Button(top, text="Câu tiếp ➡️", command=self._next)
        self._next_btn.grid(row=0, column=2, sticky="e")
        Tooltip(self._next_btn, "Đến câu hỏi tiếp theo (phím mũi tên phải)")

        # Scroll hint
        self._scroll_hint = ttk.Label(self, text="", foreground="red", font=("Segoe UI", 10))
        self._scroll_hint.grid(row=1, column=0, sticky="ew", pady=5)

        # Center Q&A scrollable
        self.center = ScrollableFrame(self)
        self.center.grid(row=2, column=0, sticky="nsew", padx=20, pady=10)
        self._qa_container = self.center.inner
        
        self._question_message = ttk.Label(
            self._qa_container, text="", wraplength=800, 
            font=("Segoe UI", 16, "bold"), anchor='center', justify='center'
        )
        self._question_message.grid(row=0, column=0, sticky="nsew", pady=10)
        
        self._answers_frame = ttk.Frame(self._qa_container)
        self._answers_frame.grid(row=1, column=0, sticky="nsew")
        
        # Feedback frame (for showing result + explanation)
        self._feedback_frame = ttk.Frame(self._qa_container)
        self._feedback_frame.grid(row=2, column=0, sticky="nsew", pady=20)
        
        self._qa_container.columnconfigure(0, weight=1)

        # Custom yscrollcommand to detect scrolling
        original_yscroll = self.center.canvas.cget("yscrollcommand")
        def my_yscroll(*args):
            if original_yscroll:
                self.center.canvas.tk.call(tuple(original_yscroll.split()) + args)
            view = self.center.canvas.yview()
            if view[1] >= 1.0:
                self._has_scrolled_to_bottom = True
        self.center.canvas.configure(yscrollcommand=my_yscroll)

        # Mouse wheel bindings
        def on_mousewheel(event):
            self.center.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        def on_button4(event):
            self.center.canvas.yview_scroll(-1, "units")
        def on_button5(event):
            self.center.canvas.yview_scroll(1, "units")

        self.bind_all("<MouseWheel>", on_mousewheel)
        self.bind_all("<Button-4>", on_button4)
        self.bind_all("<Button-5>", on_button5)

        # Bottom actions
        bottom = ttk.Frame(self)
        bottom.grid(row=3, column=0, pady=10)
        
        back_btn = ttk.Button(bottom, text="🏠 Menu chính", command=self._back_to_menu)
        back_btn.grid(row=0, column=0, padx=10)
        Tooltip(back_btn, "Dừng bài thi và quay về menu chính")
        
        self._pause_btn = ttk.Button(bottom, text="⏸️ Tạm dừng", command=self._pause_resume)
        self._pause_btn.grid(row=0, column=1, padx=10)
        Tooltip(self._pause_btn, "Tạm dừng bộ đếm thời gian. Click lại để tiếp tục.")

    def _on_resize(self, event):
        wrap = int(self.winfo_width() * 0.7)
        self._question_message.configure(wraplength=max(600, wrap))
        for child in self._answers_frame.winfo_children():
            for sub in child.winfo_children():
                if isinstance(sub, ttk.Label):
                    sub.configure(wraplength=max(600, wrap))

    def _format_timer(self, seconds: float) -> str:
        s = int(max(0, seconds))
        h = s // 3600
        m = (s % 3600) // 60
        sec = s % 60
        return f"{h:02d}:{m:02d}:{sec:02d}"

    def _tick_timer(self):
        if getattr(self.app, 'session', None) is not None and not self.app.session.is_paused():
            self._status_labels['timer'].configure(text=f"⏱️ {self._format_timer(self.app.session.elapsed())}")
        self.after(500, self._tick_timer)

    def _refresh_content(self):
        self._has_scrolled_to_bottom = False
        session = self.app.session
        pq = session.questions[session.current_index]
        idx = session.current_index
        total = len(session.questions)
        
        bank_name = Path(self.app.settings.data.get('bank_path')).stem if self.app.settings.data.get('bank_path') else 'N/A'
        
        self._status_labels['pos'].configure(text=f"📝 Câu {idx + 1}/{total}")
        self._status_labels['bank'].configure(text=f"📚 {bank_name}")
        self._status_labels['category'].configure(text=f"📂 {pq.original.category or 'N/A'}")
        self._status_labels['id'].configure(text=f"🆔 {pq.original.question_id if pq.original.question_id is not None else 'N/A'}")
        self._status_labels['difficulty'].configure(text=f"⭐ {pq.original.difficulty_stars()}")
        
        # Multi-choice hint
        if pq.is_multi():
            self._question_message.configure(text=f"(Chọn nhiều đáp án)\n\n{pq.original.question}")
        else:
            self._question_message.configure(text=pq.original.question)
        
        # Clear answer frame
        for w in list(self._answers_frame.children.values()):
            w.destroy()
        self._answers_vars = []
        
        # Clear feedback frame
        for w in list(self._feedback_frame.children.values()):
            w.destroy()
        
        wrap = int(self.winfo_width() * 0.7)
        already_answered = self._answer_submitted.get(idx, False)
        
        if pq.is_multi():
            current = set(session.answers.get(idx, []))
            for i, (letter, text) in enumerate(pq.display_choices):
                row = ttk.Frame(self._answers_frame)
                row.grid(row=i, column=0, sticky='ew', pady=4)
                var = tk.BooleanVar(value=(letter in current))
                cb = ttk.Checkbutton(row, variable=var, command=lambda: self._on_answer_change())
                cb.grid(row=0, column=0, sticky='w')
                lbl = ttk.Label(row, text=f"{letter}. {text}", wraplength=max(600, wrap), justify='left')
                lbl.grid(row=0, column=1, sticky='w')
                self._answers_vars.append((letter, var))
                
                # Disable if already answered
                if already_answered:
                    cb.configure(state='disabled')
        else:
            sel = tk.StringVar(value=(session.answers.get(idx, [None]) or [None])[0])
            for i, (letter, text) in enumerate(pq.display_choices):
                row = ttk.Frame(self._answers_frame)
                row.grid(row=i, column=0, sticky='ew', pady=4)
                rb = ttk.Radiobutton(row, variable=sel, value=letter, command=lambda: self._on_answer_change())
                rb.grid(row=0, column=0, sticky='w')
                lbl = ttk.Label(row, text=f"{letter}. {text}", wraplength=max(600, wrap), justify='left')
                lbl.grid(row=0, column=1, sticky='w')
                self._answers_vars.append((letter, sel))
                
                # Disable if already answered
                if already_answered:
                    rb.configure(state='disabled')
        
        # Show feedback if already answered
        if already_answered:
            self._show_feedback_for_current()
        
        # Update navigation buttons
        self._prev_btn.state(['!disabled'] if idx > 0 else ['disabled'])
        
        # Change Next to Submit on last question
        if idx >= total - 1:
            self._next_btn.configure(text="✅ Nộp bài", command=self._submit)
        else:
            self._next_btn.configure(text="Câu tiếp ➡️", command=self._next)
            self._next_btn.state(['!disabled'])
        
        self.after(100, self._update_scroll_hint)

    def _on_answer_change(self):
        """Called when user selects/changes an answer."""
        session = self.app.session
        idx = session.current_index
        
        # Don't process if already submitted
        if self._answer_submitted.get(idx, False):
            return
        
        # Persist the answer
        self._persist_answer()
        
        # Check if answer is complete (at least one selected)
        answers = session.answers.get(idx, [])
        if answers:
            # Mark as submitted
            self._answer_submitted[idx] = True
            
            # Show feedback
            self._show_feedback_for_current()
            
            # Disable answer widgets
            for child in self._answers_frame.winfo_children():
                for sub in child.winfo_children():
                    if isinstance(sub, (ttk.Checkbutton, ttk.Radiobutton)):
                        sub.configure(state='disabled')

    def _show_feedback_for_current(self):
        """Show result and explanation for current question."""
        session = self.app.session
        idx = session.current_index
        pq = session.questions[idx]
        
        chosen = set(session.answers.get(idx, []))
        correct = set(pq.correct_display_letters)
        is_correct = chosen == correct
        
        # Clear feedback frame
        for w in list(self._feedback_frame.children.values()):
            w.destroy()
        
        # Play sound and show icon
        if is_correct:
            sound_path, icon = play_random_sound("correct")
            result_text = "✅ CHÍNH XÁC!"
            result_color = "green"
        else:
            sound_path, icon = play_random_sound("incorrect")
            result_text = "❌ SAI RỒI!"
            result_color = "red"
        
        # Show overlay icon
        self._show_icon_overlay(icon)
        
        # Result label
        result_label = ttk.Label(
            self._feedback_frame, 
            text=result_text,
            font=("Segoe UI", 18, "bold"),
            foreground=result_color
        )
        result_label.grid(row=0, column=0, pady=10, sticky="w")
        
        # Correct answer
        correct_letters = ", ".join(sorted(correct))
        correct_label = ttk.Label(
            self._feedback_frame,
            text=f"📌 Đáp án đúng: {correct_letters}",
            font=("Segoe UI", 12, "bold")
        )
        correct_label.grid(row=1, column=0, pady=5, sticky="w")
        
        # Your answer
        your_letters = ", ".join(sorted(chosen)) if chosen else "(Không chọn)"
        your_label = ttk.Label(
            self._feedback_frame,
            text=f"📝 Bạn đã chọn: {your_letters}",
            font=("Segoe UI", 12)
        )
        your_label.grid(row=2, column=0, pady=5, sticky="w")
        
        # Explanation/Reasoning
        reasoning = pq.original.reasoning
        if reasoning:
            exp_title = ttk.Label(
                self._feedback_frame,
                text="💡 Giải thích:",
                font=("Segoe UI", 12, "bold")
            )
            exp_title.grid(row=3, column=0, pady=(15, 5), sticky="w")
            
            wrap = int(self.winfo_width() * 0.7)
            exp_text = ttk.Label(
                self._feedback_frame,
                text=reasoning,
                font=("Segoe UI", 11),
                wraplength=max(600, wrap),
                justify='left'
            )
            exp_text.grid(row=4, column=0, pady=5, sticky="w", padx=20)

    def _show_icon_overlay(self, icon: str):
        """Show a large icon overlay in the center of the screen."""
        # Remove existing overlay
        if self._icon_overlay:
            try:
                self._icon_overlay.destroy()
            except:
                pass
        
        # Create overlay
        self._icon_overlay = tk.Toplevel(self)
        self._icon_overlay.overrideredirect(True)
        self._icon_overlay.attributes('-topmost', True)
        
        # Make background transparent (Windows)
        self._icon_overlay.attributes('-transparentcolor', 'white')
        self._icon_overlay.configure(bg='white')
        
        # Get screen size
        screen_w = self.winfo_screenwidth()
        screen_h = self.winfo_screenheight()
        
        # Icon size (60% of screen height)
        icon_size = int(screen_h * 0.4)
        
        # Create label with large icon
        label = tk.Label(
            self._icon_overlay, 
            text=icon,
            font=("Segoe UI Emoji", icon_size // 4),
            bg='white'
        )
        label.pack(expand=True, fill='both')
        
        # Center the overlay
        self._icon_overlay.update_idletasks()
        w = self._icon_overlay.winfo_reqwidth()
        h = self._icon_overlay.winfo_reqheight()
        x = (screen_w - w) // 2
        y = (screen_h - h) // 2
        self._icon_overlay.geometry(f"+{x}+{y}")
        
        # Auto-hide after 1.5 seconds
        self._icon_overlay.after(1500, self._hide_icon_overlay)

    def _hide_icon_overlay(self):
        """Hide the icon overlay."""
        if self._icon_overlay:
            try:
                self._icon_overlay.destroy()
            except:
                pass
            self._icon_overlay = None

    def _update_scroll_hint(self):
        self.update_idletasks()
        req_h = self._qa_container.winfo_reqheight()
        vis_h = self.center.canvas.winfo_height()
        self._scroll_is_needed = req_h > vis_h + 10
        if self._scroll_is_needed:
            self._scroll_hint.configure(text="⚠️ Cuộn xuống để xem đầy đủ nội dung câu hỏi và các đáp án.")
        else:
            self._scroll_hint.configure(text="")

    def _prev(self):
        s = getattr(self.app, 'session', None)
        if s is None or s.current_index == 0:
            return
        self._persist_answer()
        s.current_index -= 1
        self._refresh_content()

    def _next(self):
        s = getattr(self.app, 'session', None)
        if s is None or s.current_index >= len(s.questions) - 1:
            return
        self._persist_answer()
        
        # Check if current question answered
        idx = s.current_index
        if not self._answer_submitted.get(idx, False):
            if not messagebox.askyesno("Cảnh báo", "Bạn chưa trả lời câu hỏi này. Bạn có muốn bỏ qua?"):
                return
        
        s.current_index += 1
        self._refresh_content()

    def _persist_answer(self):
        s = getattr(self.app, 'session', None)
        if s is None:
            return
        pq = s.questions[s.current_index]
        if pq.is_multi():
            letters = [letter for letter, var in self._answers_vars if isinstance(var, tk.BooleanVar) and var.get()]
            s.set_answer(s.current_index, letters)
        else:
            sel_var = None
            for letter, var in self._answers_vars:
                sel_var = var
                break
            val = sel_var.get() if sel_var else None
            s.set_answer(s.current_index, [val] if val else [])

    def _back_to_menu(self):
        if messagebox.askyesno("Xác nhận", "Dừng bài thi và quay về menu chính? Tiến trình sẽ bị mất."):
            self._hide_icon_overlay()
            self.app.show_screen('landing')

    def _pause_resume(self):
        s = getattr(self.app, 'session', None)
        if s is None:
            return
        if not s.is_paused():
            s.pause()
            self._pause_btn.configure(text="▶️ Tiếp tục")
            if not self._pause_overlay:
                self._pause_overlay = ttk.Frame(self)
                self._pause_overlay.place(relx=0, rely=0, relwidth=1, relheight=1)
                msg = ttk.Label(self._pause_overlay, text="⏸️ TẠM DỪNG", font=("Segoe UI", 32, "bold"))
                msg.place(relx=0.5, rely=0.5, anchor='center')
        else:
            s.resume()
            self._pause_btn.configure(text="⏸️ Tạm dừng")
            if self._pause_overlay:
                self._pause_overlay.destroy()
                self._pause_overlay = None

    def _submit(self):
        s = getattr(self.app, 'session', None)
        if s is None:
            return
        self._persist_answer()
        
        # Check current question
        idx = s.current_index
        if not self._answer_submitted.get(idx, False):
            answers = s.answers.get(idx, [])
            if answers:
                self._answer_submitted[idx] = True
                self._show_feedback_for_current()
                # Disable answers
                for child in self._answers_frame.winfo_children():
                    for sub in child.winfo_children():
                        if isinstance(sub, (ttk.Checkbutton, ttk.Radiobutton)):
                            sub.configure(state='disabled')
        
        # Count unanswered
        unanswered = [i+1 for i in range(len(s.questions)) if not self._answer_submitted.get(i, False)]
        if unanswered:
            msg = f"Bạn có chắc muốn nộp bài? Các câu {', '.join(map(str, unanswered))} chưa được trả lời!"
        else:
            msg = "Bạn có chắc muốn nộp bài?"
        
        if not messagebox.askyesno("Nộp bài", msg):
            return
        
        # Play outtro sound
        sound_path, icon = play_random_sound("outtro")
        
        # Get delay based on which outro song is playing
        delay_ms = get_outro_delay(sound_path)
        print(f"[DEBUG] Outro: {sound_path.name if sound_path else 'None'}, delay: {delay_ms}ms")
        
        # Show motivational message fullscreen immediately
        self._show_motivational_screen(icon)
        
        # Delay to let sound play, then show results
        self.after(delay_ms, lambda: self._finish_and_show_results())

    def _show_motivational_screen(self, icon: str):
        """Show fullscreen motivational message with icon."""
        # Hide icon overlay if exists
        self._hide_icon_overlay()
        
        # Create fullscreen overlay
        self._motivational_overlay = tk.Toplevel(self)
        self._motivational_overlay.attributes('-fullscreen', True)
        self._motivational_overlay.attributes('-topmost', True)
        self._motivational_overlay.configure(bg='#1a1a2e')
        
        # Container frame
        container = tk.Frame(self._motivational_overlay, bg='#1a1a2e')
        container.place(relx=0.5, rely=0.5, anchor='center')
        
        # Icon
        icon_label = tk.Label(
            container,
            text=icon,
            font=("Segoe UI Emoji", 120),
            bg='#1a1a2e',
            fg='white'
        )
        icon_label.pack(pady=30)
        
        # Motivational text
        text_label = tk.Label(
            container,
            text="Cứ 6 tháng tôi sẽ học một stack mới",
            font=("Segoe UI", 48, "bold"),
            bg='#1a1a2e',
            fg='#00d4ff'
        )
        text_label.pack(pady=20)
        
        # Subtitle
        subtitle = tk.Label(
            container,
            text="🚀 Keep learning, keep growing! 🚀",
            font=("Segoe UI", 24),
            bg='#1a1a2e',
            fg='#888888'
        )
        subtitle.pack(pady=10)

    def _hide_motivational_screen(self):
        """Hide the motivational screen."""
        if hasattr(self, '_motivational_overlay') and self._motivational_overlay:
            try:
                self._motivational_overlay.destroy()
            except:
                pass
            self._motivational_overlay = None

    def _finish_and_show_results(self):
        self._hide_icon_overlay()
        self._hide_motivational_screen()
        self.app.finish_exam()
