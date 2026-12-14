"""Render crisp 1920x1080 story cards (headless Chrome) and transparent HUD overlays (Pillow)."""

from __future__ import annotations

import html
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

FONT_SANS_REG_CANDIDATES = (
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/System/Library/Fonts/Supplemental/Arial.ttf",
    "/System/Library/Fonts/Helvetica.ttc",
    "C:/Windows/Fonts/segoeui.ttf",
    "C:/Windows/Fonts/arial.ttf",
    "DejaVuSans.ttf",
    "Arial.ttf",
)
FONT_SANS_BOLD_CANDIDATES = (
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/System/Library/Fonts/Helvetica.ttc",
    "C:/Windows/Fonts/segoeuib.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
    "DejaVuSans-Bold.ttf",
    "Arial Bold.ttf",
)

GOLD = "#e5a23c"
GOLD_RGB = (229, 162, 60, 255)
WHITE_RGB = (247, 242, 236, 255)
MUTED_RGB = (196, 182, 168, 255)


def _format_markup_html(text: str, *, mode: str = "em") -> str:
    """Convert *highlighted* spans into safe HTML <em> or <span class='hl'> tags."""
    parts = re.split(r"(\*[^*]+\*)", text)
    out: list[str] = []
    for part in parts:
        if len(part) >= 2 and part.startswith("*") and part.endswith("*"):
            inner = html.escape(part[1:-1])
            if mode == "em":
                out.append(f"<em>{inner}</em>")
            else:
                out.append(f'<span class="hl">{inner}</span>')
        else:
            out.append(html.escape(part))
    return "".join(out).replace("\n", "<br>")


def _find_chrome() -> str:
    env_bin = os.environ.get("CHROME_BIN", "").strip()
    if env_bin:
        resolved = shutil.which(env_bin) or (env_bin if Path(env_bin).is_file() else None)
        if resolved:
            return resolved

    for candidate in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome", "msedge"):
        found = shutil.which(candidate)
        if found:
            return found

    static_paths = [
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    ]
    local_app_data = os.environ.get("LOCALAPPDATA", "").strip()
    if local_app_data:
        static_paths.append(str(Path(local_app_data) / "Google" / "Chrome" / "Application" / "chrome.exe"))

    for path_str in static_paths:
        if Path(path_str).is_file():
            return path_str

    raise RuntimeError(
        "Google Chrome, Chromium, or Microsoft Edge is required to render HTML story cards "
        "(or set the CHROME_BIN environment variable to the browser executable)."
    )


