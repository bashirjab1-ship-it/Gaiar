# -*- coding: utf-8 -*-
"""
برنامج تجميع بيانات الإكسل — واجهة Kivy آمنة
يدعم منتقي الملفات الرسمي لأندرويد (SAF) مع خيار احتياطي للمجلد المحلي
"""

import os
os.environ['KIVY_NO_ARGS'] = '1'

import re
import shutil
import threading

from kivy.app import App
from kivy.core.window import Window
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.textinput import TextInput
from kivy.uix.popup import Popup
from kivy.uix.scrollview import ScrollView
from kivy.core.text import LabelBase
from kivy.metrics import dp
from kivy.clock import Clock
from kivy.utils import platform
from kivy.resources import resource_find
from kivy.logger import Logger

Window.clearcolor = (0.96, 0.94, 0.88, 1)

# ============================================================
# المكتبات العربية
# ============================================================
try:
    import arabic_reshaper
    from bidi.algorithm import get_display
    _HAS_ARABIC = True
except Exception as e:
    Logger.warning("Arabic libs not loaded: %s" % e)
    _HAS_ARABIC = False


def ar(text):
    if text is None:
        return ""
    text = str(text)
    if not text.strip():
        return text
    if not _HAS_ARABIC:
        return text
    try:
        return get_display(arabic_reshaper.reshape(text))
    except Exception:
        return text


# ============================================================
# الخط العربي
# ============================================================
FONT_NAME = 'Roboto'
try:
    _candidates = [
        resource_find('fonts/Amiri-Regular.ttf'),
        'fonts/Amiri-Regular.ttf',
        os.path.join(os.path.dirname(os.path.abspath(__file__)),
                     'fonts', 'Amiri-Regular.ttf'),
        resource_find('Amiri-Regular.ttf'),
        'Amiri-Regular.ttf',
        os.path.join(os.path.dirname(os.path.abspath(__file__)),
                     'Amiri-Regular.ttf'),
        '/data/data/org.example.excelgrouping/files/app/Amiri-Regular.ttf',
        '/data/data/org.example.excelgrouping/files/app/fonts/Amiri-Regular.ttf',
        '/storage/emulated/0/Fonts/Amiri-Regular.ttf',
        '/storage/emulated/0/fonts/Amiri-Regular.ttf',
    ]
    for _fp in _candidates:
        if _fp and os.path.exists(_fp):
            LabelBase.register(name='Arabic', fn_regular=_fp)
            FONT_NAME = 'Arabic'
            Logger.info("Font loaded from: %s" % _fp)
            break
except Exception as e:
    Logger.warning("Font load failed: %s" % e)


# ============================================================
# مسار الحفظ / القراءة
# ============================================================
def _get_writable_app_dir():
    """استخدام مسار ثابت وموثوق مع اختبار الكتابة والرجوع الآمن"""
    candidates = []
    if platform == 'android':
        try:
            from android.storage import primary_external_storage_path
            base = primary_external_storage_path()
            candidates.append(os.path.join(base, 'Download', 'ExcelGrouping'))
            candidates.append(os.path.join(base, 'ExcelGrouping'))
        except Exception:
            pass

    candidates.extend([
        '/storage/emulated/0/Download/ExcelGrouping',
        '/storage/emulated/0/ExcelGrouping',
        '/sdcard/ExcelGrouping',
    ])

    for d in candidates:
        try:
            os.makedirs(d, exist_ok=True)
            test_file = os.path.join(d, '.write_test')
            with open(test_file, 'w', encoding='utf-8') as f:
                f.write('ok')
            os.remove(test_file)
            return d
        except Exception:
            continue

    app = App.get_running_app()
    if app and getattr(app, 'user_data_dir', None):
        try:
            os.makedirs(app.user_data_dir, exist_ok=True)
            return app.user_data_dir
        except Exception:
            pass

    try:
        return os.path.dirname(os.path.abspath(__file__))
    except Exception:
        return '/storage/emulated/0'


BASE_REQUIRED_COLUMNS = [
    'Packing qty.', 'Description', 'Country of Origin', 'Net weight'
]

# ============================================================
# الألوان
# ============================================================
C_TITLE      = (0.28, 0.18, 0.08, 1)
C_BTN_OPEN   = (0.36, 0.50, 0.32, 1)
C_BTN_GROUP  = (0.32, 0.42, 0.58, 1)
C_BTN_SAVE   = (0.62, 0.47, 0.18, 1)
C_BTN_CANCEL = (0.55, 0.28, 0.24, 1)
C_HEADER_FG  = (0.98, 0.93, 0.78, 1)
C_GRAND_BG   = (0.72, 0.55, 0.20, 1)
C_GRAND_FG   = (1, 1, 1, 1)
C_ROW1       = (0.98, 0.96, 0.90, 1)
C_ROW2       = (0.92, 0.89, 0.82, 1)


# ============================================================
# تنظيف النص
# ============================================================
def clean_text(text):
    if not text:
        return ""
    text = str(text).strip()
    text = text.replace('Â', ' ').replace('\xa0', ' ')
    text = text.replace('\u00a0', ' ').replace('\u200f', '')
    text = text.replace('\u200e', '').replace('ï»¿', '')
    text = re.sub(r'[;؛,،、:：。\-_\t\n]', ' ', text)
    text = re.sub(r'\(.*?\)', ' ', text)
    text = re.sub(r'\s+', ' ', text).strip().upper()

    corrections = [
        ('CUSHIION', 'CUSHION'), ('CUSHI0N', 'CUSHION'),
        ('TENSINER', 'TENSIONER'), ('CRUSIER', 'CRUISER'),
        ('CRUISIER', 'CRUISER'), ('SREERING', 'STEERING'),
        ('SREERI', 'STEERING'), ('STEE RING', 'STEERING'),
        ('DIFERENTIAL', 'DIFFERENTIAL'), ('DIFFERENTAIL', 'DIFFERENTIAL'),
        ('TRANSMISSON', 'TRANSMISSION'), ('ALTERANATOR', 'ALTERNATOR'),
        ('W C KIT', 'W/C/KIT'), ('W C CUP', 'W/C/CUP'),
        ('W C REPAIR', 'W/C/REPAIR'), ('W C ', 'W/C '),
        ('CAB MOUNTING', 'CUSHION'), ('CAB MOUNT', 'CUSHION'),
        ('CAB SUSPENSION', 'CUSHION'), ('CABIN MOUNTING', 'CUSHION'),
        ('CABIN MOUNT', 'CUSHION'), ('CABIN SUSPENSION', 'CUSHION'),
        ('CAB SHOCK', 'SHOCK ABSORBER'), ('CABIN SHOCK', 'SHOCK ABSORBER'),
        ('CAB LOCK', 'LOCK'), ('CABIN LOCK', 'LOCK'),
        ('CAB BRACKET', 'BRACKET'), ('CABIN BRACKET', 'BRACKET'),
        ('CAB MTG', 'CUSHION'), ('CABIN RUBBER', 'CUSHION'),
        ('HAND BREAK', 'HANDBRAKE'), ('GAUGE', 'GAGE'),
        ('MUD GUARD', 'MUDGUARD'), ('REP KITS', 'REPAIR KIT'),
        ('REPAIR KITS', 'REPAIR KIT'),
        ('CRANK BRG KIT', 'MAIN BEARING'), ('CRANK BRG.KIT', 'MAIN BEARING'),
        ('BOOSTER ASM CLU', 'BRAKE BOOSTER'), ('BLOCK SHIFT CLU', 'SHIFT'),
        ('W/O', 'WITHOUT'), ('W O', 'WITHOUT'),
    ]
    for old, new in corrections:
        text = text.replace(old, new)
    return re.sub(r'\s+', ' ', text).strip()


