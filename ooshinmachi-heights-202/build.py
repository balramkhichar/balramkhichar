#!/usr/bin/env python3
"""Export the public Ooshinmachi Heights 202 Notion site to static HTML."""

from __future__ import annotations

import html
import json
import re
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT_ID = "1ae4045d-98a8-8027-aaf4-e1062b0625fd"
SPACE_ID = "edf3338a-d675-4420-a2ca-9bcd1c894876"
CACHE_DIR = Path("/tmp/notion-export")
OUT_DIR = Path(__file__).resolve().parent
ASSETS = OUT_DIR / "assets"
IMAGES = ASSETS / "images"
ICONS = ASSETS / "icons"

UA = "Mozilla/5.0 (compatible; notion-html-export/1.0)"

PAGE_SLUGS = {
    ROOT_ID: "index",
    "1b64045d-98a8-8077-a23b-f47e4a9f7e29": "access",
    "1b64045d-98a8-80ab-814f-c18ab707a0a4": "check-in",
    "1b64045d-98a8-804b-ac9a-c6043e2cca77": "check-out",
    "1b64045d-98a8-80ac-9012-fc316d3bdfbb": "parking",
    "1b64045d-98a8-8039-8502-c031dd884ce0": "taxi",
    "1b64045d-98a8-80b9-a9ed-e4a976f29190": "lost",
    "1b64045d-98a8-8007-b22c-e9005406d81c": "wifi",
    "28a4045d-98a8-805f-86cd-e8bee0efdf40": "water-heater",
    "1b64045d-98a8-8077-bcc5-ea2c512e8cf6": "emergency",
    "1b64045d-98a8-8013-8763-e3ae2c785044": "house-rules",
    "1b64045d-98a8-8039-a8ca-e89b82b6346c": "house-manual",
}

NAV_ORDER = [
    "1b64045d-98a8-8077-a23b-f47e4a9f7e29",
    "1b64045d-98a8-80ab-814f-c18ab707a0a4",
    "1b64045d-98a8-804b-ac9a-c6043e2cca77",
    "1b64045d-98a8-80ac-9012-fc316d3bdfbb",
    "1b64045d-98a8-8039-8502-c031dd884ce0",
    "1b64045d-98a8-80b9-a9ed-e4a976f29190",
    "1b64045d-98a8-8007-b22c-e9005406d81c",
    "28a4045d-98a8-805f-86cd-e8bee0efdf40",
    "1b64045d-98a8-8077-bcc5-ea2c512e8cf6",
    "1b64045d-98a8-8013-8763-e3ae2c785044",
    "1b64045d-98a8-8039-a8ca-e89b82b6346c",
]


def unwrap(entry: dict) -> dict:
    if not entry:
        return {}
    value = entry.get("value", entry)
    if isinstance(value, dict) and "value" in value and "id" in value.get("value", {}):
        return value["value"]
    if isinstance(value, dict) and "id" in value:
        return value
    return value if isinstance(value, dict) else {}


def plain_text(title) -> str:
    if not title:
        return ""
    return re.sub(r"[ \t]+", " ", "".join(part[0] if part else "" for part in title)).strip()


def fetch_json(page_id: str) -> dict:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    path = CACHE_DIR / f"{page_id}.json"
    if path.exists() and path.stat().st_size > 100:
        return json.loads(path.read_text())
    url = f"https://notion-api.splitbee.io/v1/page/{page_id.replace('-', '')}"
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = json.loads(resp.read().decode())
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return data


def slug_file(page_id: str) -> str:
    return f"{PAGE_SLUGS.get(page_id, page_id)}.html"


def href_for(page_id: str) -> str:
    return slug_file(page_id)


def notion_image_url(attachment: str, block_id: str) -> str:
    encoded = urllib.parse.quote(attachment, safe="")
    return (
        f"https://www.notion.so/image/{encoded}"
        f"?table=block&id={block_id}&spaceId={SPACE_ID}&cache=v2"
    )


def download(url: str, dest: Path) -> bool:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 0:
        return True
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            dest.write_bytes(resp.read())
        print(f"  saved {dest.name} ({dest.stat().st_size} bytes)")
        return True
    except Exception as exc:
        print(f"  FAIL {url[:90]} -> {exc}")
        return False


