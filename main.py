# -*- coding: utf-8 -*-
"""
برنامج تجميع بيانات الإكسل — واجهة Kivy
النسخة المُصحّحة 100% — بدون pandas (openpyxl فقط)
"""

import os
import re
import threading
from kivy.app import App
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
from kivy.graphics import Color, Rectangle
from kivy.utils import platform

import arabic_reshaper
from bidi.algorithm import get_display


# ============================================================
# الخط العربي
# ============================================================
def _get_font_path():
    candidates = []
    try:
        candidates.append(os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            'fonts', 'Amiri-Regular.ttf'))
    except Exception:
        pass
    if platform == 'android':
        try:
            candidates.append('/data/data/org.example.excelgrouping/files/app/fonts/Amiri-Regular.ttf')
        except Exception:
            pass
    candidates.append('/storage/emulated/0/fonts/Amiri-Regular.ttf')
    for c in candidates:
        if os.path.exists(c):
            return c
    return None


ARABIC_FONT_PATH = _get_font_path()

FONT_NAME = 'Roboto'
if ARABIC_FONT_PATH:
    try:
        LabelBase.register(name='Arabic', fn_regular=ARABIC_FONT_PATH)
        FONT_NAME = 'Arabic'
        print("✔ تم تحميل الخط العربي:", ARABIC_FONT_PATH)
    except Exception as e:
        print("⚠ فشل تسجيل الخط:", e)
else:
    print("⚠ ملف الخط غير موجود")


def ar(text):
    if text is None:
        return ""
    text = str(text)
    if not text.strip():
        return text
    try:
        return get_display(arabic_reshaper.reshape(text))
    except Exception:
        return text


def _get_writable_app_dir():
    """مجلد قابل للكتابة على Android"""
    if platform == 'android':
        try:
            from android.storage import primary_external_storage_path
            base = primary_external_storage_path()
            d = os.path.join(base, 'ExcelGrouping')
        except Exception:
            d = '/storage/emulated/0/ExcelGrouping'
    else:
        d = os.path.dirname(os.path.abspath(__file__))
    try:
        os.makedirs(d, exist_ok=True)
    except Exception:
        d = '/storage/emulated/0'
    return d


BASE_REQUIRED_COLUMNS = [
    'Packing qty.', 'Description', 'Country of Origin', 'Net weight'
]


# ============================================================
# لوحة الألوان
# ============================================================
C_BG_APP       = (0.96, 0.94, 0.88, 1)
C_PANEL        = (0.91, 0.87, 0.78, 1)
C_BORDER       = (0.45, 0.35, 0.20, 1)
C_TITLE        = (0.28, 0.18, 0.08, 1)
C_TITLE_BG     = (0.85, 0.78, 0.62, 1)

C_BTN_OPEN     = (0.36, 0.50, 0.32, 1)
C_BTN_GROUP    = (0.32, 0.42, 0.58, 1)
C_BTN_SAVE     = (0.62, 0.47, 0.18, 1)
C_BTN_CANCEL   = (0.55, 0.28, 0.24, 1)

C_HEADER_BG    = (0.28, 0.20, 0.10, 1)
C_HEADER_FG    = (0.98, 0.93, 0.78, 1)

C_GRAND_BG     = (0.72, 0.55, 0.20, 1)
C_GRAND_FG     = (1, 1, 1, 1)
C_ROW1         = (0.98, 0.96, 0.90, 1)
C_ROW2         = (0.92, 0.89, 0.82, 1)
C_SEP          = (0.75, 0.68, 0.55, 1)


# ============================================================
# clean_text
# ============================================================
def clean_text(text):
    if not text:
        return ""
    text = str(text).strip()
    text = text.replace('Â', ' ').replace('\xa0', ' ')
    text = text.replace('\u00a0', ' ').replace('\u200f', '')
    text = text.replace('\u200e', '').replace('ï»¿', '')
    text = re.sub(r'[;；,،，、:：。\-_\t\n]', ' ', text)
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
    text = re.sub(r'\s+', ' ', text).strip()
    return text


