import sys

from ui.main_window import MainWindow


if __name__ == "__main__":
    app = MainWindow()
    # Служебный режим для проверки полного пути запуска через run.cmd.
    # Обычный запуск без аргумента работает как прежде.
    if "--startup-check" in sys.argv:
        app.after(250, app.destroy)
    app.mainloop()
