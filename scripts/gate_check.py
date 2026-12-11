#!/usr/bin/env python3
"""检查场景构建和渲染所需的确认记录。"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys


REQUIRED = {
    "theme": "配色方向",
    "style": "画面风格",
    "form": "影片形态",
    "voice": "配音方案与音色",
    "duration_sec": "目标时长",
    "cover": "封面规格",
    "render_channel": "渲染通道（png-fast / png / jpeg q95 / jpeg q82）",
}
RENDER = "render_channel"


def render_channel(value: object) -> str:
    """将已确认的通道归一化，兼容旧记录里的 JPEG 写法。"""
    if not isinstance(value, str):
        return ""
    channel = value.strip().lower()
    if channel in ("png-fast", "png"):
        return channel
    jpeg = re.fullmatch(r"jpe?g[ -]*q?\s*([1-9][0-9]?|100)", channel)
    return f"jpeg q{jpeg[1]}" if jpeg else ""


def confirmed(item: object) -> bool:
    """检查是否记录了明确的用户选择。"""
    if not isinstance(item, dict) or str(item.get("decided_by", "")).strip().lower() != "user":
        return False
    choice = item.get("choice")
    return bool(choice.strip()) if isinstance(choice, str) else bool(choice)


def initialize(path: Path) -> int:
    """生成空白记录，保留已经存在的选择。"""
    template = {key: {"choice": "", "decided_by": "", "at": ""} for key in REQUIRED}
    try:
        with path.open("x", encoding="utf-8") as out:
            json.dump(template, out, ensure_ascii=False, indent=2)
    except FileExistsError:
        print(f"保留已有确认记录：{path}")
    else:
        print(f"已生成确认模板：{path}")
    return 0


def main() -> int:
    """校验对应阶段，或为渲染器输出唯一的规范通道值。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", default=".")
    parser.add_argument("--phase", choices=("scenes", "render", "all"), default="all")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--init", action="store_true")
    mode.add_argument("--show", action="store_true")
    mode.add_argument("--print-channel", action="store_true", help="只检查并输出已确认的渲染通道")
    args = parser.parse_args()
    path = Path(args.project).resolve() / "consent.json"

    try:
        if args.init:
            return initialize(path)
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        if not isinstance(data, dict):
            raise ValueError("顶层应为 JSON 对象")
    except (OSError, ValueError) as exc:
        print(f"ERROR  无法读取或初始化 {path}：{exc}", file=sys.stderr)
        print("确认用户选择后填入记录，可先用 gate_check.py --init 生成模板。", file=sys.stderr)
        return 1

    channel_item = data.get(RENDER)
    channel = render_channel(channel_item.get("choice")) if confirmed(channel_item) else ""
    if args.show:
        for key, label in REQUIRED.items():
            item = data.get(key)
            value = item.get("choice") if isinstance(item, dict) else None
            ok = bool(channel) if key == RENDER else confirmed(item)
            print(f"[{'OK' if ok else '!!'}] {key} · {label} · {value or '(未确认)'}")
        return 0

    phase = "render" if args.print_channel else args.phase
    delegated = data.get("_override") == "user-said-you-decide"
    missing = []
    if phase in ("all", "scenes") and not delegated:
        missing.extend(key for key in REQUIRED if key != RENDER and not confirmed(data.get(key)))
    if phase in ("all", "render") and not channel:
        missing.append(RENDER)
    if missing:
        for key in missing:
            print(f"ERROR  {path.name} 的 {key} 尚未确认或格式无效（{REQUIRED[key]}）", file=sys.stderr)
        return 1
    print(channel if args.print_channel else f"确认检查通过（{phase}）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
