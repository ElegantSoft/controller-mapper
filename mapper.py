"""
PS5 Controller -> Keyboard & Mouse Mapper (macOS / Windows)

Click a button on the on-screen controller, then press the keyboard key (or
click the mouse button) to bind it.
  - Esc while listening      -> cancel
  - Backspace while listening -> clear that button's binding
The right stick can move the mouse cursor.
Mappings are saved automatically to mappings.json.
"""
import json
import math
import os
import sys
import time

# Keep receiving controller input while another app (e.g. a game) is focused.
os.environ["SDL_JOYSTICK_ALLOW_BACKGROUND_EVENTS"] = "1"
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import pygame
from pygame._sdl2 import controller as sdlc
from pynput.keyboard import Controller as KeyboardOut, Key, KeyCode
from pynput.mouse import Controller as PynputMouse, Button

try:
    from ApplicationServices import (AXIsProcessTrusted, AXIsProcessTrustedWithOptions,
                                     kAXTrustedCheckOptionPrompt)
except ImportError:  # not on macOS / pyobjc missing
    AXIsProcessTrusted = None

ACCESSIBILITY_URL = "x-apple.systempreferences:com.apple.preference.security?Privacy_Accessibility"

IS_MAC = sys.platform == "darwin"
IS_WIN = sys.platform == "win32"

if IS_MAC:
    SAVE_DIR = os.path.expanduser("~/Library/Application Support/Controller Mapper")
elif IS_WIN:
    SAVE_DIR = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "Controller Mapper")
else:
    SAVE_DIR = os.path.expanduser("~/.config/controller-mapper")
os.makedirs(SAVE_DIR, exist_ok=True)
SAVE_FILE = os.path.join(SAVE_DIR, "mappings.json")

W, H = 960, 600
BG = (24, 26, 33)
BODY = (44, 48, 60)
BODY_EDGE = (70, 76, 92)
BTN = (64, 70, 86)
BTN_HOVER = (84, 92, 112)
BTN_PRESSED = (80, 160, 255)
BTN_LISTEN = (255, 170, 40)
TEXT = (230, 233, 240)
MUTED = (140, 146, 160)
BOUND = (120, 220, 140)
SYM = {"cross": (124, 178, 232), "circle": (255, 102, 102),
       "square": (214, 130, 220), "triangle": (64, 226, 160)}

STICK_THRESHOLD = 0.5      # fraction of full deflection
TRIGGER_THRESHOLD = 0.35
MOUSE_DEADZONE = 0.12
MOUSE_PX_PER_SEC_PER_SPEED = 250   # speed 5 -> ~1250 px/s at full tilt
DOUBLE_CLICK_SEC = 0.4

MOUSE_BINDINGS = {"mouse_left": "Left Click", "mouse_right": "Right Click",
                  "mouse_middle": "Middle Click"}
DEFAULT_MAPPINGS = {"dpad_left": "a", "dpad_down": "space", "dpad_right": "d",
                    "r1": "mouse_left", "r2": "mouse_right"}
DEFAULT_SETTINGS = {"rs_mouse": True, "mouse_speed": 5}

# ---------------------------------------------------------------- key mapping
SPECIAL_KEYS = {
    "space": Key.space, "return": Key.enter, "tab": Key.tab,
    "escape": Key.esc, "backspace": Key.backspace, "delete": Key.delete,
    "left shift": Key.shift_l, "right shift": Key.shift_r,
    "left ctrl": Key.ctrl_l, "right ctrl": Key.ctrl_r,
    "left alt": Key.alt_l, "right alt": Key.alt_r,
    "left meta": Key.cmd_l, "right meta": Key.cmd_r,
    "up": Key.up, "down": Key.down, "left": Key.left, "right": Key.right,
    "home": Key.home, "end": Key.end, "page up": Key.page_up,
    "page down": Key.page_down, "caps lock": Key.caps_lock,
    **{f"f{i}": getattr(Key, f"f{i}") for i in range(1, 13)},
}


