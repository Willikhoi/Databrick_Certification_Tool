
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
from models import QuestionBank
from ui.widgets import Tooltip, ScrollableFrame

class CustomizationScreen(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app
        self.category_vars = {}
        self._num_questions_var = tk.StringVar()
        self._pass_percent_var = tk.StringVar()
        self._bank_label = None
        self._category_container = None
        self._warning_label = None
        self._build()
        self._load_settings_into_ui()

    def _build(self):
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)
        container = ttk.Frame(self)
        container.grid(row=0, column=0, sticky="nsew", padx=20, pady=20)
        container.columnconfigure(0, weight=1)

        title = ttk.Label(container, text="Customization/Settings", font=("Segoe UI", 24, "bold"))
        title.grid(row=0, column=0, pady=20)

        # Select Quiz Bank
        bank_frame = ttk.Frame(container)
        bank_frame.grid(row=1, column=0, sticky="ew", pady=10)
        bank_frame.columnconfigure(1, weight=1)
        ttk.Label(bank_frame, text="Select Quiz Bank (JSON):", font=("Segoe UI", 15, "bold")).grid(row=0, column=0, sticky="w")
        select_btn = ttk.Button(bank_frame, text="Browse", command=self._browse_bank)
        select_btn.grid(row=0, column=2, padx=10)
        Tooltip(select_btn, "Browse for a JSON question bank")
        self._bank_label = ttk.Label(bank_frame, text="None", font=("Segoe UI", 12))
        self._bank_label.grid(row=0, column=1, sticky="w")

        # Categories
        cat_frame = ttk.Frame(container)
        cat_frame.grid(row=2, column=0, sticky="nsew", pady=10)
        cat_frame.columnconfigure(0, weight=1)
        ttk.Label(cat_frame, text="Select Categories:", font=("Segoe UI", 15, "bold")).grid(row=0, column=0, sticky="w")
        sf = ScrollableFrame(cat_frame)
        sf.grid(row=1, column=0, sticky="nsew")
        cat_frame.rowconfigure(1, weight=1)
        self._category_container = sf.inner

        # Number of questions
        num_frame = ttk.Frame(container)
        num_frame.grid(row=3, column=0, sticky="ew", pady=10)
        ttk.Label(num_frame, text="Number of questions:", font=("Segoe UI", 15, "bold")).grid(row=0, column=0, sticky="w")
        num_entry = ttk.Entry(num_frame, textvariable=self._num_questions_var)
        num_entry.grid(row=0, column=1, padx=10)
        Tooltip(num_entry, "Enter how many questions the exam should have")

        # Pass percent
        pass_frame = ttk.Frame(container)
        pass_frame.grid(row=4, column=0, sticky="ew", pady=10)
        ttk.Label(pass_frame, text="Pass percentage (%):", font=("Segoe UI", 15, "bold")).grid(row=0, column=0, sticky="w")
        pass_entry = ttk.Entry(pass_frame, textvariable=self._pass_percent_var)
        pass_entry.grid(row=0, column=1, padx=10)
        Tooltip(pass_entry, "Enter percentage considered as PASS")

        # Warning label
        self._warning_label = ttk.Label(container, text="", foreground="red")
        self._warning_label.grid(row=5, column=0, sticky="w")

        # Bottom buttons
        btn_frame = ttk.Frame(container)
        btn_frame.grid(row=6, column=0, sticky="ew", pady=20)
        for i in range(3):
            btn_frame.columnconfigure(i, weight=1)
        reset_btn = ttk.Button(btn_frame, text="Reset to default setting", command=self._reset)
        reset_btn.grid(row=0, column=0, sticky="w")
        Tooltip(reset_btn, "Reset settings to default")
        save_btn = ttk.Button(btn_frame, text="Save Setting", command=self._save)
        save_btn.grid(row=0, column=1)
        Tooltip(save_btn, "Save settings to file")
        back_btn = ttk.Button(btn_frame, text="Back to Main Menu", command=lambda: self.app.show_screen('landing'))
        back_btn.grid(row=0, column=2, sticky="e")
        Tooltip(back_btn, "Return to main menu")

    def _load_settings_into_ui(self):
        s = self.app.settings.data
        bank_path = s.get('bank_path')
        self._bank_label.configure(text=bank_path if bank_path else 'None')
        self._num_questions_var.set(str(s.get('num_questions', 10)))
        self._pass_percent_var.set(str(s.get('pass_percent', 70)))
        self._populate_categories()

    def _browse_bank(self):
        path = filedialog.askopenfilename(title='Select JSON Question Bank', filetypes=[('JSON files', '*.json')])
        if not path:
            return
        self.app.settings.data['bank_path'] = path
        self._bank_label.configure(text=path)
        self._populate_categories()

    def _populate_categories(self):
        # Clear previous
        for child in list(self._category_container.children.values()):
            child.destroy()
        self.category_vars.clear()
        path = self.app.settings.data.get('bank_path')
        if not path:
            ttk.Label(self._category_container, text="No category found").grid(row=0, column=0, sticky="w")
            return
        try:
            bank = QuestionBank(Path(path))
            bank.load()
            cats = bank.categories
            if not cats:
                ttk.Label(self._category_container, text="No category found").grid(row=0, column=0, sticky="w")
                return
            for i, cat in enumerate(cats):
                var = tk.BooleanVar(value=True)
                cb = ttk.Checkbutton(self._category_container, text=cat, variable=var)
                cb.grid(row=i, column=0, sticky="w")
                self.category_vars[cat] = var
        except Exception as e:
            ttk.Label(self._category_container, text=f"Error loading bank: {e}").grid(row=0, column=0, sticky="w")

    def _validate_numbers(self) -> bool:
        # Validate num_questions and pass_percent
        warn_msgs = []
        try:
            num_q = int(self._num_questions_var.get())
            if num_q <= 0:
                warn_msgs.append("Number of questions must be positive integer")
        except Exception:
            warn_msgs.append("Number of questions must be an integer")
        try:
            pass_p = int(self._pass_percent_var.get())
            if not (0 <= pass_p <= 100):
                warn_msgs.append("Pass percentage must be between 0 and 100")
        except Exception:
            warn_msgs.append("Pass percentage must be an integer")
        # Check against available questions in selected categories
        path = self.app.settings.data.get('bank_path')
        if path and not warn_msgs:
            try:
                bank = QuestionBank(Path(path))
                bank.load()
                selected = [c for c, v in self.category_vars.items() if v.get()]
                if selected:
                    available = [q for q in bank.questions if (q.category or 'N/A') in selected]
                    if num_q > len(available):
                        warn_msgs.append("Number of questions exceeds available in selected categories")
                else:
                    warn_msgs.append("No category selected")
            except Exception as e:
                warn_msgs.append(f"Bank load error: {e}")
        self._warning_label.configure(text="; ".join(warn_msgs))
        return len(warn_msgs) == 0

    def _reset(self):
        self.app.settings.reset()
        self._load_settings_into_ui()
        messagebox.showinfo("Reset", "Settings reset to default.")

    def _save(self):
        if not self._validate_numbers():
            messagebox.showerror("Invalid Settings", "Please fix the highlighted warnings before saving.")
            return
        s = self.app.settings.data
        s['num_questions'] = int(self._num_questions_var.get())
        s['pass_percent'] = int(self._pass_percent_var.get())
        s['selected_categories'] = [c for c, v in self.category_vars.items() if v.get()]
        self.app.settings.save()
        messagebox.showinfo("Saved", "Settings saved successfully.")
