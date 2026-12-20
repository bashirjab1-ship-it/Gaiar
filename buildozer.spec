[app]
title = Excel Grouping
package.name = excelgrouping
package.domain = org.example
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,ttf
version = 0.1

# ✅ إصدارات مثبتة ومتوافقة مع Android 13+
requirements = python3==3.11.5,hostpython3==3.11.5,kivy==2.3.0,openpyxl==3.1.5,arabic-reshaper==3.0.0,python-bidi==0.6.0,plyer==2.1.0

orientation = portrait
android.permissions = READ_MEDIA_IMAGES,READ_MEDIA_VIDEO,WRITE_EXTERNAL_STORAGE,READ_EXTERNAL_STORAGE,MANAGE_EXTERNAL_STORAGE
android.api = 33
android.minapi = 24
android.ndk = 25b
android.ndk_api = 24
android.accept_sdk_license = True
android.use_aapt2 = True
android.archs = arm64-v8a, armeabi-v7a

# ✅ دعم OpenGL ES3 (حل مشكلة الانهيار الفوري)
android.allow_backup = True
android.enable_androidx = True

[buildozer]
log_level = 2