
import tkinter as tk
from tkinter import ttk
import re

class Tooltip:
    def __init__(self, widget, text: str):
        self.widget = widget
        self.text = text
        self.tipwindow = None
        widget.bind("<Enter>", self.show)
        widget.bind("<Leave>", self.hide)

    def show(self, event=None):
        if self.tipwindow or not self.text:
            return
        x = self.widget.winfo_rootx() + 20
        y = self.widget.winfo_rooty() + 10
        self.tipwindow = tw = tk.Toplevel(self.widget)
        tw.wm_overrideredirect(True)
        tw.wm_geometry(f"+{x}+{y}")
        label = ttk.Label(tw, text=self.text, background="#ffffe0", relief=tk.SOLID, borderwidth=1)
        label.pack(ipadx=6, ipady=4)

    def hide(self, event=None):
        tw = self.tipwindow
        if tw:
            tw.destroy()
            self.tipwindow = None


class FormattedTextDisplay(tk.Frame):
    """
    A text display widget that supports code highlighting.
    - Bold text for questions
    - Code blocks with monospace font and background
    - Inline code highlighted
    """
    
    # Code-related patterns to detect code blocks
    CODE_INDICATORS = [
        r'spark\.', r'df\.', r'dbutils\.', r'\.read\(', r'\.write\(',
        r'\.format\(', r'\.option\(', r'\.load\(', r'\.save\(',
        r'SELECT\s', r'FROM\s', r'WHERE\s', r'CREATE\s', r'INSERT\s',
        r'=\s*spark', r'=\s*df', r'import\s', r'def\s', r'class\s',
    ]
    
    def __init__(self, parent, text="", bold=False, **kwargs):
        super().__init__(parent, **kwargs)
        
        self._bold = bold
        
        self.text_widget = tk.Text(
            self,
            wrap=tk.WORD,
            font=("Segoe UI", 12, "bold") if bold else ("Segoe UI", 12),
            relief=tk.FLAT,
            borderwidth=0,
            highlightthickness=0,
            padx=5,
            pady=5,
            cursor="arrow",
            state=tk.DISABLED,
            height=1,  # Will auto-adjust
        )
        self.text_widget.pack(fill=tk.BOTH, expand=True)
        
        # Make background match parent
        try:
            bg = self.winfo_toplevel().cget('bg')
            self.text_widget.configure(background=bg)
            self.configure(background=bg)
        except:
            pass
        
        # Configure tags for different styles
        self._configure_tags()
        
        if text:
            self.set_text(text)
    
    def _configure_tags(self):
        """Configure text tags for styling."""
        base_font = ("Segoe UI", 12, "bold") if self._bold else ("Segoe UI", 12)
        
        # Normal text
        self.text_widget.tag_configure("normal", font=base_font)
        
        # Code block style - monospace font with background
        self.text_widget.tag_configure(
            "code_block",
            font=("Consolas", 11),
            background="#f0f0f0",
            foreground="#333333",
            lmargin1=15,
            lmargin2=15,
            spacing1=3,
            spacing3=3,
        )
        
        # Inline code style
        self.text_widget.tag_configure(
            "inline_code",
            font=("Consolas", 11),
            background="#e8e8e8",
            foreground="#d63384"
        )
    
    def set_text(self, text: str):
        """Set and format the text content."""
        self.text_widget.configure(state=tk.NORMAL)
        self.text_widget.delete("1.0", tk.END)
        
        # Process and insert formatted text
        self._insert_formatted_text(text)
        
        # Auto-adjust height
        self._adjust_height()
        
        self.text_widget.configure(state=tk.DISABLED)
    
    def _is_code_line(self, line: str) -> bool:
        """Check if a line looks like code."""
        stripped = line.strip()
        
        # Check if line starts with tab or 4+ spaces (indented code)
        if line.startswith('\t') or line.startswith('    '):
            return True
        
        # Check for code indicators
        for pattern in self.CODE_INDICATORS:
            if re.search(pattern, stripped, re.IGNORECASE):
                return True
        
        return False
    
    def _insert_formatted_text(self, text: str):
        """Insert text with appropriate formatting."""
        lines = text.split('\n')
        i = 0
        
        while i < len(lines):
            line = lines[i]
            stripped = line.strip()
            
            # Check if this starts a code block (indented line)
            if line.startswith('\t') or line.startswith('    '):
                # Collect consecutive indented lines
                code_lines = []
                while i < len(lines):
                    current = lines[i]
                    if current.startswith('\t') or current.startswith('    ') or current.strip() == '':
                        # Check if empty line is followed by non-code
                        if current.strip() == '' and i + 1 < len(lines):
                            next_line = lines[i + 1]
                            if not (next_line.startswith('\t') or next_line.startswith('    ')):
                                break
                        code_lines.append(current)
                        i += 1
                    else:
                        break
                
                # Clean and insert code block
                if code_lines:
                    code_text = self._clean_code_block(code_lines)
                    if code_text.strip():
                        self.text_widget.insert(tk.END, code_text, "code_block")
                        self.text_widget.insert(tk.END, "\n", "normal")
            else:
                # Regular line - check for inline code patterns
                self._insert_line_with_inline_code(stripped)
                self.text_widget.insert(tk.END, "\n", "normal")
                i += 1
    
    def _clean_code_block(self, lines: list) -> str:
        """Clean up code block by removing common leading whitespace."""
        # Find minimum indentation
        min_indent = float('inf')
        for line in lines:
            if line.strip():
                # Count leading whitespace
                stripped = line.lstrip('\t ')
                indent = len(line) - len(stripped)
                min_indent = min(min_indent, indent)
        
        if min_indent == float('inf'):
            min_indent = 0
        
        # Remove common indentation
        cleaned = []
        for line in lines:
            if len(line) >= min_indent:
                cleaned.append(line[min_indent:])
            else:
                cleaned.append(line.strip())
        
        # Remove trailing empty lines
        while cleaned and not cleaned[-1].strip():
            cleaned.pop()
        
        return '\n'.join(cleaned)
    
    def _insert_line_with_inline_code(self, line: str):
        """Insert a line, detecting and highlighting inline code."""
        # Pattern for inline code: ''code'' or 'code' or `code`
        # Be careful not to match normal apostrophes in text
        pattern = r"(''[^']+''|`[^`]+`)"
        
        last_end = 0
        for match in re.finditer(pattern, line):
            # Insert text before the match
            if match.start() > last_end:
                self.text_widget.insert(tk.END, line[last_end:match.start()], "normal")
            
            # Insert the code (without the quotes)
            code = match.group(0)
            # Remove surrounding quotes
            if code.startswith("''") and code.endswith("''"):
                code = code[2:-2]
            elif code.startswith("`") and code.endswith("`"):
                code = code[1:-1]
            
            self.text_widget.insert(tk.END, code, "inline_code")
            last_end = match.end()
        
        # Insert remaining text
        if last_end < len(line):
            self.text_widget.insert(tk.END, line[last_end:], "normal")
    
    def _adjust_height(self):
        """Adjust the height of the text widget to fit content."""
        self.text_widget.update_idletasks()
        
        # Count actual display lines
        content = self.text_widget.get("1.0", "end-1c")
        num_lines = content.count('\n') + 1
        
        # Add some padding
        height = max(1, num_lines)
        self.text_widget.configure(height=height)


class ScrollableFrame(ttk.Frame):
    def __init__(self, parent, *args, **kwargs):
        super().__init__(parent, *args, **kwargs)
        canvas = tk.Canvas(self, highlightthickness=0)
        vsb = ttk.Scrollbar(self, orient="vertical", command=canvas.yview)
        inner = ttk.Frame(canvas)
        inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas_window = canvas.create_window((0,0), window=inner, anchor="nw")
        canvas.configure(yscrollcommand=vsb.set)
        canvas.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)
        self.inner = inner
        self.canvas = canvas
        self.canvas_window = canvas_window

    def set_wraplength(self, length):
        self.canvas.itemconfig(self.canvas_window, width=length)