def _render_html_to_png(
    html_doc: str,
    out_path: Path,
    *,
    width: int = 1920,
    height: int = 1080,
) -> Path:
    chrome = _find_chrome()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    scale_factor = width / 1920.0
    with tempfile.TemporaryDirectory(prefix="holo_card_") as tmp:
        html_file = Path(tmp) / "slide.html"
        html_file.write_text(html_doc, encoding="utf-8")
        cmd = [
            chrome,
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--hide-scrollbars",
            f"--force-device-scale-factor={scale_factor:g}",
            "--window-size=1920,1080",
            f"--screenshot={out_path.resolve()}",
            html_file.resolve().as_uri(),
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    with Image.open(out_path) as im:
        if im.size != (width, height):
            im.convert("RGB").resize((width, height), Image.Resampling.LANCZOS).save(out_path, format="PNG")
    return out_path


_BASE_CSS = """
* { box-sizing: border-box; margin: 0; padding: 0; }
html, body {
  width: 1920px;
  height: 1080px;
  overflow: hidden;
  background: #090403;
  color: #f7efe6;
  font-family: 'Liberation Sans', 'DejaVu Sans', 'Segoe UI', 'Helvetica Neue', Arial, sans-serif;
  -webkit-font-smoothing: antialiased;
}
.canvas {
  position: relative;
  width: 1920px;
  height: 1080px;
  background:
    radial-gradient(circle at 50% 48%, rgba(88, 34, 15, 0.42) 0%, rgba(36, 13, 7, 0.65) 45%, #070302 100%);
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  padding: 96px 140px;
}
.bokeh {
  position: absolute;
  border-radius: 50%;
  pointer-events: none;
  filter: blur(2px);
}
.b1 { width: 120px; height: 120px; top: 150px; left: 320px; background: radial-gradient(circle, rgba(229,162,60,0.08), transparent 70%); }
.b2 { width: 170px; height: 170px; bottom: 130px; right: 260px; background: radial-gradient(circle, rgba(210,120,45,0.07), transparent 70%); }
.b3 { width: 90px; height: 90px; top: 280px; right: 420px; background: radial-gradient(circle, rgba(229,162,60,0.06), transparent 70%); }
.b4 { width: 140px; height: 140px; bottom: 220px; left: 210px; background: radial-gradient(circle, rgba(180,95,35,0.06), transparent 70%); }

.act-pill {
  position: absolute;
  top: 46px;
  left: 52px;
  display: inline-flex;
  align-items: center;
  gap: 12px;
  padding: 12px 24px;
  border-radius: 999px;
  background: rgba(34, 24, 20, 0.84);
  border: 1px solid rgba(229, 162, 60, 0.28);
  font-size: 18px;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  font-weight: 700;
}
.act-dot {
  width: 9px;
  height: 9px;
  border-radius: 50%;
  background: #e5a23c;
  box-shadow: 0 0 10px rgba(229, 162, 60, 0.8);
}
.act-prefix { color: #e5a23c; }
.act-label { color: #ece5dd; font-weight: 600; }

.serif {
  font-family: 'Liberation Serif', 'DejaVu Serif', Georgia, 'Times New Roman', serif;
  font-weight: 400;
  letter-spacing: -0.01em;
}
.serif em {
  font-style: italic;
  color: #e5a23c;
}
.hl {
  color: #e5a23c;
  font-weight: 700;
}
.eyebrow {
  font-size: 19px;
  letter-spacing: 0.24em;
  text-transform: uppercase;
  color: #c88c42;
  margin-bottom: 24px;
  font-weight: 700;
}
.hero-title {
  font-size: 102px;
  line-height: 1.08;
  text-align: center;
}
.stmt-wrap {
  max-width: 1400px;
  text-align: center;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 28px;
}
.stmt-title {
  font-size: 64px;
  line-height: 1.22;
}
.stmt-sub {
  font-size: 28px;
  line-height: 1.45;
  color: #b7a798;
  transition: opacity 0.2s;
  min-height: 44px;
}
.hidden { opacity: 0; }

/* Privacy split */
.privacy-grid {
  width: 1520px;
  display: grid;
  grid-template-columns: 0.95fr 1.25fr;
  gap: 84px;
  align-items: center;
}
.privacy-left .serif {
  font-size: 74px;
  line-height: 1.15;
}
.privacy-stack {
  display: flex;
  flex-direction: column;
  gap: 24px;
}
.feature-card {
  background: rgba(30, 18, 13, 0.78);
  border: 1px solid rgba(229, 162, 60, 0.22);
  border-radius: 18px;
  padding: 28px 34px;
  box-shadow: 0 12px 36px rgba(0, 0, 0, 0.35);
}
.card-head {
  display: flex;
  align-items: center;
  gap: 14px;
  font-size: 26px;
  font-weight: 700;
  color: #f6efe8;
  margin-bottom: 8px;
}
.card-check {
  width: 28px;
  height: 28px;
  border-radius: 50%;
  border: 1.5px solid #e5a23c;
  color: #e5a23c;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  font-size: 16px;
  flex-shrink: 0;
}
.card-body {
  font-size: 20px;
  line-height: 1.45;
  color: #b4a393;
  padding-left: 42px;
}

/* Temple 2x2 grid */
.temple-wrap {
  width: 1480px;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 54px;
}
.temple-title {
  font-size: 56px;
  text-align: center;
}
.grid-2x2 {
  width: 100%;
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 28px;
}
.num-card {
  background: rgba(29, 17, 12, 0.80);
  border: 1px solid rgba(229, 162, 60, 0.22);
  border-radius: 18px;
  padding: 34px 38px;
}
.num-tag {
  font-size: 16px;
  letter-spacing: 0.16em;
  color: #d99738;
  font-weight: 700;
  margin-bottom: 10px;
}
.num-title {
  font-size: 30px;
  font-weight: 700;
  color: #f7efe6;
  margin-bottom: 10px;
}
.num-desc {
  font-size: 20px;
  line-height: 1.45;
  color: #b2a090;
}

/* Finale */
.finale-wrap {
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  gap: 44px;
}
.finale-title {
  font-size: 92px;
  line-height: 1.12;
}
.pill-row {
  display: flex;
  gap: 18px;
  flex-wrap: wrap;
  justify-content: center;
}
.tag-pill {
  padding: 13px 26px;
  border-radius: 999px;
  background: rgba(34, 21, 15, 0.86);
  border: 1px solid rgba(229, 162, 60, 0.34);
  font-size: 20px;
  color: #ece3da;
}
.finale-foot {
  margin-top: 12px;
  font-size: 16px;
  letter-spacing: 0.24em;
  color: #9e8875;
  text-transform: uppercase;
}
"""


def _badge_html(badge: dict[str, str] | None) -> str:
    if not badge:
        return ""
    prefix = html.escape(badge.get("prefix", ""))
    label = html.escape(badge.get("label", ""))
    return (
        '<div class="act-pill">'
        '<span class="act-dot"></span>'
        f'<span class="act-prefix">{prefix}</span>'
        f'<span class="act-label">{label}</span>'
        "</div>"
    )


def render_slide_png(
    spec: dict[str, Any],
    out_path: str | Path,
    *,
    reveal_count: int | None = None,
    reveal_subline: bool = True,
    width: int = 1920,
    height: int = 1080,
) -> Path:
    """Render a crisp 1080p or 4K dark story card PNG from a structured slide specification."""
    layout = spec.get("layout", "statement")
    badge_html = _badge_html(spec.get("badge"))

    if layout == "hero_title":
        eyebrow = html.escape(spec.get("eyebrow", ""))
        title_html = _format_markup_html(spec.get("title", ""), mode="em")
        body = (
            f'<div class="eyebrow">{eyebrow}</div>'
            f'<h1 class="serif hero-title">{title_html}</h1>'
        )
    elif layout == "statement":
        title_html = _format_markup_html(spec.get("title", ""), mode="em")
        sub = spec.get("subtitle", "")
        sub_html = _format_markup_html(sub, mode="span") if sub else ""
        sub_cls = "stmt-sub" if (reveal_subline and sub_html) else "stmt-sub hidden"
        body = (
            '<div class="stmt-wrap">'
            f'<h1 class="serif stmt-title">{title_html}</h1>'
            f'<p class="{sub_cls}">{sub_html}</p>'
            "</div>"
        )
    elif layout == "privacy_split":
        title_html = _format_markup_html(spec.get("title", "Private\n*by design.*"), mode="em")
        items = spec.get("items", [])
        shown = len(items) if reveal_count is None else reveal_count
        cards_html: list[str] = []
        for idx, item in enumerate(items):
            cls = "feature-card" if idx < shown else "feature-card hidden"
            cards_html.append(
                f'<div class="{cls}">'
                f'<div class="card-head"><span class="card-check">&#10003;</span>'
                f'<span>{html.escape(item.get("title", ""))}</span></div>'
                f'<div class="card-body">{html.escape(item.get("subtitle", ""))}</div>'
                "</div>"
            )
        body = (
            '<div class="privacy-grid">'
            f'<div class="privacy-left"><h1 class="serif">{title_html}</h1></div>'
            f'<div class="privacy-stack">{"".join(cards_html)}</div>'
            "</div>"
        )
    elif layout == "temple_grid":
        title_html = _format_markup_html(spec.get("title", "Built for *every temple.*"), mode="em")
        items = spec.get("items", [])
        shown = len(items) if reveal_count is None else reveal_count
        cards_html = []
        for idx, item in enumerate(items):
            cls = "num-card" if idx < shown else "num-card hidden"
            cards_html.append(
                f'<div class="{cls}">'
                f'<div class="num-tag">{html.escape(item.get("num", f"{idx + 1:02d}"))}</div>'
                f'<div class="num-title">{html.escape(item.get("title", ""))}</div>'
                f'<div class="num-desc">{html.escape(item.get("subtitle", ""))}</div>'
                "</div>"
            )
        body = (
            '<div class="temple-wrap">'
            f'<h1 class="serif temple-title">{title_html}</h1>'
            f'<div class="grid-2x2">{"".join(cards_html)}</div>'
            "</div>"
        )
    elif layout == "finale":
        title_html = _format_markup_html(spec.get("title", "Every devotee.\n*Remembered.*"), mode="em")
        pills = spec.get("pills", [])
        shown = len(pills) if reveal_count is None else reveal_count
        pills_html = "".join(
            f'<div class="tag-pill{"" if idx < shown else " hidden"}">{html.escape(p)}</div>'
            for idx, p in enumerate(pills)
        )
        footer = html.escape(spec.get("footer", ""))
        body = (
            '<div class="finale-wrap">'
            f'<h1 class="serif finale-title">{title_html}</h1>'
            f'<div class="pill-row">{pills_html}</div>'
            f'<div class="finale-foot">{footer}</div>'
            "</div>"
        )
    else:
        raise ValueError(f"Unknown slide layout: {layout!r}")

    doc = (
        "<!DOCTYPE html><html><head><meta charset='utf-8'>"
        f"<style>{_BASE_CSS}</style></head><body>"
        '<div class="canvas">'
        '<div class="bokeh b1"></div><div class="bokeh b2"></div>'
        '<div class="bokeh b3"></div><div class="bokeh b4"></div>'
        f"{badge_html}{body}</div></body></html>"
    )
    return _render_html_to_png(doc, Path(out_path), width=width, height=height)


def _load_font(
    candidates: str | tuple[str, ...],
    size: int,
) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    paths = (candidates,) if isinstance(candidates, str) else candidates
    for path in paths:
        try:
            return ImageFont.truetype(path, size=size)
        except OSError:
            continue
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def _tokenize_markup(text: str) -> list[tuple[str, bool]]:
    """Split text into [(word_with_space, is_highlighted)] tokens."""
    tokens: list[tuple[str, bool]] = []
    for part in re.split(r"(\*[^*]+\*)", text):
        if not part:
            continue
        is_hl = len(part) >= 2 and part.startswith("*") and part.endswith("*")
        clean = part[1:-1] if is_hl else part
        for word in clean.split(" "):
            if word:
                tokens.append((word, is_hl))
    return tokens


def _wrap_tokens(
    tokens: list[tuple[str, bool]],
    font_reg: ImageFont.FreeTypeFont,
    font_bold: ImageFont.FreeTypeFont,
    max_width: int,
) -> list[list[tuple[str, bool]]]:
    lines: list[list[tuple[str, bool]]] = []
    cur: list[tuple[str, bool]] = []
    cur_w = 0
    space_w = int(round(font_reg.getlength(" ")))
    for word, is_hl in tokens:
        f = font_bold if is_hl else font_reg
        w = int(round(f.getlength(word)))
        added = w if not cur else space_w + w
        if cur and cur_w + added > max_width:
            lines.append(cur)
            cur = [(word, is_hl)]
            cur_w = w
        else:
            cur.append((word, is_hl))
            cur_w += added
    if cur:
        lines.append(cur)
    return lines


def render_hud_overlay_png(
    out_path: str | Path,
    *,
    badge: dict[str, str] | None = None,
    toast: dict[str, str] | None = None,
    speaker: str | None = None,
    caption: str | None = None,
    width: int = 1920,
    height: int = 1080,
) -> Path:
    """Render a transparent 1080p or 4K RGBA HUD overlay PNG (act badge, status toast, subtitle box)."""
    s = width / 1920.0

    def sc(val: float) -> int:
        return max(1, int(round(val * s)))

    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    f_badge_bold = _load_font(FONT_SANS_BOLD_CANDIDATES, sc(18))
    f_badge_reg = _load_font(FONT_SANS_REG_CANDIDATES, sc(18))
    f_toast_title = _load_font(FONT_SANS_BOLD_CANDIDATES, sc(19))
    f_toast_sub = _load_font(FONT_SANS_REG_CANDIDATES, sc(15))
    f_speaker = _load_font(FONT_SANS_BOLD_CANDIDATES, sc(18))
    f_cap_reg = _load_font(FONT_SANS_REG_CANDIDATES, sc(32))
    f_cap_bold = _load_font(FONT_SANS_BOLD_CANDIDATES, sc(32))

    # 1. Top-left act pill
    if badge:
        prefix = badge.get("prefix", "").upper()
        label = badge.get("label", "").upper()
        px_x, px_y = sc(48), sc(42)
        pad_x, pad_y = sc(22), sc(13)
        dot_r = sc(5)
        gap = sc(12)
        w_pre = int(round(f_badge_bold.getlength(prefix + "  "))) if prefix else 0
        w_lbl = int(round(f_badge_reg.getlength(label)))
        pill_w = pad_x * 2 + dot_r * 2 + gap + w_pre + w_lbl
        pill_h = sc(46)
        draw.rounded_rectangle(
            [px_x, px_y, px_x + pill_w, px_y + pill_h],
            radius=sc(23),
            fill=(30, 24, 21, 224),
            outline=(229, 162, 60, 80),
            width=sc(1),
        )
        cx = px_x + pad_x + dot_r
        cy = px_y + pill_h // 2
        draw.ellipse([cx - dot_r, cy - dot_r, cx + dot_r, cy + dot_r], fill=GOLD_RGB)
        tx = cx + dot_r + gap
        if prefix:
            draw.text((tx, px_y + pad_y), prefix, font=f_badge_bold, fill=GOLD_RGB)
            tx += w_pre
        draw.text((tx, px_y + pad_y), label, font=f_badge_reg, fill=WHITE_RGB)

    # 2. Top-right status toast pill
    if toast:
        icon = toast.get("icon", "check")
        title = toast.get("title", "")
        subtitle = toast.get("subtitle", "")
        pad_x = sc(22)
        icon_block = sc(32)
        tw = max(
            int(round(f_toast_title.getlength(title))),
            int(round(f_toast_sub.getlength(subtitle))) if subtitle else 0,
        )
        box_w = max(sc(270), tw + pad_x * 2 + icon_block)
        box_h = sc(68) if subtitle else sc(48)
        x1 = width - sc(48)
        x0 = x1 - box_w
        y0 = sc(42)
        draw.rounded_rectangle(
            [x0, y0, x1, y0 + box_h],
            radius=sc(16),
            fill=(30, 24, 21, 228),
            outline=(229, 162, 60, 90),
            width=sc(1),
        )
        icx = x0 + pad_x + sc(10)
        icy = y0 + sc(22)
        r_ring = sc(10)
        draw.ellipse([icx - r_ring, icy - r_ring, icx + r_ring, icy + r_ring], outline=GOLD_RGB, width=sc(2))
        if icon in ("◎", "dot", "target"):
            r_dot = sc(4)
            draw.ellipse([icx - r_dot, icy - r_dot, icx + r_dot, icy + r_dot], fill=GOLD_RGB)
        else:
            draw.line(
                [(icx - sc(5), icy), (icx - sc(1), icy + sc(4)), (icx + sc(5), icy - sc(4))],
                fill=GOLD_RGB,
                width=sc(2),
            )
        tx = x0 + pad_x + icon_block
        draw.text((tx, y0 + sc(11)), title, font=f_toast_title, fill=GOLD_RGB)
        if subtitle:
            draw.text((tx, y0 + sc(38)), subtitle, font=f_toast_sub, fill=MUTED_RGB)

    # 3. Bottom-center subtitle pill
    if caption:
        max_text_w = sc(1140)
        tokens = _tokenize_markup(caption)
        lines = _wrap_tokens(tokens, f_cap_reg, f_cap_bold, max_text_w)
        line_h = sc(44)
        space_w = int(round(f_cap_reg.getlength(" ")))

        line_widths: list[int] = []
        for line in lines:
            lw = 0
            for idx, (word, is_hl) in enumerate(line):
                f = f_cap_bold if is_hl else f_cap_reg
                lw += int(round(f.getlength(word)))
                if idx < len(line) - 1:
                    lw += space_w
            line_widths.append(lw)

        sp_label = (speaker or "").upper().strip()
        sp_w = int(round(f_speaker.getlength(sp_label))) if sp_label else 0
        content_w = max(max(line_widths, default=0), sp_w)
        box_w = min(sc(1320), max(sc(520), content_w + sc(88)))
        top_pad = sc(20)
        sp_block = sc(32) if sp_label else 0
        bot_pad = sc(22)
        box_h = top_pad + sp_block + len(lines) * line_h + bot_pad

        x0 = (width - box_w) // 2
        y1 = height - sc(58)
        y0 = y1 - box_h
        draw.rounded_rectangle(
            [x0, y0, x0 + box_w, y1],
            radius=sc(22),
            fill=(22, 16, 13, 228),
            outline=(229, 162, 60, 75),
            width=sc(1),
        )

        cur_y = y0 + top_pad
        if sp_label:
            draw.text(((width - sp_w) // 2, cur_y), sp_label, font=f_speaker, fill=GOLD_RGB)
            cur_y += sp_block

        for line, lw in zip(lines, line_widths):
            cur_x = (width - lw) // 2
            for idx, (word, is_hl) in enumerate(line):
                f = f_cap_bold if is_hl else f_cap_reg
                color = GOLD_RGB if is_hl else WHITE_RGB
                draw.text((cur_x, cur_y), word, font=f, fill=color)
                cur_x += int(round(f.getlength(word)))
                if idx < len(line) - 1:
                    cur_x += space_w
            cur_y += line_h

    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, format="PNG")
    return out