# ============================================================
# PRIORITY_KEYWORDS + KEYWORDS (مختصر للوضوح - استبدلها بقائمتك الكاملة)
# ============================================================
# ⚠️ مهم: استبدل القائمتين أدناه بنسختهما الكاملة من كودك الأصلي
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
        regex = r'(?<![A-Z0-9])' + re.escape(pattern) + r'(?![A-Z0-9])'
        if re.search(regex, text):
            return group_name
    for pattern, group_name in KEYWORDS:
        regex = r'(?<![A-Z0-9])' + re.escape(pattern) + r'(?![A-Z0-9])'
        if re.search(regex, text):
            return group_name
    return "متنوعات"


# ============================================================
# دوال مساعدة للقراءة من Excel (بدون pandas)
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


# ============================================================
# ClassicButton / ClassicPanel / TableRow
# ============================================================
class ClassicButton(Button):
    def __init__(self, bg_color=(0.5, 0.5, 0.5, 1), **kwargs):
        kwargs.setdefault('background_normal', '')
        kwargs.setdefault('background_down', '')
        kwargs.setdefault('background_color', (0, 0, 0, 0))
        kwargs.setdefault('color', (1, 1, 1, 1))
        super().__init__(**kwargs)
        with self.canvas.before:
            Color(0.25, 0.18, 0.08, 0.35)
            self._shadow = Rectangle(pos=(self.x + dp(2), self.y - dp(2)),
                                     size=self.size)
            Color(0.85, 0.75, 0.45, 1)
            self._border = Rectangle(pos=self.pos, size=self.size)
            Color(*bg_color)
            self._bg = Rectangle(
                pos=(self.x + dp(2), self.y + dp(2)),
                size=(self.width - dp(4), self.height - dp(4))
            )
        self.bind(pos=self._update, size=self._update)

    def _update(self, *args):
        self._shadow.pos = (self.x + dp(2), self.y - dp(2))
        self._shadow.size = self.size
        self._border.pos = self.pos
        self._border.size = self.size
        self._bg.pos = (self.x + dp(2), self.y + dp(2))
        self._bg.size = (self.width - dp(4), self.height - dp(4))


class ClassicPanel(BoxLayout):
    def __init__(self, bg_color=(0.91, 0.87, 0.78, 1), **kwargs):
        super().__init__(**kwargs)
        with self.canvas.before:
            Color(*C_BORDER)
            self._border = Rectangle(pos=self.pos, size=self.size)
            Color(*bg_color)
            self._bg = Rectangle(
                pos=(self.x + dp(1), self.y + dp(1)),
                size=(self.width - dp(2), self.height - dp(2))
            )
        self.bind(pos=self._update, size=self._update)

    def _update(self, *args):
        self._border.pos = self.pos
        self._border.size = self.size
        self._bg.pos = (self.x + dp(1), self.y + dp(1))
        self._bg.size = (self.width - dp(2), self.height - dp(2))


class TableRow(GridLayout):
    def __init__(self, cells, bg_color, fg_color=(0, 0, 0, 1),
                 height=50, bold=False, **kwargs):
        super().__init__(cols=6, spacing=dp(1),
                         size_hint_y=None, height=dp(height),
                         padding=(dp(2), dp(1)), **kwargs)
        with self.canvas.before:
            Color(*bg_color)
            self.rect = Rectangle(pos=self.pos, size=self.size)
        self.bind(
            pos=lambda s, *a: setattr(self.rect, 'pos', s.pos),
            size=lambda s, *a: setattr(self.rect, 'size', s.size)
        )
        widths = [0.4, 2.0, 1.2, 0.9, 1.1, 1.1]
        for cell_text, w in zip(cells, widths):
            lbl = Label(
                text=str(cell_text), font_name=FONT_NAME,
                font_size='12sp', bold=bold, color=fg_color,
                size_hint_x=w, halign='center', valign='middle'
            )
            lbl.bind(size=lambda s, *a: setattr(s, 'text_size', s.size))
            self.add_widget(lbl)


