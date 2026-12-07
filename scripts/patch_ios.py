#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""在 `npx cap add ios` 之后定制 iOS 工程。

Capacitor 模板把这些值固定成英文/默认值，纯配置改不到，所以在这里打补丁：
  1. Info.plist   —— 中文显示名、Bundle ID、版本、仅竖屏、arm64、ATS
  2. pbxproj      —— 部署目标、仅 iPhone、版本号、PRODUCT_NAME
  3. 共享 scheme  —— 模板里没有 .xcscheme，xcodebuild -scheme 会直接失败

纯标准库实现，macOS runner 自带 python3 即可运行：

    python3 scripts/patch_ios.py ios
"""
from __future__ import annotations

import plistlib
import re
import sys
from pathlib import Path

APP_NAME = "丁真计算器"
BUNDLE_ID = "com.dzcalc.app2026"
DEPLOYMENT_TARGET = "16.0"
VERSION = "1.0.0"
BUILD = "1"
SCHEME_NAME = "App"
PRODUCT = "App"

SCHEME_XML = """<?xml version="1.0" encoding="UTF-8"?>
<Scheme
   LastUpgradeVersion="1600"
   version="1.7">
   <BuildAction
      parallelizeBuildables="YES"
      buildImplicitDependencies="YES">
      <BuildActionEntries>
         <BuildActionEntry
            buildForTesting="YES"
            buildForRunning="YES"
            buildForProfiling="YES"
            buildForArchiving="YES"
            buildForAnalyzing="YES">
            <BuildableReference
               BuildableIdentifier="primary"
               BlueprintIdentifier="{uuid}"
               BuildableName="{product}.app"
               BlueprintName="{product}"
               ReferencedContainer="container:{product}.xcodeproj">
            </BuildableReference>
         </BuildActionEntry>
      </BuildActionEntries>
   </BuildAction>
   <TestAction
      buildConfiguration="Debug"
      selectedDebuggerIdentifier="Xcode.DebuggerFoundation.Debugger.LLDB"
      selectedLauncherIdentifier="Xcode.DebuggerFoundation.Launcher.LLDB"
      shouldUseLaunchSchemeArgsEnv="YES">
      <Testables>
      </Testables>
   </TestAction>
   <LaunchAction
      buildConfiguration="Debug"
      selectedDebuggerIdentifier="Xcode.DebuggerFoundation.Debugger.LLDB"
      selectedLauncherIdentifier="Xcode.DebuggerFoundation.Launcher.LLDB"
      launchStyle="0"
      useCustomWorkingDirectory="NO"
      ignoresPersistentStateOnLaunch="NO"
      debugDocumentVersioning="YES"
      debugServiceExtension="internal"
      allowLocationSimulation="YES">
      <BuildableProductRunnable
         runnableDebuggingMode="0">
         <BuildableReference
            BuildableIdentifier="primary"
            BlueprintIdentifier="{uuid}"
            BuildableName="{product}.app"
            BlueprintName="{product}"
            ReferencedContainer="container:{product}.xcodeproj">
         </BuildableReference>
      </BuildableProductRunnable>
   </LaunchAction>
   <ProfileAction
      buildConfiguration="Release"
      shouldUseLaunchSchemeArgsEnv="YES"
      savedToolIdentifier=""
      useCustomWorkingDirectory="NO"
      debugDocumentVersioning="YES">
      <BuildableProductRunnable
         runnableDebuggingMode="0">
         <BuildableReference
            BuildableIdentifier="primary"
            BlueprintIdentifier="{uuid}"
            BuildableName="{product}.app"
            BlueprintName="{product}"
            ReferencedContainer="container:{product}.xcodeproj">
         </BuildableReference>
      </BuildableProductRunnable>
   </ProfileAction>
   <AnalyzeAction
      buildConfiguration="Debug">
   </AnalyzeAction>
   <ArchiveAction
      buildConfiguration="Release"
      revealArchiveInOrganizer="YES">
   </ArchiveAction>
