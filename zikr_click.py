# -*- coding: utf-8 -*-
"""
ZikrClick - يظهر ذكرًا عند كل نقرة ماوس + عدّاد + نطق + تنبيهات أوقات الصلاة
Windows 10/11  |  Python 3.10+  |  PyQt5 + pynput (+ edge-tts للنطق الأونلاين)
"""
import sys, os, json, math, random, time, hashlib, threading, subprocess, socket
import asyncio, tempfile, traceback, re, urllib.request, datetime as dt
from pathlib import Path

try:
    from zoneinfo import ZoneInfo
except Exception:
    ZoneInfo = None
try:
    from pynput import mouse as pmouse, keyboard as pkeyboard
except Exception:
    pmouse = pkeyboard = None

from PyQt5.QtCore import (Qt, QRectF, QObject, pyqtSignal, QTimer, QPoint, QPointF,
                          QVariantAnimation, QLockFile, QUrl, QSize)
from PyQt5.QtGui import (QPainter, QPainterPath, QColor, QFont, QPen, QIcon,
                         QPixmap, QCursor, QFontMetrics, QDesktopServices, QPalette,
                         QLinearGradient, QRadialGradient, QPolygonF)
from PyQt5.QtWidgets import (QApplication, QWidget, QSystemTrayIcon, QMenu, QAction,
                             QTabWidget, QVBoxLayout, QHBoxLayout, QFormLayout, QGridLayout,
                             QLabel, QPushButton, QCheckBox, QComboBox, QSpinBox,
                             QDoubleSpinBox, QSlider, QListWidget, QListWidgetItem,
                             QFontComboBox, QColorDialog, QPlainTextEdit, QLineEdit,
                             QFileDialog, QMessageBox, QFrame, QScrollArea, QStackedWidget,
                             QTableWidget, QTableWidgetItem, QProgressBar, QInputDialog,
                             QHeaderView, QGroupBox)

APP = "ZikrClick"
APP_VERSION = "0.0"                      # يستبدلها GitHub Actions تلقائيًا عند كل إصدار
DEFAULT_REPO = "hamdywahdan/ZikrClick"   # مستودع التحديث التلقائي على GitHub
API_BASE = "https://api.github.com"
IS_WIN = sys.platform == "win32"
DATA = Path(os.environ.get("APPDATA", str(Path.home() / ".config"))) / APP
CACHE = DATA / "voice_cache"
SETTINGS = DATA / "settings.json"

# ───────────────────────── الإعدادات ─────────────────────────
PRAYERS = [("fajr", "الفجر"), ("sunrise", "الشروق"), ("dhuhr", "الظهر"),
           ("asr", "العصر"), ("maghrib", "المغرب"), ("isha", "العشاء")]
PRAYER_NAME = dict(PRAYERS)

VOICES = [("حامد — سعودي (ذكر)", "ar-SA-HamedNeural"),
          ("زارية — سعودي (أنثى)", "ar-SA-ZariyahNeural"),
          ("شاكر — مصري (ذكر)", "ar-EG-ShakirNeural"),
          ("سلمى — مصري (أنثى)", "ar-EG-SalmaNeural")]

# (اسم المدينة, خط العرض, خط الطول, المنطقة الزمنية, طريقة الحساب)
CITIES = [
    ("الإسكندرية", 31.2001, 29.9187, "Africa/Cairo", "egypt"),
    ("القاهرة", 30.0444, 31.2357, "Africa/Cairo", "egypt"),
    ("المنصورة", 31.0409, 31.3785, "Africa/Cairo", "egypt"),
    ("طنطا", 30.7865, 31.0004, "Africa/Cairo", "egypt"),
    ("بورسعيد", 31.2653, 32.3019, "Africa/Cairo", "egypt"),
    ("السويس", 29.9668, 32.5498, "Africa/Cairo", "egypt"),
    ("الأقصر", 25.6872, 32.6396, "Africa/Cairo", "egypt"),
    ("أسوان", 24.0889, 32.8998, "Africa/Cairo", "egypt"),
    ("الرياض", 24.7136, 46.6753, "Asia/Riyadh", "makkah"),
    ("جدة", 21.4858, 39.1925, "Asia/Riyadh", "makkah"),
    ("مكة المكرمة", 21.3891, 39.8579, "Asia/Riyadh", "makkah"),
    ("المدينة المنورة", 24.5247, 39.5692, "Asia/Riyadh", "makkah"),
    ("الدمام", 26.4207, 50.0888, "Asia/Riyadh", "makkah"),
    ("دبي", 25.2048, 55.2708, "Asia/Dubai", "dubai"),
    ("أبوظبي", 24.4539, 54.3773, "Asia/Dubai", "dubai"),
    ("الشارقة", 25.3463, 55.4209, "Asia/Dubai", "dubai"),
    ("الدوحة", 25.2854, 51.5310, "Asia/Qatar", "makkah"),
    ("الكويت", 29.3759, 47.9774, "Asia/Kuwait", "mwl"),
    ("المنامة", 26.2285, 50.5860, "Asia/Bahrain", "makkah"),
    ("مسقط", 23.5880, 58.3829, "Asia/Muscat", "mwl"),
    ("عمّان", 31.9454, 35.9284, "Asia/Amman", "mwl"),
]
CUSTOM_CITY = "مخصص (إدخال يدوي)"

ANCHORS = {"tr": ("أعلى اليمين", (1, -1)), "tc": ("أعلى المنتصف", (0, -1)),
           "tl": ("أعلى اليسار", (-1, -1)), "mr": ("منتصف اليمين", (1, 0)),
           "mc": ("منتصف الشاشة", (0, 0)), "ml": ("منتصف اليسار", (-1, 0)),
           "br": ("أسفل اليمين", (1, 1)), "bc": ("أسفل المنتصف", (0, 1)),
           "bl": ("أسفل اليسار", (-1, 1))}

# (زاوية الفجر, زاوية العشاء, دقائق العشاء بعد المغرب, دقائق المغرب بعد الغروب)
METHODS = {
    "egypt": ("الهيئة المصرية العامة للمساحة", 19.5, 17.5, 0, 0),
    "makkah": ("أم القرى (السعودية)", 18.5, 0, 90, 0),
    "mwl": ("رابطة العالم الإسلامي", 18.0, 17.0, 0, 0),
    "dubai": ("الإمارات (دبي)", 18.2, 18.2, 0, 0),
    "karachi": ("جامعة كراتشي", 18.0, 18.0, 0, 0),
    "isna": ("أمريكا الشمالية (ISNA)", 15.0, 15.0, 0, 0),
}

DEFAULTS = {
    "first_run": True,
    "auto_update": True, "auto_restart": True, "update_repo": DEFAULT_REPO,
    "enabled": True,
    "azkar": ["استغفر الله العظيم", "سبحان الله", "الحمد لله", "الله أكبر",
              "لا إله إلا الله", "سبحان الله وبحمده", "اللهم صلِّ على محمد",
              "لا حول ولا قوة إلا بالله"],
    "mode": "fixed", "fixed_index": 0, "seq_index": 0, "buttons": "left",
    "merge_double_click": True,
    "font_family": "Segoe UI", "font_size": 28, "color": "#FFD54F",
    "bold": True, "outline": True, "animation": "float",
    "duration_ms": 1300, "distance": 60,
    "speak": True, "muted": False, "voice_mode": "auto",
    "voice": "ar-SA-HamedNeural", "voice_rate": 0, "voice_volume": 80, "speak_every": 1,
    "hotkey": "<ctrl>+<alt>+z", "mute_hotkey": "<ctrl>+<alt>+m", "autostart": False,
    "count_total": 0, "count_today": 0, "count_date": "",
    "count_month": 0, "count_month_key": "",
    "place_mode": "mouse", "place_anchor": "tr", "place_custom": [300, 200],
    "place_margin": 40, "place_screen": "cursor", "offset_x": 0, "offset_y": -28,
    "ui_mode": "dark", "ui_font": "Segoe UI", "ui_font_size": 10,
    "ui_accent": "#1E90FF", "ui_bg": "", "ui_text": "",
    "bg_pattern": True, "bg_style": "rosette", "bg_pat_color": "", "bg_glow_color": "",
    "bg_glow_pos": "left", "bg_pat_opacity": 45, "bg_glow": 75, "bg_scale": 100,
    "glass": True, "glass_level": 60,
    "tasbih_mode": False,
    "tasbih": {"active": 0, "step": 0, "n": 0, "sets": [
        {"name": "أذكار ما بعد الصلاة", "items": [
            {"text": "أستغفر الله", "target": 3},
            {"text": "سبحان الله", "target": 33},
            {"text": "الحمد لله", "target": 33},
            {"text": "الله أكبر", "target": 34},
            {"text": "لا إله إلا الله وحده لا شريك له، له الملك وله الحمد وهو على كل شيء قدير",
             "target": 1}]},
        {"name": "استغفار ×100", "items": [{"text": "أستغفر الله العظيم", "target": 100}]},
        {"name": "صلاة على النبي ×100",
         "items": [{"text": "اللهم صلِّ وسلِّم على نبينا محمد", "target": 100}]},
        {"name": "ذكر مخصص", "items": [{"text": "سبحان الله وبحمده", "target": 100}]}]},
    "tray_counter": True, "tray_counter_mode": "today",
    "mini_counter": False, "mini_size": 16, "mini_pos": [120, 120],
    "prayer_enabled": True, "city": "الإسكندرية", "lat": 31.2001, "lon": 29.9187,
    "tz": "Africa/Cairo", "method": "egypt", "asr": "standard",
    "adjust": {k: 0 for k, _ in PRAYERS},
    "prayers_on": {"fajr": True, "sunrise": False, "dhuhr": True, "asr": True,
                   "maghrib": True, "isha": True},
    "pre_on": True, "pre_minutes": 10, "prayer_toast": True,
    "prayer_sound": "voice", "sound_file": "",
    "text_now": ["حان الآن موعد صلاة {prayer} — قم إلى الصلاة",
                 "أرِحنا بها يا بلال — حان وقت صلاة {prayer}",
                 "صلاة {prayer} الآن — الصلاة أولًا وكل شيء بعدها"],
    "text_pre": ["بقي {minutes} دقيقة على أذان {prayer} — استعدّ للصلاة",
                 "اقترب موعد صلاة {prayer} ({time}) — جهّز نفسك"],
}


def load_cfg():
    cfg = json.loads(json.dumps(DEFAULTS))
    try:
        d = json.loads(SETTINGS.read_text("utf-8"))
        for k, v in d.items():
            if isinstance(v, dict) and isinstance(cfg.get(k), dict):
                cfg[k].update(v)
            else:
                cfg[k] = v
    except Exception:
        pass
    return cfg


def save_cfg(cfg):
    try:
        DATA.mkdir(parents=True, exist_ok=True)
        tmp = SETTINGS.with_suffix(".tmp")
        tmp.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), "utf-8")
        tmp.replace(SETTINGS)
    except Exception:
        pass


# ───────────────────────── حساب أوقات الصلاة ─────────────────────────
def _sin(d): return math.sin(math.radians(d))
def _cos(d): return math.cos(math.radians(d))
def _tan(d): return math.tan(math.radians(d))
def _asin(x): return math.degrees(math.asin(x))
def _acos(x): return math.degrees(math.acos(x))
def _atan2(y, x): return math.degrees(math.atan2(y, x))
def _acot(x): return math.degrees(math.atan(1.0 / x))
def _fix(a, m): return a - m * math.floor(a / m)


def _julian(y, m, d):
    if m <= 2:
        y -= 1
        m += 12
    A = y // 100
    B = 2 - A + A // 4
    return int(365.25 * (y + 4716)) + int(30.6001 * (m + 1)) + d + B - 1524.5


def _sun(jd):
    D = jd - 2451545.0
    g = _fix(357.529 + 0.98560028 * D, 360)
    q = _fix(280.459 + 0.98564736 * D, 360)
    L = _fix(q + 1.915 * _sin(g) + 0.020 * _sin(2 * g), 360)
    e = 23.439 - 0.00000036 * D
    RA = _fix(_atan2(_cos(e) * _sin(L), _cos(L)) / 15, 24)
    return _asin(_sin(e) * _sin(L)), q / 15 - RA


def prayer_times(date, lat, lon, tz_hours, method="egypt", asr_factor=1):
    _, fajr_a, isha_a, isha_min, mag_min = METHODS.get(method, METHODS["egypt"])
    jd = _julian(date.year, date.month, date.day) - lon / 360.0

    def mid(t): return _fix(12 - _sun(jd + t)[1], 24)

    def ang(a, t, ccw=False):
        D = _sun(jd + t)[0]
        try:
            v = _acos((-_sin(a) - _sin(D) * _sin(lat)) / (_cos(D) * _cos(lat))) / 15
        except ValueError:
            return float("nan")
        return mid(t) + (-v if ccw else v)

    def asr(f, t):
        D = _sun(jd + t)[0]
        return ang(-_acot(f + _tan(abs(lat - D))), t)

    h = {"fajr": ang(fajr_a, 5 / 24, True), "sunrise": ang(0.833, 6 / 24, True),
         "dhuhr": mid(12 / 24), "asr": asr(asr_factor, 13 / 24)}
    sunset = ang(0.833, 18 / 24)
    h["maghrib"] = sunset + mag_min / 60
    h["isha"] = (h["maghrib"] + isha_min / 60) if isha_min else ang(isha_a, 18 / 24)
    shift = tz_hours - lon / 15
    base = dt.datetime(date.year, date.month, date.day)
    out = {}
    for k, v in h.items():
        out[k] = None if v != v else base + dt.timedelta(hours=v + shift)
    return out


