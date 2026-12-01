# -*- coding: utf-8 -*-
"""给 Capacitor 生成的安卓工程打上「本机可构建」补丁（幂等，可反复运行）。

背景（本机实测）：
- services.gradle.org / dl.google.com 不可达，npm 官方源也不通 → 全部走国内镜像
- 只装了 android-36，Capacitor 默认要 35 → 对齐到 36
- 工程目录是中文「背诵题库」，AGP 默认拒绝 → overridePathCheck

用法：python _tools/patch_android_mirror.py
每次 `npx cap sync android` 或 `npx cap add android` 之后跑一次。
"""
import io
import os
import re
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "mobile", "android")
GRADLE_MIRROR = "https://mirrors.cloud.tencent.com/gradle/gradle-8.11.1-all.zip"
MAVEN_MIRRORS = """        maven { url 'https://maven.aliyun.com/repository/google' }
        maven { url 'https://maven.aliyun.com/repository/central' }
        maven { url 'https://maven.aliyun.com/repository/gradle-plugin' }
        maven { url 'https://mirrors.cloud.tencent.com/nexus/repository/maven-public/' }"""


def read(p):
    return io.open(p, encoding="utf-8").read()


def write(p, s):
    io.open(p, "w", encoding="utf-8", newline="\n").write(s)


def patch_wrapper():
    p = os.path.join(ROOT, "gradle", "wrapper", "gradle-wrapper.properties")
    s = read(p)
    s2 = re.sub(r"distributionUrl=https\\://[^\s]+", "distributionUrl=https\\\\:" + GRADLE_MIRROR.split(":", 1)[1], s)
    if s2 != s:
        write(p, s2)
        return "wrapper → 腾讯镜像"
    return "wrapper 已是镜像"


def patch_variables():
    p = os.path.join(ROOT, "variables.gradle")
    s = read(p)
    s2 = s.replace("compileSdkVersion = 35", "compileSdkVersion = 36").replace(
        "targetSdkVersion = 35", "targetSdkVersion = 36")
    if s2 != s:
        write(p, s2)
        return "compileSdk/targetSdk → 36"
    return "SDK 版本已是 36"


def patch_repos():
    changed = []
    for name in ("build.gradle", os.path.join("capacitor-cordova-android-plugins", "build.gradle")):
        p = os.path.join(ROOT, name)
        if not os.path.exists(p):
            continue
        s = read(p)
        # 把 google() / mavenCentral() 成对替换成镜像；两者单独出现也一并处理
        if "google()" not in s and "mavenCentral()" not in s:
            continue
        s2 = re.sub(r"[ \t]*google\(\)\n[ \t]*mavenCentral\(\)\n", MAVEN_MIRRORS + "\n", s)
        s2 = s2.replace("        google()\n", MAVEN_MIRRORS + "\n")
        s2 = s2.replace("        mavenCentral()\n", "")
        if s2 != s:
            write(p, s2)
            changed.append(name)
    return "仓库镜像 → " + ", ".join(changed) if changed else "仓库已是镜像"


def patch_props():
    p = os.path.join(ROOT, "gradle.properties")
    s = read(p)
    add = []
    if "android.overridePathCheck" not in s:
        add.append("# 工程目录含中文，AGP 默认拒绝；实测可正常构建")
        add.append("android.overridePathCheck=true")
    if "suppressUnsupportedCompileSdk" not in s:
        add.append("android.suppressUnsupportedCompileSdk=36")
    if add:
        write(p, s.rstrip() + "\n" + "\n".join(add) + "\n")
        return "gradle.properties 追加 " + str(len(add)) + " 行"
    return "gradle.properties 已就绪"


def patch_build_tools():
    """AGP 默认要 build-tools 34.0.0，本机只有 36.x，且 dl.google.com 不通装不了旧的。"""
    p = os.path.join(ROOT, "app", "build.gradle")
    s = read(p)
    if "buildToolsVersion" in s:
        return "buildToolsVersion 已指定"
    sdk = os.environ.get("ANDROID_HOME") or os.environ.get("ANDROID_SDK_ROOT") or "D:/40_Runtime/android-sdk"
    bt_dir = os.path.join(sdk, "build-tools")
    versions = []
    if os.path.isdir(bt_dir):
        versions = [d for d in os.listdir(bt_dir) if os.path.isdir(os.path.join(bt_dir, d))]
    if not versions:
        return "找不到 build-tools，跳过"
    versions.sort(key=lambda v: [int(x) if x.isdigit() else 0 for x in re.split(r"[.\-]", v)])
    best = versions[-1]
    s2 = s.replace('android {\n    namespace "com.qicongwei.ssq"',
                   'android {\n    buildToolsVersion "%s"\n    namespace "com.qicongwei.ssq"' % best, 1)
    if s2 != s:
        write(p, s2)
        return "buildToolsVersion → " + best
    return "未匹配到 android{} 块，需人工检查"


def patch_local_props():
    p = os.path.join(ROOT, "local.properties")
    sdk = os.environ.get("ANDROID_HOME") or os.environ.get("ANDROID_SDK_ROOT") or "D:/40_Runtime/android-sdk"
    line = "sdk.dir=" + sdk.replace("\\", "/") + "\n"
    if not os.path.exists(p) or read(p) != line:
        write(p, line)
        return "local.properties → " + sdk
    return "local.properties 已就绪"


def main():
    if not os.path.isdir(ROOT):
        print("找不到安卓工程：" + ROOT)
        return 1
    for fn in (patch_wrapper, patch_variables, patch_repos, patch_props, patch_build_tools, patch_local_props):
        print("  " + fn())
    print("[done] 现在可以 gradlew assembleDebug")
    return 0


if __name__ == "__main__":
    sys.exit(main())