def ext_from_name(name: str, default: str = ".bin") -> str:
    suffix = Path(name).suffix.lower()
    if suffix in {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".pdf"}:
        return suffix
    return default


def safe_filename(name: str) -> str:
    name = re.sub(r"[^\w.\-]+", "_", name, flags=re.UNICODE)
    return name.strip("._") or "file"


def asset_name(prefix: str, block_id: str, original: str) -> str:
    stem = safe_filename(Path(original).stem)[:48]
    ext = ext_from_name(original, ext_from_name(stem, ".png"))
    short = block_id.replace("-", "")
    extra = f"_{stem}" if stem and stem.lower() not in {"image", "file"} else ""
    return f"{prefix}{short}{extra}{ext}"


def render_rich(title) -> str:
    if not title:
        return ""
    parts = []
    for part in title:
        text = part[0] if part else ""
        decorations = part[1] if len(part) > 1 else []
        fragment = html.escape(text).replace("\n", "<br>\n")
        href = None
        color = None
        for deco in decorations or []:
            if not deco:
                continue
            kind = deco[0]
            if kind == "b":
                fragment = f"<strong>{fragment}</strong>"
            elif kind == "i":
                fragment = f"<em>{fragment}</em>"
            elif kind == "s":
                fragment = f"<s>{fragment}</s>"
            elif kind == "c":
                fragment = f"<code>{fragment}</code>"
            elif kind == "_":
                fragment = f"<u>{fragment}</u>"
            elif kind == "a" and len(deco) > 1:
                href = deco[1]
            elif kind == "h" and len(deco) > 1:
                color = deco[1]
        if color:
            fragment = f'<span class="hl-{html.escape(color)}">{fragment}</span>'
        if href:
            fragment = (
                f'<a href="{html.escape(href, quote=True)}" target="_blank" '
                f'rel="noopener noreferrer">{fragment}</a>'
            )
        parts.append(fragment)
    return "".join(parts)


PHONE_RE = re.compile(
    r"(?<![\w@])((?:\+?\d[\d\- ]{7,}\d)|(?<!\d)(?:110|119)(?!\d))"
)


def linkify_phones(markup: str) -> str:
    def repl(match: re.Match) -> str:
        raw = match.group(1)
        digits = re.sub(r"\D", "", raw)
        if len(digits) < 3:
            return raw
        return f'<a class="tel" href="tel:{digits}">{raw}</a>'

    return PHONE_RE.sub(repl, markup)


