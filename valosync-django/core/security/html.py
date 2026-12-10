"""富文本 HTML 白名单清洗（通知公告等）。不依赖第三方库：基于 html.parser 重新拼装，只保留白名单标签/属性。"""

from __future__ import annotations

from html import escape
from html.parser import HTMLParser

ALLOWED_TAGS = {
    "p",
    "br",
    "span",
    "div",
    "b",
    "strong",
    "i",
    "em",
    "u",
    "s",
    "del",
    "sub",
    "sup",
    "blockquote",
    "pre",
    "code",
    "h1",
    "h2",
    "h3",
    "h4",
    "h5",
    "h6",
    "ul",
    "ol",
    "li",
    "a",
    "img",
    "table",
    "thead",
    "tbody",
    "tr",
    "th",
    "td",
    "hr",
    "font",
}
VOID_TAGS = {"br", "img", "hr"}
DROP_CONTENT_TAGS = {
    "script",
    "style",
    "iframe",
    "object",
    "embed",
    "noscript",
    "template",
    "svg",
    "math",
}
ALLOWED_ATTRS = {
    "*": {"style", "class", "align"},
    "a": {"href", "title", "target", "rel"},
    "img": {"src", "alt", "title", "width", "height"},
    "td": {"colspan", "rowspan"},
    "th": {"colspan", "rowspan"},
    "font": {"color", "size"},
}
SAFE_SCHEMES = ("http://", "https://", "mailto:", "/", "#")
SAFE_IMG = (
    "http://",
    "https://",
    "/",
    "data:image/png;",
    "data:image/jpeg;",
    "data:image/gif;",
    "data:image/webp;",
)


def _safe_url(value: str, tag: str) -> bool:
    v = (value or "").strip().lower().replace("\x00", "")
    v = "".join(v.split())
    return v.startswith(SAFE_IMG if tag == "img" else SAFE_SCHEMES)


def _safe_style(value: str) -> bool:
    v = (value or "").lower()
    return not any(
        bad in v for bad in ("expression(", "javascript:", "url(", "@import", "behavior:")
    )


class _Sanitizer(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out: list[str] = []
        self.skip_depth = 0

    def handle_starttag(self, tag, attrs):
        if tag in DROP_CONTENT_TAGS:
            self.skip_depth += 1
            return
        if self.skip_depth or tag not in ALLOWED_TAGS:
            return
        allowed = ALLOWED_ATTRS.get(tag, set()) | ALLOWED_ATTRS["*"]
        parts = []
        for name, value in attrs:
            name = (name or "").lower()
            if name not in allowed or name.startswith("on"):
                continue
            value = value or ""
            if name in ("href", "src") and not _safe_url(value, tag):
                continue
            if name == "style" and not _safe_style(value):
                continue
            parts.append(f'{name}="{escape(value, quote=True)}"')
        if tag == "a":
            parts.append('rel="noopener noreferrer"')
        self.out.append(f"<{tag}{(' ' + ' '.join(parts)) if parts else ''}>")

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        if tag in DROP_CONTENT_TAGS:
            self.skip_depth = max(0, self.skip_depth - 1)
            return
        if self.skip_depth or tag not in ALLOWED_TAGS or tag in VOID_TAGS:
            return
        self.out.append(f"</{tag}>")

    def handle_data(self, data):
        if not self.skip_depth:
            self.out.append(escape(data, quote=False))


def sanitize_html(html: str) -> str:
    if not html:
        return html
    parser = _Sanitizer()
    parser.feed(html)
    parser.close()
    return "".join(parser.out)
