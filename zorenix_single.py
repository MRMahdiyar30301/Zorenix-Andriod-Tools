import os

from kivy.app import App
from kivy.core.clipboard import Clipboard
from kivy.core.window import Window
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.animation import Animation
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.screenmanager import Screen, ScreenManager, SlideTransition
from kivy.uix.slider import Slider
from kivy.uix.textinput import TextInput



"""Safe calculator: walks the syntax tree, never calls eval()."""
import ast, math, operator, re

OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
       ast.Div: operator.truediv, ast.Pow: operator.pow,
       ast.UAdd: operator.pos, ast.USub: operator.neg}

def _walk(n):
    if isinstance(n, ast.Constant) and type(n.value) in (int, float):
        return float(n.value)
    if isinstance(n, ast.BinOp) and type(n.op) in OPS:
        return OPS[type(n.op)](_walk(n.left), _walk(n.right))
    if isinstance(n, ast.UnaryOp) and type(n.op) in OPS:
        return OPS[type(n.op)](_walk(n.operand))
    if (isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
            and n.func.id == "sqrt" and len(n.args) == 1 and not n.keywords):
        return math.sqrt(_walk(n.args[0]))
    raise ValueError("Unsupported expression")

def calculate(text):
    if len(text) > 200:
        raise ValueError("Expression too long")
    s = text.replace("×", "*").replace("÷", "/").replace("^", "**").replace("√", "sqrt")
    s = re.sub(r"(\d+(?:\.\d*)?)%", r"(\1/100)", s)  # 10% -> 0.1
    if "%" in s:
        raise ValueError("% must follow a number")
    try:
        r = _walk(ast.parse(s.strip(), mode="eval").body)
        if isinstance(r, complex) or not math.isfinite(r):
            raise ValueError("No real result")
    except (SyntaxError, TypeError, OverflowError, ZeroDivisionError, RecursionError) as e:
        raise ValueError("Cannot divide by zero" if isinstance(e, ZeroDivisionError) else "Invalid expression")
    return f"{r:.12g}"

"""Unit conversions. Data units are binary: 1 MB = 1024 KB."""
import math

def _times(k):
    return lambda v: v * k

CONVERSIONS = {
    "km → m": _times(1000), "m → cm": _times(100), "cm → mm": _times(10),
    "kg → g": _times(1000), "g → kg": _times(0.001),
    "°C → °F": lambda v: v * 9 / 5 + 32, "°F → °C": lambda v: (v - 32) * 5 / 9,
    "L → mL": _times(1000), "MB → KB": _times(1024), "GB → MB": _times(1024),
}

def convert(name, text):
    value = float(text)  # also accepts Persian digits
    result = CONVERSIONS[name](value)
    if not math.isfinite(result):
        raise ValueError("Number out of range")
    return f"{result:.12g}"

"""Passwords from the secrets module. Nothing is stored."""
import math, secrets, string

SETS = {"upper": string.ascii_uppercase, "lower": string.ascii_lowercase,
        "digits": string.digits, "symbols": "!@#$%^&*()-_=+?"}

def generate(length=16, kinds=tuple(SETS)):
    pools = [SETS[k] for k in kinds]
    if not pools or not max(4, len(pools)) <= length <= 64:
        raise ValueError("Pick a set and a length from 4 to 64")
    chars = [secrets.choice(p) for p in pools]
    chars += [secrets.choice("".join(pools)) for _ in range(length - len(pools))]
    secrets.SystemRandom().shuffle(chars)
    return "".join(chars)

def strength(length, kinds):
    bits = length * math.log2(sum(len(SETS[k]) for k in kinds))
    label = "Weak" if bits < 50 else "Fair" if bits < 75 else "Strong"
    return f"{label}: about {bits:.0f} bits"

import base64, hashlib, json
from datetime import datetime, timezone
from urllib.parse import quote, unquote

def _json(t):
    return json.dumps(json.loads(t), indent=2, ensure_ascii=False)

def _valid(t):
    json.loads(t)
    return "Valid JSON"

def _time(t):
    try:
        return datetime.fromtimestamp(float(t), timezone.utc).isoformat()
    except (OverflowError, OSError):
        raise ValueError("Timestamp out of range")

DEV_TOOLS = {
    "Format JSON": _json, "Check JSON": _valid,
    "Base64 enc": lambda t: base64.b64encode(t.encode()).decode(),
    "Base64 dec": lambda t: base64.b64decode(t.strip(), validate=True).decode(),
    "URL enc": lambda t: quote(t, safe=""), "URL dec": unquote,
    "SHA-256": lambda t: hashlib.sha256(t.encode()).hexdigest(),
    "Time (UTC)": _time,
}

import platform, shutil

