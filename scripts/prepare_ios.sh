#!/usr/bin/env bash
# 准备 iOS 工程：生成平台（SPM，不依赖 CocoaPods）→ 同步 → 图标 → 补丁
# 本地 macOS 和 GitHub Actions 共用这一份，避免两边步骤不一致
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

if [ ! -d node_modules ]; then
  echo "==> 安装 npm 依赖"
  npm install --no-audit --no-fund
fi

if [ ! -d ios/App/App.xcodeproj ]; then
  echo "==> 生成 iOS 平台（Swift Package Manager）"
  # Capacitor 7.6 的 add 在 SPM 模式下收尾仍会去找 Podfile 并报 ENOENT，
  # 但工程本身已完整生成；紧接着的 sync 会补齐 Package.swift。
  npx cap add ios --packagemanager SPM || echo "    （add 收尾报错可忽略，工程已生成）"
  if [ ! -d ios/App/App.xcodeproj ]; then
    echo "!! iOS 工程生成失败" >&2
    exit 1
  fi
fi

echo "==> 同步 Web 资源"
npx cap sync ios

echo "==> 注入 AppIcon"
ICON_DIR="ios/App/App/Assets.xcassets/AppIcon.appiconset"
rm -rf "$ICON_DIR"
cp -R resources/ios-icons/AppIcon.appiconset "$ICON_DIR"

echo "==> 定制 Info.plist / 工程设置 / scheme"
python3 scripts/patch_ios.py ios
