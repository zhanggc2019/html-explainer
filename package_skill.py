#!/usr/bin/env python3
"""将 Skill 的运行文件和授权材料打成 ZIP。"""

import argparse
import re
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


ROOT = Path(__file__).resolve().parent
FILES = (
    "SKILL.md", "README.md", "README.en.md", "CHANGELOG.md", "DESIGN.md", "DESIGN.en.md",
    "CONTRIBUTING.md", "LICENSE", "THIRD_PARTY_NOTICES.md",
    "setup_env.sh", "tts.env.example", "node/package.json", "node/package-lock.json",
    "assets/frame-template.html", "assets/cover-template.html",
    "assets/gsap.min.js", "assets/gsap-README.md", "assets/motion.js",
    "references/style-catalog.json",
)
DIRECTORIES = {
    "scripts": (".py", ".mjs"),
    "references": (".md",),
    "licenses": (".txt",),
}


def release_files(with_deps):
    """枚举可分发资源，避免遍历工作区里的项目和缓存。"""
    for name in FILES:
        yield ROOT / name
    for directory, extensions in DIRECTORIES.items():
        for file in sorted((ROOT / directory).glob("*")):
            if file.suffix in extensions and not file.name.startswith((".", "_")):
                yield file
    if with_deps:
        dep = ROOT / "node" / "node_modules" / "playwright-core"
        if not (dep / "package.json").is_file() or not dep.resolve().is_relative_to(ROOT):
            raise ValueError("请先安装锁定的 playwright-core，再使用 --with-deps。")
        for file in sorted(dep.rglob("*")):
            relative = file.relative_to(dep)
            if not any(part.startswith(".") for part in relative.parts):
                yield file


def main():
    """创建正式归档，可选带上已安装的 Node 运行依赖。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--with-deps", action="store_true", help="包含已安装的 playwright-core")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()

    skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
    version = re.search(r"^version:\s*([0-9.]+)\s*$", skill, re.M)[1]
    suffix = "-full" if args.with_deps else ""
    out = (args.out or ROOT / "dist" / f"html-explainer-v{version}{suffix}.zip").resolve()
    try:
        files = [file for file in release_files(args.with_deps)
                 if file.is_file() and not file.is_symlink()
                 and file.resolve().is_relative_to(ROOT) and file.resolve() != out]
    except ValueError as exc:
        parser.error(str(exc))

    out.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(out, "w", ZIP_DEFLATED, compresslevel=9) as bundle:
        for file in files:
            bundle.write(file, "html-explainer/" + file.relative_to(ROOT).as_posix())
    print(f"✓ 打包完成：{out}（{len(files)} 个文件）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
