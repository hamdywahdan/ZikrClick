# -*- coding: utf-8 -*-
"""
ZikrClick - يظهر ذكرًا عند كل نقرة ماوس + عدّاد + نطق + تنبيهات أوقات الصلاة
Windows 10/11  |  Python 3.10+  |  PyQt5 + pynput (+ edge-tts للنطق الأونلاين)
"""
import sys, os, json, math, random, time, hashlib, threading, subprocess, socket
import asyncio, tempfile, traceback, datetime as dt
from pathlib import Path

try:
    from zoneinfo import ZoneInfo
except Exception:
    ZoneInfo = None
try:
    from pynput import mouse as pmouse, keyboard as pkeyboard
except Exception:
    pmouse = pkeyboard = None

from PyQt5.QtCore import (Qt, QObject, pyqtSignal, QTimer, QPoint, QPointF,
                          QVariantAnimation, QLockFile, QUrl)
from PyQt5.QtGui import (QPainter, QPainterPath, QColor, QFont, QPen, QIcon,
                         QPixmap, QCursor, QFontMetrics, QDesktopServices)
from PyQt5.QtWidgets import (QApplication, QWidget, QSystemTrayIcon, QMenu, QAction,
                             QTabWidget, QVBoxLayout, QHBoxLayout, QFormLayout, QGridLayout,
                             QLabel, QPushButton, QCheckBox, QComboBox, QSpinBox,
                             QDoubleSpinBox, QSlider, QListWidget, QListWidgetItem,
                             QFontComboBox, QColorDialog, QPlainTextEdit, QLineEdit,
                             QFileDialog, QMessageBox)

APP = "ZikrClick"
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
    "enabled": True,
    "azkar": ["استغفر الله العظيم", "سبحان الله", "الحمد لله", "الله أكبر",
              "لا إله إلا الله", "سبحان الله وبحمده", "اللهم صلِّ على محمد",
              "لا حول ولا قوة إلا بالله"],
    "mode": "fixed", "fixed_index": 0, "seq_index": 0, "buttons": "left",
    "font_family": "Segoe UI", "font_size": 28, "color": "#FFD54F",
    "bold": True, "outline": True, "animation": "float",
    "duration_ms": 1300, "distance": 60,
    "speak": True, "muted": False, "voice_mode": "auto",
    "voice": "ar-SA-HamedNeural", "voice_rate": 0, "voice_volume": 80, "speak_every": 1,
    "hotkey": "<ctrl>+<alt>+z", "mute_hotkey": "<ctrl>+<alt>+m", "autostart": False,
    "count_total": 0, "count_today": 0, "count_date": "",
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


# ───────────────────────── العناصر المرئية ─────────────────────────
def make_icon(text=None, enabled=True, size=64):
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#1B7F5C") if enabled else QColor("#7A7A7A"))
    p.drawEllipse(2, 2, size - 4, size - 4)
    p.setBrush(QColor("white"))
    if text:
        f = QFont("Segoe UI")
        f.setBold(True)
        f.setPixelSize(40 if len(text) <= 2 else 32 if len(text) == 3 else 25)
        p.setFont(f)
        p.setPen(QColor("white"))
        p.drawText(pm.rect(), Qt.AlignCenter, text)
    else:
        outer = QPainterPath()
        outer.addEllipse(size * 0.22, size * 0.2, size * 0.56, size * 0.6)
        inner = QPainterPath()
        inner.addEllipse(size * 0.36, size * 0.14, size * 0.5, size * 0.56)
        p.drawPath(outer.subtracted(inner))
    p.end()
    return QIcon(pm)


def fmt_n(n):
    if n < 1000:
        return str(n)
    if n < 10000:
        return f"{n / 1000:.1f}k".replace(".0k", "k")
    return f"{n // 1000}k"


