"""Turn the weekly runway email into the artifact page Ahmed keeps open.

runway_report.py writes an email-safe HTML file with inline styles, which
Gmail needs. An artifact page needs the opposite: no inline colours, one set
of colour tokens, a light and a dark theme. This strips the email styling,
keeps the content, and writes build/reports/runway-page.html. The weekly
routine republishes that file to the same artifact URL, so the link stays
the same and always shows the latest week.

  python pipeline/runway_page.py                 # newest runway-*.html
  python pipeline/runway_page.py build/reports/runway-2026-11-17.html
"""
import glob
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPORTS = os.path.join(HERE, '..', 'build', 'reports')
OUT = os.path.join(REPORTS, 'runway-page.html')

HEAD = """<title>Pye Runway</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Space+Grotesk:wght@500;700&display=swap">
<style>
/* One column report: summary tiles, then the week, the campaigns, the verdict. */
:root{--bg:#fbfbfc;--fg:#16161a;--muted:#62636b;--line:#e3e4e8;--panel:#f1f1f4;
  --pink:#d6087f;--good:#1a7f37;--bad:#b42318;--badbg:#fdecea;
  --body:"Inter",system-ui,-apple-system,"Segoe UI",sans-serif;--head:"Space Grotesk","Inter",sans-serif}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#121216;--fg:#ececf1;--muted:#a0a1aa;
  --line:#2c2c34;--panel:#1c1c22;--pink:#ff4fb0;--good:#4cc46e;--bad:#ff7b72;--badbg:#3a1d1d;color-scheme:dark}}
:root[data-theme="dark"]{--bg:#121216;--fg:#ececf1;--muted:#a0a1aa;--line:#2c2c34;--panel:#1c1c22;
  --pink:#ff4fb0;--good:#4cc46e;--bad:#ff7b72;--badbg:#3a1d1d;color-scheme:dark}
body{background:var(--bg);color:var(--fg);font:400 15px/1.55 var(--body)}
.wrap{max-width:760px;margin:0 auto;padding-block:28px 48px;
  padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px))}
h2{font:700 clamp(24px,4vw,32px)/1.15 var(--head);margin:0 0 6px;text-wrap:balance}
h2::before{content:"pye";display:block;font:700 13px/1 var(--head);letter-spacing:.08em;color:var(--pink);margin-bottom:10px}
h3{font:600 17px/1.3 var(--head);margin:32px 0 10px}
p{margin:0 0 12px;max-width:65ch}
.wrap>p:first-of-type{color:var(--muted)}
.scroll{overflow-x:auto}
table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}
th,td{padding:8px 10px;border-bottom:1px solid var(--line);text-align:right}
th:first-child,td:first-child{text-align:left}
th{font:600 12px/1.2 var(--body);letter-spacing:.04em;text-transform:uppercase;color:var(--muted)}
table.tiles td{background:var(--panel);border:0;text-align:left;vertical-align:top;color:var(--muted);font-size:13px}
table.tiles td b{display:block;font:700 26px/1.1 var(--head);color:var(--fg)}
table.tiles tr:last-child td b{display:inline;font:600 15px var(--body)}
table.tiles tr:last-child td{color:var(--fg);font-size:14px}
.yes{color:var(--bad)}.no{color:var(--good)}
.warn{background:var(--badbg);padding:10px 12px;border-radius:8px}
ul{padding-left:20px;margin:0}li{margin:4px 0}
.foot{color:var(--muted);font-size:12px;margin-top:28px}
</style>
"""


def convert(src):
    body = re.search(r'<body[^>]*>(.*)</body>', src, re.S).group(1)
    body = body.replace('<b style="color:#c00">', '<b class="yes">')
    body = body.replace('<b style="color:#1a7f37">', '<b class="no">')
    body = re.sub(r'<p style="background:#fde8e8[^"]*">', '<p class="warn">', body)
    body = re.sub(r'<p style="color:#888[^"]*">', '<p class="foot">', body)
    body = re.sub(r'<table cellpadding="6"[^>]*>', '<table class="tiles">', body)
    body = re.sub(r'\s(style|cellpadding|border|align)=("[^"]*"|\w+)', '', body)
    body = body.replace('<table', '<div class="scroll"><table').replace('</table>', '</table></div>')
    return HEAD + '<div class="wrap">' + body + '</div>\n'


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else max(
        glob.glob(os.path.join(REPORTS, 'runway-2*.html')), key=os.path.getmtime)
    page = convert(open(src, encoding='utf-8').read())
    with open(OUT, 'w', encoding='utf-8') as f:
        f.write(page)
    print(OUT)


if __name__ == '__main__':
    main()
