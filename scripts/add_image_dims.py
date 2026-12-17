#!/usr/bin/env python3
"""给 _posts 里的本地图片补上 width/height（按真实像素比缩放）和懒加载属性。

背景：博客图片多以 <img src="/static/img/..."> 形式内嵌，未写尺寸，
浏览器加载前不知道占位高度，导致文章页 CLS（布局偏移）。
本脚本读取本地图片真实尺寸，只修改“缺属性”的图片：

- 已有 width：按比例补 height（保证宽高比和显示宽度一致）
- 已有 height：按比例补 width
- 都没有：写入真实宽高
- 仅本地文件；远程图片和 Liquid 模板图片跳过
- 跳过 fenced code block / {% highlight %} / 行内代码，避免误改示例代码

用法：
    python3 scripts/add_image_dims.py            # 直接修改
    python3 scripts/add_image_dims.py --dry-run  # 只看会改哪些文件
"""
import argparse
import re
import sys
from pathlib import Path

try:
    from PIL import Image, ImageOps
except ImportError:
    sys.exit("需要 Pillow：pip install Pillow")

ROOT = Path(__file__).resolve().parent.parent
POSTS = ROOT / "_posts"

IMG_TAG = re.compile(r"<img\b[^>]*>", re.I)
MD_IMG = re.compile(r"!\[([^\]]*)\]\(\s*([^\s)]+)(?:\s+([\"'])(.*?)\3)?\s*\)")
SRC_ATTR = re.compile(r"\bsrc\s*=\s*([\"'])(.*?)\1", re.I)
WIDTH_ATTR = re.compile(r"\bwidth\s*=\s*[\"']?\s*(\d+)\s*(?:px)?", re.I)
HEIGHT_ATTR = re.compile(r"\bheight\s*=\s*[\"']?\s*(\d+)\s*(?:px)?", re.I)


def local_path(src: str):
    """把 <img src> 映射到本地文件，不存在返回 None。"""
    src = src.split("?")[0].split("#")[0].strip()
    if not src or src.startswith(("http://", "https://", "//", "data:")):
        return None
    if "{" in src or "}" in src:  # Liquid / Django 模板变量
        return None
    for candidate in (ROOT / src.lstrip("/"), POSTS / src, POSTS / Path(src).name):
        if candidate.is_file():
            return candidate
    return None


def image_size(path: Path):
    try:
        with Image.open(path) as im:
            im = ImageOps.exif_transpose(im)
            return im.size
    except Exception:
        return None


def is_code_fence(line: str) -> bool:
    s = line.strip()
    return s.startswith("```") or s.startswith("~~~")


def is_highlight_start(line: str) -> bool:
    return line.strip().startswith("{% highlight")


def is_highlight_end(line: str) -> bool:
    return line.strip().startswith("{% endhighlight")


def add_attrs(tag: str, src: str, natural):
    """按现有 width/height 推导缺失的一维，返回修改后的标签。"""
    nw, nh = natural
    if not nw or not nh:
        return tag

    w_match = WIDTH_ATTR.search(tag)
    h_match = HEIGHT_ATTR.search(tag)
    if w_match and h_match:
        return tag

    width = int(w_match.group(1)) if w_match else None
    height = int(h_match.group(1)) if h_match else None
    if width and not height:
        height = max(1, round(nh * width / nw))
    elif height and not width:
        width = max(1, round(nw * height / nh))
    elif not width and not height:
        width, height = nw, nh

    extra = []
    if not w_match:
        extra.append(f'width="{width}"')
    if not h_match:
        extra.append(f'height="{height}"')
    if not re.search(r"\bloading\s*=", tag, re.I):
        extra.append('loading="lazy"')
    if not re.search(r"\bdecoding\s*=", tag, re.I):
        extra.append('decoding="async"')
    if not extra:
        return tag

    insertion = " " + " ".join(extra)
    closing = "/>" if tag.rstrip().endswith("/>") else ">"
    body = tag.rstrip()[: -len(closing)].rstrip()
    return body + insertion + closing


def process_md_image(match: re.Match):
    alt, src, _q, title = match.groups()
    path = local_path(src)
    if not path:
        return match.group(0)
    natural = image_size(path)
    if not natural:
        return match.group(0)
    nw, nh = natural
    title_attr = f' title="{title}"' if title else ""
    return (
        f'<img src="{src}" alt="{alt}" width="{nw}" height="{nh}"'
        f'{title_attr} loading="lazy" decoding="async">'
    )


def process_segment(segment: str):
    def repl(match: re.Match):
        tag = match.group(0)
        src_match = SRC_ATTR.search(tag)
        if not src_match:
            return tag
        path = local_path(src_match.group(2))
        if not path:
            return tag
        natural = image_size(path)
        if not natural:
            return tag
        return add_attrs(tag, src_match.group(2), natural)

    return IMG_TAG.sub(repl, segment)


def process_line(line: str) -> str:
    """跳过行内代码，只处理普通文本。"""
    parts = re.split(r"(`[^`]*`)", line)
    out = []
    for i, part in enumerate(parts):
        if i % 2 == 1:  # 行内代码
            out.append(part)
        else:
            part = process_segment(part)
            out.append(MD_IMG.sub(process_md_image, part))
    return "".join(out)


def process_file(path: Path, dry_run: bool):
    original = path.read_text(encoding="utf-8")
    in_fence = False
    in_highlight = False
    changed = False
    lines = []

    for line in original.splitlines(keepends=True):
        if is_highlight_start(line):
            in_highlight = True
        elif is_highlight_end(line):
            in_highlight = False
            lines.append(line)
            continue
        elif is_code_fence(line):
            in_fence = not in_fence
            lines.append(line)
            continue

        if in_fence or in_highlight:
            lines.append(line)
            continue

        new_line = process_line(line)
        if new_line != line:
            changed = True
        lines.append(new_line)

    if changed and not dry_run:
        path.write_text("".join(lines), encoding="utf-8")
    return changed


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    changed_files = []
    for path in sorted(POSTS.glob("*.md")):
        if process_file(path, args.dry_run):
            changed_files.append(path.name)

    verb = "将修改" if args.dry_run else "已修改"
    print(f"{verb} {len(changed_files)} 个文件")
    for name in changed_files:
        print("  -", name)


if __name__ == "__main__":
    main()
