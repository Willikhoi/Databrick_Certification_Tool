import tkinter as tk
from tkinter import ttk, messagebox
from pathlib import Path
import random
import sys
import os

from ui.widgets import Tooltip, ScrollableFrame, FormattedTextDisplay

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
        
        # Practice mode completion tracking
        self._practice_completed = False
        self._practice_end_frame = None
        
        self._build()
        self.bind("<Configure>", self._on_resize)
        # Keyboard navigation
        self.bind_all('<Left>', lambda e: self._prev())
        self.bind_all('<Right>', lambda e: self._next())

    def _is_practice_mode(self) -> bool:
        """Check if current session is in practice mode."""
        return self.app.settings.data.get('exam_mode', 'exam') == 'practice'
    
    def _is_sound_enabled(self) -> bool:
        """Check if sound effects are enabled."""
        return self.app.settings.data.get('sound_enabled', True)

    def on_show(self):
        # Called by App.show_screen when this screen is raised
        if getattr(self.app, 'session', None) is None:
            messagebox.showwarning("No Exam", "No exam session found. Please start an exam from the main menu.")
            return
        # Reset tracking for new exam
        self._answer_submitted = {}
        self._practice_completed = False
        # Clear any practice end frame
        if self._practice_end_frame:
            self._practice_end_frame.destroy()
            self._practice_end_frame = None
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
        
        # Question display with code highlighting
        self._question_frame = ttk.Frame(self._qa_container)
        self._question_frame.grid(row=0, column=0, sticky="nsew", pady=10)
        self._question_frame.columnconfigure(0, weight=1)
        
        # Question type hint (multi-choice indicator)
        self._question_hint = ttk.Label(
            self._question_frame, text="", 
            font=("Segoe UI", 12, "italic"),
            foreground="gray"
        )
        self._question_hint.grid(row=0, column=0, sticky="w", pady=(0, 5))
        
        # Question text with formatting support (bold for question text)
        self._question_display = FormattedTextDisplay(self._question_frame, bold=True)
        self._question_display.grid(row=1, column=0, sticky="nsew")
        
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
        # Update wraplength for answer labels
        wrap = int(self.winfo_width() * 0.7)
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
            session = self.app.session
            
            # Check if in exam mode with time limit
            if not self._is_practice_mode() and session.time_limit_seconds:
                remaining = session.remaining_time()
                if remaining is not None:
                    if remaining <= 0 and not self._practice_completed:
                        # Time's up - auto submit
                        self._status_labels['timer'].configure(text="⏱️ Hết giờ!", foreground="red")
                        self._auto_submit_on_timeout()
                        return
                    else:
                        # Show remaining time with color warning
                        timer_text = f"⏱️ Còn lại: {self._format_timer(remaining)}"
                        if remaining <= 60:
                            self._status_labels['timer'].configure(text=timer_text, foreground="red")
                        elif remaining <= 300:
                            self._status_labels['timer'].configure(text=timer_text, foreground="orange")
                        else:
                            self._status_labels['timer'].configure(text=timer_text, foreground="black")
            else:
                # Practice mode - show elapsed time
                self._status_labels['timer'].configure(text=f"⏱️ {self._format_timer(session.elapsed())}", foreground="black")
        
        self.after(500, self._tick_timer)

    def _auto_submit_on_timeout(self):
        """Auto-submit when time runs out in exam mode."""
        messagebox.showinfo("Hết giờ", "Thời gian làm bài đã hết! Bài thi sẽ được nộp tự động.")
        self._do_submit(skip_confirmation=True)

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
            self._question_hint.configure(text="(Chọn nhiều đáp án)")
        else:
            self._question_hint.configure(text="")
        
        # Set question text with formatting
        self._question_display.set_text(pq.original.question)
        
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
        
        # Show feedback if already answered (only in practice mode)
        if already_answered and self._is_practice_mode():
            self._show_feedback_for_current()
        
        # Update navigation buttons
        self._prev_btn.state(['!disabled'] if idx > 0 else ['disabled'])
        
        # Change Next button based on mode and position
        if idx >= total - 1:
            if self._is_practice_mode():
                # In practice mode, last question doesn't need submit button
                # The options will appear after answering
                self._next_btn.configure(text="Câu tiếp ➡️", command=self._next)
                self._next_btn.state(['disabled'])  # Disable since there's no next
            else:
                # In exam mode, show submit button
                self._next_btn.configure(text="✅ Nộp bài", command=self._submit)
                self._next_btn.state(['!disabled'])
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
            # Only auto-show feedback in practice mode
            if self._is_practice_mode():
                # Mark as submitted
                self._answer_submitted[idx] = True
                
                # Show feedback
                self._show_feedback_for_current()
                
                # Disable answer widgets
                for child in self._answers_frame.winfo_children():
                    for sub in child.winfo_children():
                        if isinstance(sub, (ttk.Checkbutton, ttk.Radiobutton)):
                            sub.configure(state='disabled')
                
                # Check if this is the last question in practice mode
                if idx >= len(session.questions) - 1:
                    self._show_practice_end_options()
            # In exam mode, just save the answer without showing feedback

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
        
        # Play sound and show icon only if enabled
        icon = None
        if self._is_sound_enabled():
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
        else:
            # No sound - just show text feedback
            if is_correct:
                result_text = "✅ CHÍNH XÁC!"
                result_color = "green"
            else:
                result_text = "❌ SAI RỒI!"
                result_color = "red"
        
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
            
            # Use FormattedTextDisplay for reasoning with code highlighting (not bold)
            exp_display = FormattedTextDisplay(self._feedback_frame, bold=False)
            exp_display.set_text(reasoning)
            exp_display.grid(row=4, column=0, pady=5, sticky="nsew", padx=20)

    def _show_icon_overlay(self, icon: str):
        """Show a large icon overlay in the center of the screen."""
        if not icon:
            return
            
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

    def _show_practice_end_options(self):
        """Show options at the end of practice mode: Restart or End."""
        self._practice_completed = True
        
        # Clear existing practice end frame if any
        if self._practice_end_frame:
            self._practice_end_frame.destroy()
        
        # Create frame for end options at the bottom of feedback
        self._practice_end_frame = ttk.Frame(self._feedback_frame)
        self._practice_end_frame.grid(row=10, column=0, pady=30, sticky="ew")
        
        # Completion message
        complete_label = ttk.Label(
            self._practice_end_frame,
            text="🎉 Bạn đã hoàn thành tất cả câu hỏi!",
            font=("Segoe UI", 14, "bold"),
            foreground="green"
        )
        complete_label.grid(row=0, column=0, columnspan=2, pady=10)
        
        # Show score summary
        session = self.app.session
        correct, total = session.score()
        percent = (correct / total) * 100 if total else 0
        
        score_label = ttk.Label(
            self._practice_end_frame,
            text=f"📊 Điểm số: {correct}/{total} ({percent:.1f}%)",
            font=("Segoe UI", 12)
        )
        score_label.grid(row=1, column=0, columnspan=2, pady=5)
        
        # Buttons
        btn_frame = ttk.Frame(self._practice_end_frame)
        btn_frame.grid(row=2, column=0, columnspan=2, pady=15)
        
        restart_btn = ttk.Button(
            btn_frame,
            text="🔄 Luyện tập lại",
            command=self._restart_practice
        )
        restart_btn.grid(row=0, column=0, padx=15, ipadx=10, ipady=5)
        Tooltip(restart_btn, "Trộn lại câu hỏi và bắt đầu luyện tập mới")
        
        end_btn = ttk.Button(
            btn_frame,
            text="🏠 Kết thúc",
            command=self._end_practice
        )
        end_btn.grid(row=0, column=1, padx=15, ipadx=10, ipady=5)
        Tooltip(end_btn, "Quay về menu chính")

    def _restart_practice(self):
        """Restart practice with reshuffled questions."""
        self._hide_icon_overlay()
        if self._practice_end_frame:
            self._practice_end_frame.destroy()
            self._practice_end_frame = None
        self._practice_completed = False
        self._answer_submitted = {}
        self.app.restart_practice()

    def _end_practice(self):
        """End practice and return to main menu."""
        self._hide_icon_overlay()
        if self._practice_end_frame:
            self._practice_end_frame.destroy()
            self._practice_end_frame = None
        self._practice_completed = False
        self.app.show_screen('landing')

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
        
        # Check if current question answered (only warn in practice mode if not answered)
        idx = s.current_index
        if self._is_practice_mode():
            # In practice mode, must answer before proceeding
            if not self._answer_submitted.get(idx, False):
                if not messagebox.askyesno("Cảnh báo", "Bạn chưa trả lời câu hỏi này. Bạn có muốn bỏ qua?"):
                    return
        else:
            # In exam mode, just mark as visited (no auto-feedback)
            pass
        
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
                
                # Create a container for pause content
                pause_container = ttk.Frame(self._pause_overlay)
                pause_container.place(relx=0.5, rely=0.5, anchor='center')
                
                msg = ttk.Label(pause_container, text="⏸️ TẠM DỪNG", font=("Segoe UI", 32, "bold"))
                msg.pack(pady=20)
                
                hint = ttk.Label(pause_container, text="Nhấn nút bên dưới để tiếp tục", font=("Segoe UI", 14))
                hint.pack(pady=10)
                
                resume_btn = ttk.Button(pause_container, text="▶️ Tiếp tục", command=self._pause_resume)
                resume_btn.pack(pady=20, ipadx=20, ipady=10)
                
                # Allow clicking anywhere on overlay to resume
                self._pause_overlay.bind("<Button-1>", lambda e: self._pause_resume())
        else:
            s.resume()
            self._pause_btn.configure(text="⏸️ Tạm dừng")
            if self._pause_overlay:
                self._pause_overlay.destroy()
                self._pause_overlay = None

    def _submit(self):
        """Handle submit button click (exam mode only)."""
        self._do_submit(skip_confirmation=False)
    
    def _do_submit(self, skip_confirmation=False):
        """Perform the actual submission."""
        s = getattr(self.app, 'session', None)
        if s is None:
            return
        self._persist_answer()
        
        # In exam mode, count questions with answers (not necessarily submitted with feedback)
        unanswered = []
        for i in range(len(s.questions)):
            answers = s.answers.get(i, [])
            if not answers:
                unanswered.append(i + 1)
        
        if not skip_confirmation:
            if unanswered:
                msg = f"Bạn có chắc muốn nộp bài? Các câu {', '.join(map(str, unanswered))} chưa được trả lời!"
            else:
                msg = "Bạn có chắc muốn nộp bài?"
            
            if not messagebox.askyesno("Nộp bài", msg):
                return
        
        # Play outtro sound only if enabled
        sound_path = None
        icon = "🏆"
        if self._is_sound_enabled():
            sound_path, icon = play_random_sound("outtro")
            # Get delay based on which outro song is playing
            delay_ms = get_outro_delay(sound_path)
            print(f"[DEBUG] Outro: {sound_path.name if sound_path else 'None'}, delay: {delay_ms}ms")
            
            # Show motivational message fullscreen immediately
            self._show_motivational_screen(icon)
            
            # Delay to let sound play, then show results
            self.after(delay_ms, lambda: self._finish_and_show_results())
        else:
            # No sound - go directly to results
            self._finish_and_show_results()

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