# Physical macOS key codes (kVK_ANSI_*). Sending the physical key code, rather
# than a character, makes the event identical to pressing the real key: web
# apps (e.g. Netflix + Language Reactor) read event.code / keyCode, and this
# works no matter which keyboard layout (Arabic, English, ...) is active.
ANSI_KEYCODES = {
    "a": 0, "s": 1, "d": 2, "f": 3, "h": 4, "g": 5, "z": 6, "x": 7, "c": 8, "v": 9,
    "b": 11, "q": 12, "w": 13, "e": 14, "r": 15, "y": 16, "t": 17, "1": 18, "2": 19,
    "3": 20, "4": 21, "6": 22, "5": 23, "=": 24, "9": 25, "7": 26, "-": 27, "8": 28,
    "0": 29, "]": 30, "o": 31, "u": 32, "[": 33, "i": 34, "p": 35, "l": 37, "j": 38,
    "'": 39, "k": 40, ";": 41, "\\": 42, ",": 43, "/": 44, "n": 45, "m": 46, ".": 47,
    "`": 50,
}


# Windows virtual-key codes: letters/digits are their uppercase ASCII code,
# punctuation uses the VK_OEM_* codes (US positions, layout independent).
WIN_VK = {**{c: ord(c.upper()) for c in "abcdefghijklmnopqrstuvwxyz0123456789"},
          ";": 0xBA, "=": 0xBB, ",": 0xBC, "-": 0xBD, ".": 0xBE, "/": 0xBF,
          "`": 0xC0, "[": 0xDB, "\\": 0xDC, "]": 0xDD, "'": 0xDE}

PHYSICAL_KEYCODES = ANSI_KEYCODES if IS_MAC else WIN_VK if IS_WIN else {}


def to_output_key(name):
    if name in SPECIAL_KEYS:
        return SPECIAL_KEYS[name]
    if name in PHYSICAL_KEYCODES:
        return KeyCode.from_vk(PHYSICAL_KEYCODES[name])
    if len(name) == 1:
        return KeyCode.from_char(name)
    return None


def is_bindable(name):
    return name in MOUSE_BINDINGS or to_output_key(name) is not None


def pretty(name):
    if name is None:
        return "—"
    if name in MOUSE_BINDINGS:
        return MOUSE_BINDINGS[name]
    return {"left shift": "L-Shift", "right shift": "R-Shift",
            "left ctrl": "L-Ctrl", "right ctrl": "R-Ctrl",
            "left alt": "L-Opt" if IS_MAC else "L-Alt",
            "right alt": "R-Opt" if IS_MAC else "R-Alt",
            "left meta": "L-Cmd" if IS_MAC else "L-Win",
            "right meta": "R-Cmd" if IS_MAC else "R-Win",
            "return": "Enter", "escape": "Esc"}.get(name, name.upper() if len(name) == 1 else name.title())


