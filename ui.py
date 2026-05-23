import re
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from lexer import Lexer
from parser import Parser
from errors import LexicalError, SyntaxError, SemanticError


class LineNumberCanvas(tk.Canvas):
    def __init__(self, master, text_widget, **kwargs):
        super().__init__(master, **kwargs)
        self.text_widget = text_widget

    def redraw(self):
        self.delete("all")
        index = self.text_widget.index("@0,0")

        while True:
            info = self.text_widget.dlineinfo(index)
            if info is None:
                break

            y = info[1]
            line_number = str(index).split(".")[0]

            self.create_text(
                35, y, anchor="ne",
                text=line_number,
                fill="#475569",
                font=("Consolas", 11)
            )

            index = self.text_widget.index(f"{index}+1line")


class CompilerUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Tiny Compiler")
        self.root.geometry("1350x800")
        self.root.configure(bg="#111827")

        self.bg = "#111827"
        self.panel = "#1f2937"
        self.editor = "#0f172a"
        self.border = "#374151"
        self.text = "#e5e7eb"
        self.muted = "#9ca3af"
        self.green = "#34d399"
        self.red = "#f87171"
        self.pink = "#f472b6"
        self.purple = "#c084fc"
        self.yellow = "#fbbf24"

        self.create_widgets()

    def create_widgets(self):
        top_bar = tk.Frame(self.root, bg="#0b1120", height=58)
        top_bar.pack(fill="x")

        tk.Label(
            top_bar,
            text="▣  Tiny Compiler",
            bg="#0b1120",
            fg="#c7d2fe",
            font=("Segoe UI", 18, "bold")
        ).pack(side="left", padx=18)

        tk.Label(
            top_bar,
            text="Lexer     Parser     Semantic Analyzer",
            bg="#0b1120",
            fg=self.text,
            font=("Segoe UI", 11)
        ).pack(side="left", padx=25)

        tk.Button(
            top_bar,
            text="Open File",
            command=self.open_file,
            bg="#111827",
            fg=self.text,
            activebackground="#1f2937",
            activeforeground=self.text,
            relief="solid",
            borderwidth=1,
            width=12,
            cursor="hand2"
        ).pack(side="right", padx=(8, 18), pady=13)

        tk.Button(
            top_bar,
            text="Compile",
            command=self.compile_code,
            bg="#3b82f6",
            fg="white",
            activebackground="#2563eb",
            activeforeground="white",
            relief="flat",
            width=12,
            cursor="hand2"
        ).pack(side="right", padx=8, pady=13)

        main = tk.Frame(self.root, bg=self.bg)
        main.pack(fill="both", expand=True)

        sidebar = tk.Frame(main, bg="#1f2937", width=70)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        icons = ["▣", "≡", "▤", "⌘", "!", "⚙"]
        for i, icon in enumerate(icons):
            color = "#3b82f6" if i == 0 else "#1f2937"
            fg = "white" if i == 0 else "#d1d5db"

            tk.Label(
                sidebar,
                text=icon,
                bg=color,
                fg=fg,
                font=("Segoe UI", 17, "bold"),
                width=3,
                height=2
            ).pack(pady=(18 if i == 0 else 10, 0))

        content = tk.Frame(main, bg=self.bg)
        content.pack(side="left", fill="both", expand=True, padx=25, pady=20)

        header = tk.Frame(content, bg=self.bg)
        header.pack(fill="x")

        left_header = tk.Frame(header, bg=self.bg)
        left_header.pack(side="left")

        tk.Label(
            left_header,
            text="Project  ›  main.tc",
            bg=self.bg,
            fg=self.muted,
            font=("Segoe UI", 10)
        ).pack(anchor="w")

        tk.Label(
            left_header,
            text="Source Code",
            bg=self.bg,
            fg=self.text,
            font=("Segoe UI", 20, "bold")
        ).pack(anchor="w")

        self.status_label = tk.Label(
            header,
            text="● Status: Ready",
            bg="#1f2937",
            fg=self.muted,
            font=("Segoe UI", 10, "bold"),
            padx=15,
            pady=7
        )
        self.status_label.pack(side="right", pady=10)

        editor_outer = tk.Frame(
            content,
            bg=self.border,
            highlightbackground=self.border,
            highlightthickness=1
        )
        editor_outer.pack(fill="both", expand=True, pady=(16, 18))

        editor_title = tk.Frame(editor_outer, bg="#2b2f3a", height=36)
        editor_title.pack(fill="x")

        tk.Label(
            editor_title,
            text="●  ●  ●    main.tc — Tiny Compiler",
            bg="#2b2f3a",
            fg=self.text,
            font=("Segoe UI", 10)
        ).pack(side="left", padx=15)

        editor_body = tk.Frame(editor_outer, bg=self.editor)
        editor_body.pack(fill="both", expand=True)

        self.source_text = tk.Text(
            editor_body,
            height=16,
            font=("Consolas", 12),
            bg=self.editor,
            fg=self.text,
            insertbackground=self.text,
            relief="flat",
            padx=12,
            pady=20,
            undo=True,
            wrap="none"
        )

        self.line_numbers = LineNumberCanvas(
            editor_body,
            self.source_text,
            width=50,
            bg=self.editor,
            highlightthickness=0
        )
        self.line_numbers.pack(side="left", fill="y")

        self.source_text.pack(side="left", fill="both", expand=True)

        source_scroll = tk.Scrollbar(editor_body, command=self.on_scroll)
        source_scroll.pack(side="right", fill="y")
        self.source_text.config(yscrollcommand=source_scroll.set)

        self.source_text.bind("<KeyRelease>", self.on_text_change)
        self.source_text.bind("<MouseWheel>", self.on_text_change)
        self.source_text.bind("<ButtonRelease-1>", self.on_text_change)

        self.configure_syntax_tags()

        output_outer = tk.Frame(
            content,
            bg=self.panel,
            highlightbackground=self.border,
            highlightthickness=1
        )
        output_outer.pack(fill="both", expand=True)

        style = ttk.Style()
        style.theme_use("default")

        style.configure("TNotebook", background=self.panel, borderwidth=0)
        style.configure(
            "TNotebook.Tab",
            background=self.panel,
            foreground=self.text,
            padding=[22, 10],
            font=("Segoe UI", 10)
        )
        style.map(
            "TNotebook.Tab",
            background=[("selected", "#111827")],
            foreground=[("selected", "#bfdbfe")]
        )

        style.configure(
            "Treeview",
            background="#1f2937",
            foreground=self.text,
            fieldbackground="#1f2937",
            rowheight=32,
            borderwidth=0,
            font=("Consolas", 10)
        )
        style.configure(
            "Treeview.Heading",
            background="#2b2f3a",
            foreground=self.text,
            font=("Segoe UI", 10, "bold")
        )
        style.map("Treeview", background=[("selected", "#374151")])

        notebook = ttk.Notebook(output_outer)
        notebook.pack(fill="both", expand=True)

        self.tokens_table = self.create_tokens_table(notebook)
        self.symbols_table = self.create_symbols_table(notebook)
        self.ast_text = self.create_output_tab(notebook, "AST")
        self.errors_text = self.create_output_tab(notebook, "Errors", error=True)
        self.output_text = self.create_output_tab(notebook, "Program Output")

    def configure_syntax_tags(self):
        self.source_text.tag_configure("keyword", foreground=self.pink)
        self.source_text.tag_configure("type", foreground="#60a5fa")
        self.source_text.tag_configure("string", foreground=self.green)
        self.source_text.tag_configure("number", foreground=self.purple)
        self.source_text.tag_configure("operator", foreground=self.yellow)
        self.source_text.tag_configure("comment", foreground="#64748b")

    def on_scroll(self, *args):
        self.source_text.yview(*args)
        self.line_numbers.redraw()

    def on_text_change(self, event=None):
        self.highlight_syntax()
        self.line_numbers.redraw()

    def highlight_syntax(self):
        code = self.source_text.get("1.0", tk.END)

        for tag in ["keyword", "type", "string", "number", "operator", "comment"]:
            self.source_text.tag_remove(tag, "1.0", tk.END)

        patterns = {
            "type": r"\b(int|float)\b",
            "keyword": r"\b(if|else|while|print)\b",
            "string": r"\".*?\"",
            "number": r"\b\d+(\.\d+)?\b",
            "operator": r"(==|!=|<=|>=|&&|\|\||[+\-*/=<>])",
            "comment": r"//.*"
        }

        for tag, pattern in patterns.items():
            for match in re.finditer(pattern, code):
                start_index = f"1.0+{match.start()}c"
                end_index = f"1.0+{match.end()}c"
                self.source_text.tag_add(tag, start_index, end_index)

    def create_tokens_table(self, notebook):
        frame = tk.Frame(notebook, bg=self.panel)
        notebook.add(frame, text="Tokens")

        columns = ("line", "value", "type")

        table = ttk.Treeview(frame, columns=columns, show="headings")
        table.heading("line", text="LINE", anchor="w")
        table.heading("value", text="VALUE", anchor="w")
        table.heading("type", text="TYPE", anchor="w")
        
        table.column("line", width=90, minwidth=90, anchor="w", stretch=False)
        table.column("value", width=420, minwidth=420, anchor="w", stretch=True)
        table.column("type", width=260, minwidth=260, anchor="w", stretch=False)
        table.tag_configure("odd", background="#1f2937")
        table.tag_configure("even", background="#111827")

        scrollbar = tk.Scrollbar(frame, command=table.yview)
        scrollbar.pack(side="right", fill="y")
        table.configure(yscrollcommand=scrollbar.set)

        table.pack(fill="both", expand=True)
        return table

    def create_symbols_table(self, notebook):
        frame = tk.Frame(notebook, bg=self.panel)
        notebook.add(frame, text="Symbol Table")

        columns = ("name", "type", "line")

        table = ttk.Treeview(frame, columns=columns, show="headings")
        table.heading("name", text="NAME", anchor="w")
        table.heading("type", text="TYPE", anchor="w")
        table.heading("line", text="DECLARED LINE", anchor="w")

        table.column("name", width=260, minwidth=260, anchor="w", stretch=True)
        table.column("type", width=180, minwidth=180, anchor="w", stretch=False)
        table.column("line", width=180, minwidth=180, anchor="w", stretch=False)
        table.tag_configure("odd", background="#1f2937")
        table.tag_configure("even", background="#111827")

        scrollbar = tk.Scrollbar(frame, command=table.yview)
        scrollbar.pack(side="right", fill="y")
        table.configure(yscrollcommand=scrollbar.set)

        table.pack(fill="both", expand=True)
        return table

    def create_output_tab(self, notebook, title, error=False):
        frame = tk.Frame(notebook, bg=self.panel)
        notebook.add(frame, text=title)

        text = tk.Text(
            frame,
            font=("Consolas", 10),
            bg="#1f2937",
            fg=self.red if error else self.text,
            insertbackground=self.text,
            relief="flat",
            padx=16,
            pady=12
        )
        text.pack(side="left", fill="both", expand=True)

        scrollbar = tk.Scrollbar(frame, command=text.yview)
        scrollbar.pack(side="right", fill="y")
        text.config(yscrollcommand=scrollbar.set)

        return text

    def open_file(self):
        file_path = filedialog.askopenfilename(
            filetypes=[
                ("Tiny Compiler Files", "*.tc"),
                ("Text Files", "*.txt"),
                ("All Files", "*.*")
            ]
        )

        if file_path:
            with open(file_path, "r") as file:
                code = file.read()

            self.source_text.delete("1.0", tk.END)
            self.source_text.insert(tk.END, code)
            self.highlight_syntax()
            self.line_numbers.redraw()

            self.status_label.config(
                text="● Status: File loaded",
                bg="#1e3a8a",
                fg="#93c5fd"
            )

    def clear_outputs(self):
        for item in self.tokens_table.get_children():
            self.tokens_table.delete(item)

        for item in self.symbols_table.get_children():
            self.symbols_table.delete(item)

        self.ast_text.delete("1.0", tk.END)
        self.errors_text.delete("1.0", tk.END)
        self.output_text.delete("1.0", tk.END)

    def compile_code(self):
        self.clear_outputs()

        self.status_label.config(
            text="● Status: Compiling...",
            bg="#78350f",
            fg="#fbbf24"
        )

        source_code = self.source_text.get("1.0", tk.END)

        try:
            lexer = Lexer(source_code)
            tokens = lexer.tokenize()

            parser = Parser(tokens)
            ast = parser.parse()

            for index, token in enumerate(tokens):
                tag = "even" if index % 2 == 0 else "odd"
                self.tokens_table.insert(
                    "",
                    tk.END,
                    values=(token.line, token.value, token.token_type),
                    tags=(tag,)
                )

            symbols = parser.symbol_table.get_all_symbols()

            for index, (name, info) in enumerate(symbols.items()):
                tag = "even" if index % 2 == 0 else "odd"
                self.symbols_table.insert(
                    "",
                    tk.END,
                    values=(name, info["type"], info["line"]),
                    tags=(tag,)
                )

            self.ast_text.insert(tk.END, ast.to_string())
            self.errors_text.insert(tk.END, "No errors found.")
            source_lines = source_code.splitlines()

            for line in source_lines:
                line = line.strip()

                if line.startswith("print("):
                    content = line[6:-2]

                    if content.startswith('"') and content.endswith('"'):
                        self.output_text.insert(
                            tk.END,
                            content[1:-1] + "\n"
                        )

                    else:
                        value = parser.variable_values.get(content, "undefined")

                        self.output_text.insert(
                            tk.END,
                            str(value) + "\n"
                        )

            self.status_label.config(
                text="● Status: Compilation successful",
                bg="#064e3b",
                fg=self.green
            )

        except (LexicalError, SyntaxError, SemanticError) as error:
            self.errors_text.insert(tk.END, str(error))
            self.status_label.config(
                text="● Status: Compilation failed",
                bg="#7f1d1d",
                fg=self.red
            )
            messagebox.showerror("Compilation Error", str(error))