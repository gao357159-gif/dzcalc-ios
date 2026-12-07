#!/usr/bin/env bash
# 在 macOS（本机或 GitHub Actions）上编译 Capacitor 工程并产出未签名 .ipa
# 不需要 Apple 开发者账号：CODE_SIGNING_ALLOWED=NO 会跳过签名
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

BUILD_DIR="$ROOT/build"
APP_NAME="App"
IPA_NAME="dzcalc-unsigned.ipa"
SCHEME="App"

echo "==> 环境"
xcodebuild -version
node -v

mkdir -p "$BUILD_DIR"

echo "==> 选择构建目标"
if [ -d "ios/App/App.xcworkspace" ]; then
  TARGET_ARGS=(-workspace "ios/App/App.xcworkspace")
  echo "    使用 App.xcworkspace（含 CocoaPods）"
elif [ -d "ios/App/App.xcodeproj" ]; then
  TARGET_ARGS=(-project "ios/App/App.xcodeproj")
  echo "    使用 App.xcodeproj"
else
  echo "!! 找不到 ios/App 工程，先跑: npx cap add ios && npx cap sync ios" >&2
  exit 1
fi

echo "==> xcodebuild（未签名 Release）"
xcodebuild "${TARGET_ARGS[@]}" \
  -scheme "$SCHEME" \
  -configuration Release \
  -sdk iphoneos \
  -derivedDataPath "$BUILD_DIR/dd" \
  -destination 'generic/platform=iOS' \
  CODE_SIGNING_ALLOWED=NO \
  CODE_SIGNING_REQUIRED=NO \
  CODE_SIGN_IDENTITY="" \
  ENABLE_BITCODE=NO \
  build

APP_PATH="$BUILD_DIR/dd/Build/Products/Release-iphoneos/${APP_NAME}.app"
if [ ! -d "$APP_PATH" ]; then
  echo "!! 编译产物不存在: $APP_PATH" >&2
  find "$BUILD_DIR/dd/Build/Products" -maxdepth 2 -name '*.app' -print >&2 || true
  exit 1
fi

echo "==> 检查二进制架构"
MAIN_BIN="$APP_PATH/${APP_NAME}"
if [ -f "$MAIN_BIN" ]; then
  file "$MAIN_BIN" || true
  lipo -info "$MAIN_BIN" || true
else
  echo "!! 主可执行文件缺失: $MAIN_BIN" >&2
  exit 1
fi

echo "==> 校验 Info.plist 关键字段"
plutil -p "$APP_PATH/Info.plist" | grep -E 'CFBundleDisplayName|CFBundleIdentifier|MinimumOSVersion' || true

# 超级签平台大多直接吃未签名包；个别平台的预检要求"已签名"，这时用
#   ADHOC_SIGN=1 bash scripts/build_unsigned_ipa.sh
if [ "${ADHOC_SIGN:-0}" = "1" ]; then
  echo "==> ad-hoc 签名（仅为通过平台预检，仍不是可分发包）"
  codesign --force --deep --sign - "$APP_PATH" || echo "!! ad-hoc 签名失败，继续打包"
fi

echo "==> 打包 Payload"
rm -rf "$BUILD_DIR/Payload" "$BUILD_DIR/$IPA_NAME"
mkdir -p "$BUILD_DIR/Payload"
cp -R "$APP_PATH" "$BUILD_DIR/Payload/"

find "$BUILD_DIR/Payload" -name '.DS_Store' -delete
xattr -cr "$BUILD_DIR/Payload" 2>/dev/null || true

cd "$BUILD_DIR"
# -y 保留符号链接（Frameworks 必需），-r 递归
zip -qry "$IPA_NAME" Payload
rm -rf Payload

echo "==> 产物自检"
unzip -l "$IPA_NAME" | head -n 15
cd "$ROOT"

SIZE=$(du -h "$BUILD_DIR/$IPA_NAME" | cut -f1)
echo ""
echo "OK  $BUILD_DIR/$IPA_NAME  ($SIZE)"