def device_info(version, size, path):
    try:
        from jnius import autoclass
        android = autoclass("android.os.Build$VERSION").RELEASE
    except Exception:
        android = "Unavailable"
    try:
        free = f"{shutil.disk_usage(path).free / 1024**3:.1f} GB free"
    except OSError:
        free = "Unavailable"
    return (f"Android: {android}\nPython: {platform.python_version()}\n"
            f"Platform: {platform.system()} {platform.machine()}\n"
            f"Screen: {size[0]} × {size[1]}\nStorage: {free}\nApp: {version}")

"""Text utilities. Compare: separate the two texts with a line of ---"""
def _compare(t):
    parts = t.split("\n---\n")
    if len(parts) != 2:
        raise ValueError("Put a line with --- between the two texts")
    return "Same" if parts[0] == parts[1] else "Different"

TEXT_TOOLS = {
    "Count": lambda t: f"Words: {len(t.split())}\nCharacters: {len(t)}\nLines: {len(t.splitlines())}",
    "UPPER": str.upper, "lower": str.lower, "Reverse": lambda t: t[::-1],
    "Clean spaces": lambda t: "\n".join(" ".join(x.split()) for x in t.splitlines()),
    "Duplicate": lambda t: t + "\n" + t, "Compare": _compare,
}

"""GPU background shader, a rotating 3D Z logo and glowing buttons."""
from math import cos, sin
from kivy.animation import Animation
from kivy.clock import Clock
from kivy.graphics import Color, Line, Rectangle, RenderContext, RoundedRectangle
from kivy.metrics import dp, sp
from kivy.uix.button import Button
from kivy.uix.spinner import Spinner, SpinnerOption
from kivy.uix.togglebutton import ToggleButton
from kivy.uix.widget import Widget

FS = """$HEADER$
uniform float time;
uniform float aspect;
void main(void) {
    vec2 uv = tex_coord0;
    vec3 col = vec3(0.02, 0.04, 0.11);
    float wave = sin(uv.x * 4.0 + time * 0.6) * 0.08;
    col += vec3(0.0, 0.25, 0.55) * 0.05 / (abs(uv.y - 0.72 - wave) + 0.12);
    float y = 0.42 - uv.y;
    if (y > 0.0) {   // perspective floor grid
        vec2 p = vec2((uv.x - 0.5) * aspect / (y + 0.04), 0.5 / (y + 0.04) + time * 0.8);
        vec2 g = abs(fract(p * 2.0) - 0.5);
        float line = smoothstep(0.44, 0.5, max(g.x, g.y));
        col += vec3(0.0, 0.7, 0.9) * line * y * 1.2;
    }
    vec2 cell = floor(uv * vec2(40.0, 40.0 / aspect));   // twinkling stars
    float r = fract(sin(dot(cell, vec2(12.9, 78.2))) * 437.5);
    float d = length(fract(uv * vec2(40.0, 40.0 / aspect)) - 0.5);
    col += step(0.96, r) * smoothstep(0.15, 0.0, d) * (0.5 + 0.5 * sin(time * 2.0 + r * 90.0));
    gl_FragColor = vec4(col, 1.0);
}
"""

class Background(Widget):
    def __init__(self, **kw):
        self.canvas = RenderContext(use_parent_projection=True,
                                    use_parent_modelview=True)
        super().__init__(**kw)
        try:
            self.canvas.shader.fs = FS
            color = (1, 1, 1, 1)
        except Exception as e:  # unsupported GPU: plain navy instead
            print("Shader disabled:", e)
            color = (.03, .07, .15, 1)
        with self.canvas:
            Color(*color)
            self.rect = Rectangle()
        self.t = 0
        Clock.schedule_interval(self.tick, 1 / 30)

    def tick(self, dt):
        self.t = (self.t + dt) % 628
        self.rect.pos, self.rect.size = self.pos, self.size
        self.canvas["time"] = float(self.t)
        self.canvas["aspect"] = float(self.width / max(self.height, 1))

Z = [(-1, 1), (1, 1), (1, .6), (-.35, -.6), (1, -.6), (1, -1),
     (-1, -1), (-1, -.6), (.35, .6), (-1, .6)]