</Scheme>
"""


def patch_info_plist(path: Path) -> None:
    with open(path, "rb") as f:
        pl = plistlib.load(f)

    pl["CFBundleDisplayName"] = APP_NAME
    pl["CFBundleName"] = APP_NAME
    pl["CFBundleDevelopmentRegion"] = "zh-Hans"
    pl["CFBundleShortVersionString"] = VERSION
    pl["CFBundleVersion"] = BUILD
    # 模板默认声明 armv7（32 位遗留），iOS 16+ 只有 arm64 设备
    pl["UIRequiredDeviceCapabilities"] = ["arm64"]
    # 仅竖屏：计算器布局按竖屏设计
    pl["UISupportedInterfaceOrientations"] = ["UIInterfaceOrientationPortrait"]
    pl.pop("UISupportedInterfaceOrientations~ipad", None)
    # 远程网页若混有 http 子资源会被 WKWebView 静默拦截，只对 WebView 放开
    ats = dict(pl.get("NSAppTransportSecurity") or {})
    ats["NSAllowsArbitraryLoadsInWebContent"] = True
    pl["NSAppTransportSecurity"] = ats
    # 未使用非豁免加密，省掉一次出口合规询问
    pl["ITSAppUsesNonExemptEncryption"] = False

    with open(path, "wb") as f:
        plistlib.dump(pl, f, sort_keys=False)
    print(f"  Info.plist       {APP_NAME} / {BUNDLE_ID} / v{VERSION}({BUILD}) / 仅竖屏")


def detect_bundle_id(pbx: Path) -> str:
    text = pbx.read_text(encoding="utf-8")
    m = re.search(r"PRODUCT_BUNDLE_IDENTIFIER\s*=\s*([\w.\-]+);", text)
    return m.group(1) if m else BUNDLE_ID


def patch_pbxproj(path: Path, old_bundle_id: str) -> str:
    text = path.read_text(encoding="utf-8")
    before = text

    # 只改主 target 的 bundle id，测试 target 的 xxx.tests 保持不动
    text = re.sub(r"(PRODUCT_BUNDLE_IDENTIFIER\s*=\s*)%s;" % re.escape(old_bundle_id),
                  r"\g<1>%s;" % BUNDLE_ID, text)
    text = re.sub(r"(IPHONEOS_DEPLOYMENT_TARGET\s*=\s*)[\d.]+;",
                  r"\g<1>%s;" % DEPLOYMENT_TARGET, text)
    text = re.sub(r'(TARGETED_DEVICE_FAMILY\s*=\s*)"?[\d,]+"?;', r'\g<1>"1";', text)
    text = re.sub(r"(MARKETING_VERSION\s*=\s*)[\d.]+;", r"\g<1>%s;" % VERSION, text)
    text = re.sub(r"(CURRENT_PROJECT_VERSION\s*=\s*)[\d.]+;", r"\g<1>%s;" % BUILD, text)
    # 中文显示名只放在 Info.plist，PRODUCT_NAME 保持 ASCII 以免污染构建路径
    text = re.sub(r'(PRODUCT_NAME\s*=\s*)".*?";', r'\g<1>"%s";' % PRODUCT, text)
    text = re.sub(r"(PRODUCT_NAME\s*=\s*)[^;\"\s]+;", r"\g<1>%s;" % PRODUCT, text)

    if text != before:
        path.write_text(text, encoding="utf-8")
    changed = sum(1 for a, b in zip(before.splitlines(), text.splitlines()) if a != b)
    print(f"  project.pbxproj  部署目标 {DEPLOYMENT_TARGET} / 仅 iPhone / {changed} 行变更")
    return text


def find_target_uuid(pbx_text: str) -> str | None:
    m = re.search(
        r"([0-9A-Fa-f]{24})\s*/\*\s*%s\s*\*/\s*=\s*\{[^}]*?isa = PBXNativeTarget;"
        % re.escape(PRODUCT),
        pbx_text,
        re.S,
    )
    return m.group(1) if m else None


def ensure_scheme(project_dir: Path, pbx_text: str) -> None:
    """模板不带 .xcscheme，没有它 `xcodebuild -scheme App` 会报 scheme not found。"""
    scheme = project_dir / "xcshareddata" / "xcschemes" / f"{SCHEME_NAME}.xcscheme"
    if scheme.exists():
        print(f"  xcscheme         已存在，跳过")
        return

    uuid = find_target_uuid(pbx_text)
    if not uuid:
        print("  xcscheme         !! 找不到 App target UUID，跳过（xcodebuild 可能失败）")
        return

    scheme.parent.mkdir(parents=True, exist_ok=True)
    scheme.write_text(
        SCHEME_XML.format(uuid=uuid, product=PRODUCT),
        encoding="utf-8",
    )
    print(f"  xcscheme         已生成 {SCHEME_NAME}.xcscheme (target {uuid})")


def main(argv: list[str]) -> int:
    ios = Path(argv[1]) if len(argv) > 1 else Path("ios")
    app = ios / "App"
    plist = app / "App" / "Info.plist"
    pbx = app / "App.xcodeproj" / "project.pbxproj"

    if not plist.exists():
        print(f"!! 找不到 {plist}，先跑 npx cap add ios", file=sys.stderr)
        return 1
    if not pbx.exists():
        print(f"!! 找不到 {pbx}", file=sys.stderr)
        return 1

    old = detect_bundle_id(pbx)
    print(f"==> 定制 iOS 工程（原 bundle id: {old}）")
    patch_info_plist(plist)
    text = patch_pbxproj(pbx, old)
    ensure_scheme(app / "App.xcodeproj", text)
    print("==> 完成")
    return 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")  # Windows 控制台默认 GBK 会乱码
        except (AttributeError, OSError):
            pass
    raise SystemExit(main(sys.argv))
