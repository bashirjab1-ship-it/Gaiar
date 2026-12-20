# -*- coding: utf-8 -*-
import os
import traceback

# ⚠️ مهم جداً - اجعل Kivy يكتب السجلات في ملف
LOG_FILE = '/sdcard/kivy_log.txt'

try:
    with open(LOG_FILE, 'w') as f:
        f.write('=== APP STARTED ===\n')
except Exception:
    pass

def log(msg):
    try:
        with open(LOG_FILE, 'a') as f:
            f.write(str(msg) + '\n')
    except Exception:
        pass

try:
    log('importing kivy...')
    from kivy.app import App
    from kivy.uix.boxlayout import BoxLayout
    from kivy.uix.label import Label
    from kivy.core.text import LabelBase
    log('kivy imported OK')

    # تحميل الخط
    FONT = 'Roboto'
    for fp in [
        '/data/data/org.example.excelgrouping/files/app/fonts/Amiri-Regular.ttf',
        'fonts/Amiri-Regular.ttf',
    ]:
        if os.path.exists(fp):
            LabelBase.register(name='Arabic', fn_regular=fp)
            FONT = 'Arabic'
            log('font loaded: ' + fp)
            break

    # اختبار المكتبات
    try:
        import arabic_reshaper
        from bidi.algorithm import get_display
        log('arabic libs OK')
    except Exception as e:
        log('arabic libs FAIL: ' + str(e))

    try:
        import openpyxl
        log('openpyxl OK')
    except Exception as e:
        log('openpyxl FAIL: ' + str(e))

    class SimpleApp(App):
        def build(self):
            log('build() called')
            layout = BoxLayout(orientation='vertical', padding=20, spacing=10)
            layout.add_widget(Label(
                text='Hello - App Working',
                font_size='24sp',
                font_name=FONT,
                color=(0, 0, 0, 1)
            ))
            layout.add_widget(Label(
                text='إذا قرأت هذه الرسالة فالتطبيق يعمل',
                font_size='18sp',
                font_name=FONT,
                color=(0, 0, 0, 1)
            ))
            return layout

    log('about to run SimpleApp')
    SimpleApp().run()

except Exception as e:
    log('CRASH: ' + traceback.format_exc())