def _zone(name):
    if name and ZoneInfo:
        try:
            return ZoneInfo(name)
        except Exception:
            return None
    return None


def tz_offset(date, name):
    d = dt.datetime(date.year, date.month, date.day, 12)
    z = _zone(name)
    if z:
        return d.replace(tzinfo=z).utcoffset().total_seconds() / 3600
    return d.astimezone().utcoffset().total_seconds() / 3600


def now_in_tz(name):
    z = _zone(name)
    return (dt.datetime.now(z) if z else dt.datetime.now()).replace(tzinfo=None)


def fmt_time(t):
    h = t.hour % 12 or 12
    return f"{h}:{t.minute:02d} {'ص' if t.hour < 12 else 'م'}"


# ───────────────────────── الصوت ─────────────────────────
class Speaker:
    """تلقائي: لو في نت يستخدم صوت عصبي (edge-tts) ويخزّن الملفات، وإلا صوت ويندوز."""

    def __init__(self, get_cfg):
        self.cfg = get_cfg
        self.gen = 0
        self.mci_lock = threading.Lock()
        self.ps = None
        self._net = (0.0, False)

    def online(self):
        t, v = self._net
        if time.time() - t < 20:
            return v
        try:
            socket.create_connection(("speech.platform.bing.com", 443), timeout=1.5).close()
            v = True
        except OSError:
            v = False
        self._net = (time.time(), v)
        return v

    def _path(self, text, c):
        key = f"{c['voice']}|{c['voice_rate']}|{text}".encode("utf-8")
        return CACHE / (hashlib.md5(key).hexdigest() + ".mp3")

    def speak(self, text):
        self.gen += 1
        threading.Thread(target=self._run, args=(text, self.gen), daemon=True).start()

    def stop(self):
        self.gen += 1
        self._kill()
        self._mci("close zikr")

    def _run(self, text, gen):
        try:
            c = self.cfg()
            mode = c["voice_mode"]
            p = self._path(text, c)
            if p.exists() and mode != "offline":
                self.play_file(str(p))
                return
            if mode in ("auto", "online") and self.online():
                if self._synth(text, p, c):
                    if gen == self.gen:
                        self.play_file(str(p))
                    return
            if mode in ("auto", "offline") and gen == self.gen:
                self._sapi(text, c)
        except Exception:
            pass

    def warm(self, texts):
        """تحميل مسبق للأذكار عشان يشتغل الصوت فورًا (وبدون نت بعد كده)."""
        def job():
            for t in texts:
                c = self.cfg()
                p = self._path(t, c)
                if not p.exists() and self.online():
                    self._synth(t, p, c)
        threading.Thread(target=job, daemon=True).start()

    def _synth(self, text, path, c):
        try:
            import edge_tts
            CACHE.mkdir(parents=True, exist_ok=True)
            tmp = path.with_suffix(".part")
            rate = f"{int(c['voice_rate']):+d}%"

            async def go():
                await edge_tts.Communicate(text, c["voice"], rate=rate).save(str(tmp))
            asyncio.run(go())
            if tmp.exists() and tmp.stat().st_size > 500:
                tmp.replace(path)
                return True
        except Exception:
            pass
        return False

    def _mci(self, cmd):
        if not IS_WIN:
            return
        import ctypes
        buf = ctypes.create_unicode_buffer(255)
        ctypes.windll.winmm.mciSendStringW(cmd, buf, 254, 0)

    def play_file(self, path):
        if not IS_WIN:
            return
        vol = int(self.cfg()["voice_volume"]) * 10
        typ = " type mpegvideo" if path.lower().endswith(".mp3") else ""
        with self.mci_lock:
            self._mci("close zikr")
            self._mci(f'open "{path}"{typ} alias zikr')
            self._mci(f"setaudio zikr volume to {vol}")
            self._mci("play zikr")

    def _kill(self):
        try:
            if self.ps and self.ps.poll() is None:
                self.ps.terminate()
        except Exception:
            pass

    def _sapi(self, text, c):
        if not IS_WIN:
            return
        self._kill()
        script = ("Add-Type -AssemblyName System.Speech;"
                  "$s=New-Object System.Speech.Synthesis.SpeechSynthesizer;"
                  "$v=$s.GetInstalledVoices()|Where-Object{$_.Enabled -and "
                  "$_.VoiceInfo.Culture.Name -like 'ar*'}|Select-Object -First 1;"
                  "if($v){$s.SelectVoice($v.VoiceInfo.Name)};"
                  f"$s.Volume={int(c['voice_volume'])};"
                  f"$s.Rate={max(-10, min(10, int(c['voice_rate'] / 10)))};"
                  "$s.Speak($env:ZTEXT)")
        env = os.environ.copy()
        env["ZTEXT"] = text
        self.ps = subprocess.Popen(
            ["powershell", "-NoProfile", "-NonInteractive", "-WindowStyle", "Hidden",
             "-Command", script], env=env, creationflags=0x08000000,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


# ───────────────────────── المظهر العام (ثيم) ─────────────────────────
def system_light():
    if not IS_WIN:
        return True
    try:
        import winreg
        k = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                           r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize")
        return winreg.QueryValueEx(k, "AppsUseLightTheme")[0] == 1
    except Exception:
        return True


def resolve_mode(c):
    if c["ui_mode"] == "auto":
        return "light" if system_light() else "dark"
    return c["ui_mode"]


def _mix(a, b, t):
    a, b = QColor(a), QColor(b)
    return QColor(int(a.red() * (1 - t) + b.red() * t), int(a.green() * (1 - t) + b.green() * t),
                  int(a.blue() * (1 - t) + b.blue() * t))


def theme_colors(c):
    mode = resolve_mode(c)
    acc = c["ui_accent"] or "#1E90FF"
    A = QColor(acc)
    pattern = c.get("bg_pattern")
    if c["ui_bg"]:
        bq = QColor(c["ui_bg"])
        dark = bq.lightness() < 128
        bg = bq.name()
    elif pattern:
        dark = mode == "dark"
        bq = A.darker(480) if dark else _mix(acc, "#ffffff", 0.93)
        bg = bq.name()
    else:
        dark = mode == "dark"
        bg = "#1f2125" if dark else "#f3f5f8"
        bq = QColor(bg)
    if not c["ui_bg"] and not pattern:
        panel = "#2a2d33" if dark else "#ffffff"
    else:
        panel = (bq.lighter(135) if dark else bq.lighter(104)).name()
    text = c["ui_text"] or ("#e8e8ea" if dark else "#1c1e21")
    lum = 0.299 * A.red() + 0.587 * A.green() + 0.114 * A.blue()
    return dict(bg=bg, panel=panel, text=text, accent=acc, dark=dark,
                hl="#000000" if lum > 150 else "#ffffff",
                border=_mix(bg, text, 0.22).name(), mid=_mix(text, bg, 0.45).name(),
                pat=(A.lighter(125) if dark else A.darker(130)).name(),
                glow=(A.lighter(150) if dark else A).name())


# ───────────────────────── الزخارف الإسلامية (رسم برمجي) ─────────────────────────
def _petal_path(R, w):
    p = QPainterPath()
    p.moveTo(0, 0)
    p.cubicTo(w, -R * 0.28, w * 0.9, -R * 0.72, 0, -R)
    p.cubicTo(-w * 0.9, -R * 0.72, -w, -R * 0.28, 0, 0)
    return p


def _cell_rosette(p, s):
    p.drawPolygon(QPolygonF([QPointF(s * math.cos(math.radians(60 * k)),
                                     s * math.sin(math.radians(60 * k))) for k in range(6)]))
    R = s * 0.76
    for r, n, rot, wd in ((R, 8, 0, 0.30), (R * 0.8, 8, 22.5, 0.26),
                          (R * 0.55, 8, 0, 0.24), (R * 0.3, 8, 22.5, 0.22)):
        path = _petal_path(r, r * wd * 1.6)
        for i in range(n):
            p.save()
            p.rotate(rot + i * 360.0 / n)
            p.drawPath(path)
            p.restore()
    p.drawEllipse(QPointF(0, 0), s * 0.05, s * 0.05)
    for i in range(8):
        a = math.radians(i * 45 + 22.5)
        p.drawEllipse(QPointF(math.cos(a) * R * 0.9, math.sin(a) * R * 0.9), s * 0.02, s * 0.02)


def _cell_star(p, d):
    R = d * 0.5
    for rot in (45, 0):
        p.drawPolygon(QPolygonF([QPointF(R * 1.12 * math.cos(math.radians(rot + 90 * k)),
                                         R * 1.12 * math.sin(math.radians(rot + 90 * k))) for k in range(4)]))
    p.drawPolygon(QPolygonF([QPointF(R * 0.5 * math.cos(math.radians(22.5 + 45 * k)),
                                     R * 0.5 * math.sin(math.radians(22.5 + 45 * k))) for k in range(8)]))
    p.drawEllipse(QPointF(0, 0), R * 0.16, R * 0.16)
    p.save()
    p.translate(d / 2, d / 2)
    p.rotate(45)
    p.drawRect(QRectF(-d * 0.08, -d * 0.08, d * 0.16, d * 0.16))
    p.restore()


def _draw_tiles(p, w, h, style, s):
    if style == "star":
        d = s * 1.9
        for i in range(-1, int(w / d) + 2):
            for j in range(-1, int(h / d) + 2):
                p.save()
                p.translate(i * d + d / 2, j * d + d / 2)
                _cell_star(p, d)
                p.restore()
        return
    dx, dy = 1.5 * s, math.sqrt(3) * s
    for i in range(-1, int(w / dx) + 2):
        for j in range(-1, int(h / dy) + 2):
            p.save()
            p.translate(i * dx, j * dy + (dy / 2 if i % 2 else 0))
            if style == "circles":
                p.drawEllipse(QPointF(0, 0), s * 1.732, s * 1.732)
            else:
                _cell_rosette(p, s)
            p.restore()


def render_pattern(w, h, dpr, c):
    t = theme_colors(c)
    W, H = max(1, int(w * dpr)), max(1, int(h * dpr))
    pm = QPixmap(W, H)
    pm.setDevicePixelRatio(dpr)
    pm.fill(QColor(t["bg"]))
    if not c["bg_pattern"]:
        return pm
    pat = QColor(c["bg_pat_color"] or t["pat"])
    glow = QColor(c["bg_glow_color"] or t["glow"])
    s = 70.0 * c["bg_scale"] / 100.0

    def layer(color, alpha):
        L = QPixmap(W, H)
        L.setDevicePixelRatio(dpr)
        L.fill(Qt.transparent)
        q = QPainter(L)
        q.setRenderHint(QPainter.Antialiasing)
        col = QColor(color)
        col.setAlpha(max(0, min(255, int(alpha))))
        q.setPen(QPen(col, max(1.0, s / 55.0)))
        q.setBrush(Qt.NoBrush)
        _draw_tiles(q, w, h, c["bg_style"], s)
        q.end()
        return L

    p = QPainter(pm)
    p.drawPixmap(0, 0, layer(pat, 255 * c["bg_pat_opacity"] / 100.0 * 0.32))
    g = c["bg_glow"] / 100.0
    pos = c["bg_glow_pos"]
    if g > 0:
        cx, cy, rad = {"left": (0, h * 0.1, max(w, h) * 0.55),
                       "right": (w, h * 0.1, max(w, h) * 0.55)}.get(pos, (w / 2, h / 2, max(w, h) * 0.45))
        gl = layer(glow, 255)
        gp = QPainter(gl)
        gp.setCompositionMode(QPainter.CompositionMode_DestinationIn)
        rg = QRadialGradient(cx, cy, rad)
        rg.setColorAt(0, QColor(0, 0, 0, int(255 * g)))
        rg.setColorAt(1, QColor(0, 0, 0, 0))
        gp.fillRect(QRectF(0, 0, w, h), rg)
        gp.end()
        p.drawPixmap(0, 0, gl)
        tint = QRadialGradient(cx, cy, rad * 0.8)
        tc = QColor(glow)
        tc.setAlpha(int(90 * g))
        tint.setColorAt(0, tc)
        tc.setAlpha(0)
        tint.setColorAt(1, tc)
        p.fillRect(QRectF(0, 0, w, h), tint)
    # تعتيم تدريجي بعيدًا عن مصدر التوهج
    bgc = QColor(t["bg"])
    if pos in ("left", "right"):
        lg = QLinearGradient(0 if pos == "left" else w, 0, w if pos == "left" else 0, 0)
        c0, c1 = QColor(bgc), QColor(bgc)
        c0.setAlpha(0)
        c1.setAlpha(235)
        lg.setColorAt(0.12, c0)
        lg.setColorAt(1, c1)
        p.fillRect(QRectF(0, 0, w, h), lg)
    else:
        rv = QRadialGradient(w / 2, h / 2, max(w, h) * 0.75)
        c0, c1 = QColor(bgc), QColor(bgc)
        c0.setAlpha(0)
        c1.setAlpha(170)
        rv.setColorAt(0.35, c0)
        rv.setColorAt(1, c1)
        p.fillRect(QRectF(0, 0, w, h), rv)
    p.end()
    return pm


def build_qss(t, c):
    acc, hl, border, dark = t["accent"], t["hl"], t["border"], t["dark"]
    A = QColor(acc)
    base = f"""
QToolTip{{background:{t['panel']};color:{t['text']};border:1px solid {border};padding:4px;}}
QScrollArea{{background:transparent;border:none;}}
QScrollArea > QWidget > QWidget{{background:transparent;}}
QLabel#cur{{font-size:17pt;font-weight:bold;}}
"""
    if not c["glass"]:
        return base + f"""
QListWidget#sidebar{{background:{t['panel']};border:1px solid {border};border-radius:10px;outline:0;padding:4px;}}
QListWidget#sidebar::item{{padding:9px 12px;border-radius:7px;margin:1px 2px;}}
QListWidget#sidebar::item:selected{{background:{acc};color:{hl};}}
QListWidget#sidebar::item:hover:!selected{{background:{border};}}
QPushButton{{padding:5px 12px;border:1px solid {border};border-radius:6px;background:{t['panel']};}}
QPushButton:hover{{border-color:{acc};}}
QPushButton:checked{{background:{acc};color:{hl};border-color:{acc};}}
QPushButton#big{{padding:14px 20px;font-size:17pt;font-weight:bold;background:{acc};color:{hl};border:none;}}
QProgressBar{{border:1px solid {border};border-radius:6px;text-align:center;background:{t['panel']};}}
QProgressBar::chunk{{background:{acc};border-radius:5px;}}
QGroupBox{{border:1px solid {border};border-radius:8px;margin-top:12px;padding:8px;}}
QGroupBox::title{{subcontrol-origin:margin;subcontrol-position:top right;padding:0 6px;}}
QLabel#foot{{border-top:1px solid {border};padding:6px;}}
"""
    g = c["glass_level"] / 100.0
    W = "255,255,255"
    if dark:
        ct, cb, cbd = int(14 + 40 * g), int(5 + 16 * g), f"rgba({W},{int(26 + 52 * g)})"
        b1, b2, b3, b4 = int(60 + 70 * g), int(28 + 40 * g), int(10 + 16 * g), int(18 + 26 * g)
        hv = 34
    else:
        ct, cb, cbd = int(150 + 80 * g), int(95 + 70 * g), "rgba(110,125,150,95)"
        b1, b2, b3, b4 = 250, int(225 + 20 * g), int(190 + 30 * g), int(205 + 25 * g)
        hv = 0
    if dark:
        pc = QColor(t["panel"])
        PR = f"{pc.red()},{pc.green()},{pc.blue()}"
        card = (f"qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 rgba({PR},{int(165 + 55 * g)}),"
                f"stop:1 rgba({PR},{int(125 + 55 * g)}))")
    else:
        card = (f"qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 rgba({W},{ct}),stop:1 rgba({W},{cb}))")
    btn = (f"qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 rgba({W},{b1}),stop:0.48 rgba({W},{b2}),"
           f"stop:0.52 rgba({W},{b3}),stop:1 rgba({W},{b4}))")
    btn_h = (f"qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 rgba({W},{min(255, b1 + hv)}),"
             f"stop:0.48 rgba({W},{min(255, b2 + hv)}),stop:0.52 rgba({W},{min(255, b3 + hv)}),"
             f"stop:1 rgba({W},{min(255, b4 + hv)}))")
    a_hi, a_lo = A.lighter(165).name(), A.darker(118).name()
    acc_g = (f"qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 {a_hi},stop:0.48 {acc},"
             f"stop:0.52 {a_lo},stop:1 {acc})")
    return base + f"""
QListWidget#sidebar{{background:{card};border:1px solid {cbd};border-radius:14px;outline:0;padding:5px;}}
QListWidget#sidebar::item{{padding:9px 12px;border-radius:10px;margin:2px 3px;}}
QListWidget#sidebar::item:selected{{background:{acc_g};color:{hl};border:1px solid rgba({W},110);}}
QListWidget#sidebar::item:hover:!selected{{background:{btn};}}
QPushButton{{padding:6px 14px;border:1px solid {cbd};border-radius:11px;background:{btn};}}
QPushButton:hover{{background:{btn_h};border-color:{acc};}}
QPushButton:pressed{{padding-top:8px;padding-bottom:4px;}}
QPushButton:checked{{background:{acc_g};color:{hl};border:1px solid rgba({W},120);}}
QPushButton#big{{padding:14px 22px;font-size:17pt;font-weight:bold;background:{acc_g};color:{hl};border:1px solid rgba({W},130);border-radius:16px;}}
QProgressBar{{border:1px solid {cbd};border-radius:8px;text-align:center;background:{card};}}
QProgressBar::chunk{{background:{acc_g};border-radius:7px;}}
QGroupBox{{background:{card};border:1px solid {cbd};border-radius:14px;margin-top:14px;padding:10px;}}
QGroupBox::title{{subcontrol-origin:margin;subcontrol-position:top right;padding:0 8px;}}
QLabel#foot{{border-top:1px solid {cbd};padding:6px;}}
"""


# ───────────────────────── العناصر المرئية ─────────────────────────
def make_icon(text=None, enabled=True, size=64, accent="#1E90FF", glass=True):
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    base = QColor(accent) if enabled else QColor("#7A7A7A")
    m = size * 0.04
    rect = QRectF(m, m, size - 2 * m, size - 2 * m)
    if glass:
        g = QLinearGradient(0, 0, 0, size)
        g.setColorAt(0, base.lighter(165))
        g.setColorAt(0.55, base)
        g.setColorAt(1, base.darker(150))
        p.setBrush(g)
        p.setPen(QPen(QColor(255, 255, 255, 190), max(1.0, size * 0.04)))
        p.drawEllipse(rect)
        p.setPen(QPen(QColor(0, 0, 0, 50), max(1.0, size * 0.025)))
        p.setBrush(Qt.NoBrush)
        p.drawEllipse(rect.adjusted(size * 0.05, size * 0.05, -size * 0.05, -size * 0.05))
    else:
        p.setPen(Qt.NoPen)
        p.setBrush(base)
        p.drawEllipse(rect)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("white"))
    if text:
        f = QFont("Segoe UI")
        f.setBold(True)
        f.setPixelSize(40 if len(text) <= 2 else 32 if len(text) == 3 else 25)
        p.setFont(f)
        p.setPen(QColor(0, 0, 0, 70))
        p.drawText(pm.rect().translated(1, 2), Qt.AlignCenter, text)
        p.setPen(QColor("white"))
        p.drawText(pm.rect(), Qt.AlignCenter, text)
    else:
        outer = QPainterPath()
        outer.addEllipse(size * 0.22, size * 0.2, size * 0.56, size * 0.6)
        inner = QPainterPath()
        inner.addEllipse(size * 0.36, size * 0.14, size * 0.5, size * 0.56)
        p.drawPath(outer.subtracted(inner))
    if glass:
        gl = QLinearGradient(0, size * 0.08, 0, size * 0.55)
        gl.setColorAt(0, QColor(255, 255, 255, 170))
        gl.setColorAt(1, QColor(255, 255, 255, 12))
        p.setBrush(gl)
        p.setPen(Qt.NoPen)
        p.drawEllipse(QRectF(size * 0.14, size * 0.07, size * 0.72, size * 0.48))
    p.end()
    return QIcon(pm)