# ---------------------------------------------------------------- mouse output
class MouseOut:
    """Move the cursor and press mouse buttons.

    On macOS this posts Quartz events directly so that dragging (moving with a
    button held) and double-clicks (click count) behave like a real mouse.
    Elsewhere pynput is used, which gets both right via SendInput.
    """

    def __init__(self):
        self.held = set()                 # "left" / "right" / "middle"
        self.last_click = (None, 0.0, 0)  # button, time, count
        self.counts = {}
        if IS_MAC:
            import Quartz as Q
            self.Q = Q
            self.btn = {"left": Q.kCGMouseButtonLeft, "right": Q.kCGMouseButtonRight,
                        "middle": Q.kCGMouseButtonCenter}
            self.down_type = {"left": Q.kCGEventLeftMouseDown, "right": Q.kCGEventRightMouseDown,
                              "middle": Q.kCGEventOtherMouseDown}
            self.up_type = {"left": Q.kCGEventLeftMouseUp, "right": Q.kCGEventRightMouseUp,
                            "middle": Q.kCGEventOtherMouseUp}
            self.drag_type = {"left": Q.kCGEventLeftMouseDragged, "right": Q.kCGEventRightMouseDragged,
                              "middle": Q.kCGEventOtherMouseDragged}
        else:
            self.m = PynputMouse()
            self.pbtn = {"left": Button.left, "right": Button.right, "middle": Button.middle}

    # -- macOS helpers
    def _pos(self):
        return self.Q.CGEventGetLocation(self.Q.CGEventCreate(None))

    def _post(self, etype, pos, button, count=None, delta=None):
        Q = self.Q
        ev = Q.CGEventCreateMouseEvent(None, etype, pos, self.btn[button])
        if count is not None:
            Q.CGEventSetIntegerValueField(ev, Q.kCGMouseEventClickState, count)
        if delta is not None:
            Q.CGEventSetIntegerValueField(ev, Q.kCGMouseEventDeltaX, int(delta[0]))
            Q.CGEventSetIntegerValueField(ev, Q.kCGMouseEventDeltaY, int(delta[1]))
        Q.CGEventPost(Q.kCGHIDEventTap, ev)

    def _screen_bounds(self):
        Q = self.Q
        err, ids, n = Q.CGGetActiveDisplayList(16, None, None)
        rects = [Q.CGDisplayBounds(i) for i in ids[:n]] or [Q.CGDisplayBounds(Q.CGMainDisplayID())]
        return rects

    def _clamp(self, x, y):
        rects = self._screen_bounds()
        for r in rects:
            if r.origin.x <= x < r.origin.x + r.size.width and r.origin.y <= y < r.origin.y + r.size.height:
                return x, y
        # outside every display: clamp into the nearest one
        best = None
        for r in rects:
            cx = min(max(x, r.origin.x), r.origin.x + r.size.width - 1)
            cy = min(max(y, r.origin.y), r.origin.y + r.size.height - 1)
            d = (cx - x) ** 2 + (cy - y) ** 2
            if best is None or d < best[0]:
                best = (d, cx, cy)
        return best[1], best[2]

    # -- public API
    def move(self, dx, dy):
        if not dx and not dy:
            return
        if not IS_MAC:
            self.m.move(dx, dy)
            return
        p = self._pos()
        x, y = self._clamp(p.x + dx, p.y + dy)
        held = next(iter(self.held), None)
        if held:
            self._post(self.drag_type[held], (x, y), held, delta=(dx, dy))
        else:
            self._post(self.Q.kCGEventMouseMoved, (x, y), "left", delta=(dx, dy))

    def press(self, button):
        self.held.add(button)
        if not IS_MAC:
            self.m.press(self.pbtn[button])
            return
        now = time.monotonic()
        last_btn, last_t, last_n = self.last_click
        count = last_n + 1 if (last_btn == button and now - last_t < DOUBLE_CLICK_SEC) else 1
        self.last_click = (button, now, count)
        self.counts[button] = count
        self._post(self.down_type[button], self._pos(), button, count=count)

    def release(self, button):
        if button not in self.held:
            return
        self.held.discard(button)
        if not IS_MAC:
            self.m.release(self.pbtn[button])
            return
        self._post(self.up_type[button], self._pos(), button, count=self.counts.get(button, 1))