class Popup(QWidget):
    def __init__(self, text, pos, c, done):
        super().__init__(None, Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool |
                         Qt.WindowTransparentForInput | Qt.WindowDoesNotAcceptFocus |
                         Qt.NoDropShadowWindowHint)
        for a in (Qt.WA_TranslucentBackground, Qt.WA_ShowWithoutActivating,
                  Qt.WA_TransparentForMouseEvents):
            self.setAttribute(a)
        self.done = done
        self.kind = c["animation"]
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
        self.base = QPoint(pos.x() - w // 2, pos.y() - h // 2 - 28)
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

    def _tick(self, v):
        self.t = float(v)
        dy = -self.dist * (1 - (1 - self.t) ** 2)
        self.move(self.base.x(), self.base.y() + int(dy))
        self.update()

    def _end(self):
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
        n = c["count_today"] if c["tray_counter_mode"] == "today" else c["count_total"]
        self.txt = str(n)
        fm = QFontMetrics(self.f)
        pad = int(c["mini_size"] * 0.7)
        self.resize(fm.horizontalAdvance(self.txt) + 2 * pad, fm.height() + pad)
        self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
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

        self.tray = QSystemTrayIcon(make_icon(), self)
        self.mini = MiniCounter(self)
        self.settings = None
        self._build_tray()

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

    # ── أيقونة الإشعارات ──
    def _build_tray(self):
        m = QMenu()
        self.a_on = QAction("مفعّل", m, checkable=True)
        self.a_on.triggered.connect(lambda v: self.set_enabled(v))
        self.a_mute = QAction("كتم الصوت", m, checkable=True)
        self.a_mute.triggered.connect(lambda v: self.set_muted(v))
        self.a_count = QAction("", m)
        self.a_count.setEnabled(False)
        a_set = QAction("الإعدادات…", m)
        a_set.triggered.connect(self.open_settings)
        a_quit = QAction("إغلاق البرنامج", m)
        a_quit.triggered.connect(self.quit)
        for a in (self.a_on, self.a_mute, self.a_count, None, a_set, None, a_quit):
            m.addSeparator() if a is None else m.addAction(a)
        self.menu = m
        self.tray.setContextMenu(m)
        self.tray.activated.connect(
            lambda r: self.open_settings() if r == QSystemTrayIcon.DoubleClick else None)
        self.a_on.setChecked(self.cfg["enabled"])
        self.a_mute.setChecked(self.cfg["muted"])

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

    def count(self):
        c = self.cfg
        today = dt.date.today().isoformat()
        if c["count_date"] != today:
            c["count_date"], c["count_today"] = today, 0
        c["count_total"] += 1
        c["count_today"] += 1
        self.dirty = True

    def on_click(self, btn):
        c = self.cfg
        if not c["enabled"]:
            return
        if c["buttons"] == "left" and btn != "left":
            return
        self.count()
        text = self.pick_text()
        self.show_popup(text, QCursor.pos())
        self.click_n += 1
        if c["speak"] and not c["muted"] and self.click_n % max(1, c["speak_every"]) == 0:
            self.speaker.speak(text)

    def show_popup(self, text, pos):
        if len(self.popups) >= 14:
            return
        pw = Popup(text, pos, self.cfg, lambda w: self.popups.remove(w) if w in self.popups else None)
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
        c = self.cfg
        today = dt.date.today().isoformat()
        if c["count_date"] != today:
            c["count_date"], c["count_today"] = today, 0
        return c["count_today"] if c["tray_counter_mode"] == "today" else c["count_total"]

    def refresh_visuals(self):
        if not self.dirty:
            return
        self.dirty = False
        c = self.cfg
        n = self.counter_value()
        self.tray.setIcon(make_icon(fmt_n(n) if c["tray_counter"] else None, c["enabled"]))
        self.a_count.setText(f"العدّاد — اليوم: {c['count_today']}   الإجمالي: {c['count_total']}")
        self.a_on.setChecked(c["enabled"])
        self.a_mute.setChecked(c["muted"])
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

    def reset_counter(self):
        self.cfg["count_total"] = self.cfg["count_today"] = 0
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
        tip = f"{APP} — {'مفعّل' if c['enabled'] else 'متوقف'}\nاليوم: {c['count_today']}  |  الإجمالي: {c['count_total']}"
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
        self.setWindowTitle("ZikrClick — الإعدادات")
        self.setWindowIcon(make_icon())
        self.setLayoutDirection(Qt.RightToLeft)
        self.resize(600, 700)
        root = QVBoxLayout(self)
        head = QHBoxLayout()
        self.btn_on = QPushButton()
        self.btn_on.setCheckable(True)
        self.btn_on.setMinimumHeight(38)
        self.btn_on.clicked.connect(lambda v: ctl.set_enabled(v))
        self.lbl_cnt = QLabel()
        head.addWidget(self.btn_on, 1)
        head.addWidget(self.lbl_cnt, 2)
        root.addLayout(head)
        tabs = QTabWidget()
        root.addWidget(tabs)
        for fn, name in ((self._t_azkar, "الأذكار"), (self._t_look, "المظهر"),
                         (self._t_voice, "الصوت"), (self._t_count, "العدّاد"),
                         (self._t_prayer, "الصلاة"), (self._t_sys, "النظام")):
            tabs.addTab(fn(), name)
        foot = QLabel("هدية مجانية من <b>حمدي وهدان</b> — "
                      "لا تنسوني بدعوة بظهر الغيب بالمغفرة والرحمة")
        foot.setAlignment(Qt.AlignCenter)
        foot.setStyleSheet("color:#666;padding:8px;border-top:1px solid #ddd;")
        root.addWidget(foot)
        self.sync()

    # أدوات صغيرة
    def _set(self, k, v):
        self.c[k] = v
        self.ctl.persist()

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

    def _combo(self, items, key, after=None):
        cb = QComboBox()
        for label, val in items:
            cb.addItem(label, val)
        i = cb.findData(self.c[key])
        cb.setCurrentIndex(max(0, i))

        def f(_):
            self._set(key, cb.currentData())
            after and after()
        cb.currentIndexChanged.connect(f)
        return cb

    def sync(self):
        c = self.c
        self.btn_on.blockSignals(True)
        self.btn_on.setChecked(c["enabled"])
        self.btn_on.setText("● مفعّل — اضغط للإيقاف" if c["enabled"] else "○ متوقف — اضغط للتشغيل")
        self.btn_on.blockSignals(False)
        self.lbl_cnt.setText(f"اليوم: {c['count_today']}    |    الإجمالي: {c['count_total']}")
        if hasattr(self, "chk_mute"):
            self.chk_mute.blockSignals(True)
            self.chk_mute.setChecked(c["muted"])
            self.chk_mute.blockSignals(False)

    # تبويب الأذكار
    def _t_azkar(self):
        w = QWidget()
        v = QVBoxLayout(w)
        v.addWidget(QLabel("قائمة الأذكار (اضغط مرتين على أي ذكر لتعديله):"))
        self.lst = QListWidget()
        for z in self.c["azkar"]:
            it = QListWidgetItem(z)
            it.setFlags(it.flags() | Qt.ItemIsEditable)
            self.lst.addItem(it)
        self.lst.itemChanged.connect(lambda _: self._azkar_changed())
        v.addWidget(self.lst)
        row = QHBoxLayout()
        for text, fn in (("إضافة", self._add), ("تعديل", lambda: self.lst.currentItem() and
                                            self.lst.editItem(self.lst.currentItem())),
                         ("حذف", self._del), ("▲", lambda: self._move(-1)), ("▼", lambda: self._move(1))):
            b = QPushButton(text)
            b.clicked.connect(lambda _, f=fn: f())
            row.addWidget(b)
        v.addLayout(row)
        f = QFormLayout()
        self.cb_mode = self._combo([("ثابت على ذكر واحد", "fixed"), ("بالترتيب", "seq"),
                                    ("عشوائي", "random")], "mode", self._mode_changed)
        self.cb_fixed = QComboBox()
        self.cb_fixed.currentIndexChanged.connect(
            lambda i: i >= 0 and self._set("fixed_index", i))
        f.addRow("طريقة العرض:", self.cb_mode)
        f.addRow("الذكر الثابت:", self.cb_fixed)
        f.addRow("يعمل مع:", self._combo([("الزر الأيسر فقط", "left"), ("كل أزرار الماوس", "any")],
                                         "buttons"))
        v.addLayout(f)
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

    # تبويب المظهر
    def _t_look(self):
        w = QWidget()
        f = QFormLayout(w)
        fc = QFontComboBox()
        fc.setCurrentFont(QFont(self.c["font_family"]))
        fc.currentFontChanged.connect(lambda ft: self._set("font_family", ft.family()))
        f.addRow("نوع الخط:", fc)
        f.addRow("حجم الخط:", self._spin("font_size", 10, 150))
        self.btn_col = QPushButton()
        self._paint_col()
        self.btn_col.clicked.connect(self._pick_color)
        f.addRow("اللون:", self.btn_col)
        f.addRow("", self._chk("خط عريض", "bold"))
        f.addRow("", self._chk("حدّ حول الحروف (أوضح على أي خلفية)", "outline"))
        f.addRow("التأثير:", self._combo([("طفو لأعلى", "float"), ("تكبير مفاجئ", "pop"),
                                          ("ظهور واختفاء في مكانه", "fade")], "animation"))
        f.addRow("مدة الظهور:", self._spin("duration_ms", 400, 6000, " ملّي ثانية"))
        f.addRow("مسافة الطفو:", self._spin("distance", 0, 400, " px"))
        t = QPushButton("تجربة")
        t.clicked.connect(lambda: self.ctl.show_popup(self.ctl.pick_text(), self.geometry().center()))
        f.addRow("", t)
        return w

    def _paint_col(self):
        self.btn_col.setText(self.c["color"])
        self.btn_col.setStyleSheet(f"background:{self.c['color']};color:#000;padding:6px;")

    def _pick_color(self):
        col = QColorDialog.getColor(QColor(self.c["color"]), self, "اختر لون الخط")
        if col.isValid():
            self._set("color", col.name())
            self._paint_col()

    # تبويب الصوت
    def _t_voice(self):
        w = QWidget()
        f = QFormLayout(w)
        f.addRow("", self._chk("انطق الذكر عند كل نقرة", "speak"))
        self.chk_mute = QCheckBox("كتم الصوت")
        self.chk_mute.setChecked(self.c["muted"])
        self.chk_mute.toggled.connect(lambda v: self.ctl.set_muted(v))
        f.addRow("", self.chk_mute)
        f.addRow("طريقة النطق:", self._combo(
            [("تلقائي (أونلاين لو في نت، وإلا صوت ويندوز)", "auto"),
             ("أونلاين فقط", "online"), ("صوت ويندوز فقط", "offline")], "voice_mode"))
        f.addRow("الصوت (أونلاين):", self._combo([(a, b) for a, b in VOICES], "voice"))
        f.addRow("السرعة:", self._slider("voice_rate", -50, 50, "%"))
        f.addRow("مستوى الصوت:", self._slider("voice_volume", 0, 100, "%"))
        f.addRow("انطق كل:", self._spin("speak_every", 1, 50, " نقرة"))
        t = QPushButton("تجربة الصوت")
        t.clicked.connect(lambda: self.ctl.speaker.speak(self.ctl.pick_text()))
        f.addRow("", t)
        f.addRow("", QLabel("الأصوات الأونلاين تُخزَّن على جهازك بعد أول مرة، فتشتغل بعدها حتى بدون نت."))
        return w

    def _slider(self, key, lo, hi, suffix):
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
        s.valueChanged.connect(f)
        h.addWidget(s)
        h.addWidget(lb)
        return box

    # تبويب العدّاد
    def _t_count(self):
        w = QWidget()
        f = QFormLayout(w)
        f.addRow("", self._chk("إظهار العدّاد على أيقونة الإشعارات (بجانب الساعة)", "tray_counter"))
        f.addRow("يعرض:", self._combo([("عدد نقرات اليوم", "today"), ("الإجمالي", "total")],
                                      "tray_counter_mode", lambda: self.ctl.apply_mini()))
        f.addRow("", self._chk("عدّاد صغير عائم على الشاشة (قابل للسحب)", "mini_counter",
                               self.ctl.apply_mini))
        f.addRow("حجم العدّاد العائم:", self._spin("mini_size", 8, 80, " pt", self.ctl.apply_mini))
        r = QPushButton("تصفير العدّاد")
        r.clicked.connect(lambda: QMessageBox.question(self, "تأكيد", "تصفير العدّاد؟") ==
                          QMessageBox.Yes and self.ctl.reset_counter())
        f.addRow("", r)
        return w

    # تبويب الصلاة
    def _t_prayer(self):
        c = self.c
        w = QWidget()
        v = QVBoxLayout(w)
        v.addWidget(self._chk("تفعيل تنبيهات الصلاة", "prayer_enabled"))
        f = QFormLayout()
        self.cb_city = QComboBox()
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
        self.ed_tz.setPlaceholderText("مثال: Africa/Cairo  — اتركه فارغًا لاستخدام توقيت الجهاز")
        self.ed_tz.editingFinished.connect(self._tz_changed)
        self.cb_method = QComboBox()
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
        f.addRow("العصر:", self._combo([("الجمهور (الظل مثله)", "standard"), ("الحنفي (الظل مثليه)", "hanafi")],
                                       "asr", self.refresh_times))
        v.addLayout(f)
        self._lock_custom()

        g = QGridLayout()
        for j, h in enumerate(("الصلاة", "الوقت", "تعديل بالدقائق", "تنبيه")):
            g.addWidget(QLabel(f"<b>{h}</b>"), 0, j)
        self.time_lbls, self.adj_spins = {}, {}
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

        f2 = QFormLayout()
        pre = QHBoxLayout()
        pre.addWidget(self._chk("تنبيه قبل الصلاة بـ", "pre_on"))
        pre.addWidget(self._spin("pre_minutes", 1, 60, " دقيقة"))
        pre.addStretch()
        f2.addRow(pre)
        f2.addRow("", self._chk("إشعار ويندوز (اللوحة الجانبية)", "prayer_toast"))
        self.cb_psound = self._combo([("بدون صوت", "none"), ("نطق نص التنبيه", "voice"),
                                      ("نغمة ويندوز", "beep"), ("ملف صوتي من عندي", "file")],
                                     "prayer_sound")
        f2.addRow("صوت التنبيه:", self.cb_psound)
        pick = QPushButton("اختيار ملف صوتي…")
        pick.clicked.connect(self._pick_sound)
        f2.addRow("", pick)
        v.addLayout(f2)
        v.addWidget(QLabel("نص التنبيه عند دخول الوقت (سطر لكل جملة، تُختار عشوائيًا) — المتغيرات: {prayer} {time} {minutes}"))
        self.ed_now = QPlainTextEdit("\n".join(c["text_now"]))
        self.ed_now.setMaximumHeight(70)
        self.ed_now.textChanged.connect(lambda: self._set("text_now", self.ed_now.toPlainText().split("\n")))
        v.addWidget(self.ed_now)
        v.addWidget(QLabel("نص التنبيه قبل الصلاة:"))
        self.ed_pre = QPlainTextEdit("\n".join(c["text_pre"]))
        self.ed_pre.setMaximumHeight(60)
        self.ed_pre.textChanged.connect(lambda: self._set("text_pre", self.ed_pre.toPlainText().split("\n")))
        v.addWidget(self.ed_pre)
        row = QHBoxLayout()
        for text, mins in (("تجربة تنبيه الوقت", 0), ("تجربة تنبيه ما قبل الصلاة", 10)):
            b = QPushButton(text)
            b.clicked.connect(lambda _, m=mins: self.ctl.notify("asr", now_in_tz(self.c["tz"]), m))
            row.addWidget(b)
        v.addLayout(row)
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
                self.lbl_next.setText(f"الصلاة القادمة: {PRAYER_NAME[k]} الساعة {fmt_time(tm)} (بعد {m // 60} س و{m % 60} د)")
        except Exception:
            pass

    # تبويب النظام
    def _t_sys(self):
        w = QWidget()
        f = QFormLayout(w)
        self.ed_hk = QLineEdit(self.c["hotkey"])
        self.ed_mhk = QLineEdit(self.c["mute_hotkey"])
        f.addRow("اختصار تشغيل/إيقاف:", self.ed_hk)
        f.addRow("اختصار كتم الصوت:", self.ed_mhk)
        b = QPushButton("تطبيق الاختصارات")
        b.clicked.connect(self._apply_hk)
        f.addRow("", b)
        f.addRow("", QLabel("الصيغة: <ctrl>+<alt>+z  أو  <ctrl>+<shift>+<f9>"))
        f.addRow("", self._chk("تشغيل البرنامج مع بداية ويندوز", "autostart", self._autostart))
        o = QPushButton("فتح مجلد الإعدادات")
        o.clicked.connect(lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(DATA))))
        f.addRow("", o)
        return w

    def _apply_hk(self):
        self._set("hotkey", self.ed_hk.text().strip())
        self._set("mute_hotkey", self.ed_mhk.text().strip())
        if not self.ctl.restart_hotkeys():
            QMessageBox.warning(self, "اختصار غير صحيح", "راجع صيغة الاختصار، مثال: <ctrl>+<alt>+z")

    def _autostart(self):
        if not IS_WIN:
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
    app.setQuitOnLastWindowClosed(False)
    app.setLayoutDirection(Qt.RightToLeft)
    app.setFont(QFont("Segoe UI", 10))
    lock = QLockFile(os.path.join(tempfile.gettempdir(), "ZikrClick.lock"))
    if not lock.tryLock(200):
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