class Logo3D(Widget):
    """Extruded Z, rotated and perspective-projected on each frame."""
    def __init__(self, **kw):
        super().__init__(**kw)
        self.angle = 0
        self.boost = 0
        Clock.schedule_interval(self.draw, 1 / 30)

    def project(self, x, y, z):
        a = self.angle
        x, z = x * cos(a) + z * sin(a), z * cos(a) - x * sin(a)
        k = min(self.height * .38, dp(80)) * 4 / (4 + z)
        return self.center_x + x * k, self.center_y + y * k

    def on_touch_move(self, touch):
        if self.collide_point(*touch.pos):
            self.boost = touch.dx * .02  # swipe to spin
        return super().on_touch_move(touch)

    def draw(self, dt):
        if not self.get_root_window():
            return
        self.angle += dt * 1.2 + self.boost
        self.boost *= .92
        front = [self.project(x, y, -.3) for x, y in Z]
        back = [self.project(x, y, .3) for x, y in Z]
        self.canvas.clear()
        with self.canvas:
            Color(.05, .35, .85, .9)
            Line(points=sum(back, ()), close=True, width=dp(1))
            for f, b in zip(front, back):
                Line(points=f + b, width=dp(1))
            for i in range(24):  # orbiting particle ring
                t = i * .262 + self.angle * .6
                x, y = self.project(1.6 * cos(t), .35 * sin(t), 1.6 * sin(t))
                Color(.4, .95, 1, .9)
                Rectangle(pos=(x - dp(2), y - dp(2)), size=(dp(4), dp(4)))
            for width, alpha in ((7, .15), (2, 1)):  # glow, then edge
                Color(.2, .9, 1, alpha)
                Line(points=sum(front, ()), close=True, width=dp(width))

class Glow:
    """Rounded translucent button that pulses when pressed."""
    def setup(self):
        self.background_normal = self.background_down = ""
        self.background_color = (0, 0, 0, 0)
        with self.canvas.before:
            self.edge_color = Color(.2, .9, 1, .8)
            self.edge = Line(width=dp(1.2))
            self.fill_color = Color(.05, .3, .75, .55)
            self.fill = RoundedRectangle(radius=[dp(16)])
        self.bind(pos=self.redraw, size=self.redraw, state=self.pulse)
        self.pulse()

    def redraw(self, *_):
        self.fill.pos, self.fill.size = self.pos, self.size
        self.edge.rounded_rectangle = (*self.pos, *self.size, dp(16))

    def pulse(self, *_):
        down = self.state == "down"
        Animation.cancel_all(self.fill_color)
        Animation(a=.95 if down else .45, d=.18).start(self.fill_color)
        self.edge_color.a = 1 if down else .5

class GlowButton(Glow, Button):
    def __init__(self, **kw):
        super().__init__(**kw)
        self.setup()

class GlowToggle(Glow, ToggleButton):
    def __init__(self, **kw):
        super().__init__(**kw)
        self.setup()

class GlowOption(Glow, SpinnerOption):
    """Solid dropdown row, readable over the animated background."""
    def __init__(self, **kw):
        kw.update(font_name="DejaVuSans", font_size=sp(20), height=dp(54))
        super().__init__(**kw)
        self.setup()

    def pulse(self, *_):
        self.fill_color.rgba = (.05, .35, .85, 1) if self.state == "down" else (.04, .12, .28, 1)

class GlowSpinner(Glow, Spinner):
    def __init__(self, **kw):
        super().__init__(option_cls=GlowOption, font_name="DejaVuSans", **kw)
        self.setup()

VERSION = "1.2.0"
NAVY, CYAN = (.03, .07, .15, 1), (.2, .9, 1, 1)

def button(text, action=None, cls=GlowButton, **kw):
    b = cls(text=text, font_size=sp(18), **kw)
    if action:
        b.bind(on_release=lambda *_: action())
    return b

def label(text="", size=18, **kw):
    return Label(text=text, font_size=sp(size), color=CYAN, **kw)

FONT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets/fonts/Orbitron.ttf")
TITLE_FONT = FONT if os.path.exists(FONT) else "Roboto"

def field(**kw):
    return TextInput(multiline=False, font_size=sp(22), size_hint_y=None,
                     height=dp(56), background_color=(.85, .96, 1, .95), **kw)