# ---------------------------------------------------------------- controls
B = pygame  # constants: CONTROLLER_BUTTON_*, CONTROLLER_AXIS_*
# id, label, kind, source, shape, (x, y), size
CONTROLS = [
    ("dpad_up",    "Up",       "button", B.CONTROLLER_BUTTON_DPAD_UP,    "arrow_up",    (250, 250), 34),
    ("dpad_down",  "Down",     "button", B.CONTROLLER_BUTTON_DPAD_DOWN,  "arrow_down",  (250, 340), 34),
    ("dpad_left",  "Left",     "button", B.CONTROLLER_BUTTON_DPAD_LEFT,  "arrow_left",  (205, 295), 34),
    ("dpad_right", "Right",    "button", B.CONTROLLER_BUTTON_DPAD_RIGHT, "arrow_right", (295, 295), 34),
    ("triangle",   "Triangle", "button", B.CONTROLLER_BUTTON_Y, "triangle", (710, 250), 36),
    ("cross",      "Cross",    "button", B.CONTROLLER_BUTTON_A, "cross",    (710, 340), 36),
    ("square",     "Square",   "button", B.CONTROLLER_BUTTON_X, "square",   (665, 295), 36),
    ("circle",     "Circle",   "button", B.CONTROLLER_BUTTON_B, "circle",   (755, 295), 36),
    ("l1", "L1", "button", B.CONTROLLER_BUTTON_LEFTSHOULDER,  "pill", (250, 160), 40),
    ("r1", "R1", "button", B.CONTROLLER_BUTTON_RIGHTSHOULDER, "pill", (710, 160), 40),
    ("l2", "L2", "trigger", B.CONTROLLER_AXIS_TRIGGERLEFT,  "pill", (250, 100), 40),
    ("r2", "R2", "trigger", B.CONTROLLER_AXIS_TRIGGERRIGHT, "pill", (710, 100), 40),
    ("share",   "Create",  "button", B.CONTROLLER_BUTTON_BACK,  "pill_small", (360, 215), 30),
    ("options", "Options", "button", B.CONTROLLER_BUTTON_START, "pill_small", (600, 215), 30),
    ("ps",      "PS",      "button", B.CONTROLLER_BUTTON_GUIDE, "round", (480, 400), 30),
    ("l3", "L3", "button", B.CONTROLLER_BUTTON_LEFTSTICK,  "round", (370, 440), 30),
    ("r3", "R3", "button", B.CONTROLLER_BUTTON_RIGHTSTICK, "round", (590, 440), 30),
    # left stick directions
    ("ls_up",    "LS Up",    "axis", (B.CONTROLLER_AXIS_LEFTX, B.CONTROLLER_AXIS_LEFTY, "up"),    "arrow_up",    (370, 385), 24),
    ("ls_down",  "LS Down",  "axis", (B.CONTROLLER_AXIS_LEFTX, B.CONTROLLER_AXIS_LEFTY, "down"),  "arrow_down",  (370, 495), 24),
    ("ls_left",  "LS Left",  "axis", (B.CONTROLLER_AXIS_LEFTX, B.CONTROLLER_AXIS_LEFTY, "left"),  "arrow_left",  (315, 440), 24),
    ("ls_right", "LS Right", "axis", (B.CONTROLLER_AXIS_LEFTX, B.CONTROLLER_AXIS_LEFTY, "right"), "arrow_right", (425, 440), 24),
    # right stick directions
    ("rs_up",    "RS Up",    "axis", (B.CONTROLLER_AXIS_RIGHTX, B.CONTROLLER_AXIS_RIGHTY, "up"),    "arrow_up",    (590, 385), 24),
    ("rs_down",  "RS Down",  "axis", (B.CONTROLLER_AXIS_RIGHTX, B.CONTROLLER_AXIS_RIGHTY, "down"),  "arrow_down",  (590, 495), 24),
    ("rs_left",  "RS Left",  "axis", (B.CONTROLLER_AXIS_RIGHTX, B.CONTROLLER_AXIS_RIGHTY, "left"),  "arrow_left",  (535, 440), 24),
    ("rs_right", "RS Right", "axis", (B.CONTROLLER_AXIS_RIGHTX, B.CONTROLLER_AXIS_RIGHTY, "right"), "arrow_right", (645, 440), 24),
]
BUTTON_TO_ID = {c[3]: c[0] for c in CONTROLS if c[2] == "button"}