# ============================================================
# قوائم الكلمات المفتاحية
# ============================================================
PRIORITY_KEYWORDS = [
    ('METAL RIM', 'طاوات حديد'), ('METAL RIMS', 'طاوات حديد'),
    ('ALLOY RIM', 'طاوات حديد'), ('ALLOY RIMS', 'طاوات حديد'),
    ('ALLOY WHEEL', 'طاوات حديد'),
    ('BRACKET BUMPER', 'صدامات'), ('BUMPER BRACKET', 'صدامات'),
    ('FRONT BUMPER', 'صدامات'), ('REAR BUMPER', 'صدامات'),
    ('CABIN ASSY', 'كابينة'), ('CABIN ASSEMBLY', 'كابينة'),
    ('CABIN SHELL', 'كابينة'), ('CABIN BODY', 'كابينة'),
    ('CABIN', 'كابينة'),
    ('PLASTIC BID LINER', 'احواض بلاستيكيه'),
    ('PLASTIC BED LINER', 'احواض بلاستيكيه'),
    ('BID LINER', 'احواض بلاستيكيه'), ('BED LINER', 'احواض بلاستيكيه'),
    ('BEDLINER', 'احواض بلاستيكيه'), ('PLASTIC LINER', 'احواض بلاستيكيه'),
    ('CARGO LINER', 'احواض بلاستيكيه'), ('TRUCK BED LINER', 'احواض بلاستيكيه'),
    ('WINDSHIELD', 'فريمات سيارات'), ('WIND SHIELD', 'فريمات سيارات'),
    ('FRONT GLASS', 'فريمات سيارات'), ('REAR GLASS', 'فريمات سيارات'),
    ('BACK GLASS', 'فريمات سيارات'), ('DOOR GLASS', 'فريمات سيارات'),
    ('SIDE GLASS', 'فريمات سيارات'), ('QUARTER GLASS', 'فريمات سيارات'),
    ('VENT GLASS', 'فريمات سيارات'), ('WINDOW GLASS', 'فريمات سيارات'),
    ('GLASS ASSY', 'فريمات سيارات'), ('GLASS RUN', 'فريمات سيارات'),
    ('GLASS FR', 'فريمات سيارات'), ('GLASS RR', 'فريمات سيارات'),
    ('GLASS FRONT', 'فريمات سيارات'), ('GLASS REAR', 'فريمات سيارات'),
    ('GLASS SIDE', 'فريمات سيارات'), ('GLASS DOOR', 'فريمات سيارات'),
    ('GLASS', 'فريمات سيارات'),
    ('SIDE STEP', 'ابدان خارجيه'), ('SIDESTEP', 'ابدان خارجيه'),
    ('SPOILER', 'ابدان خارجيه'),
    ('BRAKE ROTOR', 'صحون فرامل'), ('BRAKE ROTORS', 'صحون فرامل'),
    ('DISC BRAKE', 'صحون فرامل'),
    ('DISC FRONT', 'صحون فرامل'), ('DISC REAR', 'صحون فرامل'),
    ('DISC RR', 'صحون فرامل'), ('DISC FR', 'صحون فرامل'),
    ('FOG LAMP', 'كشافات'), ('FOG LIGHT', 'كشافات'),
    ('LED COVRE FOG LAMP', 'كشافات'), ('LED COVER FOG LAMP', 'كشافات'),
    ('HEADLAMP', 'كشافات'), ('HEAD LAMP', 'كشافات'),
    ('HEADLIGHT', 'كشافات'),
    ('FRONT GRILL', 'شبك امامي نيكل'),
    ('REAR CAMERA', 'كاميرات'), ('BACK CAMERA', 'كاميرات'),
    ('FRONT CAMERA', 'كاميرات'), ('SIDE CAMERA', 'كاميرات'),
    ('PARKING CAMERA', 'كاميرات'), ('REVERSE CAMERA', 'كاميرات'),
    ('CAMERA', 'كاميرات'),
    ('CD PLAYER', 'مسجلات ومشغلات'), ('CD PLAYERS', 'مسجلات ومشغلات'),
    ('RADIO', 'مسجلات ومشغلات'), ('RADIOS', 'مسجلات ومشغلات'),
    ('TAPE PLAYER', 'مسجلات ومشغلات'),
    ('FLOOR MAT', 'فرشات'), ('FLOOR MATS', 'فرشات'),
    ('CAR MAT', 'فرشات'), ('CAR MATS', 'فرشات'),
    ('FLOOR CARPET', 'فرشات'), ('CARPET', 'فرشات'),
    ('ACCESSORIES', 'اكسسوارات'), ('ACCESSORY', 'اكسسوارات'),
    ('REAR BOX', 'اكسسوارات'), ('ACCESSOR', 'اكسسوارات'),
    ('STICKER', 'لواصق'), ('STICKERS', 'لواصق'), ('DECAL', 'لواصق'),
    ('CAR SEAT', 'كراسي ومقاعد'), ('CAR SEATS', 'كراسي ومقاعد'),
    ('SEAT ASSY', 'كراسي ومقاعد'), ('SEAT BELT', 'كراسي ومقاعد'),
    ('CARB CLEANER', 'منظف كربيتر'), ('CARBURETOR CLEANER', 'منظف كربيتر'),
    ('GASOLINE INJ CLR', 'منظف كربيتر'),
    ('GASOLINE INJECTOR CLEANER', 'منظف كربيتر'),
    ('INJECTOR CLEANER', 'منظف كربيتر'), ('INJ CLR', 'منظف كربيتر'),
    ('FUEL INJECTOR CLEANER', 'منظف كربيتر'),
    ('THROTTLE CLEANER', 'منظف كربيتر'),
    ('BRAKE FLUID', 'سائل فرامل'),
    ('MOUNTING COMP', 'كراسي مكينة'), ('MOUNTING ENG', 'كراسي مكينة'),
    ('MOUNTING,ENG', 'كراسي مكينة'),
    ('BLADE ASSY', 'مساحات الزجاج'),
    ('DISC PAD', 'كنويسات'),
    ('GRIP ASSY ASSIST', 'مغالق'), ('GRIP SUB ASSY', 'مغالق'),
    ('GRIP ASSY', 'مغالق'), ('ASSIST GRIP', 'مغالق'),
    ('DOOR GRIP', 'مغالق'), ('HANDLE GRIP', 'مغالق'),
    ('C/M/CLY KIT', 'إصلاح فرامل وكلتش'), ('C/M/CLY', 'إصلاح فرامل وكلتش'),
    ('CLY KIT', 'إصلاح فرامل وكلتش'), ('MASTER CYLINDER', 'إصلاح فرامل وكلتش'),
    ('WHEEL CYLINDER', 'إصلاح فرامل وكلتش'), ('CYLINDER KIT', 'إصلاح فرامل وكلتش'),
    ('SLAVE CYL', 'إصلاح فرامل وكلتش'), ('BRAKE CYLINDER', 'إصلاح فرامل وكلتش'),
    ('CLUTCH CYLINDER', 'إصلاح فرامل وكلتش'), ('CLUTCH MASTER', 'إصلاح فرامل وكلتش'),
    ('BRAKE MASTER', 'إصلاح فرامل وكلتش'),
    ('PINION', 'القطع غيار جيربوكس'), ('DIFFERENTIAL', 'القطع غيار جيربوكس'),
    ('METER SUB ASSY', 'قطع غيار محركات واجزاء داخليه'),
    ('INTAKE AIR FLOW', 'قطع غيار محركات واجزاء داخليه'),
    ('AIR FLOW METER', 'قطع غيار محركات واجزاء داخليه'),
    ('WATER OUTLET', 'قطع غيار محركات واجزاء داخليه'),
    ('OUTLET WATER', 'قطع غيار محركات واجزاء داخليه'),
    ('TIE ROD END', 'ذراعات'), ('END SUB ASSY TIE', 'ذراعات'),
]