class Exporter:
    def __init__(self) -> None:
        self.pages: dict[str, dict] = {}
        self.blocks: dict[str, dict] = {}
        self.image_files: dict[str, str] = {}
        self.icon_files: dict[str, str] = {}
        self.titles: dict[str, str] = {}
        self.page_icons: dict[str, str] = {}

    def load_pages(self) -> None:
        for page_id in PAGE_SLUGS:
            print(f"  page {page_id}")
            data = fetch_json(page_id)
            self.pages[page_id] = data
            for bid, entry in data.items():
                block = unwrap(entry)
                if block:
                    self.blocks[bid] = block
            page = unwrap(data.get(page_id, {}))
            self.titles[page_id] = plain_text((page.get("properties") or {}).get("title")) or page_id

    def collect_and_download_assets(self) -> None:
        IMAGES.mkdir(parents=True, exist_ok=True)
        ICONS.mkdir(parents=True, exist_ok=True)

        for bid, block in self.blocks.items():
            btype = block.get("type")
            fmt = block.get("format") or {}
            props = block.get("properties") or {}

            if btype == "image":
                source = (props.get("source") or [[None]])[0][0]
                title = plain_text(props.get("title")) or "image.png"
                if source:
                    dest = IMAGES / asset_name("", bid, title if Path(title).suffix else source)
                    if download(notion_image_url(source, bid), dest):
                        self.image_files[bid] = f"assets/images/{dest.name}"

            if btype == "page":
                cover = fmt.get("page_cover")
                if cover and str(cover).startswith("attachment:"):
                    dest = IMAGES / asset_name("cover_", bid, cover.split(":")[-1])
                    if download(notion_image_url(cover, bid), dest):
                        self.image_files[f"cover:{bid}"] = f"assets/images/{dest.name}"
                icon = fmt.get("page_icon")
                if icon and str(icon).startswith("attachment:"):
                    dest = IMAGES / asset_name("icon_", bid, icon.split(":")[-1])
                    if download(notion_image_url(icon, bid), dest):
                        self.page_icons[bid] = f"assets/images/{dest.name}"
                elif icon and str(icon).startswith("/icons/"):
                    dest = ICONS / Path(icon).name
                    url = "https://www.notion.so" + icon
                    if download(url, dest):
                        self.page_icons[bid] = f"assets/icons/{dest.name}"
                elif icon:
                    self.page_icons[bid] = icon  # emoji

            if btype == "bookmark":
                for key, prefix in (("bookmark_icon", "bmicon_"), ("bookmark_cover", "bmcover_")):
                    url = fmt.get(key)
                    if not url:
                        continue
                    path_name = urllib.parse.urlparse(url).path or f"{key}.png"
                    dest = IMAGES / asset_name(prefix, bid, path_name)
                    if download(url, dest):
                        self.image_files[f"{key}:{bid}"] = f"assets/images/{dest.name}"

    def icon_html(self, page_id: str, size_class: str = "icon") -> str:
        icon = self.page_icons.get(page_id, "")
        if not icon:
            return f'<span class="{size_class} emoji">📄</span>'
        if icon.startswith("assets/"):
            return (
                f'<img class="{size_class}" src="{html.escape(icon, quote=True)}" '
                f'alt="" width="32" height="32">'
            )
        return f'<span class="{size_class} emoji">{html.escape(icon)}</span>'

    def render_blocks(self, ids: list[str], current_page: str) -> str:
        chunks = []
        i = 0
        while i < len(ids):
            bid = ids[i]
            block = self.blocks.get(bid, {})
            btype = block.get("type")
            if btype in {"bulleted_list", "numbered_list"}:
                list_type = btype
                items = []
                while i < len(ids):
                    child = self.blocks.get(ids[i], {})
                    if child.get("type") != list_type:
                        break
                    items.append(self.render_list_item(ids[i], current_page))
                    i += 1
                tag = "ul" if list_type == "bulleted_list" else "ol"
                chunks.append(f'<{tag} class="notion-list">\n{"".join(items)}</{tag}>')
                continue
            if btype == "image":
                images = []
                while i < len(ids) and self.blocks.get(ids[i], {}).get("type") == "image":
                    images.append(self.render_block(ids[i], current_page))
                    i += 1
                if len(images) > 1:
                    chunks.append(f'<div class="image-row">{"".join(images)}</div>')
                elif images:
                    chunks.append(images[0])
                continue
            chunks.append(self.render_block(bid, current_page))
            i += 1
        return "\n".join(chunk for chunk in chunks if chunk)

    def render_list_item(self, bid: str, current_page: str) -> str:
        block = self.blocks.get(bid, {})
        body = render_rich((block.get("properties") or {}).get("title"))
        nested = ""
        if block.get("content"):
            nested = self.render_blocks(block["content"], current_page)
        return f"<li>{body}{nested}</li>\n"

    def render_block(self, bid: str, current_page: str) -> str:
        block = self.blocks.get(bid, {})
        if not block:
            return ""
        btype = block.get("type")
        props = block.get("properties") or {}
        fmt = block.get("format") or {}
        title = render_rich(props.get("title"))

        if btype == "page":
            if bid == current_page:
                return ""
            if bid in PAGE_SLUGS:
                return (
                    f'<a class="page-card" href="{href_for(bid)}">'
                    f"{self.icon_html(bid, 'card-icon')}"
                    f"<span>{html.escape(self.titles.get(bid, plain_text(props.get('title'))))}</span>"
                    f"</a>"
                )
            return f'<p class="page-mention">{title}</p>'

        if btype == "text":
            if not title:
                return '<p class="spacer"></p>'
            return f"<p>{linkify_phones(title)}</p>"

        if btype == "header":
            return f"<h1>{linkify_phones(title)}</h1>"
        if btype == "sub_header":
            return f"<h2>{linkify_phones(title)}</h2>"
        if btype == "sub_sub_header":
            plain = plain_text(props.get("title"))
            if plain.startswith("SSID") or plain.startswith("PASS"):
                label, _, value = plain.partition("：")
                if not value:
                    label, _, value = plain.partition(":")
                return (
                    f'<div class="credential"><span>{html.escape(label.strip())}</span>'
                    f"<code>{html.escape(value.strip())}</code></div>"
                )
            return f"<h3>{title}</h3>"
        if btype == "divider":
            return "<hr>"

        if btype == "image":
            src = self.image_files.get(bid)
            caption = html.escape(plain_text(props.get("title")))
            if not src:
                return f"<p class='missing'>[image missing: {caption}]</p>"
            alt = caption or "Photo"
            return (
                f'<figure class="notion-image">'
                f'<img src="{html.escape(src, quote=True)}" alt="{alt}" loading="lazy">'
                f"</figure>"
            )

        if btype == "embed":
            source = (props.get("source") or [[""]])[0][0]
            display = fmt.get("display_source") or source
            provider = fmt.get("link_provider") or ""
            link_title = fmt.get("link_title") or source
            if "google.com/maps" in (display or "") or "maps.app.goo.gl" in (source or ""):
                embed_src = (
                    "https://maps.google.com/maps?q=36.1533805,137.2563725&z=16&output=embed"
                )
                return (
                    f'<div class="map-wrap">'
                    f'<iframe title="{html.escape(link_title)}" src="{embed_src}" '
                    f'loading="lazy" referrerpolicy="no-referrer-when-downgrade"></iframe>'
                    f'<p><a href="{html.escape(source, quote=True)}" target="_blank" '
                    f'rel="noopener noreferrer">Open in Google Maps — {html.escape(link_title)}</a></p>'
                    f"</div>"
                )
            return (
                f'<p class="embed-link"><a href="{html.escape(source, quote=True)}" '
                f'target="_blank" rel="noopener noreferrer">{html.escape(provider or source)}</a></p>'
            )

        if btype == "bookmark":
            url = (props.get("link") or [[""]])[0][0]
            bm_title = plain_text(props.get("title")) or url
            desc = plain_text(props.get("description"))
            icon = self.image_files.get(f"bookmark_icon:{bid}")
            cover = self.image_files.get(f"bookmark_cover:{bid}")
            icon_html = (
                f'<img class="bm-icon" src="{html.escape(icon, quote=True)}" alt="">'
                if icon
                else ""
            )
            cover_html = (
                f'<img class="bm-cover" src="{html.escape(cover, quote=True)}" alt="">'
                if cover
                else ""
            )
            host = urllib.parse.urlparse(url).netloc
            return (
                f'<a class="bookmark" href="{html.escape(url, quote=True)}" target="_blank" '
                f'rel="noopener noreferrer">'
                f'<div class="bm-text">{icon_html}'
                f"<strong>{html.escape(bm_title)}</strong>"
                f"<span class='bm-desc'>{html.escape(desc)}</span>"
                f"<span class='bm-host'>{html.escape(host)}</span></div>"
                f"{cover_html}</a>"
            )

        if btype == "callout":
            icon = fmt.get("page_icon") or ""
            color = fmt.get("block_color") or ""
            nested = self.render_blocks(block.get("content") or [], current_page)
            heading = f"<div class='callout-title'>{title}</div>" if title else ""
            return (
                f"<aside class='callout {html.escape(color)}'>"
                f"<div class='callout-icon'>{html.escape(icon)}</div>"
                f"<div class='callout-body'>{heading}{nested}</div></aside>"
            )

        nested = ""
        if block.get("content"):
            nested = self.render_blocks(block["content"], current_page)
        if title or nested:
            return f"<div class='unknown {html.escape(str(btype))}'>{title}{nested}</div>"
        return ""

    def nav_html(self, current: str) -> str:
        items = [
            (
                f'<a class="nav-item{" current" if ROOT_ID == current else ""}" '
                f'href="{href_for(ROOT_ID)}">{self.icon_html(ROOT_ID, "nav-icon")}'
                f"<span>Home</span></a>"
            )
        ]
        for pid in NAV_ORDER:
            items.append(
                f'<a class="nav-item{" current" if pid == current else ""}" '
                f'href="{href_for(pid)}">{self.icon_html(pid, "nav-icon")}'
                f"<span>{html.escape(self.titles[pid])}</span></a>"
            )
        return "\n".join(items)

    def page_grid(self) -> str:
        cards = []
        for pid in NAV_ORDER:
            cards.append(
                f'<a class="home-card" href="{href_for(pid)}">'
                f"{self.icon_html(pid, 'home-icon')}"
                f"<span>{html.escape(self.titles[pid])}</span></a>"
            )
        return f'<nav class="home-grid" aria-label="Guest manual">{"".join(cards)}</nav>'

    def render_page(self, page_id: str) -> str:
        page = unwrap(self.pages[page_id].get(page_id, {}))
        children = page.get("content") or []
        is_home = page_id == ROOT_ID
        body_parts = []
        if is_home:
            page_children = [cid for cid in children if self.blocks.get(cid, {}).get("type") == "page"]
            other = [cid for cid in children if cid not in page_children]
            body_parts.append(self.page_grid())
            body_parts.append(self.render_blocks(other, page_id))
        else:
            body_parts.append(self.render_blocks(children, page_id))

        title = self.titles[page_id]
        cover = self.image_files.get(f"cover:{page_id}") or self.image_files.get(f"cover:{ROOT_ID}")
        cover_html = (
            f'<div class="cover" style="background-image:url(\'{html.escape(cover, quote=True)}\')"></div>'
            if cover
            else ""
        )
        css_rel = "assets/style.css"
        home_rel = href_for(ROOT_ID)
        return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(title)} — Ooshinmachi Heights 202</title>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,500;0,600;0,700;1,500&family=Noto+Sans+JP:wght@400;500;700&family=Source+Sans+3:ital,wght@0,400;0,600;1,400&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="{css_rel}">
  <link rel="icon" href="{html.escape(self.page_icons.get(ROOT_ID, 'assets/images/icon.png'), quote=True)}">