# ============================================================
# بنية بيانات خفيفة تُحاكي DataFrame
# ============================================================
class GroupedResult:
    """تحاكي DataFrame مع الواجهة المستخدمة في الكود."""
    def __init__(self, rows):
        self._rows = rows

    def __len__(self):
        return len(self._rows)

    def iterrows(self):
        for i, r in enumerate(self._rows):
            yield i, r

    def col_values(self, col):
        return [r.get(col) for r in self._rows]

    def col_sum(self, col):
        total = 0.0
        for r in self._rows:
            v = r.get(col)
            if isinstance(v, (int, float)):
                total += v
        return total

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

        with self.canvas.before:
            Color(*C_BG_APP)
            self._bg_rect = Rectangle(pos=self.pos, size=self.size)
        self.bind(
            pos=lambda s, *a: setattr(self._bg_rect, 'pos', s.pos),
            size=lambda s, *a: setattr(self._bg_rect, 'size', s.size)
        )

        # ===== العنوان =====
        title_panel = ClassicPanel(
            orientation='vertical',
            size_hint_y=None, height=dp(60),
            padding=dp(4), spacing=0,
            bg_color=C_TITLE_BG
        )
        title_lbl = Label(
            text=ar('✦  برنامج تجميع بيانات الإكسل  ✦'),
            font_name=FONT_NAME, font_size='19sp', bold=True,
            color=C_TITLE, halign='center', valign='middle'
        )
        title_lbl.bind(size=lambda s, *a: setattr(s, 'text_size', s.size))
        title_panel.add_widget(title_lbl)
        self.add_widget(title_panel)

        # ===== الأزرار =====
        btn_panel = ClassicPanel(
            orientation='horizontal',
            size_hint_y=None, height=dp(56),
            padding=dp(6), spacing=dp(6)
        )
        self.btn_open = ClassicButton(
            text=ar('📂  فتح'), font_name=FONT_NAME, font_size='14sp',
            bold=True, bg_color=C_BTN_OPEN
        )
        self.btn_open.bind(on_release=self.open_file_chooser)
        btn_panel.add_widget(self.btn_open)

        self.btn_group = ClassicButton(
            text=ar('📊  تجميع'), font_name=FONT_NAME, font_size='14sp',
            bold=True, bg_color=C_BTN_GROUP, disabled=True
        )
        self.btn_group.bind(on_release=self.start_grouping)
        btn_panel.add_widget(self.btn_group)

        self.btn_save = ClassicButton(
            text=ar('💾  حفظ'), font_name=FONT_NAME, font_size='14sp',
            bold=True, bg_color=C_BTN_SAVE, disabled=True
        )
        self.btn_save.bind(on_release=self.save_excel)
        btn_panel.add_widget(self.btn_save)
        self.add_widget(btn_panel)

        # ===== الحالة =====
        status_panel = ClassicPanel(
            orientation='vertical',
            size_hint_y=None, height=dp(38),
            padding=(dp(8), dp(4)),
            bg_color=(0.98, 0.96, 0.90, 1)
        )
        self.status = Label(
            text=ar('لم يتم اختيار ملف'), font_name=FONT_NAME,
            font_size='12sp', color=(0.35, 0.25, 0.12, 1),
            halign='center', valign='middle'
        )
        self.status.bind(size=lambda s, *a: setattr(s, 'text_size', s.size))
        status_panel.add_widget(self.status)
        self.add_widget(status_panel)

        # ===== رأس الجدول =====
        header_panel = BoxLayout(orientation='vertical',
                                  size_hint_y=None, height=dp(54))
        header = GridLayout(cols=6, spacing=dp(1),
                            padding=dp(1), size_hint_y=1)
        with header.canvas.before:
            Color(0.85, 0.75, 0.45, 1)
            self._hdr_border = Rectangle(pos=header.pos, size=header.size)
            Color(*C_HEADER_BG)
            self._hdr_bg = Rectangle(
                pos=(header.x + dp(1), header.y + dp(1)),
                size=(header.width - dp(2), header.height - dp(2))
            )
        header.bind(
            pos=lambda s, *a: (
                setattr(self._hdr_border, 'pos', s.pos),
                setattr(self._hdr_border, 'size', s.size),
                setattr(self._hdr_bg, 'pos', (s.x + dp(1), s.y + dp(1))),
                setattr(self._hdr_bg, 'size',
                        (s.width - dp(2), s.height - dp(2)))
            ),
            size=lambda s, *a: (
                setattr(self._hdr_border, 'size', s.size),
                setattr(self._hdr_bg, 'size',
                        (s.width - dp(2), s.height - dp(2)))
            )
        )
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
        header_panel.add_widget(header)
        self.add_widget(header_panel)

        # ===== منطقة الجدول =====
        table_panel = ClassicPanel(
            orientation='vertical',
            padding=dp(2),
            bg_color=(0.98, 0.96, 0.90, 1)
        )
        self.scroll = ScrollView(do_scroll_x=False, do_scroll_y=True)
        self.results_grid = GridLayout(cols=1, spacing=dp(1),
                                        size_hint_y=None, padding=dp(2))
        self.results_grid.bind(
            minimum_height=self.results_grid.setter('height')
        )
        self.scroll.add_widget(self.results_grid)
        table_panel.add_widget(self.scroll)
        self.add_widget(table_panel)

        # ===== زر العودة =====
        back_bar = BoxLayout(
            orientation='horizontal',
            size_hint_y=None, height=dp(45),
            padding=[dp(5), dp(5)]
        )
        back_btn = Button(
            text=ar('← العودة للرئيسية'),
            font_name=FONT_NAME, font_size='14sp',
            size_hint_x=None, width=dp(170),
            background_normal='',
            background_color=(0.2, 0.45, 0.75, 1),
            color=(1, 1, 1, 1), bold=True
        )
        back_btn.bind(on_release=self.go_back_to_launcher)
        back_bar.add_widget(back_btn)
        self.add_widget(back_bar)

    # ============================================================
    # دوال مساعدة
    # ============================================================
    def get_arabic_text(self, text, max_length=None):
        if max_length and len(str(text)) > max_length:
            text = str(text)[:max_length] + '...'
        return ar(text)

    def get_font_name(self):
        return FONT_NAME

    def show_info(self, msg):
        popup = Popup(
            title=ar('معلومة'), title_font=FONT_NAME,
            content=Label(text=ar(msg), font_name=FONT_NAME),
            size_hint=(0.8, 0.4)
        )
        popup.open()

    def show_success(self, msg):
        popup = Popup(
            title=ar('نجاح'), title_font=FONT_NAME,
            content=Label(text=ar(msg), font_name=FONT_NAME,
                          color=(0.15, 0.55, 0.25, 1)),
            size_hint=(0.8, 0.4)
        )
        popup.open()

    def show_error(self, msg):
        self._show_error(msg)

    def _show_error(self, msg):
        self.status.text = ar('❌ حدث خطأ')
        self.status.color = (0.7, 0, 0, 1)
        self.btn_group.disabled = False
        popup = Popup(
            title=ar('خطأ'), title_font=FONT_NAME,
            content=Label(text=ar(msg), font_name=FONT_NAME),
            size_hint=(0.85, 0.5)
        )
        popup.open()

    def _find_sd_card_path(self):
        candidates = ['/storage/3665-6534', '/storage/emulated/1',
                      '/storage/sdcard1']
        try:
            import glob
            candidates += glob.glob('/storage/[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}')
        except Exception:
            pass
        for c in candidates:
            if os.path.exists(c) and c != '/storage/emulated/0':
                return c
        return '/storage/emulated/1'

    def go_back_to_launcher(self, instance=None):
        try:
            if 'launcher_go_back' in globals():
                launcher_go_back()
            else:
                print("⚠️ دالة العودة غير متوفرة")
        except Exception as e:
            print(f"❌ خطأ في العودة: {e}")

    # ============================================================
    # مدير الملفات
    # ============================================================
    def open_file_chooser(self, instance):
        try:
            if self.file_manager_popup:
                self.file_manager_popup.dismiss()

            sd_card_path = self._find_sd_card_path()
            internal_storage = '/storage/emulated/0'
            start_path = (internal_storage if os.path.exists(internal_storage)
                          else os.path.expanduser('~'))

            content = BoxLayout(orientation='vertical',
                                spacing=dp(10), padding=dp(15))
            title_label = Label(
                text=self.get_arabic_text("📁 تصفح واختيار ملف الـ Excel"),
                font_name=self.get_font_name(), font_size='18sp', bold=True,
                color=(0.12, 0.33, 0.6, 1), size_hint_y=None, height=dp(40)
            )
            content.add_widget(title_label)

            memory_box = BoxLayout(orientation='horizontal',
                                   size_hint_y=None, height=dp(50),
                                   spacing=dp(10))
            int_btn = Button(
                text=self.get_arabic_text("📱 الذاكرة الداخلية"),
                font_name=self.get_font_name(), font_size='14sp', bold=True,
                background_normal='', background_color=(0.12, 0.45, 0.7, 1)
            )
            ext_btn = Button(
                text=self.get_arabic_text("💾 الذاكرة الخارجية"),
                font_name=self.get_font_name(), font_size='14sp', bold=True,
                background_normal='', background_color=(0.14, 0.55, 0.45, 1)
            )

            int_btn.bind(on_press=lambda x: self.refresh_file_browser(
                internal_storage))
            ext_btn.bind(on_press=lambda x: (
                self.refresh_file_browser(sd_card_path)
                if os.path.exists(sd_card_path)
                else self.show_info("الذاكرة الخارجية غير متصلة أو غير متاحة")
            ))

            memory_box.add_widget(int_btn)
            memory_box.add_widget(ext_btn)
            content.add_widget(memory_box)

            self.file_grid = GridLayout(cols=1, spacing=dp(6),
                                        size_hint_y=None, padding=dp(4))
            self.file_grid.bind(
                minimum_height=self.file_grid.setter('height'))
            self.populate_excel_file_list(self.file_grid, start_path)

            scroll_view = ScrollView(size_hint=(1, 0.75))
            scroll_view.add_widget(self.file_grid)
            content.add_widget(scroll_view)

            close_btn = Button(
                text=self.get_arabic_text("إغلاق النافذة"),
                size_hint_y=None, height=dp(48),
                font_name=self.get_font_name(),
                background_normal='', background_color=(0.75, 0.2, 0.2, 1)
            )
            content.add_widget(close_btn)

            self.file_manager_popup = Popup(
                title='', content=content,
                size_hint=(0.95, 0.9), separator_height=0
            )
            close_btn.bind(on_press=self.file_manager_popup.dismiss)
            self.file_manager_popup.open()

        except Exception as e:
            self._show_error(f"خطأ في فتح المتصفح: {e}")

    def populate_excel_file_list(self, layout, path):
        layout.clear_widgets()
        font_name = self.get_font_name()
        if not os.path.exists(path):
            return

        if path != '/' and os.path.dirname(path) != path:
            back_btn = Button(
                text=self.get_arabic_text("↩ العودة للمجلد السابق"),
                size_hint_y=None, height=dp(48),
                font_name=font_name,
                background_normal='',
                background_color=(0.3, 0.35, 0.4, 1)
            )
            back_btn.bind(
                on_press=lambda x: self.populate_excel_file_list(
                    layout, os.path.dirname(path))
            )
            layout.add_widget(back_btn)

        try:
            for item in sorted(os.listdir(path), key=lambda s: s.lower()):
                full_path = os.path.join(path, item)
                try:
                    is_dir = os.path.isdir(full_path)
                except Exception:
                    continue

                if not is_dir and not item.lower().endswith(
                        ('.xlsx', '.xls', '.xlsm')):
                    continue

                if is_dir:
                    btn_bg = (0.15, 0.4, 0.65, 1)
                    display_text = f"📁 {item}"
                else:
                    btn_bg = (0.18, 0.55, 0.34, 1)
                    display_text = f"📊 {item}"

                btn = Button(
                    text=self.get_arabic_text(display_text, max_length=40),
                    size_hint_y=None, height=dp(52),
                    font_name=font_name, font_size='15sp',
                    background_normal='', background_color=btn_bg
                )

                if is_dir:
                    btn.bind(on_press=lambda x, p=full_path:
                             self.populate_excel_file_list(layout, p))
                else:
                    btn.bind(on_press=lambda x, p=full_path:
                             self.select_excel_file(p))

                layout.add_widget(btn)

        except PermissionError:
            layout.add_widget(Label(
                text=self.get_arabic_text("⚠️ لا توجد صلاحية للوصول"),
                font_name=font_name, color=(1, 0, 0, 1)
            ))
        except Exception as e:
            print(f"خطأ في عرض القائمة: {e}")

    def refresh_file_browser(self, new_path):
        if hasattr(self, 'file_grid') and self.file_grid and os.path.exists(new_path):
            self.populate_excel_file_list(self.file_grid, new_path)

    def select_excel_file(self, path):
        self.selected_file = path
        self.status.text = ar(f'📄  {os.path.basename(path)}')
        self.status.color = (0.20, 0.45, 0.18, 1)
        self.btn_group.disabled = False
        if self.file_manager_popup:
            self.file_manager_popup.dismiss()
        self.show_success(f"تم اختيار: {os.path.basename(path)}")

    # ============================================================
    # اسم فريد
    # ============================================================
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

    # ============================================================
    # التجميع — بدون pandas
    # ============================================================
    def start_grouping(self, instance):
        if not self.selected_file:
            return
        self.status.text = ar('⏳ جارٍ المعالجة...')
        self.status.color = (0.69, 0.42, 0, 1)
        self.btn_group.disabled = True
        threading.Thread(target=self._process_file, daemon=True).start()

    def _process_file(self):
        try:
            from openpyxl import load_workbook

            wb = load_workbook(self.selected_file, data_only=True,
                               read_only=True)
            ws = wb.active

            # قراءة الرأس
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

            # تجميع
            groups = {}
            for row in ws.iter_rows(min_row=2, values_only=True):
                if row is None:
                    continue
                # حماية من صفوف أقصر من الرأس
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

            # بناء النتيجة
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
            Clock.schedule_once(
                lambda dt: self._display_results(grouped))

        except Exception as e:
            import traceback
            print(traceback.format_exc())
            Clock.schedule_once(lambda dt: self._show_error(f"خطأ:\n{e}"))

    # ============================================================
    # العرض
    # ============================================================
    def _display_results(self, grouped):
        try:
            self.results_grid.clear_widgets()
            has_gross = self._has_gross

            def add_separator():
                sep = Label(text='', size_hint_y=None, height=dp(6))
                with sep.canvas.before:
                    Color(*C_SEP)
                    rect = Rectangle(pos=sep.pos, size=sep.size)
                sep.bind(
                    pos=lambda s, *a, r=rect: setattr(r, 'pos', s.pos),
                    size=lambda s, *a, r=rect: setattr(r, 'size', s.size)
                )
                self.results_grid.add_widget(sep)

            add_separator()
            row_num = 1
            toggle = 0
            for _, row in grouped.iterrows():
                bg = C_ROW2 if toggle % 2 == 1 else C_ROW1
                g_str = f'{row["Gross weight"]:,.2f}' if has_gross else '—'
                self.results_grid.add_widget(
                    TableRow([str(row_num), ar(row['Full_Description']),
                              ar(row['Country of Origin']),
                              f'{row["Packing qty."]:,.2f}', g_str,
                              f'{row["Net weight"]:,.2f}'],
                             bg, (0, 0, 0, 1), height=50, bold=False)
                )
                toggle += 1
                row_num += 1

            add_separator()
            g_total = (f'{grouped.col_sum("Gross weight"):,.2f}'
                       if has_gross else '—')
            self.results_grid.add_widget(
                TableRow(['', ar('الإجمالي العام'), '',
                          f'{grouped.col_sum("Packing qty."):,.2f}',
                          g_total,
                          f'{grouped.col_sum("Net weight"):,.2f}'],
                         C_GRAND_BG, C_GRAND_FG, height=58, bold=True)
            )

            self.status.text = ar(
                f'✔ عدد السجلات: {len(grouped)} — '
                f'المناشئ: {grouped.col_nunique("Country of Origin")} — '
                f'المجموعات: {grouped.col_nunique("General_Name")}'
            )
            self.status.color = (0.18, 0.55, 0.34, 1)
            self.btn_group.disabled = False
            self.btn_save.disabled = False

        except Exception as e:
            import traceback
            print(traceback.format_exc())
            self._show_error(f"خطأ في العرض:\n{e}")

    # ============================================================
    # الحفظ
    # ============================================================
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

        title_lbl = Label(
            text=ar('💾 حفظ النتائج'),
            font_name=FONT_NAME, font_size='18sp', bold=True,
            color=(0.28, 0.18, 0.08, 1),
            size_hint_y=None, height=dp(38)
        )
        content.add_widget(title_lbl)

        dir_lbl = Label(
            text=ar(f'📁 المجلد: {APP_DIR}'),
            font_name=FONT_NAME, font_size='11sp',
            color=(0.35, 0.30, 0.20, 1),
            size_hint_y=None, height=dp(30),
            halign='center', valign='middle'
        )
        dir_lbl.bind(size=lambda s, *a: setattr(s, 'text_size', s.size))
        content.add_widget(dir_lbl)

        name_hint = Label(
            text=ar('اسم الملف:'),
            font_name=FONT_NAME, font_size='13sp', bold=True,
            color=(0.28, 0.18, 0.08, 1),
            size_hint_y=None, height=dp(26),
            halign='right', valign='middle'
        )
        name_hint.bind(size=lambda s, *a: setattr(s, 'text_size', s.size))
        content.add_widget(name_hint)

        filename_input = TextInput(
            text=_preview_name, font_name=FONT_NAME,
            size_hint_y=None, height=dp(45),
            multiline=False,
            halign='center'
        )
        content.add_widget(filename_input)

        content.add_widget(Label(size_hint_y=None, height=dp(5)))

        btns = BoxLayout(size_hint_y=None, height=dp(55), spacing=dp(10))
        b_ok = ClassicButton(
            text=ar('💾 حفظ'), font_name=FONT_NAME,
            font_size='15sp', bold=True, bg_color=C_BTN_SAVE
        )
        b_cancel = ClassicButton(
            text=ar('❌ إلغاء'), font_name=FONT_NAME,
            font_size='15sp', bold=True, bg_color=C_BTN_CANCEL
        )
        btns.add_widget(b_ok)
        btns.add_widget(b_cancel)
        content.add_widget(btns)

        popup = Popup(
            title='', title_font=FONT_NAME,
            separator_color=(0.72, 0.55, 0.20, 1),
            background='', background_color=(0.96, 0.94, 0.88, 1),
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
                fname = self._get_unique_filename(APP_DIR, fname)
                out_path = os.path.join(APP_DIR, fname)

                rows_data = []
                grouped = self.grouped_result
                has_gross = self._has_gross
                row_num = 1
                for _, row in grouped.iterrows():
                    g_val = (round(row['Gross weight'], 2)
                             if has_gross else '—')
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
                           if has_gross else '—')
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
                wb.save(out_path)

                self.status.text = ar(f'✔ تم الحفظ: {fname}')
                self.status.color = (0.18, 0.55, 0.34, 1)
                popup.dismiss()

                self._show_excel_open_dialog(out_path)

            except Exception as e:
                import traceback
                print(traceback.format_exc())
                self._show_error(f"خطأ في الحفظ:\n{e}")

        b_ok.bind(on_release=do_save)
        b_cancel.bind(on_release=lambda x: popup.dismiss())
        popup.open()

    # ============================================================
    # نافذة الفتح
    # ============================================================
    def _show_excel_open_dialog(self, excel_path):
        content = BoxLayout(orientation='vertical',
                            spacing=dp(15), padding=dp(25))
        font_name = self.get_font_name()

        content.add_widget(Label(
            text="✓", size_hint_y=None, height=dp(60),
            font_size='48sp', color=(0.25, 0.65, 0.35, 1)
        ))

        msg = f"تم التصدير بنجاح إلى:\n{excel_path}\n\nهل تريد فتح الملف الآن?"
        content.add_widget(Label(
            text=self.get_arabic_text(msg), size_hint_y=None, height=dp(130),
            font_name=font_name, font_size='14sp',
            halign='center', valign='middle',
            text_size=(dp(280), None), color=(0.3, 0.3, 0.35, 1)
        ))

        buttons = BoxLayout(orientation='horizontal',
                           size_hint_y=None, height=dp(55), spacing=dp(15))
        popup = Popup(
            title='', content=content, size_hint=(0.9, 0.55),
            auto_dismiss=False, separator_height=0,
            background_color=(1, 1, 1, 1)
        )

        def on_open(x):
            popup.dismiss()
            self._open_file_logic(excel_path)

        open_btn = Button(
            text=self.get_arabic_text("نعم، فتح"), font_name=font_name,
            background_normal='', background_color=(0.25, 0.65, 0.35, 1),
            color=(1, 1, 1, 1), bold=True
        )
        open_btn.bind(on_release=on_open)

        close_btn = Button(
            text=self.get_arabic_text("لا، إغلاق"), font_name=font_name,
            background_normal='', background_color=(0.75, 0.3, 0.3, 1),
            color=(1, 1, 1, 1), bold=True
        )
        close_btn.bind(on_release=lambda x: popup.dismiss())

        buttons.add_widget(open_btn)
        buttons.add_widget(close_btn)
        content.add_widget(buttons)
        popup.open()

    def _open_file_logic(self, file_path):
        try:
            if platform == 'android':
                from jnius import autoclass, cast
                StrictMode = autoclass('android.os.StrictMode')
                StrictMode.disableDeathOnFileUriExposure()

                PythonActivity = autoclass('org.kivy.android.PythonActivity')
                Intent = autoclass('android.content.Intent')
                Uri = autoclass('android.net.Uri')
                File = autoclass('java.io.File')

                file_obj = File(file_path)
                uri = Uri.fromFile(file_obj)

                mime_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                if file_path.lower().endswith(('.xls',)):
                    mime_type = "application/vnd.ms-excel"
                elif file_path.lower().endswith('.csv'):
                    mime_type = "text/csv"

                intent = Intent(Intent.ACTION_VIEW)
                intent.setDataAndType(uri, mime_type)
                intent.setFlags(Intent.FLAG_ACTIVITY_NEW_TASK)

                current_activity = cast('android.app.Activity',
                                        PythonActivity.mActivity)
                current_activity.startActivity(intent)
            else:
                import webbrowser
                webbrowser.open("file://" + os.path.abspath(file_path))
        except Exception as e:
            print(f"فشل فتح الملف: {e}")
            self._show_error("لم نجد تطبيقاً لفتح الملف")


# ============================================================
# التطبيق
# ============================================================
class ExcelGroupingApp(App):
    def build(self):
        self.title = ar('تجميع الإكسل')
        return ExcelApp()


if __name__ == '__main__':
    ExcelGroupingApp().run()