KEYWORDS = [
    ('SPARK PLUG LASER', 'شمعات احتراق ليزر'),
    ('SPARK PLUG IRIDIUM', 'شمعات احتراق ليزر'),
    ('SPARK PLUG', 'شمعات احتراق عادي'), ('PLUG SPARK', 'شمعات احتراق عادي'),
    ('IRIDIUM', 'شمعات احتراق ليزر'), ('LASER', 'شمعات احتراق ليزر'),
    ('BEARING', 'بيرنجات'), ('METAL SET', 'بيرنجات'),
    ('METAL KIT', 'بيرنجات'), ('METAL', 'بيرنجات'),
    ('MAIN BEARING', 'بيرنجات'), ('CENTER BEARING', 'بيرنجات'),
    ('CRANK', 'بيرنجات'), ('PISTON', 'بستونات'),
    ('REPAIR KIT', 'إصلاح فرامل وكلتش'), ('W/C/KIT', 'إصلاح فرامل وكلتش'),
    ('W/C/CUP', 'إصلاح فرامل وكلتش'), ('W/C/REPAIR', 'إصلاح فرامل وكلتش'),
    ('W/C', 'إصلاح فرامل وكلتش'), ('CUP SET', 'إصلاح فرامل وكلتش'),
    ('CUP KIT', 'إصلاح فرامل وكلتش'), ('WHEEL CYLINDER', 'إصلاح فرامل وكلتش'),
    ('MASTER CYLINDER', 'إصلاح فرامل وكلتش'), ('CYLINDER KIT', 'إصلاح فرامل وكلتش'),
    ('FITTING KIT', 'إصلاح فرامل وكلتش'), ('BRAKE BOOSTER', 'إصلاح فرامل وكلتش'),
    ('MASTER VAC', 'إصلاح فرامل وكلتش'), ('SLAVE CYL', 'إصلاح فرامل وكلتش'),
    ('BOOSTER ASM CLU', 'إصلاح فرامل وكلتش'),
    ('CLUTCH DISC', 'صحون كلتش'), ('CLUTCH COVER', 'صحون كلتش'),
    ('CLUTCH DRUM', 'صحون كلتش'),
    ('DISC ASSY CLUTCH', 'صحون كلتش'), ('PLATE', 'صحون كلتش'),
    ('BRAKE DISC', 'صحون فرامل'), ('BRAKE DRUM', 'صحون فرامل'),
    ('PAD KIT', 'كنويسات'), ('SHOE KIT', 'كنويسات'),
    ('BRAKE PAD', 'كنويسات'), ('BRAKE SHOE', 'كنويسات'),
    ('SHOE ASSY PARKING', 'كنويسات'), ('SHOE ASSY', 'كنويسات'),
    ('ADJUSTER ASSY SHOE', 'كنويسات'),
    ('STRUT SET PARKING', 'كنويسات'),
    ('LINING', 'كنويسات'), ('MVP BRAKE PAD', 'كنويسات'),
    ('PAD SET', 'كنويسات'), ('ADJUSTER ASSY', 'كنويسات'),
    ('PIN SET', 'بلتات'), ('BOLT', 'بلتات'), ('NUT', 'بلتات'),
    ('SCREW', 'بلتات'), ('STUD', 'بلتات'), ('DOWEL', 'بلتات'),
    ('PIN', 'بلتات'),
    ('FILTER', 'فلاتر'), ('ELEMENT', 'فلاتر'),
    ('STRAINER', 'فلاتر'), ('SEDIMENTER', 'فلاتر'),
    ('CLEANER', 'فلاتر'), ('PUMP', 'بمب'),
    ('CABLE', 'أسلاك كهرباء'), ('WIRE', 'أسلاك كهرباء'),
    ('HARNESS', 'أسلاك كهرباء'), ('CORD', 'أسلاك كهرباء'),
    ('COIL IGNITION', 'أسلاك كهرباء'), ('COIL', 'أسلاك كهرباء'),
    ('BELT', 'سيور'), ('CHAIN', 'سلاسل'),
    ('CROWN WHEEL', 'القطع غيار جيربوكس'),
    ('TRANSMISSION', 'القطع غيار جيربوكس'),
    ('GEARBOX', 'القطع غيار جيربوكس'),
    ('SYNCHRONIZER', 'القطع غيار جيربوكس'),
    ('SHIFT LEVER', 'القطع غيار جيربوكس'),
    ('SHIFT', 'القطع غيار جيربوكس'),
    ('GEAR COUNTER', 'القطع غيار جيربوكس'),
    ('GEAR REVERSE', 'القطع غيار جيربوكس'),
    ('GEAR 1ST', 'القطع غيار جيربوكس'),
    ('GEAR 2ND', 'القطع غيار جيربوكس'),
    ('GEAR 3RD', 'القطع غيار جيربوكس'),
    ('MAIN DRIVE', 'القطع غيار جيربوكس'),
    ('ALTERNATOR', 'دينمو'), ('GENERATOR', 'دينمو'),
    ('DYNAMO', 'دينمو'), ('STARTER', 'سلف'),
    ('FAN', 'مروحة التبريد'),
    ('RADIATOR', 'قطع غيار رديترات'), ('COOLER', 'قطع غيار رديترات'),
    ('HOSE', 'خراطيم (هوز)'),
    ('PIPE', 'أنابيب (بيب)'), ('UNION', 'أنابيب (بيب)'),
    ('MUFFLER', 'شكمانات'), ('EXHAUST', 'شكمانات'),
    ('SILENCER', 'شكمانات'), ('RESONATOR', 'شكمانات'),
    ('ENGINE MOUNTING', 'كراسي مكينة'),
    ('INSULATOR', 'ربلات'), ('BUSHING', 'ربلات'),
    ('BUSH', 'ربلات'), ('CUSHION', 'ربلات'),
    ('RUBBER', 'ربلات'), ('BOOT', 'ربلات'),
    ('GROMMET', 'ربلات'),
    ('ABSORBER', 'مرتزيات ومساعدات'), ('SHOCK', 'مرتزيات ومساعدات'),
    ('STRUT', 'مرتزيات ومساعدات'), ('SPRING', 'سبرنجات'),
    ('HUB', 'هوبات'),
    ('SEMIAXIS', 'عمود دوران'), ('SHAFT', 'عمود دوران'),
    ('AXLE', 'عمود دوران'), ('PROPELLER', 'عمود دوران'),
    ('SPINDLE', 'عمود دوران'), ('FORK', 'عمود دوران'),
    ('JOURNAL', 'عمود دوران'),
    ('ARM', 'ذراعات'), ('LEVER', 'ذراعات'), ('LINK', 'ذراعات'),
    ('ROD', 'ذراعات'), ('TIE ROD', 'ذراعات'), ('DRAG', 'ذراعات'),
    ('KNUCKLE', 'ذراعات'), ('PITMAN', 'ذراعات'),
    ('KING PIN', 'ذراعات'), ('CAMBER CAM', 'ذراعات'),
    ('CAMBER', 'ذراعات'), ('STAY', 'ذراعات'),
    ('BUMPER', 'صدامات'),
    ('PANEL', 'ابدان خارجيه'), ('DOOR', 'ابدان خارجيه'),
    ('HINGE', 'ابدان خارجيه'),
    ('HANDLE', 'ابدان خارجيه'), ('REGULATOR', 'ابدان خارجيه'),
    ('WEATHERSTRIP', 'ابدان خارجيه'), ('MUDGUARD', 'ابدان خارجيه'),
    ('MOLDING', 'ابدان خارجيه'), ('DUCT', 'ابدان خارجيه'),
    ('FLAP', 'ابدان خارجيه'), ('ESCUTCHEON', 'ابدان خارجيه'),
    ('LID', 'ابدان خارجيه'), ('FLOOR', 'ابدان خارجيه'),
    ('STRIP', 'ابدان خارجيه'),
    ('LAMP', 'كشافات'), ('BULB', 'كشافات'),
    ('LENS', 'كشافات'), ('SEALED BEAM', 'كشافات'),
    ('MIRROR', 'مرايا'), ('WIPER', 'مساحات الزجاج'),
    ('HORN', 'هون'),
    ('CARBURETOR', 'كربيتور'), ('CARB', 'كربيتور'),
    ('JACK', 'مكينة رفع'), ('STEERING', 'علب سكان'),
    ('GRILLE', 'شبك امامي نيكل'),
    ('LOCK', 'مغالق'), ('LATCH', 'مغالق'),
    ('IGNITION SWITCH', 'مفاتيح'), ('SWITCH', 'مفاتيح'),
    ('KEY', 'مفاتيح'),
    ('JOINT', 'جوزات وركب'), ('SPIDER', 'جوزات وركب'),
    ('COUPLING', 'جوزات وركب'),
    ('CHROME', 'طاوات كروم'), ('WHEEL', 'طاوات حديد'),
    ('RIM', 'طاوات حديد'), ('FRAME', 'فريم اتوماتيك'),
    ('SPROCKET', 'تروس وعجلات'), ('PULLEY', 'تروس وعجلات'),
    ('GEAR', 'تروس وعجلات'),
    ('CLUTCH', 'صحون كلتش'), ('BRAKE', 'صحون فرامل'),
    ('DRUM', 'صحون فرامل'), ('COOLANT', 'سائل تبريد '),
    ('GASKET', 'قطع غيار محركات واجزاء داخليه'),
    ('SEAL', 'قطع غيار محركات واجزاء داخليه'),
    ('ENGINE', 'قطع غيار محركات واجزاء داخليه'),
    ('CAMSHAFT', 'قطع غيار محركات واجزاء داخليه'),
    ('CRANKSHAFT', 'قطع غيار محركات واجزاء داخليه'),
    ('CYLINDER', 'قطع غيار محركات واجزاء داخليه'),
    ('VALVE', 'قطع غيار محركات واجزاء داخليه'),
    ('LINER', 'قطع غيار محركات واجزاء داخليه'),
    ('THERMOSTAT', 'قطع غيار محركات واجزاء داخليه'),
    ('INJECTOR', 'قطع غيار محركات واجزاء داخليه'),
    ('NOZZLE', 'قطع غيار محركات واجزاء داخليه'),
    ('SENSOR', 'قطع غيار محركات واجزاء داخليه'),
    ('RELAY', 'قطع غيار محركات واجزاء داخليه'),
    ('MOTOR', 'قطع غيار محركات واجزاء داخليه'),
    ('TERMINAL', 'قطع غيار محركات واجزاء داخليه'),
    ('CONNECTOR', 'قطع غيار محركات واجزاء داخليه'),
    ('LIFTER', 'قطع غيار محركات واجزاء داخليه'),
    ('CAM', 'قطع غيار محركات واجزاء داخليه'),
    ('TENSIONER', 'قطع غيار محركات واجزاء داخليه'),
    ('TENSINER', 'قطع غيار محركات واجزاء داخليه'),
    ('SLIPPER', 'قطع غيار محركات واجزاء داخليه'),
    ('GUIDE', 'قطع غيار محركات واجزاء داخليه'),
    ('DAMPER', 'قطع غيار محركات واجزاء داخليه'),
    ('POINT DISTRIBUTOR', 'قطع غيار محركات واجزاء داخليه'),
    ('DISTRIBUTOR', 'قطع غيار محركات واجزاء داخليه'),
    ('POINT', 'قطع غيار محركات واجزاء داخليه'),
    ('GOVERNOR', 'قطع غيار محركات واجزاء داخليه'),
    ('PLUNGER', 'قطع غيار محركات واجزاء داخليه'),
    ('TIMER', 'قطع غيار محركات واجزاء داخليه'),
    ('STOPPER', 'قطع غيار محركات واجزاء داخليه'),
    ('BRUSH', 'قطع غيار محركات واجزاء داخليه'),
    ('WATER INLET', 'قطع غيار محركات واجزاء داخليه'),
    ('INLET WATER', 'قطع غيار محركات واجزاء داخليه'),
    ('INLET', 'قطع غيار محركات واجزاء داخليه'),
    ('WATER DRIVE', 'قطع غيار محركات واجزاء داخليه'),
    ('RETAINER', 'قطع غيار محركات واجزاء داخليه'),
    ('SUPPORT', 'قطع غيار محركات واجزاء داخليه'),
    ('BRACKET', 'قطع غيار محركات واجزاء داخليه'),
    ('STABILIZER', 'قطع غيار محركات واجزاء داخليه'),
    ('HOOK', 'قطع غيار محركات واجزاء داخليه'),
    ('FLANGE', 'قطع غيار محركات واجزاء داخليه'),
    ('DIAPHRAGM', 'قطع غيار محركات واجزاء داخليه'),
    ('ROTOR', 'قطع غيار محركات واجزاء داخليه'),
    ('STATOR', 'قطع غيار محركات واجزاء داخليه'),
    ('TUBE', 'قطع غيار محركات واجزاء داخليه'),
    ('CAP', 'قطع غيار محركات واجزاء داخليه'),
    ('PLUG', 'قطع غيار محركات واجزاء داخليه'),
    ('CLIP', 'قطع غيار محركات واجزاء داخليه'),
    ('SHIM', 'قطع غيار محركات واجزاء داخليه'),
    ('SPACER', 'قطع غيار محركات واجزاء داخليه'),
    ('WASHER', 'قطع غيار محركات واجزاء داخليه'),
    ('RING', 'قطع غيار محركات واجزاء داخليه'),
    ('PAD', 'قطع غيار محركات واجزاء داخليه'),
    ('GAGE', 'قطع غيار محركات واجزاء داخليه'),
    ('FILLER', 'قطع غيار محركات واجزاء داخليه'),
    ('PAN', 'قطع غيار محركات واجزاء داخليه'),
    ('CARRIER', 'قطع غيار محركات واجزاء داخليه'),
    ('COVER', 'قطع غيار محركات واجزاء داخليه'),
    ('TANK', 'قطع غيار محركات واجزاء داخليه'),
    ('HOLDER', 'قطع غيار محركات واجزاء داخليه'),
    ('CASE', 'قطع غيار محركات واجزاء داخليه'),
    ('HEAD', 'قطع غيار محركات واجزاء داخليه'),
    ('PROTECTOR', 'قطع غيار محركات واجزاء داخليه'),
    ('NIPPLE', 'قطع غيار محركات واجزاء داخليه'),
    ('COLLAR', 'قطع غيار محركات واجزاء داخليه'),
    ('FLYWHEEL', 'قطع غيار محركات واجزاء داخليه'),
    ('HANGER', 'قطع غيار محركات واجزاء داخليه'),
    ('GUARD', 'ابدان خارجيه'),
    ('THERMOMETER', 'قطع غيار محركات واجزاء داخليه'),
    ('FUEL TANK UNIT', 'قطع غيار محركات واجزاء داخليه'),
    ('OIL PRESSURE UNIT', 'قطع غيار محركات واجزاء داخليه'),
    ('THERMOMETER UNIT', 'قطع غيار محركات واجزاء داخليه'),
    ('FLASHER UNIT', 'قطع غيار محركات واجزاء داخليه'),
]


