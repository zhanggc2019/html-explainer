#!/usr/bin/env python3
"""检查渲染环境，可选补装项目依赖。"""

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
NODE_DIR = ROOT / "node"
PY_DEPS = ("numpy", "pillow", "imageio-ffmpeg")
EDGE_TTS_MIN = (7, 3, 1)
EDGE_TTS_REQUIREMENT = "edge-tts==" + ".".join(map(str, EDGE_TTS_MIN))


def command(args, timeout=20):
    """捕获自检输出，给失败或超时返回可读诊断。"""
    try:
        result = subprocess.run(args, capture_output=True, encoding="utf-8", errors="replace", timeout=timeout)
        return result.returncode == 0, (result.stdout if result.returncode == 0 else result.stderr).strip()
    except (OSError, subprocess.TimeoutExpired) as exc:
        return False, str(exc)


def install(args):
    """执行明确请求的安装并实时显示进度。"""
    try:
        return subprocess.run(args, check=False).returncode == 0
    except OSError as exc:
        print(f"安装失败：{exc}")
        return False


def python_dependencies(include_edge):
    """实测导入公共依赖，并按需检查 Edge TTS 的最低版本。"""
    code = "import numpy, PIL, imageio_ffmpeg"
    if include_edge:
        code += ("; import edge_tts, importlib.metadata as m; "
                 f"assert tuple(map(int, m.version('edge-tts').split('.')[:3])) >= {EDGE_TTS_MIN!r}")
    return command([sys.executable, "-c", code])[0]


def find_node():
    """优先使用 PATH，再查找 WorkBuddy 托管的 Node。"""
    node = shutil.which("node")
    if node:
        return node
    managed = Path.home() / ".workbuddy" / "binaries" / "node" / "versions"
    name = "node.exe" if os.name == "nt" else "node"
    for node_path in sorted(managed.glob(f"*/{name}"), reverse=True):
        if node_path.is_file():
            os.environ["PATH"] = str(node_path.parent) + os.pathsep + os.environ.get("PATH", "")
            return str(node_path)
    return None


def main():
    """验证锁定的 Node 包、实际浏览器启动和 FFmpeg。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--install", action="store_true", help="联网补装缺失依赖")
    parser.add_argument("--provider", choices=("edge", "volcano"),
                        help="检查所选配音引擎的依赖，默认只检查公共依赖")
    args = parser.parse_args()
    if sys.version_info < (3, 9):
        parser.error(f"当前 Python 为 {sys.version.split()[0]}，最低支持 3.9。")
    print(f"Python {sys.version.split()[0]} · {sys.executable}", flush=True)
    missing = []
    include_edge = args.provider == "edge"
    requirements = (*PY_DEPS, EDGE_TTS_REQUIREMENT) if include_edge else PY_DEPS
    python_ok = python_dependencies(include_edge)
    if args.install and not python_ok:
        pip_args = [sys.executable, "-m", "pip", "install"]
        if sys.prefix == sys.base_prefix:
            pip_args.append("--user")
        install([*pip_args, *requirements])
        python_ok = python_dependencies(include_edge)
    if not python_ok:
        missing.append("Python 依赖：" + " ".join(requirements))

    lock = json.loads((NODE_DIR / "package-lock.json").read_text(encoding="utf-8"))
    locked = lock["packages"]["node_modules/playwright-core"]
    minimum = int(re.match(r">=(\d+)", locked["engines"]["node"])[1])
    node = find_node()
    ok, version = command([node, "--version"]) if node else (False, "")
    match = re.match(r"v(\d+)", version)
    if not ok or not match or int(match[1]) < minimum:
        missing.append(f"Node {minimum}+（已检测：{version or '无'}）")
    else:
        print(f"Node {version} · {node}", flush=True)
        cli = NODE_DIR / "node_modules" / "playwright-core" / "cli.js"
        npm = shutil.which("npm.cmd" if os.name == "nt" else "npm")

        def playwright_ready():
            """核对实际安装版本与锁文件一致。"""
            try:
                pkg = json.loads((cli.parent / "package.json").read_text(encoding="utf-8"))
                return cli.is_file() and pkg["version"] == locked["version"]
            except (OSError, ValueError, KeyError):
                return False

        if args.install and not playwright_ready() and npm:
            install([npm, "ci", "--prefix", str(NODE_DIR), "--no-audit", "--no-fund"])
        if not playwright_ready():
            missing.append(f"playwright-core {locked['version']}（运行 npm ci --prefix node）")
        else:
            check = [node, ROOT / "scripts" / "browser_runtime.mjs"]
            browser_ok, detail = command(check)
            if args.install and not browser_ok and not os.environ.get("BROWSER_PATH"):
                install([node, cli, "install", "chromium"])
                browser_ok, detail = command(check)
            if browser_ok:
                print(f"Chromium 已启动 · {detail}")
            else:
                missing.append(f"浏览器启动失败：{detail.splitlines()[0] if detail else '无诊断'}")

    ffmpeg = os.environ.get("FFMPEG_PATH") or shutil.which("ffmpeg")
    if not ffmpeg:
        ok, fallback = command([sys.executable, "-c", "import imageio_ffmpeg;print(imageio_ffmpeg.get_ffmpeg_exe())"])
        if ok:
            ffmpeg = fallback
    if not ffmpeg or not command([ffmpeg, "-version"])[0]:
        missing.append("FFmpeg（PATH / FFMPEG_PATH / imageio-ffmpeg）")
    if not (ROOT / "assets" / "gsap.min.js").is_file():
        missing.append("assets/gsap.min.js（请重新解压 Skill 包）")
    if missing:
        for item in missing:
            print(f"缺失或不可用 · {item}", file=sys.stderr)
        return 1
    print("环境就绪")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
