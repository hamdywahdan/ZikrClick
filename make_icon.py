# يولّد أيقونة البرنامج zikr.ico (اختياري - لو فشل البناء يكمل بدون أيقونة)
try:
    from PyQt5.QtWidgets import QApplication
    app = QApplication([])
    from zikr_click import make_icon
    make_icon(size=256).pixmap(256, 256).save("zikr.ico", "ICO")
except Exception as e:
    print("icon skipped:", e)