def extract_general_name(description):
    if not description:
        return "غير مصنف"
    text = clean_text(description)
    if not text:
        return "غير مصنف"
    for pattern, group_name in PRIORITY_KEYWORDS:
        if re.search(r'(?<![A-Z0-9])' + re.escape(pattern) + r'(?![A-Z0-9])', text):
            return group_name
    for pattern, group_name in KEYWORDS:
        if re.search(r'(?<![A-Z0-9])' + re.escape(pattern) + r'(?![A-Z0-9])', text):
            return group_name
    return "متنوعات"


# ============================================================
# أدوات مساعدة
# ============================================================
def _to_float(val):
    if val is None:
        return 0.0
    if isinstance(val, (int, float)):
        return float(val)
    s = str(val).replace('kg', '').replace('KG', '').strip()
    if not s or s.lower() in ('nan', 'none'):
        return 0.0
    try:
        return float(s)
    except Exception:
        return 0.0


def _to_str(val):
    if val is None:
        return ''
    s = str(val).strip()
    if s.lower() in ('nan', 'none'):
        return ''
    return s


class GroupedResult:
    def __init__(self, rows):
        self._rows = rows

    def __len__(self):
        return len(self._rows)

    def iterrows(self):
        for i, r in enumerate(self._rows):
            yield i, r

    def col_sum(self, col):
        return sum(r.get(col, 0) for r in self._rows
                   if isinstance(r.get(col), (int, float)))

    def col_nunique(self, col):
        return len(set(r.get(col) for r in self._rows))


