#!/bin/bash
# macOS 一键出包：双击运行（或在终端执行 bash make-ipa.command）
# 产物：build/dzcalc-unsigned.ipa，可直接丢给超级签平台
cd "$(dirname "$0")" || exit 1

echo "========================================"
echo "  丁真计算器 · 一键出包"
echo "========================================"

pause() { read -r -p "按回车键关闭窗口..." _; }

if ! command -v xcodebuild >/dev/null 2>&1; then
  echo "✗ 未检测到 Xcode。"
  echo "  1. 从 App Store 安装 Xcode（约 10 GB）"
  echo "  2. 首次打开并同意许可"
  echo "  3. 执行：sudo xcode-select -s /Applications/Xcode.app/Contents/Developer"
  pause; exit 1
fi

if ! command -v node >/dev/null 2>&1; then
  echo "✗ 未检测到 Node.js（需要 20 或更高版本）。"
  echo "  安装：https://nodejs.org  （选 LTS 版本）"
  pause; exit 1
fi

echo "Xcode : $(xcodebuild -version | head -n 1)"
echo "Node  : $(node -v)"
echo ""

if ! bash scripts/prepare_ios.sh; then
  echo ""
  echo "✗ 准备阶段失败，请把上面的报错发给我。"
  pause; exit 1
fi

echo ""
if ! bash scripts/build_unsigned_ipa.sh; then
  echo ""
  echo "✗ 编译失败，请把上面的报错发给我。"
  pause; exit 1
fi

IPA="$(pwd)/build/dzcalc-unsigned.ipa"
echo ""
echo "========================================"
echo "  ✓ 成功"
echo "  $IPA"
echo "========================================"
echo ""
echo "下一步：把这个 ipa 上传到超级签平台，按提示提交设备 UDID。"
open -R "$IPA" 2>/dev/null || true
pause
