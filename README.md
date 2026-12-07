# 丁真计算器 · iOS 套壳工程（GitHub Actions 出包）

把 **https://www.vinoworld.shop** 远程套壳成 iPhone App，用 GitHub 免费的 macOS 机器编译出**超级签平台可直接使用的未签名 `.ipa`**。

| 项目 | 值 |
|---|---|
| 显示名 | 丁真计算器 |
| Bundle ID | `com.dzcalc.app2026` |
| 套壳地址 | `https://www.vinoworld.shop`（远程 URL，不打包网页） |
| 最低系统 | iOS 16.0 |
| 设备 | 仅 iPhone，竖屏 |
| 版本 | 1.0.0 (1) |
| 依赖管理 | Swift Package Manager（**不需要 CocoaPods**） |
| 产物 | `dzcalc-unsigned-ipa.zip` → `dzcalc-unsigned.ipa` |

---

## 一、出包（3 步，5–10 分钟）

### 第 1 步：建一个**公开**仓库

GitHub → New repository → 名字随意（如 `dzcalc-ios`）→ 选 **Public** → 不要勾选任何 README/gitignore → Create。

> 必须 public：公开仓库的 macOS runner 免费且不限时长；私有仓库的 macOS 按 **10 倍**分钟数计费。

### 第 2 步：把文件推上去

在解压后的目录里执行：

```bash
git init
git add .
git commit -m "init"
git branch -M main
git remote add origin https://github.com/<你的用户名>/dzcalc-ios.git
git push -u origin main
```

用 `git add .` 而不是网页拖拽，是因为 `.github/` 是隐藏目录，网页上传很容易漏掉它——漏了就没有任何 workflow 可跑。

> 只能用网页上传的话：先把其余文件拖进去，然后用 **Add file → Create new file**，文件名直接输入 `.github/workflows/ios-unsigned.yml`（GitHub 会自动建目录），把**文末附录**的内容粘进去，commit。

推上去后会自动触发构建（`push` 到 main）。也可以手动：**Actions** → 左侧 `ios-unsigned-ipa` → **Run workflow**。

### 第 3 步：下载 ipa

进 run 页面，等 `build` 变绿（约 5–10 分钟），页面底部 **Artifacts** → 下载 `dzcalc-unsigned-ipa` → 解压得到 `dzcalc-unsigned.ipa`。

## 二、喂给超级签

超级签（企业签/UDID 签）的标准输入就是**未签名 ipa**，平台会：解包 → 剥离签名 → 用他们的企业证书 + 含你设备 UDID 的描述文件重签 → 给你安装链接。

工程刻意做成这样：

| 特征 | 状态 | 原因 |
|---|---|---|
| 代码签名 | 无（`CODE_SIGNING_ALLOWED=NO`） | 平台自己重签，残留签名反而要清理 |
| `get-task-allow` | 无 | Release 配置，不带调试权限 |
| 架构 | arm64 | 模板原本声明 `armv7`（32 位遗留），已改掉 |
| Bitcode | 关闭 | 现代 Xcode 已不支持 |
| 原生权限 | 无 | 纯 WKWebView，不需要相机/定位等描述文案 |

**你需要提供给平台**：这个 ipa + 设备 UDID（平台一般有引导页，或用爱思助手/iTunes 查）。

若平台预检报「未签名无法处理」，在 workflow 里给构建步骤加一个环境变量再跑：

```yaml
      - name: 编译并打包未签名 ipa
        env:
          ADHOC_SIGN: "1"
        run: bash scripts/build_unsigned_ipa.sh
```

这会给包补一个空签名（ad-hoc），仍装不进未越狱设备，但能过某些平台的格式校验。

> ⚠️ 超级签用的是共享企业证书，Apple 批量吊销时已安装的 App 会直接闪退，需要重签重装；周期可能只有几周。要长期稳定请走 $99/年 个人开发者账号 + TestFlight。

## 三、备选：本地 Mac 出包

```bash
npm install
bash scripts/prepare_ios.sh
bash scripts/build_unsigned_ipa.sh
```

