"""Re-inject generated illustrations into pages: python3 scripts/inject_art.py dist/capabilities/index.html cap-hero:page-art-hero ..."""
import re
import subprocess
import sys

page, *pairs = sys.argv[1:]
html = open(page).read()
for pair in pairs:
    gen, cls = pair.split(":")
    art = subprocess.run([sys.executable, "scripts/illustrations.py", gen], check=True, capture_output=True, text=True).stdout.strip()
    pat = re.compile(r'(<div class="page-art ' + re.escape(cls) + r'\b[^"]*"[^>]*>\s*<div class="bx-stage">)(.*?)(</div>)', re.S)
    html, n = pat.subn(lambda m: m.group(1) + "\n" + art + "\n" + m.group(3), html, count=1)
    if n != 1:
        sys.exit(f"{cls}: not found")
open(page, "w").write(html)
print("injected", len(pairs))