class ZorenixApp(App):
    title = "Zorenix Android Tools"

    def build(self):
        Window.clearcolor = NAVY
        Window.softinput_mode = "below_target"
        Window.bind(on_keyboard=self.on_back)
        self.sm = ScreenManager(transition=SlideTransition(duration=.3))
        home = self.page("home", "Z  ZORENIX", back=False)
        home.add_widget(Logo3D(size_hint_y=None, height=dp(180)))
        home.add_widget(label("Welcome to Zorenix Android Tools"))
        menu = GridLayout(cols=2, spacing=dp(10), size_hint_y=None, height=dp(230))
        for name, text in (("calc", "Calculator"), ("conv", "Converter"),
                           ("pwd", "Password"), ("text", "Text tools"),
                           ("dev", "Developer"), ("info", "Device")):
            menu.add_widget(button(text, lambda n=name: self.go(n)))
        home.add_widget(menu)
        home.add_widget(label(f"v{VERSION}\nPowered by ZorenixStudio", 14, halign="center"))
        self.calculator()
        self.converter()
        self.passwords()
        self.tools("text", "Text tools", TEXT_TOOLS)
        self.tools("dev", "Developer", DEV_TOOLS)
        self.info()
        root = FloatLayout()
        root.add_widget(Background())
        root.add_widget(self.sm)
        return root

    def page(self, name, heading, back=True):
        screen = Screen(name=name)
        box = BoxLayout(orientation="vertical", padding=dp(16), spacing=dp(10))
        box.add_widget(label(heading, 24, font_name=TITLE_FONT, size_hint_y=None, height=dp(56)))
        if back:
            box.add_widget(button("Back", lambda: self.go("home"),
                                  size_hint_y=None, height=dp(48)))
        screen.add_widget(box)
        screen.bind(on_pre_enter=lambda *_: self.fade(box))
        self.sm.add_widget(screen)
        return box

    def fade(self, box):
        box.opacity = 0
        Animation(opacity=1, d=.45, t="out_quad").start(box)

    def go(self, name):
        self.sm.transition.direction = "right" if name == "home" else "left"
        self.sm.current = name

    def on_back(self, window, key, *args):
        if key == 27 and self.sm.current != "home":
            self.go("home")
            return True
        return False

    def tools(self, name, heading, actions):
        box = self.page(name, heading)
        src = TextInput(hint_text="Input", font_size=sp(18))
        out = TextInput(hint_text="Result", readonly=True, font_size=sp(18))
        def run(action):
            try:
                out.text = action(src.text)
            except (ValueError, RecursionError) as e:
                out.text = f"Error: {e}"
        grid = GridLayout(cols=2, spacing=dp(6), size_hint_y=None, height=dp(210))
        for text, action in actions.items():
            grid.add_widget(button(text, lambda a=action: run(a)))
        grid.add_widget(button("Copy result", lambda: out.text and Clipboard.copy(out.text)))
        for w in (src, grid, out):
            box.add_widget(w)

    def info(self):
        box = self.page("info", "Device")
        text = label(halign="center", line_height=1.6)
        box.add_widget(text)
        self.sm.get_screen("info").bind(on_pre_enter=lambda *_: setattr(
            text, "text", device_info(VERSION, Window.size, self.user_data_dir)))

    def calculator(self):
        box = self.page("calc", "Calculator")
        entry = field(readonly=True)
        history = label("", 15)
        past = []
        def press(k):
            if k == "C":
                entry.text = ""
            elif k == "⌫":
                entry.text = entry.text[:-1]
            elif k == "=":
                try:
                    result = calculate(entry.text)
                    past.insert(0, f"{entry.text} = {result}")
                    history.text = "\n".join(past[:4])
                    entry.text = result
                except ValueError as e:
                    history.text = str(e)
            else:
                entry.text += "√(" if k == "√" else k
        box.add_widget(entry)
        box.add_widget(history)
        grid = GridLayout(cols=4, spacing=dp(6), size_hint_y=2.5)
        for k in "C ( ) ⌫ √ ^ % ÷ 7 8 9 × 4 5 6 - 1 2 3 + 0 . =".split():
            grid.add_widget(button(k, lambda k=k: press(k), font_name="DejaVuSans"))
        box.add_widget(grid)

    def converter(self):
        box = self.page("conv", "Unit converter")
        names = list(CONVERSIONS)
        pick = GlowSpinner(text=names[0], values=names, font_size=sp(24),
                           size_hint_y=None, height=dp(64))
        entry = field(hint_text="Value", input_type="number")
        out = label("", 40, bold=True)
        def update(*_):
            try:
                unit = pick.text.split()[-1]
                out.text = f"{convert(pick.text, entry.text)} {unit}" if entry.text else "Type a value"
            except ValueError:
                out.text = "Enter a valid number"
        pick.bind(text=update)
        entry.bind(text=update)
        update()
        for w in (pick, entry, out):
            box.add_widget(w)

    def passwords(self):
        box = self.page("pwd", "Password generator")
        length_text = label("Length: 16")
        slider = Slider(min=4, max=64, value=16, step=1)
        slider.bind(value=lambda _, v: setattr(length_text, "text", f"Length: {int(v)}"))
        row = BoxLayout(spacing=dp(6), size_hint_y=None, height=dp(52))
        toggles = {}
        for kind, text in zip(SETS, ("A-Z", "a-z", "0-9", "#$&")):
            toggles[kind] = button(text, cls=GlowToggle, state="down")
            row.add_widget(toggles[kind])
        out = field(readonly=True)
        info = label()
        def make():
            kinds = [k for k, t in toggles.items() if t.state == "down"]
            try:
                out.text = generate(int(slider.value), kinds)
                info.text = strength(len(out.text), kinds)
            except ValueError as e:
                out.text, info.text = "", str(e)
        def copy():
            if out.text:
                Clipboard.copy(out.text)
                info.text = "Copied"
        for w in (length_text, slider, row, out, info,
                  button("Generate", make), button("Copy", copy)):
            box.add_widget(w)

if __name__ == "__main__":
    ZorenixApp().run()
