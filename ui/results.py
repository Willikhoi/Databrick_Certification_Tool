import sys
import webbrowser
import tkinter as tk
from tkinter import ttk

DEBUG_FIRST_ITEM = False  # set True to inspect the first question in console

class ResultsScreen(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app
        self._window_id = None
        self._category_expanded = {}  # Track which categories are expanded
        self._category_frames = {}    # Store category content frames
        self._category_buttons = {}   # Store category toggle buttons
        self._build()

    def _is_exam_mode(self) -> bool:
        """Check if current session was exam mode."""
        return self.app.settings.data.get('exam_mode', 'exam') == 'exam'

    def _build(self):
        self.columnconfigure(0, weight=1)

        # Title
        title = ttk.Label(self, text="🏆 Kết quả bài thi", font=("Segoe UI", 28, "bold"))
        title.grid(row=0, column=0, columnspan=2, pady=10, sticky='ew')

        # Summary
        self._summary = ttk.Label(self, text="", font=("Segoe UI", 16))
        self._summary.grid(row=1, column=0, columnspan=2, sticky='w', pady=10, padx=20)

        # --- Scrollable area ---
        self._canvas = tk.Canvas(self, highlightthickness=0)
        scrollbar = ttk.Scrollbar(self, orient="vertical", command=self._canvas.yview)

        self._scrollable_frame = ttk.Frame(self._canvas)

        # Update scrollregion whenever inner frame changes size
        self._scrollable_frame.bind(
            "<Configure>",
            lambda e: self._canvas.configure(scrollregion=self._canvas.bbox("all"))
        )

        # Create window and keep its id to set width later
        self._window_id = self._canvas.create_window(
            (0, 0), window=self._scrollable_frame, anchor="nw"
        )

        # Keep inner frame width equal to canvas width (nice wrapping)
        self._canvas.bind(
            "<Configure>",
            lambda e: self._canvas.itemconfigure(self._window_id, width=e.width)
        )

        self._canvas.configure(yscrollcommand=scrollbar.set)
        self._canvas.grid(row=2, column=0, sticky='nsew', padx=20, pady=20)
        scrollbar.grid(row=2, column=1, sticky='ns')

        self.rowconfigure(2, weight=1)

        # Enable wheel scrolling when hovering the scrollable content
        self._enable_mousewheel(self._scrollable_frame)

        # Back button frame
        self._btn_frame = ttk.Frame(self)
        self._btn_frame.grid(row=3, column=0, columnspan=2, pady=10, sticky='ew')
        self._btn_frame.columnconfigure(0, weight=1)
        
        self._back_btn = ttk.Button(self._btn_frame, text="🏠 Quay về Menu chính",
                                    command=lambda: self.app.show_screen('landing'))
        self._back_btn.grid(row=0, column=0, pady=10)

        # Content in scrollable frame
        self._scrollable_frame.columnconfigure(0, weight=1)
        
        # Categories container (will hold collapsible category sections)
        self._categories_container = ttk.Frame(self._scrollable_frame)
        self._categories_container.grid(row=0, column=0, sticky='nsew', pady=10)
        self._categories_container.columnconfigure(0, weight=1)
        self._scrollable_frame.rowconfigure(0, weight=1)

    # ---------- Mouse wheel helpers ----------
    def _enable_mousewheel(self, widget):
        """Bind mouse wheel events when cursor enters the scrollable content."""
        widget.bind("<Enter>", lambda e: self._bind_wheel())
        widget.bind("<Leave>", lambda e: self._unbind_wheel())

    def _bind_wheel(self):
        # Windows/macOS: <MouseWheel>; Linux: Button-4/5
        self._canvas.bind_all("<MouseWheel>", self._on_mousewheel)
        self._canvas.bind_all("<Button-4>", self._on_mousewheel_linux)
        self._canvas.bind_all("<Button-5>", self._on_mousewheel_linux)

    def _unbind_wheel(self):
        self._canvas.unbind_all("<MouseWheel>")
        self._canvas.unbind_all("<Button-4>")
        self._canvas.unbind_all("<Button-5>")

    def _on_mousewheel(self, event):
        delta = event.delta
        if sys.platform == "darwin":
            self._canvas.yview_scroll(-1 * int(delta), "units")
        else:
            self._canvas.yview_scroll(-1 * int(delta / 120), "units")

    def _on_mousewheel_linux(self, event):
        if event.num == 4:  # up
            self._canvas.yview_scroll(-1, "units")
        elif event.num == 5:  # down
            self._canvas.yview_scroll(1, "units")

    # ---------- Toggle category visibility ----------
    def _toggle_category(self, category):
        """Toggle visibility of a category's questions."""
        is_expanded = self._category_expanded.get(category, False)
        self._category_expanded[category] = not is_expanded
        
        frame = self._category_frames.get(category)
        btn = self._category_buttons.get(category)
        
        if frame:
            if is_expanded:
                # Collapse
                frame.grid_remove()
                if btn:
                    current_text = btn.cget("text")
                    btn.configure(text=current_text.replace("▼", "▶"))
            else:
                # Expand
                frame.grid()
                if btn:
                    current_text = btn.cget("text")
                    btn.configure(text=current_text.replace("▶", "▼"))

    # ---------- Populate ----------
    def populate(self):
        session = self.app.session
        correct, total = session.score()
        percent = (correct / total) * 100 if total else 0
        elapsed = self._format_timer(session.elapsed())
        passed = percent >= self.app.settings.data.get('pass_percent', 70)
        bank_name = self.app.bank_name
        
        # Determine mode text
        is_exam = self._is_exam_mode()
        mode_text = "Thi thử" if is_exam else "Luyện tập"
        
        # Build summary text based on mode
        if is_exam:
            self._summary.configure(
                text=f"📚 Bộ đề: {bank_name}\n"
                     f"📋 Chế độ: {mode_text}\n"
                     f"📊 Điểm số: {correct}/{total} ({percent:.1f}%)\n"
                     f"⏱️ Thời gian: {elapsed}\n"
                     f"{'🎉 KẾT QUẢ: ĐẬU' if passed else '😢 KẾT QUẢ: RỚT'}"
            )
        else:
            self._summary.configure(
                text=f"📚 Bộ đề: {bank_name}\n"
                     f"📋 Chế độ: {mode_text}\n"
                     f"📊 Điểm số: {correct}/{total} ({percent:.1f}%)\n"
                     f"⏱️ Thời gian: {elapsed}"
            )
        
        # Update buttons based on mode
        for w in list(self._btn_frame.children.values()):
            w.destroy()
        
        if is_exam:
            # Exam mode - just back button
            self._back_btn = ttk.Button(self._btn_frame, text="🏠 Quay về Menu chính",
                                        command=lambda: self.app.show_screen('landing'))
            self._back_btn.grid(row=0, column=0, pady=10, padx=20)
        else:
            # Practice mode - back button only (restart is handled in exam screen)
            self._back_btn = ttk.Button(self._btn_frame, text="🏠 Quay về Menu chính",
                                        command=lambda: self.app.show_screen('landing'))
            self._back_btn.grid(row=0, column=0, pady=10, padx=20)

        # Clear previous content
        for w in list(self._categories_container.children.values()):
            w.destroy()
        
        self._category_expanded = {}
        self._category_frames = {}
        self._category_buttons = {}

        # Per-category stats
        stats = session.per_category_stats()
        
        # Group questions by category
        questions_by_category = {}
        for i, pq in enumerate(session.questions):
            src = getattr(pq, "original", {})
            cat = self._get_field(src, "category") or "N/A"
            if cat not in questions_by_category:
                questions_by_category[cat] = []
            questions_by_category[cat].append((i, pq))

        # Optional debug
        if DEBUG_FIRST_ITEM and session.questions:
            pq0 = session.questions[0]
            print("[DEBUG] type(pq.original):", type(getattr(pq0, "original", None)))
            print("[DEBUG] pq.original:", getattr(pq0, "original", None))
            print("[DEBUG] pq.correct_display_letters:", getattr(pq0, "correct_display_letters", None))
            print("[DEBUG] session.answers[0]:", session.answers.get(0, None))

        # Build collapsible sections for each category
        row_idx = 0
        for category in sorted(questions_by_category.keys()):
            cat_correct, cat_total = stats.get(category, (0, 0))
            cat_percent = (cat_correct / cat_total * 100) if cat_total else 0
            
            # Status indicator
            if cat_percent >= 80:
                status_icon = "🟢"
            elif cat_percent >= 50:
                status_icon = "🟡"
            else:
                status_icon = "🔴"
            
            # Category header frame
            header_frame = ttk.Frame(self._categories_container)
            header_frame.grid(row=row_idx, column=0, sticky='ew', pady=(5, 0))
            header_frame.columnconfigure(0, weight=1)
            
            # Toggle button for category
            btn_text = f"▶ {status_icon} {category} - {cat_correct}/{cat_total} ({cat_percent:.1f}%)"
            toggle_btn = ttk.Button(
                header_frame,
                text=btn_text,
                command=lambda c=category: self._toggle_category(c),
                style="Category.TButton"
            )
            toggle_btn.grid(row=0, column=0, sticky='ew', padx=5)
            self._category_buttons[category] = toggle_btn
            
            row_idx += 1
            
            # Category content frame (initially hidden)
            content_frame = ttk.Frame(self._categories_container)
            content_frame.grid(row=row_idx, column=0, sticky='ew', padx=(20, 0))
            content_frame.columnconfigure(0, weight=1)
            content_frame.grid_remove()  # Hidden by default
            self._category_frames[category] = content_frame
            self._category_expanded[category] = False
            
            # Build questions for this category
            questions = questions_by_category[category]
            for q_idx, (i, pq) in enumerate(questions):
                self._build_question_block(content_frame, i, pq, session, q_idx)
            
            row_idx += 1

    def _build_question_block(self, parent, i, pq, session, local_idx):
        """Build a single question block inside a category."""
        chosen_raw = session.answers.get(i, [])
        chosen_letters = sorted(self._normalize_answers_to_letters(chosen_raw))

        # Extract from pq.original
        src = getattr(pq, "original", {})
        q_text = self._get_field(src, "question") or "N/A"
        reasoning = self._get_field(src, "reasoning") or "N/A"
        url = self._get_field(src, "link")

        # Determine correct letters
        actual_letters = sorted(self._get_actual_letters(src, pq))

        # Compare correctness (exact match set-wise)
        ok = set(chosen_letters) == set(actual_letters)

        # Map letters to texts
        correct_texts = self._letters_to_texts(actual_letters, pq.display_choices)
        chosen_texts = self._letters_to_texts(chosen_letters, pq.display_choices)

        # Container for this question
        block = ttk.Frame(parent)
        block.pack(fill='x', expand=True, pady=(4, 6))

        # --- Header row (INLINE, no grid column drift) ---
        header_prefix_text = (
            f"Q{i+1}: {'Correct' if ok else 'Incorrect'} | "
            f"Correct: {', '.join(actual_letters) or 'N/A'} |"
        )
        your_text = f" Your: {', '.join(chosen_letters) or 'N/A'}"
        your_color = "green" if ok else "red"

        header_frame = ttk.Frame(block)
        header_frame.grid(row=0, column=0, sticky='w')

        ttk.Label(
            header_frame,
            text=header_prefix_text,
            font=("Segoe UI", 12, "bold"),
            wraplength=0
        ).pack(side='left')

        ttk.Label(
            header_frame,
            text=your_text,
            font=("Segoe UI", 12, "bold"),
            foreground=your_color,
            wraplength=0
        ).pack(side='left')

        # Question content
        ttk.Label(block, text="📋 Câu hỏi:", font=("Segoe UI", 11, "bold")).grid(row=1, column=0, sticky='w', pady=(6, 0))
        ttk.Label(block, text=q_text, font=("Segoe UI", 11),
                  wraplength=max(self._canvas.winfo_width(), 900), justify='left').grid(row=2, column=0, sticky='w', padx=(10, 0))

        # Correct Answer(s) content
        label_text = "✅ Đáp án đúng:" if len(actual_letters) <= 1 else "✅ Các đáp án đúng:"
        ttk.Label(block, text=label_text, font=("Segoe UI", 11, "bold")).grid(row=3, column=0, sticky='w', pady=(6, 0))
        ttk.Label(block, text=("\n".join(correct_texts) if correct_texts else "N/A"), font=("Segoe UI", 11),
                  wraplength=max(self._canvas.winfo_width(), 900), justify='left').grid(row=4, column=0, sticky='w', padx=(10, 0))

        # The option(s) you chose (content)
        your_label = "📝 Bạn đã chọn:" if len(chosen_texts) <= 1 else "📝 Các lựa chọn của bạn:"
        ttk.Label(block, text=your_label, font=("Segoe UI", 11, "bold")).grid(row=5, column=0, sticky='w', pady=(6, 0))
        ttk.Label(block, text=("\n".join(chosen_texts) if chosen_texts else "N/A"), font=("Segoe UI", 11),
                  wraplength=max(self._canvas.winfo_width(), 900), justify='left', foreground=your_color)\
            .grid(row=6, column=0, sticky='w', padx=(10, 0))

        # Reasoning
        ttk.Label(block, text="💡 Giải thích:", font=("Segoe UI", 11, "bold")).grid(row=7, column=0, sticky='w', pady=(6, 0))
        ttk.Label(block, text=reasoning, font=("Segoe UI", 11),
                  wraplength=max(self._canvas.winfo_width(), 900), justify='left').grid(row=8, column=0, sticky='w', padx=(10, 0))

        # Read more (if available)
        if url and isinstance(url, str) and url.strip():
            ttk.Button(block, text="Read more", command=lambda u=url: self._open_link(u))\
                .grid(row=9, column=0, sticky='w', pady=(8, 0))

        # Separator between question blocks
        sep = ttk.Separator(parent, orient='horizontal')
        sep.pack(fill='x', pady=(10, 10))

    # ---------- Helpers ----------
    def _get_field(self, src, key, default=None):
        """Safe getter for dicts or objects."""
        try:
            if isinstance(src, dict):
                val = src.get(key, default)
            else:
                val = getattr(src, key, default)
            return val
        except Exception:
            return default

    def _get_actual_letters(self, src, pq):
        """
        Always use the display letters from PreparedQuestion.
        """
        return self._normalize_answers_to_letters(pq.correct_display_letters)

    def _normalize_answers_to_letters(self, raw):
        """
        Normalize incoming answers (letters or numeric indexes) into letters:
        - 'A', 'b' -> 'A', 'B'
        - 0, '0' -> 'A'; 1 -> 'B', etc.
        """
        if raw is None:
            return []
        if isinstance(raw, (str, int)):
            raw = [raw]
        letters = []
        for x in raw:
            if isinstance(x, int) or (isinstance(x, str) and x.isdigit()):
                idx = int(x)
                if 0 <= idx < 26:
                    letters.append(chr(ord('A') + idx))
            elif isinstance(x, str) and x.strip():
                letters.append(x.strip().upper())
        return letters

    def _letters_to_texts(self, letters, display_choices):
        """
        Convert letters (e.g., ['A','C']) to their corresponding choice strings
        using the provided display_choices list of (letter, text).
        """
        if isinstance(letters, str):
            letters = [letters]
        results = []
        letter_to_text = {L.upper(): txt for L, txt in display_choices}
        for L in letters or []:
            txt = letter_to_text.get(L.upper(), "N/A")
            results.append(txt)
        return results

    def _open_link(self, url: str):
        try:
            webbrowser.open_new_tab(url)
        except Exception:
            pass

    def _format_timer(self, seconds: float) -> str:
        s = int(max(0, seconds))
        h = s // 3600
        m = (s % 3600) // 60
        sec = s % 60
        return f"{h:02d}:{m:02d}:{sec:02d}"