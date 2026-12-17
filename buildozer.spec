[app]

# (str) Title of your application
title = Cosmic Birds

# (str) Package name
package.name = cosmicbirds

# (str) Package domain (needed for android/ios packaging)
package.domain = com.edrianmagan

# (str) Source code where the main.py live
source.dir = .

# (list) Source files to include (let empty to include all the files)
source.include_exts = py

# (list) Directory to exclude from the APK package
source.exclude_dirs = tests, bin, venv, .git, .github, __pycache__, .buildozer, android_app, tools

# (list) List of exclusions using pattern matching
source.exclude_patterns = *.bat, *.sh, *.ipynb, *.md, *.spec, *.log, *.zip, save_data.json

# (str) Application versioning
version = 1.0

# (list) Application requirements
# Compiles Python 3 + Pygame (SDL2) + Pymunk (Chipmunk2D via CFFI) with zero code changes!
requirements = python3,pygame,pymunk,cffi,pycparser,setuptools,libffi

# (str) Supported orientation (locked strictly to Landscape / Reverse-Landscape — NO portrait!)
orientation = landscape, landscape-reverse

# (bool) Indicate if the application should be fullscreen or not
fullscreen = 1

# (list) Permissions
android.permissions = VIBRATE

# (int) Target Android API
android.api = 35

# (int) Minimum API your APK / AAB will support
android.minapi = 21

# (str) Android NDK version to use (matches p4a develop recommendation)
android.ndk = 28c

# (int) Android NDK API to use
android.ndk_api = 21

# (bool) Automatically accept Android SDK licenses
android.accept_sdk_license = True

# (list) The Android archs to build for (arm64-v8a covers all modern Android phones & builds 2x faster with half the RAM!)
android.archs = arm64-v8a

# (bool) Enable AndroidX support
android.enable_androidx = True

# (bool) Prevent pycparser/cffi optimize=2 crash on Android startup
android.no-compile-pyo = True

# (bool) Allow backup of per-user save data
android.allow_backup = True

# (str) python-for-android bootstrap (sdl2 powers Pygame graphics, touch & audio)
p4a.bootstrap = sdl2

# (str) python-for-android branch to use
p4a.branch = develop

[buildozer]

# (int) Log level (0 = error only, 1 = info, 2 = debug with command output)
log_level = 2

# (int) Display warning if buildozer is run as root (0 = False, 1 = True)
warn_on_root = 1