# ============================================================
# الواجهة الرئيسية
# ============================================================
class ExcelApp(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(orientation='vertical', padding=dp(8),
                         spacing=dp(6), **kwargs)

        self.selected_file = None
        self.grouped_result = None
        self.file_manager_popup = None
        self.file_grid = None
        self._has_gross = False
        self._saf_handler = None
        self._last_saved_path = None

        # العنوان
        title_lbl = Label(
            text=ar('برنامج تجميع بيانات الإكسل'),
            font_name=FONT_NAME, font_size='20sp', bold=True,
            color=C_TITLE, halign='center', valign='middle',
            size_hint_y=None, height=dp(56)
        )
        title_lbl.bind(size=lambda s, *a: setattr(s, 'text_size', s.size))
        self.add_widget(title_lbl)

        # الأزرار
        btn_panel = BoxLayout(
            orientation='horizontal',
            size_hint_y=None, height=dp(56),
            spacing=dp(6)
        )
        self.btn_open = Button(
            text=ar('فتح'), font_name=FONT_NAME, font_size='15sp',
            bold=True, background_normal='',
            background_color=C_BTN_OPEN, color=(1, 1, 1, 1)
        )
        self.btn_open.bind(on_release=self.open_file_chooser)
        btn_panel.add_widget(self.btn_open)

        self.btn_group = Button(
            text=ar('تجميع'), font_name=FONT_NAME, font_size='15sp',
            bold=True, background_normal='',
            background_color=C_BTN_GROUP, color=(1, 1, 1, 1),
            disabled=True
        )
        self.btn_group.bind(on_release=self.start_grouping)
        btn_panel.add_widget(self.btn_group)

        self.btn_save = Button(
            text=ar('حفظ'), font_name=FONT_NAME, font_size='15sp',
            bold=True, background_normal='',
            background_color=C_BTN_SAVE, color=(1, 1, 1, 1),
            disabled=True
        )
        self.btn_save.bind(on_release=self.save_excel)
        btn_panel.add_widget(self.btn_save)

        self.add_widget(btn_panel)

        # الحالة
        self.status = Label(
            text=ar('لم يتم اختيار ملف'),
            font_name=FONT_NAME, font_size='13sp',
            color=(0.35, 0.25, 0.12, 1),
            halign='center', valign='middle',
            size_hint_y=None, height=dp(38)
        )
        self.status.bind(size=lambda s, *a: setattr(s, 'text_size', s.size))
        self.add_widget(self.status)

        # رأس الجدول
        header = GridLayout(cols=6, spacing=dp(1),
                            size_hint_y=None, height=dp(44))
        headers_data = [
            ('م', 0.4), ('الوصف العام', 2.0), ('المنشأ', 1.2),
            ('الكمية', 0.9), ('الوزن القائم', 1.1), ('الوزن الصافي', 1.1),
        ]
        for htext, w in headers_data:
            lbl = Label(
                text=ar(htext), font_name=FONT_NAME, font_size='12sp',
                bold=True, color=C_HEADER_FG, size_hint_x=w,
                halign='center', valign='middle'
            )
            lbl.bind(size=lambda s, *a: setattr(s, 'text_size', s.size))
            header.add_widget(lbl)
        self.add_widget(header)

        # منطقة الجدول
        self.scroll = ScrollView(do_scroll_x=False, do_scroll_y=True)
        self.results_grid = GridLayout(cols=1, spacing=dp(1),
                                       size_hint_y=None, padding=dp(2))
        self.results_grid.bind(
            minimum_height=self.results_grid.setter('height')
        )
        self.scroll.add_widget(self.results_grid)
        self.add_widget(self.scroll)

    # ---------- دوال مساعدة ----------
    def show_info(self, msg):
        popup = Popup(
            title=ar('معلومة'), title_font=FONT_NAME,
            content=Label(text=ar(msg), font_name=FONT_NAME),
            size_hint=(0.85, 0.45)
        )
        popup.open()

    def _show_error(self, msg):
        try:
            self.status.text = ar('حدث خطأ')
            self.status.color = (0.7, 0, 0, 1)
            self.btn_group.disabled = False
        except Exception:
            pass
        popup = Popup(
            title=ar('خطأ'), title_font=FONT_NAME,
            content=Label(text=ar(str(msg)), font_name=FONT_NAME),
            size_hint=(0.88, 0.52)
        )
        popup.open()

    def _scan_file_android(self, path):
        if platform != 'android' or not path:
            return
        try:
            from jnius import autoclass
            PythonActivity = autoclass('org.kivy.android.PythonActivity')
            MediaScannerConnection = autoclass('android.media.MediaScannerConnection')
            context = PythonActivity.mActivity
            MediaScannerConnection.scanFile(context, [path], None, None)
        except Exception as e:
            Logger.warning("MediaScanner failed: %s" % e)

    def _save_workbook_with_fallback(self, wb, preferred_dir, fname):
        candidate_dirs = [preferred_dir]
        app = App.get_running_app()
        if app and getattr(app, 'user_data_dir', None):
            if app.user_data_dir not in candidate_dirs:
                candidate_dirs.append(app.user_data_dir)

        last_err = None
        for d in candidate_dirs:
            try:
                os.makedirs(d, exist_ok=True)
                unique_name = self._get_unique_filename(d, fname)
                out_path = os.path.join(d, unique_name)
                wb.save(out_path)
                self._scan_file_android(out_path)
                if os.path.exists(out_path):
                    return out_path, unique_name, os.path.getsize(out_path)
            except Exception as e:
                last_err = e
                Logger.warning("Save failed in %s: %s" % (d, e))
                continue

        raise last_err if last_err else RuntimeError("تعذر حفظ الملف")

    # ---------- فتح الملفات (SAF أولاً ثم احتياطي المجلد) ----------
    def open_file_chooser(self, instance):
        if platform == 'android':
            if self._launch_android_saf_picker():
                return
        try:
            folder = _get_writable_app_dir()
            self._open_simple_chooser(folder)
        except Exception as e:
            Logger.exception("open_file_chooser error")
            self._show_error(f"خطأ في فتح المجلد: {e}")

    def _launch_android_saf_picker(self):
        try:
            from jnius import autoclass
            from android import activity

            Intent = autoclass('android.content.Intent')
            PythonActivity = autoclass('org.kivy.android.PythonActivity')

            intent = Intent(Intent.ACTION_OPEN_DOCUMENT)
            intent.addCategory(Intent.CATEGORY_OPENABLE)
            intent.setType('application/*')
            intent.putExtra(Intent.EXTRA_MIME_TYPES, [
                'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                'application/vnd.ms-excel',
                'application/vnd.ms-excel.sheet.macroEnabled.12',
                'application/octet-stream',
            ])

            request_code = 9001

            def _on_result(req_code, result_code, data):
                if req_code != request_code:
                    return
                try:
                    activity.unbind(on_activity_result=_on_result)
                except Exception:
                    pass
                self._saf_handler = None

                RESULT_OK = -1
                if result_code != RESULT_OK or data is None:
                    return

                uri = data.getData()
                if uri is None:
                    Clock.schedule_once(
                        lambda dt: self._show_error("لم يتم استلام رابط الملف من النظام")
                    )
                    return

                threading.Thread(
                    target=self._import_android_uri,
                    args=(uri,),
                    daemon=True
                ).start()

            self._saf_handler = _on_result
            activity.bind(on_activity_result=_on_result)
            PythonActivity.mActivity.startActivityForResult(intent, request_code)
            return True
        except Exception as e:
            Logger.warning("SAF picker fallback to simple chooser: %s" % e)
            return False

    def _import_android_uri(self, uri):
        try:
            from jnius import autoclass

            PythonActivity = autoclass('org.kivy.android.PythonActivity')
            OpenableColumns = autoclass('android.provider.OpenableColumns')
            context = PythonActivity.mActivity
            resolver = context.getContentResolver()

            display_name = 'imported.xlsx'
            cursor = None
            try:
                projection = [OpenableColumns.DISPLAY_NAME]
                cursor = resolver.query(uri, projection, None, None, None)
                if cursor is not None and cursor.moveToFirst():
                    idx = cursor.getColumnIndex(OpenableColumns.DISPLAY_NAME)
                    if idx >= 0:
                        val = cursor.getString(idx)
                        if val:
                            display_name = str(val)
            except Exception as qe:
                Logger.warning("SAF query warning: %s" % qe)
            finally:
                if cursor is not None:
                    try:
                        cursor.close()
                    except Exception:
                        pass

            # تنظيف اسم الملف من أي مسارات أو رموز قد تسبب مشاكل
            display_name = os.path.basename(display_name.replace('\\', '/'))
            display_name = re.sub(r'[<>:"/\\|?*]', '_', display_name).strip()
            if not display_name:
                display_name = 'imported.xlsx'
            if not display_name.lower().endswith(('.xlsx', '.xls', '.xlsm')):
                display_name += '.xlsx'

            app = App.get_running_app()
            cache_dir = (
                app.user_data_dir
                if app and getattr(app, 'user_data_dir', None)
                else _get_writable_app_dir()
            )
            import_dir = os.path.join(cache_dir, 'imported_excel')
            os.makedirs(import_dir, exist_ok=True)
            local_path = os.path.join(import_dir, display_name)

            input_stream = resolver.openInputStream(uri)
            if input_stream is None:
                raise RuntimeError("تعذر فتح تيار القراءة للملف المختار")

            try:
                with open(local_path, 'wb') as out_f:
                    buf = bytearray(16384)
                    while True:
                        read_len = input_stream.read(buf)
                        if read_len is None or read_len < 0:
                            break
                        if read_len > 0:
                            out_f.write(bytes(buf[:read_len]))
            finally:
                try:
                    input_stream.close()
                except Exception:
                    pass

            if not os.path.exists(local_path) or os.path.getsize(local_path) == 0:
                raise RuntimeError("الملف المنسوخ فارغ أو غير موجود")

            Clock.schedule_once(lambda dt: self.select_excel_file(local_path))
        except Exception as e:
            Logger.exception("SAF import failed")
            err_msg = f"تعذر استيراد الملف من الذاكرة الخارجية:\n{e}"
            Clock.schedule_once(lambda dt, m=err_msg: self._show_error(m))


    def _open_simple_chooser(self, path):
        content = BoxLayout(orientation='vertical',
                            spacing=dp(10), padding=dp(10))
        content.add_widget(Label(
            text=ar(f'اختر ملف Excel من: {path}'),
            font_name=FONT_NAME, font_size='14sp', bold=True,
            size_hint_y=None, height=dp(50)
        ))
        grid = GridLayout(cols=1, spacing=dp(4),
                          size_hint_y=None, padding=dp(4))
        grid.bind(minimum_height=grid.setter('height'))

        try:
            if not os.path.exists(path):
                os.makedirs(path, exist_ok=True)
            items = sorted(os.listdir(path))
            excel_files = [i for i in items if i.lower().endswith(('.xlsx', '.xls', '.xlsm'))]

            if not excel_files:
                grid.add_widget(Label(
                    text=ar('لا توجد ملفات Excel في هذا المجلد\nقم بنقل ملف الإكسل إلى:\n' + path),
                    font_name=FONT_NAME, size_hint_y=None, height=dp(120),
                    halign='center', valign='middle',
                    text_size=(dp(300), None)
                ))
            else:
                for item in excel_files:
                    full = os.path.join(path, item)
                    btn = Button(
                        text=ar(item), size_hint_y=None, height=dp(52),
                        font_name=FONT_NAME,
                        background_normal='',
                        background_color=(0.18, 0.55, 0.34, 1)
                    )
                    btn.bind(on_press=lambda x, p=full: self.select_excel_file(p))
                    grid.add_widget(btn)
        except Exception as e:
            Logger.warning("listdir error: %s" % e)
            grid.add_widget(Label(
                text=ar(f'تعذر قراءة المجلد:\n{e}'),
                font_name=FONT_NAME, size_hint_y=None, height=dp(100),
                halign='center', valign='middle'
            ))

        scroll = ScrollView()
        scroll.add_widget(grid)
        content.add_widget(scroll)

        close_btn = Button(
            text=ar('إغلاق'), size_hint_y=None, height=dp(45),
            font_name=FONT_NAME,
            background_normal='',
            background_color=(0.75, 0.2, 0.2, 1)
        )
        content.add_widget(close_btn)

        self.file_manager_popup = Popup(
            title='', content=content,
            size_hint=(0.92, 0.8), separator_height=0
        )
        close_btn.bind(on_press=self.file_manager_popup.dismiss)
        self.file_manager_popup.open()

    def select_excel_file(self, path):
        self.selected_file = path
        self.status.text = ar(f'الملف: {os.path.basename(path)}')
        self.status.color = (0.20, 0.45, 0.18, 1)
        self.btn_group.disabled = False
        if self.file_manager_popup:
            self.file_manager_popup.dismiss()
        self.show_info(f"تم اختيار: {os.path.basename(path)}")

    # ---------- اسم فريد ----------
    def _get_unique_filename(self, directory, base_name):
        name_part, ext_part = os.path.splitext(base_name)
        if not ext_part:
            ext_part = '.xlsx'
        candidate = os.path.join(directory, base_name)
        if not os.path.exists(candidate):
            return base_name
        counter = 1
        while True:
            new_name = f"{name_part} ({counter}){ext_part}"
            candidate = os.path.join(directory, new_name)
            if not os.path.exists(candidate):
                return new_name
            counter += 1

    # ---------- التجميع ----------
    def start_grouping(self, instance):
        if not self.selected_file:
            return
        self.status.text = ar('جارٍ المعالجة...')
        self.status.color = (0.69, 0.42, 0, 1)
        self.btn_group.disabled = True
        threading.Thread(target=self._process_file, daemon=True).start()

    def _process_file(self):
        try:
            from openpyxl import load_workbook

            wb = load_workbook(self.selected_file, data_only=True,
                               read_only=True)
            ws = wb.active

            header_vals = []
            for cell in ws[1]:
                header_vals.append(_to_str(cell.value))
            col_map = {name: idx for idx, name in enumerate(header_vals)
                       if name}

            missing = [c for c in BASE_REQUIRED_COLUMNS
                       if c not in col_map]
            if missing:
                wb.close()
                Clock.schedule_once(
                    lambda dt: self._show_error(
                        "أعمدة مفقودة:\n" + "\n".join(missing))
                )
                return

            has_gross = 'Gross weight' in col_map
            self._has_gross = has_gross

            idx_desc = col_map['Description']
            idx_origin = col_map['Country of Origin']
            idx_qty = col_map['Packing qty.']
            idx_net = col_map['Net weight']
            idx_gross = col_map.get('Gross weight', -1)

            groups = {}
            for row in ws.iter_rows(min_row=2, values_only=True):
                if row is None:
                    continue
                max_idx = max(idx_desc, idx_origin, idx_qty, idx_net,
                              idx_gross if idx_gross >= 0 else 0)
                if len(row) <= max_idx:
                    continue
                desc = _to_str(row[idx_desc])
                origin = _to_str(row[idx_origin])
                if not desc or not origin:
                    continue
                qty = _to_float(row[idx_qty])
                net = _to_float(row[idx_net])
                gross = (_to_float(row[idx_gross])
                         if idx_gross >= 0 else 0.0)

                general = extract_general_name(desc)
                key = (general, origin)

                if key not in groups:
                    groups[key] = {'qty': 0.0, 'net': 0.0, 'gross': 0.0}
                groups[key]['qty'] += qty
                groups[key]['net'] += net
                groups[key]['gross'] += gross

            wb.close()

            rows_list = []
            for (general, origin), vals in groups.items():
                rows_list.append({
                    'General_Name': general,
                    'Country of Origin': origin,
                    'Packing qty.': vals['qty'],
                    'Net weight': vals['net'],
                    'Gross weight': vals['gross'],
                    'Full_Description': f'قطع غيار سيارات - {general}',
                })

            rows_list.sort(key=lambda r: r['Net weight'], reverse=True)

            grouped = GroupedResult(rows_list)
            self.grouped_result = grouped
            Clock.schedule_once(lambda dt: self._display_results(grouped))

        except Exception as e:
            Logger.exception("process_file error")
            Clock.schedule_once(lambda dt: self._show_error(f"خطأ:\n{e}"))

    # ---------- العرض ----------
    def _display_results(self, grouped):
        try:
            self.results_grid.clear_widgets()
            has_gross = self._has_gross

            row_num = 1
            toggle = 0
            for _, row in grouped.iterrows():
                bg = C_ROW2 if toggle % 2 == 1 else C_ROW1
                g_str = f'{row["Gross weight"]:,.2f}' if has_gross else '-'
                self.results_grid.add_widget(
                    self._make_row(
                        [str(row_num), ar(row['Full_Description']),
                         ar(row['Country of Origin']),
                         f'{row["Packing qty."]:,.2f}', g_str,
                         f'{row["Net weight"]:,.2f}'],
                        bg, (0, 0, 0, 1), 46, False
                    )
                )
                toggle += 1
                row_num += 1

            g_total = (f'{grouped.col_sum("Gross weight"):,.2f}'
                       if has_gross else '-')
            self.results_grid.add_widget(
                self._make_row(
                    ['', ar('الإجمالي العام'), '',
                     f'{grouped.col_sum("Packing qty."):,.2f}',
                     g_total,
                     f'{grouped.col_sum("Net weight"):,.2f}'],
                    C_GRAND_BG, C_GRAND_FG, 52, True
                )
            )

            self.status.text = ar(f'تم التجميع: {len(grouped)} سجل')
            self.status.color = (0.18, 0.55, 0.34, 1)
            self.btn_group.disabled = False
            self.btn_save.disabled = False

        except Exception as e:
            Logger.exception("display_results error")
            self._show_error(f"خطأ في العرض:\n{e}")

    def _make_row(self, cells, bg_color, fg_color, height, bold):
        row = GridLayout(cols=6, spacing=dp(1),
                         size_hint_y=None, height=dp(height))
        widths = [0.4, 2.0, 1.2, 0.9, 1.1, 1.1]
        for cell_text, w in zip(cells, widths):
            lbl = Label(
                text=str(cell_text), font_name=FONT_NAME,
                font_size='11sp', bold=bold, color=fg_color,
                size_hint_x=w, halign='center', valign='middle'
            )
            lbl.bind(size=lambda s, *a: setattr(s, 'text_size', s.size))
            row.add_widget(lbl)
        return row

    # ---------- الحفظ ----------
    def save_excel(self, instance):
        if self.grouped_result is None:
            return

        APP_DIR = _get_writable_app_dir()

        if self.selected_file:
            _default_name = os.path.basename(self.selected_file)
            if not _default_name.lower().endswith('.xlsx'):
                _default_name = os.path.splitext(_default_name)[0] + '.xlsx'
        else:
            _default_name = 'grouped_results.xlsx'

        _preview_name = self._get_unique_filename(APP_DIR, _default_name)

        content = BoxLayout(orientation='vertical', spacing=dp(10),
                            padding=dp(15))
        content.add_widget(Label(
            text=ar('حفظ النتائج'),
            font_name=FONT_NAME, font_size='16sp', bold=True,
            color=(0.28, 0.18, 0.08, 1),
            size_hint_y=None, height=dp(38)
        ))

        dir_lbl = Label(
            text=ar(f'المجلد: {APP_DIR}'),
            font_name=FONT_NAME, font_size='11sp',
            color=(0.35, 0.30, 0.20, 1),
            size_hint_y=None, height=dp(30),
            halign='center', valign='middle'
        )
        dir_lbl.bind(size=lambda s, *a: setattr(s, 'text_size', s.size))
        content.add_widget(dir_lbl)

        content.add_widget(Label(
            text=ar('اسم الملف:'),
            font_name=FONT_NAME, font_size='13sp', bold=True,
            color=(0.28, 0.18, 0.08, 1),
            size_hint_y=None, height=dp(26),
            halign='center', valign='middle'
        ))

        filename_input = TextInput(
            text=_preview_name, font_name=FONT_NAME,
            size_hint_y=None, height=dp(45),
            multiline=False, halign='center'
        )
        content.add_widget(filename_input)

        btns = BoxLayout(size_hint_y=None, height=dp(55), spacing=dp(10))
        b_ok = Button(
            text=ar('حفظ'), font_name=FONT_NAME,
            font_size='15sp', bold=True,
            background_normal='', background_color=C_BTN_SAVE
        )
        b_cancel = Button(
            text=ar('إلغاء'), font_name=FONT_NAME,
            font_size='15sp', bold=True,
            background_normal='', background_color=C_BTN_CANCEL
        )
        btns.add_widget(b_ok)
        btns.add_widget(b_cancel)
        content.add_widget(btns)

        popup = Popup(
            title='', title_font=FONT_NAME,
            content=content, size_hint=(0.92, 0.55),
            auto_dismiss=False
        )

        def do_save(inst):
            try:
                from openpyxl import Workbook
                from openpyxl.styles import (
                    Border, Side, Font, PatternFill, Alignment
                )

                fname = filename_input.text.strip() or _default_name
                if not fname.lower().endswith('.xlsx'):
                    fname += '.xlsx'

                rows_data = []
                grouped = self.grouped_result
                has_gross = self._has_gross
                row_num = 1
                for _, row in grouped.iterrows():
                    g_val = (round(row['Gross weight'], 2)
                             if has_gross else '-')
                    rows_data.append({
                        'type': 'record',
                        'values': [row_num, row['Full_Description'],
                                   row['Country of Origin'],
                                   round(row['Packing qty.'], 2),
                                   g_val,
                                   round(row['Net weight'], 2)]
                    })
                    row_num += 1

                g_total = (round(grouped.col_sum('Gross weight'), 2)
                           if has_gross else '-')
                rows_data.append({
                    'type': 'grand',
                    'values': ['', 'الإجمالي العام', '',
                               round(grouped.col_sum('Packing qty.'), 2),
                               g_total,
                               round(grouped.col_sum('Net weight'), 2)]
                })

                wb = Workbook()
                ws = wb.active
                ws.title = 'النتائج'
                ws.sheet_view.rightToLeft = True

                thin = Border(
                    left=Side(style='thin', color='BBBBBB'),
                    right=Side(style='thin', color='BBBBBB'),
                    top=Side(style='thin', color='BBBBBB'),
                    bottom=Side(style='thin', color='BBBBBB'),
                )
                hf = Font(name='Arial', size=12, bold=True, color='FFFFFF')
                hfill = PatternFill('solid', fgColor='1F3B6B')
                ha = Alignment(horizontal='center', vertical='center')
                rf = Font(name='Arial', size=11)
                rf1 = PatternFill('solid', fgColor='FFFFFF')
                rf2 = PatternFill('solid', fgColor='F5F5F7')
                ra = Alignment(horizontal='center', vertical='center')
                gf = Font(name='Arial', size=12, bold=True, color='FFFFFF')
                gfill = PatternFill('solid', fgColor='C99A17')
                ga = Alignment(horizontal='center', vertical='center')

                headers = ['م', 'الوصف العام', 'المنشأ',
                           'الكمية', 'الوزن القائم', 'الوزن الصافي']
                ws.append(headers)
                for ci in range(1, 7):
                    c = ws.cell(row=1, column=ci)
                    c.font = hf
                    c.fill = hfill
                    c.alignment = ha
                    c.border = thin

                row_idx = 2
                alt = 0
                for rd in rows_data:
                    ws.append(rd['values'])
                    rtype = rd['type']
                    for ci in range(1, 7):
                        c = ws.cell(row=row_idx, column=ci)
                        if rtype == 'record':
                            c.font = rf
                            c.fill = rf1 if alt % 2 == 0 else rf2
                            c.alignment = ra
                            c.border = thin
                            if ci >= 4 and isinstance(c.value, (int, float)):
                                c.number_format = '#,##0.00'
                        elif rtype == 'grand':
                            c.font = gf
                            c.fill = gfill
                            c.alignment = ga
                            c.border = thin
                            if ci >= 4 and isinstance(c.value, (int, float)):
                                c.number_format = '#,##0.00'
                    if rtype == 'record':
                        alt += 1
                    else:
                        alt = 0
                    row_idx += 1

                ws.column_dimensions['A'].width = 6
                ws.column_dimensions['B'].width = 25
                ws.column_dimensions['C'].width = 18
                ws.column_dimensions['D'].width = 14
                ws.column_dimensions['E'].width = 16
                ws.column_dimensions['F'].width = 16
                ws.row_dimensions[1].height = 30
                for i in range(2, row_idx):
                    rtype = rows_data[i - 2]['type']
                    if rtype == 'grand':
                        ws.row_dimensions[i].height = 32
                    else:
                        ws.row_dimensions[i].height = 24
                ws.freeze_panes = 'A2'

                out_path, final_name, file_size = self._save_workbook_with_fallback(
                    wb, APP_DIR, fname
                )
                self._last_saved_path = out_path

                self.status.text = ar(f'تم الحفظ: {final_name}')
                self.status.color = (0.18, 0.55, 0.34, 1)
                popup.dismiss()
                self.show_info(
                    f"تم الحفظ ({file_size} بايت)\nالمسار:\n{out_path}"
                )

            except Exception as e:
                Logger.exception("save error")
                self._show_error(f"خطأ في الحفظ:\n{e}")

        b_ok.bind(on_release=do_save)
        b_cancel.bind(on_release=lambda x: popup.dismiss())
        popup.open()


# ============================================================
# التطبيق
# ============================================================
class ExcelGroupingApp(App):
    def build(self):
        self.title = ar('تجميع الإكسل')
        if platform == 'android':
            try:
                from android.permissions import request_permissions, Permission
                request_permissions([
                    Permission.READ_EXTERNAL_STORAGE,
                    Permission.WRITE_EXTERNAL_STORAGE,
                ])
            except Exception as e:
                Logger.warning("Permission request failed: %s" % e)
        try:
            return ExcelApp()
        except Exception:
            Logger.exception("Build failed")
            box = BoxLayout(orientation='vertical', padding=dp(20))
            box.add_widget(Label(
                text='خطأ في التهيئة',
                font_name='Roboto', font_size='20sp',
                color=(1, 0, 0, 1)
            ))
            return box


if __name__ == '__main__':
    ExcelGroupingApp().run()
