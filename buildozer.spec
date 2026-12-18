[app]
title = Excel Grouping
package.name = excelgrouping
package.domain = org.example
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,ttf
version = 0.1
requirements = python3,kivy,pandas,openpyxl,arabic-reshaper,python-bidi,plyer
orientation = portrait
android.permissions = READ_MEDIA_FILES,WRITE_EXTERNAL_STORAGE
android.api = 33
android.minapi = 21
android.ndk = 25b
android.sdk = 24
android.buildtools = 30.0.3
android.use_aapt2 = True
android.archs = arm64-v8a, armeabi-v7a

[buildozer]
log_level = 2