#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把已编译的 .app 目录打包成未签名 .ipa（Windows / Linux 备用方案）。

用法:
    python pack_ipa.py <App.app 路径> [输出.ipa]

注意:
  * 正式打包请在 macOS 上用 scripts/build_unsigned_ipa.sh（zip -y 保留符号链接）。
  * Windows 无法保留符号链接，若 .app 内含 Frameworks/*.framework 的链接目录，
    这里会写成符号链接条目；某些解包工具（如 Windows 资源管理器）会把它还原成
    普通文件，可能导致安装后启动失败。纯 WKWebView 壳（无原生插件）通常没问题。
"""
from __future__ import annotations

import os
import stat
import sys
import time
import zipfile

S_IFLNK = 0o120000
S_IFDIR = 0o040000
S_IFREG = 0o100000

# Mach-O / Fat 文件头：这些文件在 ipa 里必须有可执行位，否则安装后启动即闪退
MACHO_MAGICS = {
    b"\xfe\xed\xfa\xce", b"\xce\xfa\xed\xfe",  # 32 位
    b"\xfe\xed\xfa\xcf", b"\xcf\xfa\xed\xfe",  # 64 位
    b"\xca\xfe\xba\xbe", b"\xbe\xba\xfe\xca",  # FAT
    b"\xca\xfe\xba\xbf", b"\xbf\xba\xfe\xca",  # FAT64
}


def _is_macho(path: str) -> bool:
    try:
        with open(path, "rb") as f:
            return f.read(4) in MACHO_MAGICS
    except OSError:
        return False


def _zipinfo(arc: str, mode: int, mtime: float | None = None) -> zipfile.ZipInfo:
    """构造一个带 Unix 权限位的 ZipInfo，让 macOS 解包后保留可执行权限。"""
    t = time.localtime(mtime if mtime is not None else time.time())[:6]
    zi = zipfile.ZipInfo(arc, t)
    zi.create_system = 3  # 3 = Unix
    zi.external_attr = (mode & 0xFFFF) << 16
    zi.compress_type = zipfile.ZIP_DEFLATED
    return zi


def add(zf: zipfile.ZipFile, src: str, arc: str) -> None:
    if os.path.islink(src):
        target = os.readlink(src).encode("utf-8", "surrogateescape")
        zf.writestr(_zipinfo(arc, S_IFLNK | 0o777), target)
        return

    st = os.stat(src)
    if stat.S_ISDIR(st.st_mode):
        zf.writestr(_zipinfo(arc.rstrip("/") + "/", S_IFDIR | 0o755, st.st_mtime), b"")
        for name in sorted(os.listdir(src)):
            add(zf, os.path.join(src, name), f"{arc.rstrip('/')}/{name}")
    elif stat.S_ISREG(st.st_mode):
        with open(src, "rb") as f:
            data = f.read()
        mode = stat.S_IMODE(st.st_mode)
        # Windows 没有可执行位：Mach-O 一律按 0755 写入
        if _is_macho(src):
            mode |= 0o111
        zf.writestr(_zipinfo(arc, S_IFREG | mode, st.st_mtime), data)
    else:
        print(f"跳过特殊文件: {src}")


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print(__doc__)
        return 2

    app = os.path.abspath(argv[1])
    if not os.path.isdir(app) or not app.endswith(".app"):
        print(f"错误: 不是 .app 目录 -> {app}")
        return 2

    out = os.path.abspath(argv[2]) if len(argv) > 2 else os.path.splitext(app)[0] + "-unsigned.ipa"
    payload_root = "Payload/" + os.path.basename(app)

    print(f"源:   {app}")
    print(f"目标: {out}")

    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        add(zf, app, payload_root)

    with zipfile.ZipFile(out) as zf:
        names = zf.namelist()
        roots = sorted({n.split("/")[0] for n in names if n})
        print(f"完成: {len(names)} 个条目, 根目录: {roots}")
        ok = True
        for must in (payload_root + "/", payload_root + "/Info.plist"):
            hit = must in names
            ok = ok and hit
            print(("  OK    " if hit else "  缺失  ") + must)
        if roots != ["Payload"]:
            ok = False
            print("  警告  ipa 根目录必须只有 Payload/，否则无法安装")
        if not ok:
            return 1
    return 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")  # Windows 控制台默认 GBK 会乱码
        except (AttributeError, OSError):
            pass
    sys.exit(main(sys.argv))
