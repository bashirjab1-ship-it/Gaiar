[app]
title = Excel Grouping
package.name = excelgrouping
package.domain = org.example
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,ttf
version = 0.1

# ✅ تمت إزالة numpy و pandas تماماً
requirements = python3==3.11.5,hostpython3==3.11.5,kivy,openpyxl,arabic-reshaper,python-bidi,plyer

orientation = portrait
android.permissions = READ_MEDIA_FILES,WRITE_EXTERNAL_STORAGE,READ_EXTERNAL_STORAGE
android.api = 33
android.minapi = 24
android.ndk = 25b
android.ndk_api = 24
android.accept_sdk_license = True
android.use_aapt2 = True
android.archs = arm64-v8a

# ✅ فرع master الثابت
p4a.branch = master

[buildozer]
log_level = 2