或直接双击 `make-ipa.command`。步骤与 CI 完全一致（同一个 `prepare_ios.sh`），产物同样是 `build/dzcalc-unsigned.ipa`。

## 四、改哪些地方

| 想改 | 改哪里 |
|---|---|
| 套壳地址 / appId / 显示名 | `capacitor.config.json` |
| Bundle ID、版本号、最低系统、屏幕方向 | `scripts/patch_ios.py` 顶部常量 |
| 图标 | 替换 `resources/icon.png`（1024×1024、无透明通道）后跑 `python scripts/make_icon.py` |
| ipa 文件名 | `scripts/build_unsigned_ipa.sh` 的 `IPA_NAME` |

## 五、验证记录（本机实测）

| 检查项 | 结果 |
|---|---|
| `cap add ios --packagemanager SPM` | ✅ 生成完整工程；CLI 收尾误报 Podfile ENOENT（已知 bug，脚本已容错） |
| `cap sync ios` | ✅ 退出码 0，写出 `CapApp-SPM/Package.swift` |
| 共享 scheme | ✅ 模板**不自带** `.xcscheme`，按 target UUID 生成，XML 校验通过、UUID 与 pbxproj 一致 |
| 图标注入 | ✅ 9 张 PNG，全部 RGB 无 alpha（含 1024 marketing） |
| `Info.plist` | ✅ 丁真计算器 / zh-Hans / 1.0.0(1) / arm64 / 仅竖屏 / ATS 仅对 WebView 放开 |
| `project.pbxproj` | ✅ 部署目标 16.0（3 处）、`TARGETED_DEVICE_FAMILY = "1"`、`PRODUCT_NAME = "App"` |
| workflow YAML | ✅ 语法校验通过，7 个步骤顺序正确 |
| shell / python 脚本 | ✅ `bash -n` 与 `py_compile` 通过 |
| `xcodebuild` 编译 | ⛔ 本机 Windows 无 Xcode，由 Actions 首次运行确认 |

## 六、排错

- **Actions 里没有 workflow** → `.github/` 没推上去。用 `git ls-files | grep .github` 确认。
- **`The project does not contain a scheme named "App"`** → 补丁没跑，检查 `prepare_ios.sh` 是否执行到最后一步。
- **`\r: command not found`** → 脚本被 CRLF 污染。仓库里已带 `.gitattributes` 强制 LF；网页上传的请确保编辑器用 LF。
- **`No such module 'Capacitor'`** → SPM 依赖没拉下来，重跑一次（runner 首次解析网络偶发超时）。
- **白屏** → 站点必须 HTTPS 可达；远程套壳断网就是白屏（`www/index.html` 只是兜底页）。
- **编译超时** → 默认 30 分钟上限，正常 5–10 分钟；若卡住，多半是 SPM 解析。
- **超级签装完闪退** → 证书被吊销或 UDID 没进描述文件，找平台重签。

## 附录：workflow 全文（网页上传时粘贴）

```yaml
name: ios-unsigned-ipa

# 公开仓库的 macOS runner 免费，未签名构建不需要 Apple 账号
on:
  workflow_dispatch:
  push:
    branches: [main]
    paths-ignore:
      - "**.md"

jobs:
  build:
    # macos-latest 始终可用；想固定 iOS 18 SDK 可改成 macos-15
    runs-on: macos-latest
    timeout-minutes: 30

    steps:
      - uses: actions/checkout@v4

      - uses: actions/setup-node@v4
        with:
          node-version: "22"

      - name: 显示工具链版本
        run: |
          xcodebuild -version
          node -v
          npm -v

      - name: 安装 npm 依赖
        run: npm install --no-audit --no-fund

      - name: 准备 iOS 工程（生成 / 同步 / 图标 / 补丁）
        run: bash scripts/prepare_ios.sh

      - name: 编译并打包未签名 ipa
        run: bash scripts/build_unsigned_ipa.sh

      - name: 上传产物
        uses: actions/upload-artifact@v4
        with:
          name: dzcalc-unsigned-ipa
          path: build/*.ipa
          if-no-files-found: error
          retention-days: 14
```
