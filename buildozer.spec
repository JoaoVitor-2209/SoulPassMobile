[app]

title = SoulUP
package.name = soulup
package.domain = org.soulup
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,json
version = 1.0.0
requirements = python3,kivy,plyer,certifi
orientation = portrait
osx.python_version = 3
osx.kivy_version = 2.3.0
android.permissions = ACCESS_FINE_LOCATION,ACCESS_COARSE_LOCATION,FOREGROUND_SERVICE,INTERNET,ACCESS_NETWORK_STATE
android.api = 33
android.minapi = 23
android.ndk = 25b
android.gradle_dependencies = androidx.appcompat:appcompat:1.6.1,com.google.android.gms:play-services-location:21.0.1
android.enable_androidx = True
android.add_src = src
android.add_jar =
android.add_aar =
android.allow_backup = True
android.use_deprecated_toolchain = False
android.archs = arm64-v8a,armeabi-v7a
android.gradle_script = build.gradle
android.kotlin_version = 1.9.0
android.bundle_dir = bundles
android.keystore =
android.keystore_password =
android.keyalias =
android.keypass =
android.sdk_path =
android.ndk_path =
android.icon = icon.png
android.presplash = presplash.png
android.wakelock = True
android.hide_statusbar = False
android.fullscreen = False
android.package = org.soulup
android.activity_class_name = MainActivity
android.service_class_name = GPSService
android.service_name = GPS Tracking
android.service_auto_start = True
android.service_foreground = True
android.service_stop_on_uninstall = True
android.meta_data = com.google.android.gms.version=@integer/google_play_services_version
ios.kivy_ios_version = 1.1.1
ios.ios_deploy_version = 1.11.0
ios.codesign.allowed = false
ios.codesign.identity =
ios.codesign.team =
ios.provisioning_profile =
ios.entitlements =
ios.info.plist = Info.plist
ios.icon = icon.png
ios.presplash = presplash.png

[buildozer]

log_level = 2
warn_on_root = 1

[debug]

token =