# ---------------------------------------------------------------- app
class App:
    def __init__(self):
        pygame.init()
        sdlc.init()
        pygame.display.set_caption("Controller Mapper")
        # Set our icon before creating the window, otherwise pygame's default
        # icon replaces the app icon in the Dock.
        base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
        icon_path = os.path.join(base, "assets", "icon.png")
        if os.path.exists(icon_path):
            pygame.display.set_icon(pygame.image.load(icon_path))
        self.screen = pygame.display.set_mode((W, H))
        self.clock = pygame.time.Clock()
        face = "Helvetica" if IS_MAC else "Segoe UI,Arial"
        self.font = pygame.font.SysFont(face, 15)
        self.font_b = pygame.font.SysFont(face, 15, bold=True)
        self.font_big = pygame.font.SysFont(face, 20, bold=True)
        self.kb = KeyboardOut()
        self.mouse = MouseOut()

        self.mappings, self.settings = self.load()
        self.pressed = {c[0]: False for c in CONTROLS}   # physical state
        self.held_keys = {}                              # control id -> output held
        self.mouse_frac = [0.0, 0.0]                     # sub-pixel remainder
        self.listening = None
        self.enabled = True
        self.pad = None
        self.pad_name = None
        self.toggle_rect = pygame.Rect(W - 330, 20, 150, 40)
        self.clear_rect = pygame.Rect(W - 170, 20, 150, 40)
        self.fix_rect = pygame.Rect(W - 200, 76, 180, 32)
        self.rsmouse_rect = pygame.Rect(300, 532, 190, 30)
        self.speed_rect = pygame.Rect(500, 532, 160, 30)
        self.speed_minus = pygame.Rect(500, 532, 30, 30)
        self.speed_plus = pygame.Rect(630, 532, 30, 30)
        self.last_input = None
        self.trusted = self.check_trusted(prompt=True)
        self.last_trust_check = pygame.time.get_ticks()
        self.open_first_controller()

    # ---------- accessibility permission (needed to send key presses)
    @staticmethod
    def check_trusted(prompt=False):
        if AXIsProcessTrusted is None:
            return True
        if prompt:
            # Shows the macOS dialog and adds this app to the Accessibility list.
            return bool(AXIsProcessTrustedWithOptions({kAXTrustedCheckOptionPrompt: True}))
        return bool(AXIsProcessTrusted())

    # ---------- persistence
    def load(self):
        try:
            with open(SAVE_FILE) as f:
                data = json.load(f)
        except (OSError, ValueError):
            return dict(DEFAULT_MAPPINGS), dict(DEFAULT_SETTINGS)
        if "mappings" in data:
            settings = {**DEFAULT_SETTINGS, **data.get("settings", {})}
            return data["mappings"], settings
        # Old format (v1.0.x): a flat dict of mappings. Upgrade it: keep the
        # user's bindings and add the new mouse defaults where R1/R2 are free.
        mappings = dict(data)
        for cid in ("r1", "r2"):
            mappings.setdefault(cid, DEFAULT_MAPPINGS[cid])
        return mappings, dict(DEFAULT_SETTINGS)

    def save(self):
        with open(SAVE_FILE, "w") as f:
            json.dump({"mappings": self.mappings, "settings": self.settings}, f, indent=2)

    def rs_is_mouse(self, cid):
        return self.settings["rs_mouse"] and cid.startswith("rs_")

    # ---------- controller
    def open_first_controller(self):
        for i in range(sdlc.get_count()):
            if sdlc.is_controller(i):
                self.pad = sdlc.Controller(i)
                try:
                    self.pad_name = self.pad.name
                except AttributeError:
                    self.pad_name = "Controller"
                return
        self.pad, self.pad_name = None, None

    def set_state(self, cid, down):
        if self.pressed[cid] == down:
            return
        self.pressed[cid] = down
        if down:
            self.last_input = next(c[1] for c in CONTROLS if c[0] == cid)
            self.on_press(cid)
        else:
            self.on_release(cid)

    def on_press(self, cid):
        if not self.enabled or self.listening or self.rs_is_mouse(cid):
            return
        name = self.mappings.get(cid)
        if name in MOUSE_BINDINGS:
            button = name.split("_")[1]
            self.mouse.press(button)
            self.held_keys[cid] = ("mouse", button)
            return
        key = to_output_key(name) if name else None
        if key is not None:
            self.kb.press(key)
            self.held_keys[cid] = ("key", key)

    def on_release(self, cid):
        held = self.held_keys.pop(cid, None)
        if held is None:
            return
        kind, value = held
        if kind == "mouse":
            # Only release if no other control still holds the same button.
            if (kind, value) not in self.held_keys.values():
                self.mouse.release(value)
        else:
            self.kb.release(value)

    def move_mouse(self, dt):
        if not (self.pad and self.enabled and self.settings["rs_mouse"]):
            self.mouse_frac = [0.0, 0.0]
            return
        x = self.pad.get_axis(B.CONTROLLER_AXIS_RIGHTX) / 32767
        y = self.pad.get_axis(B.CONTROLLER_AXIS_RIGHTY) / 32767
        mag = math.hypot(x, y)
        if mag <= MOUSE_DEADZONE:
            self.mouse_frac = [0.0, 0.0]
            return
        # Quadratic response: small tilts for precision, full tilt for speed.
        n = min(1.0, (mag - MOUSE_DEADZONE) / (1 - MOUSE_DEADZONE)) ** 2
        speed = n * MOUSE_PX_PER_SEC_PER_SPEED * self.settings["mouse_speed"] * dt
        fx = self.mouse_frac[0] + x / mag * speed
        fy = self.mouse_frac[1] + y / mag * speed
        dx, dy = int(fx), int(fy)
        self.mouse_frac = [fx - dx, fy - dy]
        self.mouse.move(dx, dy)

    def release_all(self):
        for cid in list(self.held_keys):
            self.on_release(cid)

    def poll_axes(self):
        if not self.pad:
            return
        for cid, _, kind, src, *_ in CONTROLS:
            if kind == "trigger":
                v = self.pad.get_axis(src) / 32767
                self.set_state(cid, v > TRIGGER_THRESHOLD)
            elif kind == "axis":
                ax, ay, d = src
                x = self.pad.get_axis(ax) / 32767
                y = self.pad.get_axis(ay) / 32767
                val = {"up": -y, "down": y, "left": -x, "right": x}[d]
                self.set_state(cid, val > STICK_THRESHOLD)

    # ---------- events
    def handle(self, e):
        if e.type == pygame.QUIT:
            return False
        if e.type == pygame.CONTROLLERDEVICEADDED and self.pad is None:
            self.open_first_controller()
        elif e.type == pygame.CONTROLLERDEVICEREMOVED:
            self.release_all()
            self.pressed = {k: False for k in self.pressed}
            self.pad = None
            self.open_first_controller()
        elif e.type == pygame.CONTROLLERBUTTONDOWN and e.button in BUTTON_TO_ID:
            self.set_state(BUTTON_TO_ID[e.button], True)
        elif e.type == pygame.CONTROLLERBUTTONUP and e.button in BUTTON_TO_ID:
            self.set_state(BUTTON_TO_ID[e.button], False)
        elif e.type == pygame.MOUSEBUTTONDOWN and self.listening and e.button in (1, 2, 3):
            # While listening, a mouse click binds that mouse button.
            self.mappings[self.listening] = {1: "mouse_left", 2: "mouse_middle", 3: "mouse_right"}[e.button]
            self.save()
            self.listening = None
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            self.click(e.pos)
        elif e.type == pygame.KEYDOWN and self.listening:
            name = pygame.key.name(e.key)
            if name == "escape":
                pass
            elif name == "backspace":
                self.mappings.pop(self.listening, None)
                self.save()
            elif is_bindable(name):
                self.mappings[self.listening] = name
                self.save()
            else:
                return True  # unsupported key, keep listening
            self.listening = None
        return True

    def click(self, pos):
        if not self.trusted and self.fix_rect.collidepoint(pos):
            os.system(f"open '{ACCESSIBILITY_URL}'")
            return
        if self.toggle_rect.collidepoint(pos):
            self.enabled = not self.enabled
            if not self.enabled:
                self.release_all()
            return
        if self.clear_rect.collidepoint(pos):
            self.release_all()
            self.mappings = {}
            self.save()
            return
        if self.rsmouse_rect.collidepoint(pos):
            self.release_all()
            self.settings["rs_mouse"] = not self.settings["rs_mouse"]
            self.save()
            return
        if self.settings["rs_mouse"] and self.speed_minus.collidepoint(pos):
            self.settings["mouse_speed"] = max(1, self.settings["mouse_speed"] - 1)
            self.save()
            return
        if self.settings["rs_mouse"] and self.speed_plus.collidepoint(pos):
            self.settings["mouse_speed"] = min(10, self.settings["mouse_speed"] + 1)
            self.save()
            return
        for cid, _, _, _, _, (x, y), size in CONTROLS:
            if self.rs_is_mouse(cid):
                continue
            if math.hypot(pos[0] - x, pos[1] - y) <= size * 0.75:
                self.release_all()
                self.listening = None if self.listening == cid else cid
                return
        self.listening = None

    # ---------- drawing
    def draw_body(self):
        s = self.screen
        pygame.draw.rect(s, BODY, (150, 180, 660, 220), border_radius=90)
        pygame.draw.ellipse(s, BODY, (130, 200, 240, 360))
        pygame.draw.ellipse(s, BODY, (590, 200, 240, 360))
        pygame.draw.rect(s, BODY_EDGE, (400, 190, 160, 110), border_radius=14)  # touchpad
        t = self.font.render("touchpad", True, MUTED)
        s.blit(t, t.get_rect(center=(480, 245)))
        for cx in (370, 590):
            pygame.draw.circle(s, BODY_EDGE, (cx, 440), 68, 2)

    def draw_shape(self, shape, x, y, size, color, sym_color):
        s = self.screen
        r = size // 2
        if shape in ("cross", "circle", "square", "triangle"):
            pygame.draw.circle(s, color, (x, y), r + 4)
            k = r * 0.5
            if shape == "cross":
                pygame.draw.line(s, sym_color, (x - k, y - k), (x + k, y + k), 3)
                pygame.draw.line(s, sym_color, (x - k, y + k), (x + k, y - k), 3)
            elif shape == "circle":
                pygame.draw.circle(s, sym_color, (x, y), int(k) + 1, 3)
            elif shape == "square":
                pygame.draw.rect(s, sym_color, (x - k, y - k, 2 * k, 2 * k), 3)
            else:
                pts = [(x, y - k - 1), (x - k - 1, y + k * 0.8), (x + k + 1, y + k * 0.8)]
                pygame.draw.polygon(s, sym_color, pts, 3)
        elif shape.startswith("arrow"):
            pygame.draw.rect(s, color, (x - r, y - r, size, size), border_radius=6)
            k = r * 0.5
            d = shape.split("_")[1]
            pts = {"up": [(x, y - k), (x - k, y + k * 0.6), (x + k, y + k * 0.6)],
                   "down": [(x, y + k), (x - k, y - k * 0.6), (x + k, y - k * 0.6)],
                   "left": [(x - k, y), (x + k * 0.6, y - k), (x + k * 0.6, y + k)],
                   "right": [(x + k, y), (x - k * 0.6, y - k), (x - k * 0.6, y + k)]}[d]
            pygame.draw.polygon(s, TEXT, pts)
        elif shape in ("pill", "pill_small"):
            w = size * 2.4 if shape == "pill" else size * 1.6
            h = size * 0.75
            pygame.draw.rect(s, color, (x - w / 2, y - h / 2, w, h), border_radius=int(h / 2))
        else:  # round
            pygame.draw.circle(s, color, (x, y), r + 2)

    @staticmethod
    def badge_pos(cid, x, y, size, kind, tw):
        off = size * 0.75 + 10 if kind != "axis" else size * 0.5 + 9
        if cid in ("l1", "l2"):
            return (x - size * 1.2 - 14 - tw / 2, y)
        if cid in ("r1", "r2"):
            return (x + size * 1.2 + 14 + tw / 2, y)
        if cid in ("dpad_left", "square", "ls_left", "rs_left"):
            return (x - off - tw / 2 + 4, y)
        if cid in ("dpad_right", "circle", "ls_right", "rs_right"):
            return (x + off + tw / 2 - 4, y)
        if cid in ("dpad_up", "triangle", "ls_up", "rs_up"):
            return (x, y - off)
        return (x, y + off)

    def draw_controls(self):
        mouse = pygame.mouse.get_pos()
        for cid, label, kind, _, shape, (x, y), size in CONTROLS:
            hover = math.hypot(mouse[0] - x, mouse[1] - y) <= size * 0.75
            if self.listening == cid:
                color = BTN_LISTEN
            elif self.pressed[cid]:
                color = BTN_PRESSED
            elif hover:
                color = BTN_HOVER
            else:
                color = BTN
            self.draw_shape(shape, x, y, size, color, SYM.get(shape, TEXT))

            if shape in ("pill", "pill_small", "round"):
                t = self.font_b.render(label, True, TEXT)
                self.screen.blit(t, t.get_rect(center=(x, y)))

            # binding badge
            key = self.mappings.get(cid)
            if self.listening == cid:
                txt, col = "press a key…", BTN_LISTEN
            elif self.rs_is_mouse(cid):
                if cid != "rs_down":
                    continue
                txt, col = "Mouse", BTN_PRESSED
            else:
                txt, col = pretty(key), (BOUND if key else MUTED)
            t = self.font.render(txt, True, col)
            pos = self.badge_pos(cid, x, y, size, kind, t.get_width())
            bg = t.get_rect(center=(int(pos[0]), int(pos[1]))).inflate(10, 4)
            pygame.draw.rect(self.screen, BG, bg, border_radius=6)
            self.screen.blit(t, t.get_rect(center=bg.center))

    def draw_ui(self):
        s = self.screen
        status = f"Connected: {self.pad_name}" if self.pad else "No controller connected"
        s.blit(self.font_big.render(status, True, TEXT if self.pad else (255, 120, 120)), (20, 20))
        hint = ("Listening — press a key or click a mouse button  (Esc = cancel, Backspace = clear)" if self.listening
                else "Click a button, then press a key or click a mouse button to bind it.")
        s.blit(self.font.render(hint, True, BTN_LISTEN if self.listening else MUTED), (20, 50))
        if self.last_input:
            s.blit(self.font.render(f"Last controller input: {self.last_input}", True, MUTED), (20, 72))

        if not self.trusted:
            bar = pygame.Rect(0, H - 84, W, 44)
            pygame.draw.rect(s, (150, 40, 48), bar)
            msg = "Accessibility permission missing: keys can't be sent to other apps."
            t = self.font_b.render(msg, True, TEXT)
            s.blit(t, t.get_rect(midleft=(20, bar.centery)))
            self.fix_rect.midright = (W - 16, bar.centery)
            self.fix_rect.width = 150
            pygame.draw.rect(s, TEXT, self.fix_rect, border_radius=8)
            t = self.font_b.render("Open Settings", True, (150, 40, 48))
            s.blit(t, t.get_rect(center=self.fix_rect.center))

        # right stick -> mouse toggle and speed
        on = self.settings["rs_mouse"]
        pygame.draw.rect(s, BTN_PRESSED if on else BTN, self.rsmouse_rect, border_radius=8)
        t = self.font_b.render("Right stick: Mouse" if on else "Right stick: Keys", True, TEXT)
        s.blit(t, t.get_rect(center=self.rsmouse_rect.center))
        if on:
            pygame.draw.rect(s, BTN, self.speed_rect, border_radius=8)
            for r, sym in ((self.speed_minus, "−"), (self.speed_plus, "+")):
                pygame.draw.rect(s, BTN_HOVER, r, border_radius=8)
                t = self.font_big.render(sym, True, TEXT)
                s.blit(t, t.get_rect(center=r.center))
            t = self.font.render(f"Speed {self.settings['mouse_speed']}", True, TEXT)
            s.blit(t, t.get_rect(center=self.speed_rect.center))

        col = (60, 170, 90) if self.enabled else (170, 60, 60)
        pygame.draw.rect(s, col, self.toggle_rect, border_radius=8)
        t = self.font_b.render("Mapping: ON" if self.enabled else "Mapping: OFF", True, TEXT)
        s.blit(t, t.get_rect(center=self.toggle_rect.center))
        pygame.draw.rect(s, BTN, self.clear_rect, border_radius=8)
        t = self.font.render("Clear all", True, TEXT)
        s.blit(t, t.get_rect(center=self.clear_rect.center))

        foot = ("Keys are sent to whichever app is focused. Needs Accessibility permission (System Settings > Privacy & Security)."
                if IS_MAC else "Keys are sent to whichever app is focused. For games running as admin, run this app as admin too.")
        t = self.font.render(foot, True, MUTED)
        s.blit(t, t.get_rect(center=(W // 2, H - 22)))

    def run(self):
        running = True
        while running:
            for e in pygame.event.get():
                if not self.handle(e):
                    running = False
            self.poll_axes()
            self.move_mouse(self.clock.get_time() / 1000)
            now = pygame.time.get_ticks()
            if now - self.last_trust_check > 1000:
                self.last_trust_check = now
                self.trusted = self.check_trusted()
            self.screen.fill(BG)
            self.draw_body()
            self.draw_controls()
            self.draw_ui()
            pygame.display.flip()
            self.clock.tick(120)
        self.release_all()
        pygame.quit()


if __name__ == "__main__":
    try:
        App().run()
    except KeyboardInterrupt:
        sys.exit(0)
