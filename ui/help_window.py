from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from ui.help_library import (
    CHAPTER_BY_ADDRESS,
    DOCUMENT_BY_KEY,
    HELP_DOCUMENTS,
    field_context,
    field_target,
    graph_target,
    result_target,
)
from ui.theme import (
    ACCENT,
    ACCENT_SOFT,
    BG,
    CHIP,
    FONT_FAMILY,
    SURFACE,
    TEXT,
    TEXT_MUTED,
    show_maximized,
)


class HelpWindow(tk.Toplevel):
    """Полноразмерная справка с деревом тематических документов и глав."""

    def __init__(self, master):
        super().__init__(master)
        self.title("Справка по расчёту посадочного пробега")
        self.configure(bg=BG)
        self.geometry("1120x760")
        self.minsize(900, 600)
        self.withdraw()

        self.address_by_item: dict[str, tuple[str, str | None]] = {}
        self.item_by_address: dict[tuple[str, str | None], str] = {}
        self.current_address: tuple[str, str | None] = ("manual", "quick_start")
        self.current_context: tuple[str, str] | None = None
        self.history: list[tuple[str, str | None, tuple[str, str] | None]] = []
        self.history_index = -1
        self._selecting = False

        header = ttk.Frame(self, padding=(18, 14, 18, 8))
        header.pack(fill="x")
        tk.Label(
            header,
            text="Справка по расчёту",
            bg=BG,
            fg=TEXT,
            font=(FONT_FAMILY, 18, "bold"),
            anchor="w",
        ).pack(side="left")
        ttk.Button(header, text="Закрыть", command=self.withdraw, style="Ghost.TButton").pack(side="right")

        history_bar = ttk.Frame(self, padding=(18, 0, 18, 8))
        history_bar.pack(fill="x")
        self.back_button = ttk.Button(history_bar, text="← Назад", command=self._go_back, state="disabled")
        self.back_button.pack(side="left")
        self.forward_button = ttk.Button(history_bar, text="Вперёд →", command=self._go_forward, state="disabled")
        self.forward_button.pack(side="left", padx=(6, 0))
        self.breadcrumb_var = tk.StringVar()
        ttk.Label(history_bar, textvariable=self.breadcrumb_var, style="Muted.TLabel").pack(side="left", padx=16)

        body = ttk.PanedWindow(self, orient="horizontal")
        body.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        nav = ttk.Frame(body, padding=(4, 4))
        article = ttk.Frame(body, padding=(12, 4, 4, 4))
        body.add(nav, weight=0)
        body.add(article, weight=1)

        ttk.Label(nav, text="Документы и главы", style="Field.TLabel").pack(anchor="w", pady=(0, 8))

        search_row = ttk.Frame(nav)
        search_row.pack(fill="x", pady=(0, 8))
        ttk.Label(search_row, text="Поиск:").pack(side="left", padx=(0, 5))
        self.search_var = tk.StringVar()
        self.search_entry = ttk.Entry(search_row, textvariable=self.search_var, width=26)
        self.search_entry.pack(side="left", fill="x", expand=True)
        ttk.Button(search_row, text="×", width=2, command=lambda: self.search_var.set("")).pack(side="left", padx=(4, 0))
        self.search_var.trace_add("write", self._on_search)

        tree_frame = ttk.Frame(nav)
        tree_frame.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(tree_frame, show="tree", selectmode="browse", height=28)
        tree_scroll = ttk.Scrollbar(tree_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=tree_scroll.set)
        self.tree.column("#0", width=315, minwidth=240, stretch=False)
        self.tree.pack(side="left", fill="both", expand=True)
        tree_scroll.pack(side="right", fill="y")
        self.tree.bind("<<TreeviewSelect>>", self._on_select)

        self.text = tk.Text(
            article,
            wrap="word",
            borderwidth=0,
            padx=20,
            pady=16,
            font=(FONT_FAMILY, 10),
            spacing1=2,
            spacing3=7,
            background=SURFACE,
            foreground=TEXT,
            insertbackground=TEXT,
            highlightthickness=0,
        )
        article_scroll = ttk.Scrollbar(article, orient="vertical", command=self.text.yview)
        self.text.configure(yscrollcommand=article_scroll.set)
        self.text.pack(side="left", fill="both", expand=True)
        article_scroll.pack(side="right", fill="y")

        self.text.tag_configure("document", font=(FONT_FAMILY, 18, "bold"), foreground=TEXT, spacing3=12)
        self.text.tag_configure("title", font=(FONT_FAMILY, 17, "bold"), foreground=TEXT, spacing3=12)
        self.text.tag_configure("subtitle", font=(FONT_FAMILY, 12, "bold"), foreground=ACCENT, spacing1=10, spacing3=5)
        self.text.tag_configure("summary", font=(FONT_FAMILY, 11), foreground=TEXT_MUTED, spacing3=14)
        self.text.tag_configure("formula", font=("Consolas", 10), background=CHIP, lmargin1=16, lmargin2=16, rmargin=10, spacing1=4, spacing3=4)
        self.text.tag_configure("context_title", font=(FONT_FAMILY, 11, "bold"), foreground=ACCENT, spacing1=8, spacing3=4)
        self.text.tag_configure("context", background=ACCENT_SOFT, lmargin1=12, lmargin2=12, rmargin=12, spacing1=5, spacing3=8)
        self.text.tag_configure("chapter_link", font=(FONT_FAMILY, 10), foreground=ACCENT, lmargin1=12, lmargin2=28)
        self.text.tag_configure("search", background="#FFF3C4")
        self.text.configure(state="disabled", cursor="arrow")

        self.bind("<Control-f>", lambda _event: self.search_entry.focus_set())
        self.protocol("WM_DELETE_WINDOW", self.withdraw)

        self._rebuild_tree()
        self._navigate("manual", "quick_start", record=True)

    def open(self, document_key: str = "manual", chapter_key: str | None = "quick_start"):
        """Открыть справку с указанного документа/главы."""
        self._navigate(document_key, chapter_key, context=None, record=True)
        self._reveal()

    def open_for_field(self, field, default_value: str):
        document_key, chapter_key = field_target(field.group, field.attr)
        context = field_context(field.attr, field.label, default_value)
        self._navigate(document_key, chapter_key, context=context, record=True)
        self._reveal()

    def _reveal(self) -> None:
        """Показать справку. Скрытое окно разворачивается, уже открытое не трогаем."""
        try:
            hidden = not self.winfo_viewable()
        except tk.TclError:
            hidden = True
        self.deiconify()
        if hidden:
            show_maximized(self)
        self.lift()
        self.focus_force()

    def open_for_result(self, key: str):
        document_key, chapter_key = result_target(key)
        self.open(document_key, chapter_key)

    def open_for_graph(self, title: str):
        document_key, chapter_key = graph_target(title)
        self.open(document_key, chapter_key)

    def _rebuild_tree(self):
        query = self.search_var.get().strip().casefold()
        self._selecting = True
        try:
            self.tree.delete(*self.tree.get_children())
            self.address_by_item.clear()
            self.item_by_address.clear()

            for document in HELP_DOCUMENTS:
                document_match = query and query in f"{document.title} {document.summary}".casefold()
                matching_chapters = [
                    item for item in document.chapters
                    if not query or document_match or query in f"{item.title} {item.body}".casefold()
                ]
                if query and not matching_chapters:
                    continue

                doc_item = self.tree.insert("", "end", text=document.title, open=bool(query))
                address = (document.key, None)
                self.address_by_item[doc_item] = address
                self.item_by_address[address] = doc_item
                for item in matching_chapters:
                    child = self.tree.insert(doc_item, "end", text=item.title)
                    child_address = (document.key, item.key)
                    self.address_by_item[child] = child_address
                    self.item_by_address[child_address] = child
        finally:
            self._selecting = False

        self._select_current_in_tree()

    def _on_search(self, *_):
        self.after_idle(self._rebuild_tree)

    def _on_select(self, _event=None):
        if self._selecting:
            return
        selection = self.tree.selection()
        if not selection:
            return
        address = self.address_by_item.get(selection[0])
        if address is not None and address != self.current_address:
            self._navigate(
                address[0], address[1], context=None, record=True,
                select_tree=False, clear_search=False,
            )

    def _navigate(
        self,
        document_key: str,
        chapter_key: str | None,
        *,
        context: tuple[str, str] | None = None,
        record: bool,
        select_tree: bool = True,
        clear_search: bool = True,
    ):
        if document_key not in DOCUMENT_BY_KEY:
            document_key, chapter_key = "manual", "quick_start"
        if chapter_key is not None and (document_key, chapter_key) not in CHAPTER_BY_ADDRESS:
            chapter_key = None

        if clear_search and self.search_var.get():
            self.search_var.set("")
            self.update_idletasks()

        self.current_address = (document_key, chapter_key)
        self.current_context = context
        if record:
            entry = (document_key, chapter_key, context)
            if self.history_index < len(self.history) - 1:
                self.history = self.history[:self.history_index + 1]
            if not self.history or self.history[-1] != entry:
                self.history.append(entry)
                self.history_index = len(self.history) - 1

        self._render()
        if select_tree:
            self._select_current_in_tree()
        self._update_history_buttons()

    def _select_current_in_tree(self):
        item = self.item_by_address.get(self.current_address)
        if item is None:
            return
        self._selecting = True
        try:
            parent = self.tree.parent(item)
            if parent:
                self.tree.item(parent, open=True)
            self.tree.selection_set(item)
            self.tree.see(item)
        finally:
            self._selecting = False

    def _render(self):
        document_key, chapter_key = self.current_address
        document = DOCUMENT_BY_KEY[document_key]

        self.text.configure(state="normal")
        self.text.delete("1.0", "end")

        if chapter_key is None:
            self.breadcrumb_var.set(document.title)
            self.text.insert("end", document.title + "\n", "document")
            self.text.insert("end", document.summary + "\n", "summary")
            self.text.insert("end", "Главы документа\n", "subtitle")
            for item in document.chapters:
                self.text.insert("end", f"• {item.title}\n", "chapter_link")
        else:
            item = CHAPTER_BY_ADDRESS[(document_key, chapter_key)]
            self.breadcrumb_var.set(f"{document.title}  ›  {item.title}")
            self.text.insert("end", item.title + "\n", "title")
            if self.current_context is not None:
                context_title, context_body = self.current_context
                self.text.insert("end", "Выбранный параметр\n", "context_title")
                self.text.insert("end", context_title + "\n" + context_body + "\n", "context")
            self._insert_body(item.body)

        self._highlight_search()
        self.text.configure(state="disabled")
        self.text.yview_moveto(0.0)

    def _insert_body(self, body: str):
        for line in body.splitlines():
            if line.startswith("## "):
                self.text.insert("end", line[3:] + "\n", "subtitle")
            elif line.startswith("    "):
                self.text.insert("end", line.strip() + "\n", "formula")
            else:
                self.text.insert("end", line + "\n")

    def _highlight_search(self):
        query = self.search_var.get().strip()
        if not query:
            return
        start = "1.0"
        while True:
            position = self.text.search(query, start, stopindex="end", nocase=True)
            if not position:
                break
            end = f"{position}+{len(query)}c"
            self.text.tag_add("search", position, end)
            start = end

    def _update_history_buttons(self):
        self.back_button.configure(state="normal" if self.history_index > 0 else "disabled")
        self.forward_button.configure(
            state="normal" if self.history_index + 1 < len(self.history) else "disabled"
        )

    def _go_back(self):
        if self.history_index <= 0:
            return
        self.history_index -= 1
        document_key, chapter_key, context = self.history[self.history_index]
        self._navigate(document_key, chapter_key, context=context, record=False)

    def _go_forward(self):
        if self.history_index + 1 >= len(self.history):
            return
        self.history_index += 1
        document_key, chapter_key, context = self.history[self.history_index]
        self._navigate(document_key, chapter_key, context=context, record=False)
