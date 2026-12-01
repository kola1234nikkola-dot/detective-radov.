import os, re, sys, types, queue, threading
os.environ["RADOV_CHILD"] = "1"
sys.modules["tkinter"] = types.ModuleType("tkinter")

from kivy.app import App
from kivy.clock import Clock
from kivy.core.clipboard import Clipboard
from kivy.core.window import Window
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput

Window.softinput_mode = "below_target"
Window.clearcolor = (0.07, 0.08, 0.10, 1)
ANSI_RE = re.compile(r"\d1b\[[0-9;]*[A-Za-z]")

class GuiStream:
    def __init__(self, app): self.app = app
    def write(self, text):
        if not text: return
        rep = "\r" in text
        clean = ANSI_RE.sub("", text).replace("\r", "")
        if clean: self.app.append_output(clean, replace_last=rep)
    def flush(self): pass

class DetectiveApp(App):
    def build(self):
        self.title = "Детектив Про Радова"
        self.input_queue = queue.Queue()
        self.max_chars = 28000
        root = BoxLayout(orientation="vertical", padding=8, spacing=6)
        top = BoxLayout(size_hint_y=None, height="42dp", spacing=6)
        top.add_widget(Label(text="[b]Детектив Про Радова[/b]", markup=True, halign="left", valign="middle", color=(0.92, 0.86, 0.68, 1)))
        bres = Button(text="Новая игра", size_hint_x=None, width="115dp", background_color=(0.24, 0.30, 0.38, 1))
        bres.bind(on_release=lambda *_: self.restart_game())
        top.add_widget(bres)
        root.add_widget(top)
        self.scroll = ScrollView(do_scroll_x=False)
        self.output = Label(text="", size_hint_y=None, halign="left", valign="top", font_size="15sp", line_height=1.18, color=(0.93, 0.94, 0.96, 1))
        self.output.bind(width=self._on_w, texture_size=self._on_t)
        self.scroll.add_widget(self.output)
        root.add_widget(self.scroll)
        quick = BoxLayout(size_hint_y=None, height="38dp", spacing=4)
        for lbl, cmd in [("Осмотр","осмотреться"),("Инвентарь","инвентарь"),("Пути","куда идти"),("Справка","помощь"),("Обвинить","обвинить")]:
            b = Button(text=lbl, font_size="13sp", background_color=(0.18, 0.22, 0.28, 1))
            b.bind(on_release=lambda _, c=cmd: self.send_command(c))
            quick.add_widget(b)
        root.add_widget(quick)
        bot = BoxLayout(size_hint_y=None, height="46dp", spacing=6)
        self.entry = TextInput(hint_text="Введите команду...", multiline=False, font_size="16sp", background_color=(0.14, 0.16, 0.20, 1), foreground_color=(1,1,1,1), cursor_color=(0.95,0.85,0.55,1))
        self.entry.bind(on_text_validate=lambda *_: self.on_send())
        sb = Button(text="Ввод", size_hint_x=None, width="84dp", background_color=(0.20, 0.48, 0.34, 1))
        sb.bind(on_release=lambda *_: self.on_send())
        bot.add_widget(self.entry)
        bot.add_widget(sb)
        root.add_widget(bot)
        self.start_game_thread()
        return root

    def _on_w(self, inst, t): inst.text_size = (max(w - 12, 100), None)
    def _on_t(self, inst, sz): _, h = sz; inst.height = h + 16
    def append_output(self, chunk, replace_last=False):
        def _ui(_dt):
            cur = self.output.text
            if replace_last and "\n" in cur:
                head, _ = cur.rsplit("\n", 1)
                cur = head + "\n"
            new_text = cur + chunk
            if len(new_text) > self.max_chars:
                new_text = "...\n" + new_text[-self.max_chars:]
            self.output.text = new_text
            self.scroll.scroll_y = 0
        Clock.schedule_once(_ui, 0)
    def gui_input(self, prompt=""):
        if prompt: self.append_output(str(prompt))
        val = self.input_queue.get()
        if val == "__RESTART__": raise SystemExit("RESTART")
        self.append_output(f"> {val}\n")
        return val
    def on_send(self):
        txt = self.entry.text.strip()
        self.entry.text = ""
        self.send_command(txt)

    def send_command(self, cmd):
        self.input_queue.put(cmd)

    def restart_game(self):
        self.output.text = ""
        self.input_queue.put("__RESTART__")

    def start_game_thread(self):
        t = threading.Thread(target=self._run_game, daemon=True)
        t.start()

    @staticmethod
    def _copy_clip(txt):
        Clipboard.copy(str(txt).strip())
        return True

    def _run_game(self):
        import builtins
        sys.stdout = GuiStream(self)
        sys.stderr = GuiStream(self)
        builtins.input = self.gui_input
        import radov_game
        radov_game._smart_copy_to_clipboard = self._copy_clip
        while True:
            try:
                game = radov_game.DetectiveGame()
                game.play()
                self.append_output("\n--- Игра завершена. Нажмите «Новая игра» сверху. ---\n")
                while self.input_queue.get() != "__RESTART__":
                    pass
            except SystemExit as e:
                if str(e) != "RESTART":
                    self.append_output("\n--- Сессия завершена. Нажмите «Новая игра» сверху. ---\n")
                    while self.input_queue.get() != "__RESTART__":
                        pass
            except Exception as err:
                self.append_output(f"\n[Ошибка]: {err}\n")
                while self.input_queue.get() != "__RESTART__":
                    pass


if __name__ == "__main__":
    DetectiveApp().run()
