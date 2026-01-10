
import tkinter as tk
from tkinter import ttk
from pathlib import Path
from settings import Settings
from models import QuestionBank
from exam import ExamSession
from ui.landing import LandingScreen
from ui.exam_window import ExamScreen
from ui.results import ResultsScreen

class App:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("🎓 Databricks Certification Practice")
        # Maximized window (platform-friendly)
        try:
            self.root.state('zoomed')
        except Exception:
            sw = self.root.winfo_screenwidth()
            sh = self.root.winfo_screenheight()
            self.root.geometry(f"{sw}x{sh}+0+0")
        # Global styles
        style = ttk.Style()
        style.configure('.', font=('Segoe UI', 12))
        # State
        self.settings = Settings(Path('settings.json'))
        self.settings.load()
        self.bank_name = 'N/A'
        self.session: ExamSession = None
        # Screens
        self.container = ttk.Frame(root)
        self.container.pack(fill='both', expand=True)
        self.screens = {}
        for name, cls in [('landing', LandingScreen), ('exam', ExamScreen), ('results', ResultsScreen)]:
            frame = cls(self.container, self)
            frame.grid(row=0, column=0, sticky='nsew')
            self.screens[name] = frame
        self.container.rowconfigure(0, weight=1)
        self.container.columnconfigure(0, weight=1)
        self.show_screen('landing')

    def show_screen(self, name: str):
        frame = self.screens[name]
        frame.tkraise()
        # Special populate hooks
        if name == 'results':
            frame.populate()
        if name == 'exam':
            try:
                frame.on_show()
            except Exception as e:
                print(f"[ERROR] Exception in on_show: {e}")
                import traceback
                traceback.print_exc()

    def start_exam(self):
        # Load bank, filter by categories, create session
        path = Path(self.settings.data['bank_path'])
        bank = QuestionBank(path)
        valid_count, skipped = bank.load()
        print(f"[DEBUG] Loaded {valid_count} questions, skipped {skipped}")
        print(f"[DEBUG] Categories: {bank.categories}")
        
        # Use all questions (no category filter for simplicity)
        filtered = bank.questions
        num_q = self.settings.data.get('num_questions', 10)
        
        print(f"[DEBUG] Filtered questions: {len(filtered)}, num_q: {num_q}")
        
        if not filtered:
            from tkinter import messagebox
            messagebox.showerror("Lỗi", "Không tìm thấy câu hỏi nào trong bộ đề!")
            return
        
        # Get time limit for exam mode
        exam_mode = self.settings.data.get('exam_mode', 'exam')
        time_limit = None
        if exam_mode == 'exam':
            time_limit = self.settings.data.get('time_limit_minutes', 90)
        
        self.session = ExamSession(filtered, num_q, time_limit_minutes=time_limit)
        self.session.start()
        self.bank_name = path.name
        self.show_screen('exam')

    def restart_practice(self):
        """Restart practice mode with reshuffled questions."""
        if self.session:
            self.session.restart_with_shuffle()
            self.show_screen('exam')

    def finish_exam(self):
        self.show_screen('results')

    def quit(self):
        self.root.quit()

if __name__ == '__main__':
    root = tk.Tk()
    app = App(root)
    root.mainloop()
