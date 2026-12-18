
[app]

title = ViraMusic
package.name = viramusic
package.domain = com.viramusic

source.dir = .
source.include_exts = py,png,jpg,kv,atlas

version = 1.0.0

requirements = python3,kivy,pyjnius

orientation = portrait
fullscreen = 0

android.permissions = READ_MEDIA_AUDIO,READ_EXTERNAL_STORAGE

android.api = 35
android.minapi = 23
android.ndk = 27b
android.archs = arm64-v8a
android.accept_sdk_license = True
android.enable_androidx = True

[buildozer]

log_level = 2
warn_on_root = 1
