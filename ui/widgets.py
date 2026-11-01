from __future__ import annotations

import time
import tkinter as tk
from tkinter import ttk

from ui.theme import ACCENT, BG, BORDER, FONT_METRIC, FONT_METRIC_LABEL, FONT_UI_SMALL, SURFACE, TEXT, TEXT_MUTED


def ease_out_cubic(t: float) -> float:
    """Кривая анимации: быстро в начале, мягкая остановка в конце. t от 0 до 1."""
    t = 0.0 if t < 0 else 1.0 if t > 1 else t
    return 1.0 - (1.0 - t) ** 3


class Tween:
    """Интерполяция 0..1 с ease-out, ~60 кадр/с. При повторном старте продолжает с текущего кадра."""

    def __init__(self, widget: tk.Misc):
        self.widget = widget
        self._job = None

    def cancel(self) -> None:
        """Остановить текущую анимацию, если она ещё идёт."""
        if self._job is not None:
            try:
                self.widget.after_cancel(self._job)
            except Exception:
                pass
            self._job = None

    def start(self, duration_ms: int, on_update, on_done=None) -> None:
        """Запустить анимацию. on_update(t) получает eased-значение 0..1; on_done — в конце."""
        self.cancel()
        duration_ms = max(16, int(duration_ms))
        t0 = time.perf_counter()

        def tick():
            self._job = None
            if not self.widget.winfo_exists():
                return
            t = min(1.0, (time.perf_counter() - t0) * 1000.0 / duration_ms)
            on_update(ease_out_cubic(t))
            if t >= 1.0:
                if on_done is not None:
                    on_done()
                return
            self._job = self.widget.after(16, tick)

        self._job = self.widget.after(16, tick)


class ScrollableFrame(ttk.Frame):
    """Прокручиваемая панель. Контент доступен как .content.

    Колесо мыши крутит эту панель, только пока курсор находится над ней —
    глобальный bind_all больше не перехватывает прокрутку чужих окон.
    """

    def __init__(self, master, *, height: int = 360):
        super().__init__(master)
        self.canvas = tk.Canvas(
            self,
            highlightthickness=0,
            height=height,
            bg=BG,
            bd=0,
        )
        self.scrollbar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.content = ttk.Frame(self.canvas, style="TFrame")

        self._window_id = self.canvas.create_window((0, 0), window=self.content, anchor="nw")
        self.content.bind("<Configure>", self._on_content_configure)
        self.canvas.bind("<Configure>", self._on_canvas_configure)
        self._scroll_frozen = False

        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y")

        # bind_all нужен, чтобы колесо работало над дочерними ttk-виджетами.
        # Обработчик крутит только ту панель, над которой курсор — чужие окна не трогает.
        self.bind_all("<MouseWheel>", self._on_mousewheel, add="+")
        self.canvas.bind("<MouseWheel>", self._on_mousewheel)
        self.content.bind("<MouseWheel>", self._on_mousewheel)

    def freeze_scroll(self):
        """Не пересчитывать область прокрутки, пока идёт массовая перекладка."""
        self._scroll_frozen = True

    def thaw_scroll(self):
        """Снова следить за размером содержимого и обновить полосу прокрутки."""
        self._scroll_frozen = False
        self._on_content_configure()

    def _on_content_configure(self, _event=None):
        if self._scroll_frozen:
            return
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _on_canvas_configure(self, event):
        """Ширина внутренней рамки = ширина видимой области, без горизонтального обрезания."""
        self.canvas.itemconfigure(self._window_id, width=event.width)

    def _on_mousewheel(self, event):
        """Крутить эту панель, только если курсор над ней или её потомком."""
        if not self.winfo_exists() or not self.winfo_viewable():
            return
        widget = self.winfo_containing(event.x_root, event.y_root)
        if widget is None or not self._is_descendant(widget):
            return
        self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        return "break"

    def _is_descendant(self, widget) -> bool:
        """True, если widget лежит внутри этой ScrollableFrame."""
        current = widget
        while current is not None:
            if current == self:
                return True
            try:
                parent_name = current.winfo_parent()
                if not parent_name:
                    return False
                current = current.nametowidget(parent_name)
            except (tk.TclError, KeyError, AttributeError):
                return False
        return False


