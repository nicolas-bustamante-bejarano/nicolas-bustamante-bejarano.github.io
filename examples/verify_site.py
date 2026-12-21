"""Check the actual files destined for Pages, including internal fragment links."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit

ROOT = Path(__file__).resolve().parents[1]


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.ids, self.links, self.headings = set(), [], 0
        self.path = path
        self.feed(path.read_text(encoding="utf-8"))
        self.close()
        if self.headings != 1:
            raise ValueError(f"Expected one h1 in {path}")

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.headings += int(tag == "h1")
        if "id" in attrs:
            if attrs["id"] in self.ids:
                raise ValueError(f"Duplicate id in {self.path}")
            self.ids.add(attrs["id"])
        if tag == "img" and "alt" not in attrs:
            raise ValueError(f"Missing alt in {self.path}")
        for key in ["src", "href"]:
            if key in attrs:
                self.links.append(attrs[key])


pages = {path: Page(path) for path in ROOT.rglob("index.html") if "_site" not in path.parts}
if ROOT / "index.html" not in pages:
    raise ValueError("Missing homepage")
count = 0
for path, doc in pages.items():
    for href in doc.links:
        url = urlsplit(urljoin("/" + str(path.relative_to(ROOT)), href))
        if url.netloc and url.scheme == "https":
            continue
        target = ROOT / url.path.lstrip("/")
        if target.is_dir():
            target /= "index.html"
        if url.scheme or url.netloc or not target.is_file() or not target.stat().st_size:
            raise ValueError((path, href))
        if url.fragment and (target not in pages or url.fragment not in pages[target].ids):
            raise ValueError((path, href))
        count += 1
print(f"Validated {len(pages)} pages and {count} local links and assets.")