def fmt_n(n):
    if n < 1000:
        return str(n)
    if n < 10000:
        return f"{n / 1000:.1f}k".replace(".0k", "k")
    return f"{n // 1000}k"


class Popup(QWidget):
    def __init__(self, text, c, done, center=None, anchor=None, rect=None, use_offset=True):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool |
                         Qt.WindowTransparentForInput | Qt.WindowDoesNotAcceptFocus |
                         Qt.NoDropShadowWindowHint)
        for a in (Qt.WA_TranslucentBackground, Qt.WA_ShowWithoutActivating,
                  Qt.WA_TransparentForMouseEvents):
            self.setAttribute(a)
        self.done = done
        self._dead = False
        self.kind = c["animation"]
        self.sign = 1 if (anchor and anchor[1] < 0) else -1
        self.dist = c["distance"] if self.kind == "float" else (
            c["distance"] * 0.35 if self.kind == "pop" else 0)
        self.outline = c["outline"]
        self.col = QColor(c["color"])
        lum = 0.299 * self.col.red() + 0.587 * self.col.green() + 0.114 * self.col.blue()
        self.ocol = QColor(0, 0, 0, 230) if lum > 110 else QColor(255, 255, 255, 230)
        f = QFont(c["font_family"])
        f.setPixelSize(int(c["font_size"] * 1.33))
        f.setBold(c["bold"])
        path = QPainterPath()
        path.addText(0, 0, f, text)
        br = path.boundingRect()
        self.pw = max(2.0, c["font_size"] / 7)
        px = int(br.width() * 0.1 + c["font_size"] * 0.6 + 10)
        py = int(c["font_size"] * 1.0 + 10)
        self.path = path.translated(-br.left() + px, -br.top() + py)
        w, h = int(br.width() + 2 * px), int(br.height() + 2 * py)
        self.resize(w, h)
        if anchor and rect:
            m = int(c["place_margin"])
            ax, ay = anchor
            x = rect.left() + m if ax < 0 else rect.right() - m - w if ax > 0 else rect.center().x() - w // 2
            y = rect.top() + m if ay < 0 else rect.bottom() - m - h if ay > 0 else rect.center().y() - h // 2
            self.base = QPoint(x, y)
        else:
            ox, oy = (int(c["offset_x"]), int(c["offset_y"])) if use_offset else (0, 0)
            self.base = QPoint(center.x() - w // 2 + ox, center.y() - h // 2 + oy)
        self.move(self.base)
        self.t = 0.0
        self.anim = QVariantAnimation(self)
        self.anim.setStartValue(0.0)
        self.anim.setEndValue(1.0)
        self.anim.setDuration(int(c["duration_ms"]))
        self.anim.valueChanged.connect(self._tick)
        self.anim.finished.connect(self._end)

    def start(self):
        self.show()
        self.anim.start()

    def finish_now(self):
        self.anim.stop()
        self._end()

    def _tick(self, v):
        self.t = float(v)
        dy = self.sign * self.dist * (1 - (1 - self.t) ** 2)
        self.move(self.base.x(), self.base.y() + int(dy))
        self.update()

    def _end(self):
        if self._dead:
            return
        self._dead = True
        self.done(self)
        self.close()
        self.deleteLater()

    def paintEvent(self, _):
        t = self.t
        op = max(0.0, min(1.0, min(1.0, t / 0.12) * min(1.0, (1 - t) / 0.45)))
        s = 0.6 + 0.48 * (1 - (1 - min(1.0, t / 0.25)) ** 3) if self.kind == "pop" else 1.0
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setOpacity(op)
        c = QPointF(self.width() / 2, self.height() / 2)
        p.translate(c)
        p.scale(s, s)
        p.translate(-c)
        if self.outline:
            p.strokePath(self.path, QPen(self.ocol, self.pw, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.fillPath(self.path, self.col)


class MiniCounter(QWidget):
    def __init__(self, ctl):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.ctl = ctl
        self.drag = None
        self.txt = "0"
        self.f = QFont("Segoe UI")

    def refresh(self):
        c = self.ctl.cfg
        self.f = QFont("Segoe UI")
        self.f.setPixelSize(int(c["mini_size"] * 1.33))
        self.f.setBold(True)
        self.txt = str(self.ctl.counter_value())
        fm = QFontMetrics(self.f)
        pad = int(c["mini_size"] * 0.7)
        self.resize(fm.horizontalAdvance(self.txt) + 2 * pad, fm.height() + pad)
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        if self.ctl.cfg["glass"]:
            acc = QColor(self.ctl.cfg["ui_accent"])
            g = QLinearGradient(0, 0, 0, r.height())
            top, bot = QColor(acc.lighter(150)), QColor(acc.darker(170))
            top.setAlpha(190)
            bot.setAlpha(170)
            g.setColorAt(0, top)
            g.setColorAt(1, bot)
            p.setBrush(g)
            p.setPen(QPen(QColor(255, 255, 255, 140), 1.2))
            p.drawRoundedRect(r, 12, 12)
            gl = QLinearGradient(0, 0, 0, r.height() * 0.55)
            gl.setColorAt(0, QColor(255, 255, 255, 110))
            gl.setColorAt(1, QColor(255, 255, 255, 5))
            p.setBrush(gl)
            p.setPen(Qt.NoPen)
            p.drawRoundedRect(QRectF(r.left() + 3, r.top() + 2, r.width() - 6, r.height() * 0.5), 9, 9)
        else:
            p.setBrush(QColor(0, 0, 0, 150))
            p.setPen(Qt.NoPen)
            p.drawRoundedRect(self.rect(), 10, 10)
        p.setFont(self.f)
        p.setPen(QColor("white"))
        p.drawText(self.rect(), Qt.AlignCenter, self.txt)

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.drag = e.globalPos() - self.frameGeometry().topLeft()

    def mouseMoveEvent(self, e):
        if self.drag is not None:
            self.move(e.globalPos() - self.drag)

    def mouseReleaseEvent(self, e):
        if self.drag is not None:
            self.drag = None
            self.ctl.cfg["mini_pos"] = [self.x(), self.y()]
            self.ctl.persist()


# ───────────────────────── التحديث التلقائي ─────────────────────────
_UA = {"User-Agent": "ZikrClick-Updater", "Accept": "application/vnd.github+json"}


def _ver(s):
    return tuple(int(x) for x in re.findall(r"\d+", s or "")) or (0,)


class Updater(QObject):
    sig_status = pyqtSignal(str)
    sig_ready = pyqtSignal(str)

    def __init__(self, get_cfg):
        super().__init__()
        self.cfg = get_cfg
        self.busy = False
        self.last_status = f"الإصدار الحالي: {APP_VERSION}"

    def _say(self, t):
        self.last_status = t
        self.sig_status.emit(t)

    def check(self, manual=False):
        if self.busy:
            return
        self.busy = True
        threading.Thread(target=self._run, args=(manual,), daemon=True).start()

    def _run(self, manual):
        try:
            repo = self.cfg()["update_repo"].strip()
            if not repo or "YOUR_GITHUB" in repo or "/" not in repo:
                self._say("حدّد مستودع GitHub بصيغة  اسم_المستخدم/اسم_المستودع")
                return
            if "windowsapps" in str(sys.executable).lower():
                self._say("نسخة Microsoft Store تتحدّث تلقائيًا عبر المتجر")
                return
            if manual:
                self._say("جاري البحث عن تحديث…")
            req = urllib.request.Request(f"{API_BASE}/repos/{repo}/releases/latest", headers=_UA)
            with urllib.request.urlopen(req, timeout=15) as r:
                data = json.loads(r.read().decode("utf-8"))
            tag = data.get("tag_name", "")
            if _ver(tag) <= _ver(APP_VERSION):
                self._say(f"أنت على آخر إصدار ({APP_VERSION})")
                return
            if not getattr(sys, "frozen", False):
                self._say(f"يوجد إصدار أحدث {tag} (التحديث التلقائي يعمل في نسخة exe فقط)")
                return
            assets = {a["name"]: a for a in data.get("assets", [])}
            a = assets.get("ZikrClick.exe")
            if not a:
                self._say("الإصدار الجديد لا يحتوي على ZikrClick.exe")
                return
            self._say(f"جاري تنزيل الإصدار {tag}…")
            exe = Path(sys.executable)
            new, old = exe.with_name(exe.name + ".new"), exe.with_name(exe.name + ".old")
            want = None
            if "ZikrClick.exe.sha256" in assets:
                rq = urllib.request.Request(assets["ZikrClick.exe.sha256"]["browser_download_url"], headers=_UA)
                with urllib.request.urlopen(rq, timeout=15) as r:
                    want = r.read().decode().split()[0].lower()
            h = hashlib.sha256()
            rq = urllib.request.Request(a["browser_download_url"], headers=_UA)
            with urllib.request.urlopen(rq, timeout=60) as r, open(new, "wb") as f:
                while True:
                    b = r.read(65536)
                    if not b:
                        break
                    f.write(b)
                    h.update(b)
            if new.stat().st_size != a["size"] or (want and h.hexdigest() != want):
                new.unlink(missing_ok=True)
                self._say("فشل التحقق من الملف المنزَّل، سيُعاد المحاولة لاحقًا")
                return
            try:
                if old.exists():
                    old.unlink()
            except OSError:
                pass
            os.replace(exe, old)
            try:
                os.replace(new, exe)
            except OSError:
                os.replace(old, exe)
                raise
            self._say(f"تم التحديث إلى {tag}")
            self.sig_ready.emit(tag)
        except Exception as e:
            self._say(f"تعذّر التحديث: {e}" if manual else self.last_status)
        finally:
            self.busy = False


# ───────────────────────── المتحكم الرئيسي ─────────────────────────
class Controller(QObject):
    sig_click = pyqtSignal(str)
    sig_toggle = pyqtSignal()
    sig_mute = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.cfg = load_cfg()
        self.speaker = Speaker(lambda: self.cfg)
        self.popups = []
        self.fired = set()
        self.click_n = 0
        self.last_text = None
        self.dirty = True
        self.last_tip = ""
        self.mlistener = None
        self.hk = None
        self.picking = False
        self._first_click = None

        self.tray = QSystemTrayIcon(make_icon(accent=self.cfg["ui_accent"], glass=self.cfg["glass"]), self)
        self.mini = MiniCounter(self)
        self.settings = None
        self._build_tray()
        self.apply_theme()
        self._theme_timer = QTimer(self)
        self._theme_timer.setSingleShot(True)
        self._theme_timer.timeout.connect(self.apply_theme)
        self.updater = Updater(lambda: self.cfg)
        self.updater.sig_ready.connect(self.on_updated)
        for p in (Path(sys.executable).with_name(Path(sys.executable).name + ".old"),
                  Path(sys.executable).with_name(Path(sys.executable).name + ".new")):
            if getattr(sys, "frozen", False):
                try:
                    p.unlink(missing_ok=True)
                except OSError:
                    pass

        self.sig_click.connect(self.on_click)
        self.sig_toggle.connect(lambda: self.set_enabled(not self.cfg["enabled"]))
        self.sig_mute.connect(lambda: self.set_muted(not self.cfg["muted"]))

        if pmouse:
            self.mlistener = pmouse.Listener(
                on_click=lambda x, y, b, pr: self.sig_click.emit(b.name) if pr else None)
            self.mlistener.daemon = True
            self.mlistener.start()
        self.restart_hotkeys()

        for interval, fn in ((400, self.refresh_visuals), (1000, self.refresh_tip),
                             (20000, self.check_prayers), (15000, self.persist_now)):
            t = QTimer(self)
            t.timeout.connect(fn)
            t.start(interval)
        self.tray.show()
        self.refresh_visuals()
        self.apply_mini()
        self.speaker.warm(self.cfg["azkar"])
        QTimer.singleShot(3000, self.check_prayers)
        QTimer.singleShot(20000, self.auto_check_update)
        t = QTimer(self)
        t.timeout.connect(self.auto_check_update)
        t.start(6 * 3600 * 1000)

    # ── التحديث ──
    def auto_check_update(self):
        if self.cfg["auto_update"]:
            self.updater.check(manual=False)

    def on_updated(self, tag):
        ar = self.cfg["auto_restart"]
        self.tray.showMessage("تم تحديث ZikrClick", f"الإصدار {tag} جاهز" +
                              (" — جاري إعادة التشغيل…" if ar else " — يعمل عند التشغيل القادم"),
                              QSystemTrayIcon.Information, 6000)
        if ar:
            QTimer.singleShot(5000, self.restart_app)

    def restart_app(self):
        if IS_WIN and getattr(sys, "frozen", False):
            env = os.environ.copy()
            env["PYINSTALLER_RESET_ENVIRONMENT"] = "1"
            subprocess.Popen([sys.executable, "--after-update"], env=env,
                             creationflags=0x00000208, close_fds=True)
        self.quit()

    # ── المظهر ──
    def apply_theme(self):
        app = QApplication.instance()
        c = self.cfg
        t = theme_colors(c)
        p = QPalette()
        bg, panel, text, acc = QColor(t["bg"]), QColor(t["panel"]), QColor(t["text"]), QColor(t["accent"])
        for role, col in ((QPalette.Window, bg), (QPalette.WindowText, text), (QPalette.Base, panel),
                          (QPalette.AlternateBase, bg), (QPalette.Text, text), (QPalette.Button, panel),
                          (QPalette.ButtonText, text), (QPalette.ToolTipBase, panel),
                          (QPalette.ToolTipText, text), (QPalette.Highlight, acc),
                          (QPalette.HighlightedText, QColor(t["hl"])), (QPalette.Link, acc),
                          (QPalette.Mid, QColor(t["mid"])), (QPalette.BrightText, QColor("#ff5555"))):
            p.setColor(role, col)
        p.setColor(QPalette.PlaceholderText, QColor(t["mid"]))
        for role in (QPalette.Text, QPalette.WindowText, QPalette.ButtonText):
            p.setColor(QPalette.Disabled, role, QColor(t["mid"]))
        app.setPalette(p)
        app.setFont(QFont(c["ui_font"], int(c["ui_font_size"])))
        app.setStyleSheet(build_qss(t, c))
        self.dirty = True
        if self.settings:
            self.settings.setWindowIcon(make_icon(accent=c["ui_accent"], glass=c["glass"]))
            self.settings.refresh_bg()

    def apply_theme_soon(self):
        self._theme_timer.start(120)

    # ── أيقونة الإشعارات ──
    def _build_tray(self):
        m = QMenu()
        self.a_on = QAction("مفعّل", m, checkable=True)
        self.a_on.triggered.connect(lambda v: self.set_enabled(v))
        self.a_mute = QAction("كتم الصوت", m, checkable=True)
        self.a_mute.triggered.connect(lambda v: self.set_muted(v))
        self.a_tas = QAction("وضع السبحة (كل نقرة = تسبيحة)", m, checkable=True)
        self.a_tas.triggered.connect(lambda v: self.set_tasbih_mode(v))
        self.a_count = QAction("", m)
        self.a_count.setEnabled(False)
        a_set = QAction("الإعدادات…", m)
        a_set.triggered.connect(self.open_settings)
        a_quit = QAction("إغلاق البرنامج", m)
        a_quit.triggered.connect(self.quit)
        for a in (self.a_on, self.a_mute, self.a_tas, self.a_count, None, a_set, None, a_quit):
            m.addSeparator() if a is None else m.addAction(a)
        self.menu = m
        self.tray.setContextMenu(m)
        self.tray.activated.connect(
            lambda r: self.open_settings() if r == QSystemTrayIcon.DoubleClick else None)
        self.a_on.setChecked(self.cfg["enabled"])
        self.a_mute.setChecked(self.cfg["muted"])
        self.a_tas.setChecked(self.cfg["tasbih_mode"])

    def open_settings(self):
        if self.settings is None:
            self.settings = Settings(self)
        self.settings.show()
        self.settings.raise_()
        self.settings.activateWindow()

    def quit(self):
        self.persist_now()
        self.speaker.stop()
        self.tray.hide()
        QApplication.quit()

    # ── حفظ ──
    def persist(self):
        self.dirty = True
        save_cfg(self.cfg)

    def persist_now(self):
        save_cfg(self.cfg)

    # ── تشغيل/كتم ──
    def set_enabled(self, v):
        self.cfg["enabled"] = bool(v)
        self.a_on.setChecked(bool(v))
        self.persist()
        if self.settings:
            self.settings.sync()

    def set_muted(self, v):
        self.cfg["muted"] = bool(v)
        self.a_mute.setChecked(bool(v))
        if v:
            self.speaker.stop()
        self.persist()
        if self.settings:
            self.settings.sync()

    def set_tasbih_mode(self, v):
        self.cfg["tasbih_mode"] = bool(v)
        self.a_tas.setChecked(bool(v))
        self.persist()
        if self.settings:
            self.settings.sync()

    # ── السبحة ──
    def tasbih_state(self):
        ts = self.cfg["tasbih"]
        if not ts["sets"]:
            ts["sets"].append({"name": "ذكر مخصص", "items": [{"text": "سبحان الله", "target": 33}]})
        ts["active"] = max(0, min(int(ts["active"]), len(ts["sets"]) - 1))
        s = ts["sets"][ts["active"]]
        if s["items"]:
            ts["step"] = max(0, min(int(ts["step"]), len(s["items"]) - 1))
        else:
            ts["step"] = 0
        return ts, s

    def tasbih_tick(self, delta=1):
        ts, s = self.tasbih_state()
        items = s["items"]
        if not items:
            return None
        st = ts["step"]
        it = items[st]
        tgt = max(1, int(it["target"]))
        if delta > 0:
            ts["n"] += 1
            n = ts["n"]
            label = f"{it['text']}  ({n}/{tgt})"
            all_done = False
            if n >= tgt:
                label += " ✓"
                ts["n"] = 0
                ts["step"] = st + 1
                if ts["step"] >= len(items):
                    ts["step"] = 0
                    all_done = True
            return {"text": it["text"], "label": label, "all_done": all_done}
        if ts["n"] > 0:
            ts["n"] -= 1
        elif st > 0:
            ts["step"] = st - 1
            ts["n"] = max(0, int(items[st - 1]["target"]) - 1)
        return {"text": it["text"], "label": it["text"], "all_done": False}

    def tasbih_press(self, popup=True):
        c = self.cfg
        r = self.tasbih_tick(1)
        if not r:
            return
        self.click_n += 1
        if popup:
            self.show_popup(r["label"])
        if c["speak"] and not c["muted"] and self.click_n % max(1, c["speak_every"]) == 0:
            self.speaker.speak(r["text"])
        if r["all_done"]:
            name = self.tasbih_state()[1]["name"]
            self.set_tasbih_mode(False)
            self.tray.showMessage("تقبّل الله منا ومنكم", f"أتممت «{name}»",
                                  QSystemTrayIcon.Information, 8000)
        self.dirty = True
        if self.settings:
            self.settings.tasbih_refresh()

    # ── النقر ──
    def pick_text(self):
        az = [z for z in self.cfg["azkar"] if z.strip()] or ["استغفر الله العظيم"]
        m = self.cfg["mode"]
        if m == "fixed":
            return az[min(self.cfg["fixed_index"], len(az) - 1)]
        if m == "seq":
            i = self.cfg["seq_index"] % len(az)
            self.cfg["seq_index"] = (i + 1) % len(az)
            return az[i]
        pool = [z for z in az if z != self.last_text] or az
        self.last_text = random.choice(pool)
        return self.last_text

    def roll(self):
        c = self.cfg
        today = dt.date.today().isoformat()
        if c["count_date"] != today:
            c["count_date"], c["count_today"] = today, 0
        if c["count_month_key"] != today[:7]:
            c["count_month_key"], c["count_month"] = today[:7], 0

    def count(self):
        self.roll()
        c = self.cfg
        c["count_total"] += 1
        c["count_today"] += 1
        c["count_month"] += 1
        self.dirty = True

    def _dbl_secs(self):
        if IS_WIN:
            try:
                import ctypes
                return max(0.2, min(1.0, ctypes.windll.user32.GetDoubleClickTime() / 1000.0))
            except Exception:
                pass
        return 0.4

    def _is_second_of_double(self, btn):
        """النقرة الثانية في دبل كليك (نفس الزر، خلال زمن الدبل كليك، وفي نفس المكان تقريبًا)."""
        if not self.cfg["merge_double_click"]:
            self._first_click = None
            return False
        now, pos = time.monotonic(), QCursor.pos()
        fc = self._first_click
        if fc and fc[0] == btn and now - fc[1] <= self._dbl_secs() \
                and abs(pos.x() - fc[2].x()) + abs(pos.y() - fc[2].y()) <= 12:
            self._first_click = None
            return True
        self._first_click = (btn, now, pos)
        return False

    def on_click(self, btn):
        c = self.cfg
        if self.picking:
            self.picking = False
            p = QCursor.pos()
            c["place_custom"] = [p.x(), p.y()]
            c["place_mode"], c["place_anchor"] = "fixed", "custom"
            self.persist()
            if self.settings:
                self.settings.sync_place()
                self.settings.show()
                self.settings.raise_()
            self.show_popup(self.pick_text())
            return
        if not c["enabled"]:
            return
        if self.settings and self.settings.isActiveWindow():
            return
        if c["buttons"] == "left" and btn != "left":
            return
        if self._is_second_of_double(btn):
            return
        self.count()
        if c["tasbih_mode"]:
            self.tasbih_press(popup=True)
            return
        text = self.pick_text()
        self.show_popup(text)
        self.click_n += 1
        if c["speak"] and not c["muted"] and self.click_n % max(1, c["speak_every"]) == 0:
            self.speaker.speak(text)

    def begin_pick(self):
        self.picking = True
        if self.settings:
            self.settings.hide()
        self.tray.showMessage("تحديد مكان الذكر", "انقر في المكان الذي تريد ظهور الذكر فيه.",
                              QSystemTrayIcon.Information, 5000)

    def target_rect(self):
        s = self.cfg["place_screen"]
        scr = QApplication.screenAt(QCursor.pos()) if s == "cursor" else None
        if scr is None and s != "cursor":
            try:
                scr = QApplication.screens()[int(s)]
            except Exception:
                scr = None
        return (scr or QApplication.primaryScreen()).availableGeometry()

    def _pdone(self, w):
        if w in self.popups:
            self.popups.remove(w)

    def show_popup(self, text, center=None):
        c = self.cfg
        if c["place_mode"] == "fixed":
            for old in list(self.popups):
                old.finish_now()
            if c["place_anchor"] == "custom":
                x, y = c["place_custom"]
                pw = Popup(text, c, self._pdone, center=QPoint(int(x), int(y)), use_offset=False)
            else:
                pw = Popup(text, c, self._pdone, anchor=ANCHORS.get(c["place_anchor"], ANCHORS["tr"])[1],
                           rect=self.target_rect())
        else:
            if len(self.popups) >= 14:
                return
            pw = Popup(text, c, self._pdone, center=center or QCursor.pos())
        self.popups.append(pw)
        pw.start()

    # ── اختصارات ──
    def restart_hotkeys(self):
        if not pkeyboard:
            return True
        if self.hk:
            try:
                self.hk.stop()
            except Exception:
                pass
            self.hk = None
        try:
            m = {}
            if self.cfg["hotkey"].strip():
                m[self.cfg["hotkey"].strip()] = lambda: self.sig_toggle.emit()
            if self.cfg["mute_hotkey"].strip():
                m[self.cfg["mute_hotkey"].strip()] = lambda: self.sig_mute.emit()
            self.hk = pkeyboard.GlobalHotKeys(m)
            self.hk.daemon = True
            self.hk.start()
            return True
        except Exception:
            self.hk = None
            return False

    # ── العدّاد والأيقونة ──
    def counter_value(self):
        self.roll()
        c = self.cfg
        return {"today": c["count_today"], "month": c["count_month"],
                "total": c["count_total"]}.get(c["tray_counter_mode"], c["count_today"])

    def counts_text(self):
        c = self.cfg
        return f"اليوم: {c['count_today']}    |    الشهر: {c['count_month']}    |    الإجمالي: {c['count_total']}"

    def refresh_visuals(self):
        if not self.dirty:
            return
        self.dirty = False
        c = self.cfg
        n = self.counter_value()
        self.tray.setIcon(make_icon(fmt_n(n) if c["tray_counter"] else None, c["enabled"],
                                    accent=c["ui_accent"], glass=c["glass"]))
        self.a_count.setText("العدّاد — " + self.counts_text().replace("    |    ", "  |  "))
        self.a_on.setChecked(c["enabled"])
        self.a_mute.setChecked(c["muted"])
        self.a_tas.setChecked(c["tasbih_mode"])
        if self.mini.isVisible():
            self.mini.refresh()
        if self.settings and self.settings.isVisible():
            self.settings.sync()

    def apply_mini(self):
        if self.cfg["mini_counter"]:
            self.mini.refresh()
            x, y = self.cfg["mini_pos"]
            scr = QApplication.primaryScreen().availableGeometry()
            if not scr.contains(QPoint(x, y)):
                x, y = 120, 120
            self.mini.move(x, y)
            self.mini.show()
        else:
            self.mini.hide()

    def reset_counter(self, which):
        c = self.cfg
        self.roll()
        if which in ("today", "all"):
            c["count_today"] = 0
        if which in ("month", "all"):
            c["count_month"] = 0
        if which in ("total", "all"):
            c["count_total"] = 0
        self.persist()

    # ── الصلاة ──
    def times_for(self, date):
        c = self.cfg
        raw = prayer_times(date, c["lat"], c["lon"], tz_offset(date, c["tz"]),
                           c["method"], 1 if c["asr"] == "standard" else 2)
        for k, v in raw.items():
            if v:
                raw[k] = v + dt.timedelta(minutes=int(c["adjust"].get(k, 0)))
        return raw

    def next_prayer(self):
        c = self.cfg
        now = now_in_tz(c["tz"])
        for day in (0, 1):
            d = now.date() + dt.timedelta(days=day)
            t = self.times_for(d)
            for k in ("fajr", "dhuhr", "asr", "maghrib", "isha"):
                if t[k] and t[k] > now:
                    return k, t[k], now
        return None

    def refresh_tip(self):
        c = self.cfg
        before = (c["count_today"], c["count_month"])
        self.roll()
        if before != (c["count_today"], c["count_month"]):
            self.dirty = True
        tip = (f"{APP} — {'مفعّل' if c['enabled'] else 'متوقف'}\n"
               f"اليوم: {c['count_today']}  |  الشهر: {c['count_month']}  |  الإجمالي: {c['count_total']}")
        if c["tasbih_mode"]:
            ts, s = self.tasbih_state()
            if s["items"]:
                it = s["items"][ts["step"]]
                tip += f"\nالسبحة: {it['text'][:30]} ({ts['n']}/{it['target']})"
        if c["prayer_enabled"]:
            try:
                nx = self.next_prayer()
                if nx:
                    k, t, now = nx
                    mins = int((t - now).total_seconds() // 60)
                    tip += f"\nالصلاة القادمة: {PRAYER_NAME[k]} ({fmt_time(t)}) بعد {mins // 60}:{mins % 60:02d}"
            except Exception:
                pass
        if tip != self.last_tip:
            self.last_tip = tip
            self.tray.setToolTip(tip)

    def check_prayers(self):
        c = self.cfg
        if not c["prayer_enabled"]:
            return
        try:
            now = now_in_tz(c["tz"])
            t = self.times_for(now.date())
        except Exception:
            return
        today = str(now.date())
        self.fired = {f for f in self.fired if f.startswith(today)}
        for k, _ in PRAYERS:
            tm = t.get(k)
            if not tm or not c["prayers_on"].get(k):
                continue
            key = f"{today}-{k}"
            if tm <= now < tm + dt.timedelta(minutes=3):
                if key + "-n" not in self.fired:
                    self.fired.add(key + "-n")
                    self.notify(k, tm, 0)
            elif c["pre_on"] and k != "sunrise":
                if tm - dt.timedelta(minutes=int(c["pre_minutes"])) <= now < tm \
                        and key + "-p" not in self.fired:
                    self.fired.add(key + "-p")
                    self.notify(k, tm, max(1, round((tm - now).total_seconds() / 60)))

    def notify(self, k, tm, minutes):
        c = self.cfg
        pool = [s for s in (c["text_pre"] if minutes else c["text_now"]) if s.strip()]
        name = PRAYER_NAME[k]
        text = (random.choice(pool) if pool else "حان وقت صلاة {prayer}")
        text = (text.replace("{prayer}", name).replace("{time}", fmt_time(tm))
                .replace("{minutes}", str(minutes)))
        title = f"اقترب موعد صلاة {name}" if minutes else f"حان وقت صلاة {name}"
        if c["prayer_toast"]:
            self.tray.showMessage(title, text, QSystemTrayIcon.Information, 15000)
        mode = c["prayer_sound"]
        if mode == "voice":
            self.speaker.speak(text)
        elif mode == "beep" and IS_WIN:
            import winsound
            winsound.PlaySound("SystemExclamation", winsound.SND_ALIAS | winsound.SND_ASYNC)
        elif mode == "file" and c["sound_file"] and os.path.exists(c["sound_file"]):
            threading.Thread(target=self.speaker.play_file, args=(c["sound_file"],), daemon=True).start()


# ───────────────────────── نافذة الإعدادات ─────────────────────────
class Settings(QWidget):
    def __init__(self, ctl):
        super().__init__()
        self.ctl, self.c = ctl, ctl.cfg
        self._paints = {}
        self.setWindowTitle("ZikrClick — الإعدادات")
        self.setWindowIcon(make_icon(accent=self.c["ui_accent"], glass=self.c["glass"]))
        self.setLayoutDirection(Qt.RightToLeft)
        self.resize(980, 540)
        self.setMinimumSize(760, 420)
        self._bgpix, self._bgkey, self._resizing = None, None, False
        self._bg_timer = QTimer(self)
        self._bg_timer.setSingleShot(True)
        self._bg_timer.timeout.connect(self._bg_dirty)
        root = QVBoxLayout(self)
        root.setContentsMargins(10, 8, 10, 0)
        root.setSpacing(6)

        head = QHBoxLayout()
        self.btn_on = QPushButton()
        self.btn_on.setCheckable(True)
        self.btn_on.setMinimumHeight(34)
        self.btn_on.clicked.connect(lambda v: ctl.set_enabled(v))
        self.lbl_cnt = QLabel()
        self.btn_theme = QPushButton("☀ / 🌙")
        self.btn_theme.setToolTip("تبديل سريع بين الوضع الفاتح والداكن")
        self.btn_theme.clicked.connect(self._quick_theme)
        head.addWidget(self.btn_on, 2)
        head.addWidget(self.lbl_cnt, 3)
        head.addWidget(self.btn_theme, 1)
        root.addLayout(head)

        body = QHBoxLayout()
        self.side = QListWidget()
        self.side.setObjectName("sidebar")
        self.side.setFixedWidth(150)
        self.stack = QStackedWidget()
        for name, fn in (("الأذكار", self._t_azkar), ("العرض والمكان", self._t_look),
                         ("السبحة", self._t_tasbih), ("الصوت", self._t_voice),
                         ("العدّاد", self._t_count), ("الصلاة", self._t_prayer),
                         ("المظهر العام", self._t_theme), ("الخلفية والزجاج", self._t_bg),
                         ("النظام", self._t_sys)):
            it = QListWidgetItem(name)
            it.setSizeHint(QSize(0, 38))
            self.side.addItem(it)
            self.stack.addWidget(self._scroll(fn()))
        self.side.currentRowChanged.connect(self.stack.setCurrentIndex)
        self.side.setCurrentRow(0)
        body.addWidget(self.side)
        body.addWidget(self.stack, 1)
        root.addLayout(body, 1)

        foot = QLabel("هدية مجانية من <b>حمدي وهدان</b> — "
                      "لا تنسوني بدعوة بظهر الغيب بالمغفرة والرحمة")
        foot.setObjectName("foot")
        foot.setAlignment(Qt.AlignCenter)
        foot.setForegroundRole(QPalette.Mid)
        root.addWidget(foot)
        self.sync()
        self.tasbih_refresh()

    # ── الخلفية ──
    _BG_KEYS = ("bg_pattern", "bg_style", "bg_pat_color", "bg_glow_color", "bg_glow_pos", "bg_pat_opacity",
                "bg_glow", "bg_scale", "ui_mode", "ui_accent", "ui_bg", "ui_text")

    def refresh_bg(self):
        self._bg_timer.start(40)

    def _bg_dirty(self):
        self._resizing = False
        self._bgkey = None
        self.update()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._resizing = True
        self._bg_timer.start(160)

    def paintEvent(self, e):
        dpr = self.devicePixelRatioF()
        key = (self.width(), self.height(), dpr) + tuple(str(self.c[k]) for k in self._BG_KEYS)
        if (self._bgkey != key and not self._resizing) or self._bgpix is None:
            self._bgpix = render_pattern(self.width(), self.height(), dpr, self.c)
            self._bgkey = key
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(theme_colors(self.c)["bg"]))
        p.drawPixmap(0, 0, self._bgpix)

    # ── أدوات ──
    def _scroll(self, w):
        s = QScrollArea()
        s.setWidgetResizable(True)
        s.setFrameShape(QFrame.NoFrame)
        s.setWidget(w)
        s.viewport().setAutoFillBackground(False)
        w.setAutoFillBackground(False)
        return s

    def _set(self, k, v):
        self.c[k] = v
        self.ctl.persist()

    def _confirm(self, text):
        return QMessageBox.question(self, "تأكيد", text) == QMessageBox.Yes

    def _chk(self, text, key, after=None):
        b = QCheckBox(text)
        b.setChecked(bool(self.c[key]))

        def f(v):
            self._set(key, v)
            after and after()
        b.toggled.connect(f)
        return b

    def _spin(self, key, lo, hi, suffix="", after=None):
        s = QSpinBox()
        s.setRange(lo, hi)
        s.setSuffix(suffix)
        s.setValue(int(self.c[key]))

        def f(v):
            self._set(key, v)
            after and after()
        s.valueChanged.connect(f)
        return s

    def _cc(self, cb):
        cb.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        cb.setMinimumContentsLength(10)
        return cb

    def _combo(self, items, key, after=None):
        cb = self._cc(QComboBox())
        for label, val in items:
            cb.addItem(label, val)
        cb.setCurrentIndex(max(0, cb.findData(self.c[key])))

        def f(_):
            self._set(key, cb.currentData())
            after and after()
        cb.currentIndexChanged.connect(f)
        return cb

    def _slider(self, key, lo, hi, suffix, after=None):
        box = QWidget()
        h = QHBoxLayout(box)
        h.setContentsMargins(0, 0, 0, 0)
        s = QSlider(Qt.Horizontal)
        s.setRange(lo, hi)
        s.setValue(int(self.c[key]))
        lb = QLabel(f"{self.c[key]}{suffix}")
        lb.setMinimumWidth(48)

        def f(v):
            lb.setText(f"{v}{suffix}")
            self._set(key, v)
            after and after()
        s.valueChanged.connect(f)
        h.addWidget(s)
        h.addWidget(lb)
        return box

    def _color_btn(self, key, after=None):
        b = QPushButton()

        def paint():
            v = self.c[key]
            if v:
                b.setText(v)
                b.setStyleSheet(f"background:{v};color:{'#000' if QColor(v).lightness() > 128 else '#fff'};")
            else:
                b.setText("افتراضي (حسب الوضع)")
                b.setStyleSheet("")

        def pick():
            col = QColorDialog.getColor(QColor(self.c[key] or "#808080"), self, "اختر لونًا")
            if col.isValid():
                self._set(key, col.name())
                paint()
                after and after()
        b.clicked.connect(pick)
        self._paints[key] = paint
        paint()
        return b

    def _reset_color(self, key, after=None):
        b = QPushButton("افتراضي")

        def f():
            self._set(key, "")
            self._paints[key]()
            after and after()
        b.clicked.connect(f)
        return b

    def sync(self):
        c = self.c
        self.btn_on.blockSignals(True)
        self.btn_on.setChecked(c["enabled"])
        self.btn_on.setText("● مفعّل — اضغط للإيقاف" if c["enabled"] else "○ متوقف — اضغط للتشغيل")
        self.btn_on.blockSignals(False)
        txt = self.ctl.counts_text()
        self.lbl_cnt.setText(txt)
        if hasattr(self, "lbl_counts"):
            self.lbl_counts.setText(txt)
        if hasattr(self, "chk_mute"):
            self.chk_mute.blockSignals(True)
            self.chk_mute.setChecked(c["muted"])
            self.chk_mute.blockSignals(False)
        if hasattr(self, "chk_tas"):
            self.chk_tas.blockSignals(True)
            self.chk_tas.setChecked(c["tasbih_mode"])
            self.chk_tas.blockSignals(False)

    # ── الأذكار ──
    def _t_azkar(self):
        w = QWidget()
        h = QHBoxLayout(w)
        left = QVBoxLayout()
        left.addWidget(QLabel("قائمة الأذكار (اضغط مرتين على أي ذكر لتعديله):"))
        self.lst = QListWidget()
        for z in self.c["azkar"]:
            it = QListWidgetItem(z)
            it.setFlags(it.flags() | Qt.ItemIsEditable)
            self.lst.addItem(it)
        self.lst.itemChanged.connect(lambda _: self._azkar_changed())
        left.addWidget(self.lst)
        row = QHBoxLayout()
        for text, fn in (("إضافة", self._add),
                         ("تعديل", lambda: self.lst.currentItem() and self.lst.editItem(self.lst.currentItem())),
                         ("حذف", self._del), ("▲", lambda: self._move(-1)), ("▼", lambda: self._move(1))):
            b = QPushButton(text)
            b.clicked.connect(lambda _, f=fn: f())
            row.addWidget(b)
        left.addLayout(row)
        g = QGroupBox("طريقة العرض والنقر")
        f = QFormLayout(g)
        self.cb_mode = self._combo([("ثابت على ذكر واحد", "fixed"), ("بالترتيب", "seq"),
                                    ("عشوائي", "random")], "mode", self._mode_changed)
        self.cb_fixed = self._cc(QComboBox())
        self.cb_fixed.currentIndexChanged.connect(lambda i: i >= 0 and self._set("fixed_index", i))
        f.addRow("الطريقة:", self.cb_mode)
        f.addRow("الذكر الثابت:", self.cb_fixed)
        f.addRow("يعمل مع:", self._combo([("الزر الأيسر فقط", "left"), ("كل أزرار الماوس", "any")], "buttons"))
        f.addRow("", self._chk("احتساب الدبل كليك كضغطة واحدة", "merge_double_click"))
        h.addLayout(left, 3)
        h.addWidget(g, 2, Qt.AlignTop)
        self._refill_fixed()
        self._mode_changed()
        return w

    def _refill_fixed(self):
        self.cb_fixed.blockSignals(True)
        self.cb_fixed.clear()
        self.cb_fixed.addItems(self.c["azkar"])
        self.cb_fixed.setCurrentIndex(min(self.c["fixed_index"], max(0, len(self.c["azkar"]) - 1)))
        self.cb_fixed.blockSignals(False)

    def _mode_changed(self):
        self.cb_fixed.setEnabled(self.c["mode"] == "fixed")

    def _azkar_changed(self):
        items = [self.lst.item(i).text().strip() for i in range(self.lst.count())]
        self.c["azkar"] = [x for x in items if x] or list(DEFAULTS["azkar"][:1])
        self._refill_fixed()
        self.ctl.persist()
        self.ctl.speaker.warm(self.c["azkar"])

    def _add(self):
        self.lst.blockSignals(True)
        it = QListWidgetItem("ذكر جديد")
        it.setFlags(it.flags() | Qt.ItemIsEditable)
        self.lst.addItem(it)
        self.lst.blockSignals(False)
        self.lst.setCurrentItem(it)
        self._azkar_changed()
        self.lst.editItem(it)

    def _del(self):
        r = self.lst.currentRow()
        if r >= 0 and self.lst.count() > 1:
            self.lst.blockSignals(True)
            self.lst.takeItem(r)
            self.lst.blockSignals(False)
            self._azkar_changed()

    def _move(self, d):
        r = self.lst.currentRow()
        n = r + d
        if r < 0 or not 0 <= n < self.lst.count():
            return
        self.lst.blockSignals(True)
        it = self.lst.takeItem(r)
        self.lst.insertItem(n, it)
        self.lst.setCurrentRow(n)
        self.lst.blockSignals(False)
        self._azkar_changed()

    # ── العرض والمكان ──
    def _t_look(self):
        w = QWidget()
        h = QHBoxLayout(w)
        g1 = QGroupBox("شكل الذكر")
        f = QFormLayout(g1)
        fc = QFontComboBox()
        fc.setCurrentFont(QFont(self.c["font_family"]))
        fc.currentFontChanged.connect(lambda ft: self._set("font_family", ft.family()))
        f.addRow("نوع الخط:", fc)
        f.addRow("حجم الخط:", self._spin("font_size", 10, 150))
        f.addRow("اللون:", self._color_btn("color"))
        f.addRow("", self._chk("خط عريض", "bold"))
        f.addRow("", self._chk("حدّ حول الحروف", "outline"))
        f.addRow("التأثير:", self._combo([("طفو", "float"), ("تكبير مفاجئ", "pop"),
                                          ("ظهور واختفاء", "fade")], "animation"))
        f.addRow("مدة الظهور:", self._spin("duration_ms", 400, 6000, " ms"))
        f.addRow("مسافة الحركة:", self._spin("distance", 0, 400, " px"))

        g2 = QGroupBox("مكان الظهور")
        f2 = QFormLayout(g2)
        self.cb_pmode = self._combo([("ملازم للماوس", "mouse"), ("مكان ثابت على الشاشة", "fixed")],
                                    "place_mode", self._place_update)
        f2.addRow("الوضع:", self.cb_pmode)
        self.sp_ox = self._spin("offset_x", -500, 500, " px")
        self.sp_oy = self._spin("offset_y", -500, 500, " px")
        f2.addRow("إزاحة أفقية عن الماوس:", self.sp_ox)
        f2.addRow("إزاحة رأسية عن الماوس:", self.sp_oy)
        self.cb_anchor = self._combo([(v[0], k) for k, v in ANCHORS.items()] +
                                     [("مكان مخصص (أحدده بالماوس)", "custom")],
                                     "place_anchor", self._place_update)
        f2.addRow("الموضع الثابت:", self.cb_anchor)
        self.btn_pick = QPushButton("حدّد المكان بالنقر على الشاشة")
        self.btn_pick.clicked.connect(self.ctl.begin_pick)
        self.lbl_custom = QLabel()
        f2.addRow("", self.btn_pick)
        f2.addRow("", self.lbl_custom)
        self.sp_margin = self._spin("place_margin", 0, 400, " px")
        f2.addRow("البعد عن الحافة:", self.sp_margin)
        scr = [("الشاشة التي عليها الماوس", "cursor")] + \
              [(f"شاشة {i + 1}", i) for i in range(len(QApplication.screens()))]
        self.cb_screen = self._combo(scr, "place_screen")
        f2.addRow("الشاشة:", self.cb_screen)
        t = QPushButton("تجربة")
        t.clicked.connect(lambda: self.ctl.show_popup(self.ctl.pick_text(), self.geometry().center()))
        f2.addRow("", t)
        h.addWidget(g1, 1, Qt.AlignTop)
        h.addWidget(g2, 1, Qt.AlignTop)
        self._place_update()
        return w

    def _place_update(self):
        c = self.c
        mouse = c["place_mode"] == "mouse"
        custom = c["place_anchor"] == "custom"
        for x in (self.sp_ox, self.sp_oy):
            x.setEnabled(mouse)
        self.cb_anchor.setEnabled(not mouse)
        self.btn_pick.setEnabled(not mouse and custom)
        self.sp_margin.setEnabled(not mouse and not custom)
        self.cb_screen.setEnabled(not mouse and not custom)
        x, y = c["place_custom"]
        self.lbl_custom.setText(f"المكان المخصص: X={x}  Y={y}" if custom else "")

    def sync_place(self):
        for cb, key in ((self.cb_pmode, "place_mode"), (self.cb_anchor, "place_anchor")):
            cb.blockSignals(True)
            cb.setCurrentIndex(max(0, cb.findData(self.c[key])))
            cb.blockSignals(False)
        self._place_update()

    # ── السبحة ──
    def _t_tasbih(self):
        w = QWidget()
        h = QHBoxLayout(w)
        # يسار: الأوراد
        g1 = QGroupBox("الأوراد")
        v = QVBoxLayout(g1)
        row = QHBoxLayout()
        self.cb_set = self._cc(QComboBox())
        self.cb_set.currentIndexChanged.connect(self._ts_set_changed)
        row.addWidget(self.cb_set, 1)
        for text, fn in (("جديد", self._ts_new), ("إعادة تسمية", self._ts_rename), ("حذف", self._ts_del)):
            b = QPushButton(text)
            b.clicked.connect(lambda _, f=fn: f())
            row.addWidget(b)
        v.addLayout(row)
        self.tbl = QTableWidget(0, 2)
        self.tbl.setHorizontalHeaderLabels(["الذكر", "العدد"])
        hd = self.tbl.horizontalHeader()
        hd.setSectionResizeMode(0, QHeaderView.Stretch)
        hd.setSectionResizeMode(1, QHeaderView.Fixed)
        self.tbl.setColumnWidth(1, 70)
        self.tbl.setWordWrap(True)
        self.tbl.itemChanged.connect(lambda _: self._ts_table_changed())
        v.addWidget(self.tbl)
        row2 = QHBoxLayout()
        for text, fn in (("إضافة ذكر", self._ts_add_item), ("حذف المحدد", self._ts_del_item)):
            b = QPushButton(text)
            b.clicked.connect(lambda _, f=fn: f())
            row2.addWidget(b)
        v.addLayout(row2)
        # يمين: السبحة
        g2 = QGroupBox("السبحة")
        r = QVBoxLayout(g2)
        self.chk_tas = QCheckBox("وضع السبحة: كل نقرة ماوس = تسبيحة")
        self.chk_tas.setChecked(self.c["tasbih_mode"])
        self.chk_tas.toggled.connect(lambda v: self.ctl.set_tasbih_mode(v))
        r.addWidget(self.chk_tas)
        self.lbl_cur = QLabel()
        self.lbl_cur.setObjectName("cur")
        self.lbl_cur.setAlignment(Qt.AlignCenter)
        self.lbl_cur.setWordWrap(True)
        self.lbl_prog = QLabel()
        self.lbl_prog.setAlignment(Qt.AlignCenter)
        self.bar = QProgressBar()
        self.bar.setTextVisible(False)
        r.addWidget(self.lbl_cur)
        r.addWidget(self.lbl_prog)
        r.addWidget(self.bar)
        big = QPushButton("سبّح  +1")
        big.setObjectName("big")
        big.clicked.connect(lambda: self.ctl.tasbih_press(popup=False))
        r.addWidget(big)
        row3 = QHBoxLayout()
        for text, fn in (("−1", self._ts_undo), ("الذكر التالي ⏭", self._ts_next), ("إعادة من البداية", self._ts_reset)):
            b = QPushButton(text)
            b.clicked.connect(lambda _, f=fn: f())
            row3.addWidget(b)
        r.addLayout(row3)
        r.addStretch()
        h.addWidget(g1, 3)
        h.addWidget(g2, 2)
        self._ts_fill_sets()
        return w

    def _ts_fill_sets(self):
        ts, _ = self.ctl.tasbih_state()
        self.cb_set.blockSignals(True)
        self.cb_set.clear()
        for s in ts["sets"]:
            self.cb_set.addItem(s["name"])
        self.cb_set.setCurrentIndex(ts["active"])
        self.cb_set.blockSignals(False)
        self._ts_fill_table()

    def _ts_fill_table(self):
        _, s = self.ctl.tasbih_state()
        self.tbl.blockSignals(True)
        self.tbl.setRowCount(len(s["items"]))
        for i, it in enumerate(s["items"]):
            self.tbl.setItem(i, 0, QTableWidgetItem(it["text"]))
            self.tbl.setItem(i, 1, QTableWidgetItem(str(it["target"])))
        self.tbl.resizeRowsToContents()
        self.tbl.blockSignals(False)
        self.tasbih_refresh()

    def _ts_set_changed(self, i):
        if i < 0:
            return
        ts = self.c["tasbih"]
        ts["active"], ts["step"], ts["n"] = i, 0, 0
        self.ctl.persist()
        self._ts_fill_table()

    def _ts_new(self):
        name, ok = QInputDialog.getText(self, "ورد جديد", "اسم الورد:")
        if ok and name.strip():
            ts = self.c["tasbih"]
            ts["sets"].append({"name": name.strip(), "items": [{"text": "سبحان الله", "target": 33}]})
            ts["active"], ts["step"], ts["n"] = len(ts["sets"]) - 1, 0, 0
            self.ctl.persist()
            self._ts_fill_sets()

    def _ts_rename(self):
        ts, s = self.ctl.tasbih_state()
        name, ok = QInputDialog.getText(self, "إعادة تسمية", "الاسم الجديد:", text=s["name"])
        if ok and name.strip():
            s["name"] = name.strip()
            self.ctl.persist()
            self._ts_fill_sets()

    def _ts_del(self):
        ts, s = self.ctl.tasbih_state()
        if len(ts["sets"]) > 1 and self._confirm(f"حذف «{s['name']}»؟"):
            ts["sets"].pop(ts["active"])
            ts["active"], ts["step"], ts["n"] = 0, 0, 0
            self.ctl.persist()
            self._ts_fill_sets()

    def _ts_table_changed(self):
        _, s = self.ctl.tasbih_state()
        items = []
        for i in range(self.tbl.rowCount()):
            t = self.tbl.item(i, 0)
            n = self.tbl.item(i, 1)
            text = t.text().strip() if t else ""
            try:
                tgt = max(1, int(n.text())) if n else 1
            except ValueError:
                tgt = 1
            if text:
                items.append({"text": text, "target": tgt})
        s["items"] = items or [{"text": "سبحان الله", "target": 33}]
        self.c["tasbih"]["step"] = min(self.c["tasbih"]["step"], len(s["items"]) - 1)
        self.ctl.persist()
        self.tasbih_refresh()

    def _ts_add_item(self):
        _, s = self.ctl.tasbih_state()
        s["items"].append({"text": "ذكر جديد", "target": 33})
        self.ctl.persist()
        self._ts_fill_table()
        self.tbl.editItem(self.tbl.item(len(s["items"]) - 1, 0))

    def _ts_del_item(self):
        _, s = self.ctl.tasbih_state()
        r = self.tbl.currentRow()
        if r >= 0 and len(s["items"]) > 1:
            s["items"].pop(r)
            self.c["tasbih"]["step"], self.c["tasbih"]["n"] = 0, 0
            self.ctl.persist()
            self._ts_fill_table()

    def _ts_undo(self):
        self.ctl.tasbih_tick(-1)
        self.ctl.persist()
        self.tasbih_refresh()

    def _ts_next(self):
        ts, s = self.ctl.tasbih_state()
        ts["step"] = (ts["step"] + 1) % max(1, len(s["items"]))
        ts["n"] = 0
        self.ctl.persist()
        self.tasbih_refresh()

    def _ts_reset(self):
        ts = self.c["tasbih"]
        ts["step"], ts["n"] = 0, 0
        self.ctl.persist()
        self.tasbih_refresh()

    def tasbih_refresh(self):
        if not hasattr(self, "lbl_cur"):
            return
        ts, s = self.ctl.tasbih_state()
        if not s["items"]:
            return
        it = s["items"][ts["step"]]
        tgt = max(1, int(it["target"]))
        self.lbl_cur.setText(it["text"])
        self.lbl_prog.setText(f"{ts['n']} / {tgt}   —   الذكر {ts['step'] + 1} من {len(s['items'])}")
        self.bar.setMaximum(tgt)
        self.bar.setValue(min(ts["n"], tgt))

    # ── الصوت ──
    def _t_voice(self):
        w = QWidget()
        h = QHBoxLayout(w)
        g1 = QGroupBox("النطق")
        f = QFormLayout(g1)
        f.addRow("", self._chk("انطق الذكر عند كل نقرة", "speak"))
        self.chk_mute = QCheckBox("كتم الصوت")
        self.chk_mute.setChecked(self.c["muted"])
        self.chk_mute.toggled.connect(lambda v: self.ctl.set_muted(v))
        f.addRow("", self.chk_mute)
        f.addRow("الطريقة:", self._combo(
            [("تلقائي (أونلاين لو في نت وإلا ويندوز)", "auto"), ("أونلاين فقط", "online"),
             ("صوت ويندوز فقط", "offline")], "voice_mode"))
        f.addRow("الصوت:", self._combo([(a, b) for a, b in VOICES], "voice"))
        f.addRow("انطق كل:", self._spin("speak_every", 1, 50, " نقرة"))
        g2 = QGroupBox("الجودة")
        f2 = QFormLayout(g2)
        f2.addRow("السرعة:", self._slider("voice_rate", -50, 50, "%"))
        f2.addRow("مستوى الصوت:", self._slider("voice_volume", 0, 100, "%"))
        t = QPushButton("تجربة الصوت")
        t.clicked.connect(lambda: self.ctl.speaker.speak(self.ctl.pick_text()))
        f2.addRow("", t)
        n = QLabel("الأصوات الأونلاين تُخزَّن على جهازك بعد أول مرة، فتشتغل بعدها بدون نت.")
        n.setWordWrap(True)
        f2.addRow("", n)
        h.addWidget(g1, 1, Qt.AlignTop)
        h.addWidget(g2, 1, Qt.AlignTop)
        return w

    # ── العدّاد ──
    def _t_count(self):
        w = QWidget()
        h = QHBoxLayout(w)
        g1 = QGroupBox("العرض")
        f = QFormLayout(g1)
        f.addRow("", self._chk("العدّاد على أيقونة الإشعارات (بجانب الساعة)", "tray_counter"))
        f.addRow("يعرض:", self._combo([("نقرات اليوم", "today"), ("نقرات الشهر", "month"),
                                       ("الإجمالي", "total")], "tray_counter_mode", self.ctl.apply_mini))
        f.addRow("", self._chk("عدّاد صغير عائم على الشاشة (قابل للسحب)", "mini_counter", self.ctl.apply_mini))
        f.addRow("حجم العدّاد العائم:", self._spin("mini_size", 8, 80, " pt", self.ctl.apply_mini))
        g2 = QGroupBox("الأرقام والتصفير")
        v = QVBoxLayout(g2)
        self.lbl_counts = QLabel(self.ctl.counts_text())
        v.addWidget(self.lbl_counts)
        for text, which, msg in (("تصفير اليوم", "today", "تصفير عدّاد اليوم؟"),
                                 ("تصفير الشهر", "month", "تصفير عدّاد الشهر؟"),
                                 ("تصفير الإجمالي", "total", "تصفير الإجمالي؟")):
            b = QPushButton(text)
            b.clicked.connect(lambda _, wh=which, m=msg: self._confirm(m) and self.ctl.reset_counter(wh))
            v.addWidget(b)
        v.addStretch()
        h.addWidget(g1, 1, Qt.AlignTop)
        h.addWidget(g2, 1, Qt.AlignTop)
        return w

    # ── الصلاة ──
    def _t_prayer(self):
        c = self.c
        w = QWidget()
        h = QHBoxLayout(w)
        g1 = QGroupBox("الموقع والأوقات")
        v = QVBoxLayout(g1)
        v.addWidget(self._chk("تفعيل تنبيهات الصلاة", "prayer_enabled"))
        f = QFormLayout()
        self.cb_city = self._cc(QComboBox())
        self.cb_city.addItems([x[0] for x in CITIES] + [CUSTOM_CITY])
        i = self.cb_city.findText(c["city"])
        self.cb_city.setCurrentIndex(i if i >= 0 else self.cb_city.count() - 1)
        self.cb_city.currentIndexChanged.connect(self._city_changed)
        self.sp_lat = QDoubleSpinBox()
        self.sp_lat.setRange(-90, 90)
        self.sp_lat.setDecimals(4)
        self.sp_lat.setValue(c["lat"])
        self.sp_lon = QDoubleSpinBox()
        self.sp_lon.setRange(-180, 180)
        self.sp_lon.setDecimals(4)
        self.sp_lon.setValue(c["lon"])
        self.sp_lat.valueChanged.connect(lambda x: (self._set("lat", x), self.refresh_times()))
        self.sp_lon.valueChanged.connect(lambda x: (self._set("lon", x), self.refresh_times()))
        self.ed_tz = QLineEdit(c["tz"])
        self.ed_tz.setPlaceholderText("مثال: Africa/Cairo (فارغ = توقيت الجهاز)")
        self.ed_tz.editingFinished.connect(self._tz_changed)
        self.cb_method = self._cc(QComboBox())
        for k, m in METHODS.items():
            self.cb_method.addItem(m[0], k)
        self.cb_method.setCurrentIndex(max(0, self.cb_method.findData(c["method"])))
        self.cb_method.currentIndexChanged.connect(
            lambda _: (self._set("method", self.cb_method.currentData()), self.refresh_times()))
        f.addRow("المدينة:", self.cb_city)
        f.addRow("خط العرض:", self.sp_lat)
        f.addRow("خط الطول:", self.sp_lon)
        f.addRow("المنطقة الزمنية:", self.ed_tz)
        f.addRow("طريقة الحساب:", self.cb_method)
        f.addRow("العصر:", self._combo([("الجمهور", "standard"), ("الحنفي", "hanafi")], "asr", self.refresh_times))
        v.addLayout(f)
        self._lock_custom()
        g = QGridLayout()
        for j, t in enumerate(("الصلاة", "الوقت", "تعديل (د)", "تنبيه")):
            g.addWidget(QLabel(f"<b>{t}</b>"), 0, j)
        self.time_lbls = {}
        for r, (k, name) in enumerate(PRAYERS, start=1):
            g.addWidget(QLabel(name), r, 0)
            tl = QLabel("--")
            self.time_lbls[k] = tl
            g.addWidget(tl, r, 1)
            sp = QSpinBox()
            sp.setRange(-60, 60)
            sp.setValue(int(c["adjust"].get(k, 0)))
            sp.valueChanged.connect(lambda val, kk=k: (c["adjust"].__setitem__(kk, val),
                                                       self.ctl.persist(), self.refresh_times()))
            g.addWidget(sp, r, 2)
            cb = QCheckBox()
            cb.setChecked(bool(c["prayers_on"].get(k)))
            cb.toggled.connect(lambda val, kk=k: (c["prayers_on"].__setitem__(kk, val), self.ctl.persist()))
            g.addWidget(cb, r, 3)
        v.addLayout(g)
        self.lbl_next = QLabel()
        v.addWidget(self.lbl_next)
        v.addStretch()

        g2 = QGroupBox("التنبيهات")
        v2 = QVBoxLayout(g2)
        pre = QHBoxLayout()
        pre.addWidget(self._chk("تنبيه قبل الصلاة بـ", "pre_on"))
        pre.addWidget(self._spin("pre_minutes", 1, 60, " دقيقة"))
        pre.addStretch()
        v2.addLayout(pre)
        v2.addWidget(self._chk("إشعار ويندوز (اللوحة الجانبية)", "prayer_toast"))
        f2 = QFormLayout()
        self.cb_psound = self._combo([("بدون صوت", "none"), ("نطق نص التنبيه", "voice"),
                                      ("نغمة ويندوز", "beep"), ("ملف صوتي من عندي", "file")], "prayer_sound")
        f2.addRow("الصوت:", self.cb_psound)
        pick = QPushButton("اختيار ملف صوتي…")
        pick.clicked.connect(self._pick_sound)
        f2.addRow("", pick)
        v2.addLayout(f2)
        v2.addWidget(QLabel("نص التنبيه عند دخول الوقت (سطر لكل جملة، تُختار عشوائيًا)\nالمتغيرات: {prayer} {time} {minutes}"))
        self.ed_now = QPlainTextEdit("\n".join(c["text_now"]))
        self.ed_now.setMaximumHeight(70)
        self.ed_now.textChanged.connect(lambda: self._set("text_now", self.ed_now.toPlainText().split("\n")))
        v2.addWidget(self.ed_now)
        v2.addWidget(QLabel("نص التنبيه قبل الصلاة:"))
        self.ed_pre = QPlainTextEdit("\n".join(c["text_pre"]))
        self.ed_pre.setMaximumHeight(60)
        self.ed_pre.textChanged.connect(lambda: self._set("text_pre", self.ed_pre.toPlainText().split("\n")))
        v2.addWidget(self.ed_pre)
        row = QHBoxLayout()
        for text, mins in (("تجربة وقت الصلاة", 0), ("تجربة ما قبل الصلاة", 10)):
            b = QPushButton(text)
            b.clicked.connect(lambda _, m=mins: self.ctl.notify("asr", now_in_tz(self.c["tz"]), m))
            row.addWidget(b)
        v2.addLayout(row)
        v2.addStretch()
        h.addWidget(g1, 1)
        h.addWidget(g2, 1)
        self.refresh_times()
        return w

    def _lock_custom(self):
        custom = self.cb_city.currentText() == CUSTOM_CITY
        self.sp_lat.setEnabled(custom)
        self.sp_lon.setEnabled(custom)

    def _city_changed(self, _):
        name = self.cb_city.currentText()
        self._set("city", name)
        for n, lat, lon, tz, m in CITIES:
            if n == name:
                for sp, val in ((self.sp_lat, lat), (self.sp_lon, lon)):
                    sp.blockSignals(True)
                    sp.setValue(val)
                    sp.blockSignals(False)
                self.c.update(lat=lat, lon=lon, tz=tz, method=m)
                self.ed_tz.setText(tz)
                self.cb_method.setCurrentIndex(self.cb_method.findData(m))
                self.ctl.persist()
        self._lock_custom()
        self.refresh_times()

    def _tz_changed(self):
        t = self.ed_tz.text().strip()
        if t and _zone(t) is None:
            QMessageBox.warning(self, "منطقة زمنية غير صحيحة",
                                "اكتبها بصيغة مثل Africa/Cairo أو Asia/Riyadh أو Asia/Dubai.")
            self.ed_tz.setText(self.c["tz"])
            return
        self._set("tz", t)
        self.refresh_times()

    def _pick_sound(self):
        p, _ = QFileDialog.getOpenFileName(self, "اختر ملف صوتي", "", "Audio (*.mp3 *.wav *.wma *.m4a)")
        if p:
            self._set("sound_file", p)
            self.cb_psound.setCurrentIndex(self.cb_psound.findData("file"))

    def refresh_times(self):
        try:
            now = now_in_tz(self.c["tz"])
            t = self.ctl.times_for(now.date())
            for k, _ in PRAYERS:
                self.time_lbls[k].setText(fmt_time(t[k]) if t[k] else "--")
            nx = self.ctl.next_prayer()
            if nx:
                k, tm, n = nx
                m = int((tm - n).total_seconds() // 60)
                self.lbl_next.setText(f"القادمة: {PRAYER_NAME[k]} {fmt_time(tm)} (بعد {m // 60} س و{m % 60} د)")
        except Exception:
            pass

    # ── المظهر العام ──
    def _t_theme(self):
        w = QWidget()
        h = QHBoxLayout(w)
        g1 = QGroupBox("الوضع والخط")
        f = QFormLayout(g1)
        self.cb_uimode = self._combo([("تلقائي (حسب ويندوز)", "auto"), ("فاتح", "light"), ("داكن", "dark")],
                                     "ui_mode", self.ctl.apply_theme)
        f.addRow("وضع البرنامج:", self.cb_uimode)
        fc = QFontComboBox()
        fc.setCurrentFont(QFont(self.c["ui_font"]))
        fc.currentFontChanged.connect(lambda ft: (self._set("ui_font", ft.family()), self.ctl.apply_theme()))
        f.addRow("خط البرنامج:", fc)
        f.addRow("حجم الخط:", self._spin("ui_font_size", 8, 20, " pt", self.ctl.apply_theme))
        g2 = QGroupBox("الألوان")
        f2 = QFormLayout(g2)
        f2.addRow("لون التمييز:", self._color_btn("ui_accent", self.ctl.apply_theme))
        r1 = QHBoxLayout()
        r1.addWidget(self._color_btn("ui_bg", self.ctl.apply_theme), 1)
        r1.addWidget(self._reset_color("ui_bg", self.ctl.apply_theme))
        f2.addRow("الخلفية:", r1)
        r2 = QHBoxLayout()
        r2.addWidget(self._color_btn("ui_text", self.ctl.apply_theme), 1)
        r2.addWidget(self._reset_color("ui_text", self.ctl.apply_theme))
        f2.addRow("لون النص:", r2)
        rb = QPushButton("استعادة الألوان الافتراضية")
        rb.clicked.connect(self._reset_theme)
        f2.addRow("", rb)
        h.addWidget(g1, 1, Qt.AlignTop)
        h.addWidget(g2, 1, Qt.AlignTop)
        return w

    def _reset_theme(self):
        self.c.update(ui_accent="#1B7F5C", ui_bg="", ui_text="")
        for k in ("ui_accent", "ui_bg", "ui_text"):
            self._paints[k]()
        self.ctl.persist()
        self.ctl.apply_theme()

    def _quick_theme(self):
        new = "light" if resolve_mode(self.c) == "dark" else "dark"
        self._set("ui_mode", new)
        self.cb_uimode.blockSignals(True)
        self.cb_uimode.setCurrentIndex(self.cb_uimode.findData(new))
        self.cb_uimode.blockSignals(False)
        self.ctl.apply_theme()

    # ── الخلفية والزجاج ──
    PRESETS = [("أزرق ملكي", dict(ui_mode="dark", ui_accent="#1E90FF")),
               ("أخضر زمردي", dict(ui_mode="dark", ui_accent="#1B9A6C")),
               ("ذهبي", dict(ui_mode="dark", ui_accent="#D4AF37")),
               ("بنفسجي", dict(ui_mode="dark", ui_accent="#8E5CF7")),
               ("عاجي فاتح", dict(ui_mode="light", ui_accent="#1B7F5C"))]

    def _t_bg(self):
        w = QWidget()
        h = QHBoxLayout(w)
        soon = self.ctl.apply_theme_soon
        g1 = QGroupBox("الزخارف والنقوش")
        f = QFormLayout(g1)
        f.addRow("", self._chk("تفعيل الزخارف الإسلامية في الخلفية", "bg_pattern", soon))
        f.addRow("النقش:", self._combo([("وردة سداسية", "rosette"), ("نجمة ثمانية", "star"),
                                        ("دوائر متداخلة", "circles")], "bg_style", soon))
        r1 = QHBoxLayout()
        r1.addWidget(self._color_btn("bg_pat_color", soon), 1)
        r1.addWidget(self._reset_color("bg_pat_color", soon))
        f.addRow("لون النقش:", r1)
        r2 = QHBoxLayout()
        r2.addWidget(self._color_btn("bg_glow_color", soon), 1)
        r2.addWidget(self._reset_color("bg_glow_color", soon))
        f.addRow("لون التوهج:", r2)
        f.addRow("مكان التوهج:", self._combo([("أعلى اليسار", "left"), ("أعلى اليمين", "right"),
                                              ("المنتصف", "center")], "bg_glow_pos", soon))
        f.addRow("وضوح النقش:", self._slider("bg_pat_opacity", 0, 100, "%", soon))
        f.addRow("شدة التوهج:", self._slider("bg_glow", 0, 100, "%", soon))
        f.addRow("حجم النقش:", self._slider("bg_scale", 50, 200, "%", soon))
        right = QVBoxLayout()
        g2 = QGroupBox("الزجاج (الأزرار والأيقونات)")
        f2 = QFormLayout(g2)
        f2.addRow("", self._chk("تفعيل الشكل الزجاجي", "glass", soon))
        f2.addRow("شدة الزجاج:", self._slider("glass_level", 0, 100, "%", soon))
        g3 = QGroupBox("ثيمات جاهزة (لون + نقش + توهج)")
        gl = QGridLayout(g3)
        for i, (name, vals) in enumerate(self.PRESETS):
            b = QPushButton(name)
            b.clicked.connect(lambda _, v=vals: self._preset(v))
            gl.addWidget(b, i // 2, i % 2)
        right.addWidget(g2)
        right.addWidget(g3)
        right.addStretch()
        h.addWidget(g1, 1, Qt.AlignTop)
        h.addLayout(right, 1)
        return w

    def _preset(self, vals):
        self.c.update(vals)
        self.c.update(ui_bg="", ui_text="", bg_pat_color="", bg_glow_color="", bg_pattern=True)
        for k in ("ui_accent", "ui_bg", "ui_text", "bg_pat_color", "bg_glow_color"):
            if k in self._paints:
                self._paints[k]()
        self.cb_uimode.blockSignals(True)
        self.cb_uimode.setCurrentIndex(self.cb_uimode.findData(self.c["ui_mode"]))
        self.cb_uimode.blockSignals(False)
        self.ctl.persist()
        self.ctl.apply_theme()

    # ── النظام ──
    def _t_sys(self):
        w = QWidget()
        h = QHBoxLayout(w)
        g = QGroupBox("الاختصارات والنظام")
        f = QFormLayout(g)
        self.ed_hk = QLineEdit(self.c["hotkey"])
        self.ed_mhk = QLineEdit(self.c["mute_hotkey"])
        f.addRow("اختصار تشغيل/إيقاف:", self.ed_hk)
        f.addRow("اختصار كتم الصوت:", self.ed_mhk)
        b = QPushButton("تطبيق الاختصارات")
        b.clicked.connect(self._apply_hk)
        f.addRow("", b)
        f.addRow("", QLabel("الصيغة: <ctrl>+<alt>+z   أو   <ctrl>+<shift>+<f9>"))
        self.chk_auto = self._chk("تشغيل البرنامج مع بداية ويندوز", "autostart", self._autostart)
        f.addRow("", self.chk_auto)
        o = QPushButton("فتح مجلد الإعدادات")
        o.clicked.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(DATA))))
        f.addRow("", o)
        g2 = QGroupBox("التحديثات")
        f2 = QFormLayout(g2)
        f2.addRow("الإصدار الحالي:", QLabel(APP_VERSION))
        f2.addRow("", self._chk("تحديث البرنامج تلقائيًا", "auto_update"))
        f2.addRow("", self._chk("إعادة التشغيل تلقائيًا بعد التحديث", "auto_restart"))
        ed = QLineEdit(self.c["update_repo"])
        ed.setPlaceholderText("اسم_المستخدم/اسم_المستودع")
        ed.editingFinished.connect(lambda: self._set("update_repo", ed.text().strip()))
        f2.addRow("مستودع GitHub:", ed)
        self.lbl_upd = QLabel(self.ctl.updater.last_status)
        self.lbl_upd.setWordWrap(True)
        self.ctl.updater.sig_status.connect(self.lbl_upd.setText)
        bc = QPushButton("فحص التحديثات الآن")
        bc.clicked.connect(lambda: (self._set("update_repo", ed.text().strip()),
                                    self.ctl.updater.check(manual=True)))
        f2.addRow("", bc)
        f2.addRow("", self.lbl_upd)
        h.addWidget(g, 1, Qt.AlignTop)
        h.addWidget(g2, 1, Qt.AlignTop)
        return w

    def _apply_hk(self):
        self._set("hotkey", self.ed_hk.text().strip())
        self._set("mute_hotkey", self.ed_mhk.text().strip())
        if not self.ctl.restart_hotkeys():
            QMessageBox.warning(self, "اختصار غير صحيح", "راجع صيغة الاختصار، مثال: <ctrl>+<alt>+z")

    def _autostart(self):
        if not IS_WIN:
            return
        if "windowsapps" in str(sys.executable).lower():
            # نسخة Microsoft Store: التشغيل مع ويندوز يُدار من إعدادات ويندوز (StartupTask)
            self.chk_auto.blockSignals(True)
            self.chk_auto.setChecked(False)
            self.chk_auto.blockSignals(False)
            self.c["autostart"] = False
            self.ctl.persist()
            QDesktopServices.openUrl(QUrl("ms-settings:startupapps"))
            QMessageBox.information(self, "التشغيل مع ويندوز",
                                    "في نسخة Microsoft Store يتم التحكم من إعدادات ويندوز:\n"
                                    "التطبيقات ← بدء التشغيل ← فعّل ZikrClick.")
            return
        try:
            import winreg
            k = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                               r"Software\Microsoft\Windows\CurrentVersion\Run", 0, winreg.KEY_SET_VALUE)
            if self.c["autostart"]:
                if getattr(sys, "frozen", False):
                    cmd = f'"{sys.executable}"'
                else:
                    cmd = f'"{sys.executable.replace("python.exe", "pythonw.exe")}" "{os.path.abspath(__file__)}"'
                winreg.SetValueEx(k, APP, 0, winreg.REG_SZ, cmd)
            else:
                try:
                    winreg.DeleteValue(k, APP)
                except FileNotFoundError:
                    pass
            winreg.CloseKey(k)
        except Exception as e:
            QMessageBox.warning(self, "تعذّر الضبط", str(e))

    def closeEvent(self, e):
        e.ignore()
        self.hide()


# ───────────────────────── التشغيل ─────────────────────────
def main():
    def hook(t, v, tb):
        try:
            DATA.mkdir(parents=True, exist_ok=True)
            (DATA / "error.log").open("a", encoding="utf-8").write(
                "".join(traceback.format_exception(t, v, tb)) + "\n")
        except Exception:
            pass
    sys.excepthook = hook
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setQuitOnLastWindowClosed(False)
    app.setLayoutDirection(Qt.RightToLeft)
    lock = QLockFile(os.path.join(tempfile.gettempdir(), "ZikrClick.lock"))
    after = "--after-update" in sys.argv
    if not lock.tryLock(20000 if after else 200):
        QMessageBox.information(None, APP, "البرنامج يعمل بالفعل — ابحث عن أيقونته بجانب الساعة.")
        return 0
    ctl = Controller()
    if ctl.cfg["first_run"]:
        ctl.cfg["first_run"] = False
        ctl.persist()
        ctl.open_settings()
    return app.exec_()


if __name__ == "__main__":
    sys.exit(main())
