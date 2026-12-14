#!/usr/bin/env python3
"""Package the buildless guide and every referenced XML into one offline HTML.

Usage: python3 lab/build-offline-guide-v12.py --source /path/to/dist
Only Python's standard library is needed. The source directory is never changed.
"""

import argparse
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit
import xml.etree.ElementTree as ET


def script_json(value):
    # Data stays inert even when an item description contains an HTML end tag.
    return (json.dumps(value, ensure_ascii=False, separators=(",", ":"))
            .replace("<", "\\u003c").replace(">", "\\u003e")
            .replace("&", "\\u0026").replace("\u2028", "\\u2028")
            .replace("\u2029", "\\u2029"))


def replace_once(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f"Expected exactly one source marker: {old[:90]!r}")
    return text.replace(old, new, 1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path, help="Buildless dist directory")
    parser.add_argument("--output", type=Path,
                        default=Path(__file__).resolve().parents[1] / "planner-v1.2.html")
    args = parser.parse_args()
    source = args.source.resolve()
    page = (source / "index.html").read_text(encoding="utf-8")
    css = (source / "styles.css").read_text(encoding="utf-8")
    js = (source / "app.js").read_text(encoding="utf-8")
    data = json.loads((source / "data.json").read_text(encoding="utf-8"))
    count = 0
    xml_bytes = 0

    for build in data["builds"]:
        for profile in build.get("variants", []) + build.get("campaignProfiles", []):
            download = urlsplit(profile["download"])
            if download.scheme or download.netloc:
                raise ValueError(f"Expected a local XML download: {profile['download']}")
            path = (source / unquote(download.path).lstrip("/")).resolve()
            path.relative_to(source)
            raw = path.read_bytes()
            ET.fromstring(raw)
            profile["offlineXML"] = raw.decode("utf-8-sig")
            profile["downloadFilename"] = f"{build['id']}-{profile['id']}.xml"
            profile["offlineXMLSha256"] = hashlib.sha256(raw).hexdigest()
            count += 1
            xml_bytes += len(raw)

    load_source = """      const response = await fetch('./data.json', { cache: 'no-cache' });
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      const data = await response.json();"""
    load_embedded = """      const data = JSON.parse(document.getElementById('offline-guide-data').textContent);
      for (const build of data.builds) {
        for (const profile of [...(build.variants || []), ...(build.campaignProfiles || [])]) {
          profile.download = URL.createObjectURL(new Blob([profile.offlineXML], { type: 'application/xml;charset=utf-8' }));
        }
      }"""
    js = replace_once(js, load_source, load_embedded)
    js = replace_once(js, "['https:', 'http:'].includes(parsed.protocol)",
                      "['https:', 'http:', 'blob:'].includes(parsed.protocol)")
    js = replace_once(js, 'href="${link}" download>',
                      'href="${link}" download="${esc(v.downloadFilename || \'profile.xml\')}">')
    if re.search(r"\bfetch\s*\(", js):
        raise ValueError("An unexpected network fetch remains in the offline application")

    page = replace_once(page, '<link rel="stylesheet" href="./styles.css" />',
                        '<style>\n' + css + '\n</style>')
    page = replace_once(page, '<script src="./app.js" defer></script>', '')
    page = replace_once(page, '</body>',
                        '<script id="offline-guide-data" type="application/json">' + script_json(data)
                        + '</script>\n<script>\n' + js.replace('</script', '<\\/script')
                        + '\n</script>\n</body>')
    page = page.replace('<title>Мили-маги · PoE 2</title>',
                        '<title>Мили-маги · PoE 2 · офлайн-гайд</title>')
    if re.search(r'<script\b[^>]*\bsrc\s*=', page, re.I):
        raise ValueError("An external script remains")
    if re.search(r'<link\b[^>]*\brel=[\"\']stylesheet', page, re.I):
        raise ValueError("An external stylesheet remains")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(page, encoding="utf-8")
    print(json.dumps({"output": str(args.output), "builds": len(data["builds"]),
                      "profiles": count, "embedded_xml_bytes": xml_bytes,
                      "html_bytes": args.output.stat().st_size}, ensure_ascii=False))


if __name__ == "__main__":
    main()