class ExpandPane(tk.Frame):
    """Клип с анимируемой высотой: содержимое .inner всегда собрано, видно столько, сколько height."""

    def __init__(self, master):
        super().__init__(master, bg=BG, highlightthickness=0, bd=0)
        self.pack_propagate(False)
        self.canvas = tk.Canvas(self, bg=BG, highlightthickness=0, bd=0, height=0)
        self.inner = ttk.Frame(self.canvas)
        self._win = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.canvas.pack(fill="both", expand=True)
        self.inner.bind("<Configure>", self._on_inner)
        self.canvas.bind("<Configure>", self._on_canvas)
        self._height = 0
        self._full_height = 0
        self.expanded = False
        self._tween = Tween(self)
        self._set_height(0)

    def _on_inner(self, _event=None):
        """Подстроить ширину содержимого; если панель открыта — подтянуть высоту под поля."""
        width = max(self.canvas.winfo_width(), 1)
        self.canvas.itemconfigure(self._win, width=width)
        if self.expanded and self._tween._job is None:
            target = self.inner.winfo_reqheight()
            if target != self._height:
                self._set_height(target)

    def _on_canvas(self, event):
        self.canvas.itemconfigure(self._win, width=event.width)

    def _set_height(self, height: int) -> None:
        """Высота и холста, и внешней рамки — иначе pack_propagate её схлопнет."""
        height = max(0, int(height))
        self._height = height
        self.canvas.configure(height=height)
        self.configure(height=height)

    def _content_height(self) -> int:
        """Полная высота полей внутри, даже когда панель сейчас сжата до нуля."""
        try:
            self.inner.update_idletasks()
        except tk.TclError:
            return self._full_height
        height = int(self.inner.winfo_reqheight())
        if height <= 1:
            bbox = self.canvas.bbox(self._win)
            if bbox:
                height = int(bbox[3] - bbox[1])
        if height > 1:
            self._full_height = height
        return height if height > 1 else self._full_height

    def set_expanded(self, expanded: bool, *, animate: bool = True, duration_ms: int = 280) -> None:
        """Открыть или закрыть панель. Повторный вызов во время анимации продолжает с текущей высоты."""
        self.expanded = bool(expanded)
        target = self._content_height() if self.expanded else 0
        start = self._height
        if not animate or start == target:
            self._tween.cancel()
            self._set_height(target)
            return

        def on_update(t):
            self._set_height(round(start + (target - start) * t))

        def on_done():
            if self.expanded:
                self._set_height(self._content_height())
            else:
                self._set_height(0)

        self._tween.start(duration_ms, on_update, on_done)


class BooleanChoice(ttk.Frame):
    """Два видимых выбора: да / нет. Пустое внутреннее значение = «взять из базы»."""

    def __init__(self, master, variable: tk.StringVar):
        super().__init__(master)
        self.variable = variable
        ttk.Radiobutton(self, text="да", value="yes", variable=self.variable).pack(side="left", padx=(0, 10))
        ttk.Radiobutton(self, text="нет", value="no", variable=self.variable).pack(side="left")

    def clear(self):
        """Сбросить выбор: форма снова возьмёт базовое значение."""
        self.variable.set("")

    def set_bool(self, value: bool):
        """Явно поставить «да» или «нет»."""
        self.variable.set("yes" if value else "no")


class MetricCard(tk.Frame):
    """Карточка сводки в окне результатов: цветная кромка, подпись, значение."""

    def __init__(self, master, title: str, value: str, accent: str = ACCENT, delta: str | None = None):
        super().__init__(
            master,
            bg=SURFACE,
            highlightbackground=BORDER,
            highlightthickness=1,
            bd=0,
        )
        bar = tk.Frame(self, bg=accent, width=4, bd=0)
        bar.pack(side="left", fill="y")
        body = tk.Frame(self, bg=SURFACE)
        body.pack(side="left", fill="both", expand=True, padx=12, pady=8)
        tk.Label(
            body,
            text=title,
            bg=SURFACE,
            fg=TEXT_MUTED,
            font=FONT_METRIC_LABEL,
            anchor="w",
        ).pack(fill="x")
        tk.Label(
            body,
            text=value,
            bg=SURFACE,
            fg=TEXT,
            font=FONT_METRIC,
            anchor="w",
        ).pack(fill="x", pady=(2, 0))
        self._delta_text = delta or ""
        self.delta_label = None
        if delta:
            self.delta_label = tk.Label(
                body,
                text=delta,
                bg=SURFACE,
                fg=TEXT_MUTED,
                font=FONT_UI_SMALL,
                anchor="w",
            )
            self.delta_label.pack(fill="x", pady=(2, 0))

    def set_delta_visible(self, visible: bool) -> None:
        """Показать или спрятать строку «к предыдущему». Высота карточки не меняется."""
        if self.delta_label is None:
            return
        if visible:
            self.delta_label.configure(text=self._delta_text, fg=TEXT_MUTED)
        else:
            # Неразрывный пробел сохраняет высоту карточки, чтобы сводка не прыгала.
            self.delta_label.configure(text="\u00a0", fg=SURFACE)