</head>
<body class="{'home' if is_home else 'subpage'}">
  <a class="skip" href="#content">Skip to content</a>
  <header class="topbar">
    <a class="brand" href="{home_rel}">
      {self.icon_html(ROOT_ID, "brand-icon")}
      <div>
        <strong>Ooshinmachi Heights 202</strong>
        <span>Hida Takayama guest manual</span>
      </div>
    </a>
    <button class="menu-toggle" type="button" aria-expanded="false" aria-controls="sidebar">Menu</button>
  </header>
  <div class="shell">
    <aside id="sidebar" class="sidebar">
      <nav aria-label="Pages">
        {self.nav_html(page_id)}
      </nav>
    </aside>
    <main id="content">
      {cover_html if is_home else ""}
      <article class="page">
        <header class="page-header">
          {self.icon_html(page_id, "page-icon")}
          <h1>{html.escape(title)}</h1>
        </header>
        <div class="page-body">
          {"".join(body_parts)}
        </div>
      </article>
    </main>
  </div>
  <footer class="site-footer">
    <p>Converted from the public Notion guest manual for Ooshinmachi Heights 202, Takayama.</p>
  </footer>
  <script>
    const toggle = document.querySelector(".menu-toggle");
    const sidebar = document.getElementById("sidebar");
    toggle?.addEventListener("click", () => {{
      const open = sidebar.classList.toggle("open");
      toggle.setAttribute("aria-expanded", open ? "true" : "false");
    }});
  </script>
</body>
</html>
"""

    def write_pages(self) -> None:
        for page_id in PAGE_SLUGS:
            dest = OUT_DIR / slug_file(page_id)
            dest.write_text(self.render_page(page_id), encoding="utf-8")
            print(f"wrote {dest.name}")


def main() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    exporter = Exporter()
    print("Loading cached Notion pages…")
    exporter.load_pages()
    print("Downloading images and icons…")
    exporter.collect_and_download_assets()
    print("Writing HTML…")
    exporter.write_pages()
    print("Done.")


if __name__ == "__main__":
    main()
