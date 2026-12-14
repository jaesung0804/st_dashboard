"""Apply one navigation contract to existing public pages without rerunning research."""
from __future__ import annotations
import argparse
import hashlib
import html
import json
import re
from pathlib import Path
from dashboard_theme import decorate_theme, theme_head_script
VERSION = "20261215-shared-layout"
ASSETS = Path(__file__).resolve().parent / "dashboard_web"

def header(prefix: str, active: str, theme: str = "") -> str:
    items = (("research", "research/index.html?view=latest", "최신 실험"), ("investment", "investment/", "장기 후보"), ("papers", "papers/", "논문 리서치"))
    links = "".join(f'<a href="{prefix}{path}"' + (' aria-current="page"' if key == active else '') + f'>{label}</a>' for key, path, label in items)
    return f'<header id="st-site-header"><div class="st-header-inner"><a class="st-brand" href="{prefix}research/index.html?view=latest">ST <strong>Research</strong></a><nav class="st-primary" aria-label="주요 메뉴">{links}</nav>{theme}</div></header>'

def root_entry() -> str:
    return """<!doctype html><html lang="ko" data-portfolio-entry="v1"><head>
<meta charset="utf-8">@@THEME_HEAD@@<meta name="viewport" content="width=device-width,initial-scale=1">
<title>ST Research · 대표 모형과 최신 실험</title><link rel="stylesheet" href="site-nav.css?v=20261215-research">
<script>(()=>{const q=new URLSearchParams(location.search);const stock=q.get('q')||q.get('ticker');
const target=new URL(stock?'investment/':'research/',location.href);
if(stock)target.searchParams.set('q',stock.slice(0,100));else target.hash=location.hash;
location.replace(target.href);})();</script>
<noscript><meta http-equiv="refresh" content="0;url=research/"></noscript></head>
<body><p><a href="research/index.html?view=latest">대표 모형·최신 실험</a> · <a href="investment/">장기 투자 후보 찾기</a></p></body></html>
""".replace('@@THEME_HEAD@@', theme_head_script())

def decorate(text: str, relative: str) -> str:
    prefix = "../" * (len(Path(relative).parts) - 1)
    if relative.startswith("simulation/"):
        # Older simulation bundles kept their separate header below the shared one.
        text = re.sub(r'<header><div class="wrap top">.*?</header>', '', text, flags=re.S)
    active = "papers" if relative.startswith("papers/") else ("" if relative == "portfolio/index.html" else ("investment" if relative.startswith("investment/") or "lgbm_" in relative else "research"))
    theme_match = re.search(r'<button\b[^>]*id="(?:theme|themeToggle)"[^>]*>.*?</button>', text, re.S)
    theme = theme_match.group(0) if theme_match else '<button id="themeToggle" type="button" aria-pressed="false">다크모드</button>'
    shared = header(prefix, active, theme)
    # Replace an existing shared header as well, so preserved pages receive new tabs.
    old_header = re.search(r'<header (?:id="st-site-header"|class="(?:app-header|site-header)")>.*?</header>', text, re.S)
    already_shared = 'id="st-site-header"' in text
    local = ""
    if relative == "portfolio/index.html":
        local = '<details class="st-section-nav"><summary>포트폴리오 목차</summary><nav aria-label="포트폴리오 목차"><a href="#account">가상 계좌</a><a href="#readiness">운용 준비</a><a href="#evidence">검증 결과</a><a href="model.html">모델 구조</a></nav></details>'
    if already_shared:
        local = ""
    if old_header:
        text = text[:old_header.start()] + shared + local + text[old_header.end():]
    else:
        text = re.sub(r'(<body[^>]*>)(<nav\b[^>]*>.*?</nav>)',
                      lambda m: m.group(1) + '<details class="st-section-nav"><summary>이 페이지 목차</summary>' + m.group(2) + '</details>',
                      text, count=1, flags=re.S)
        text, count = re.subn(r'(<body\b[^>]*>)', lambda m: m.group(1) + shared, text, count=1, flags=re.I)
        if not count:
            # Some published research documents omit explicit head/body tags.
            pos = text.find("<main")
            if pos < 0:
                raise ValueError(f"No page body: {relative}")
            text = text[:pos] + shared + text[pos:]
    css = f'<link rel="stylesheet" href="{prefix}site-nav.css?v={VERSION}">'
    text = re.sub(r'<link\b[^>]*href="[^"]*site-nav\.css[^\"]*"[^>]*>', '', text)
    if "</head>" in text:
        text = text.replace("</head>", css + "</head>", 1)
    else:
        # Insert after existing styles so unscoped paper CSS cannot override the shell.
        pos = text.rfind("</style>")
        text = text[:pos+8] + css + text[pos+8:] if pos >= 0 else css + text
    if relative == "investment/index.html":
        text = text.replace("ST Research · 한·미 투자매력도 연구", "장기 투자 후보 · ST Research")
        text = text.replace("한국과 미국,<br><span>한 화면에서.</span>", "장기 투자 후보를,<br><span>한 곳에서 선별.</span>")
        text = text.replace("통합 매력도부터 실적과 현금흐름까지.<br>숫자를 비교하고, 종목을 눌러 근거를 확인하세요.", "기존 모형으로 먼저 살펴볼 종목을 추립니다.<br>장기 투자 판단은 재무·사업·가격 검토로 이어갑니다.")
        text = text.replace("원화 기준 통합 점수 · 약 3개월 전망", "장기 투자 후보 선별용 · 기존 약 3개월 전망")
    if relative.startswith("portfolio/") and relative != "portfolio/index.html":
        text = text.replace("<main", '<main data-st-archive="true"', 1) if 'data-st-archive="true"' not in text else text
    if relative == "portfolio/index.html":
        teaser = ('<aside class="st-lab-teaser" data-st-lab-teaser="v1"><a href="../research/index.html?view=latest">'
                  '이전 가상계좌 기록 · 최신 모형의 운용 성과가 아닙니다 · 최신 실험 보기</a></aside>')
        text = re.sub(r'<aside class="st-lab-teaser" data-st-lab-teaser="v1">.*?</aside>', '', text, flags=re.S)
        text = re.sub(r'(<main\b[^>]*>)', lambda match: match.group(1) + teaser, text, count=1)
    panels = {
        "research/index.html": ("research", "lab-hero"),
        "investment/index.html": ("investment", "investment-intro"),
        "papers/index.html": ("papers", "papers-intro"),
    }
    if relative in panels:
        panel, hero = panels[relative]
        text = re.sub(r' data-st-primary-panel="[^"]+"', '', text)
        text = re.sub(r'(<main\b[^>]*)(>)', lambda m: m.group(1) + f' data-st-primary-panel="{panel}">', text, count=1)
        text = text.replace(f'<section class="{hero} st-tab-hero">', f'<section class="{hero}">')
        text = text.replace(f'<section class="{hero}">', f'<section class="{hero} st-tab-hero">', 1)
        if panel == "investment":
            # Retire the detached legacy menu and use the same in-content row as research.
            text = re.sub(r'<details class="st-section-nav"><summary>후보 선별 목차</summary>.*?</details>', '', text, flags=re.S)
            text = re.sub(r'<nav class="lab-jumps" data-st-candidate-jumps="v1".*?</nav>', '', text, flags=re.S)
            row = ('<nav class="lab-jumps" data-st-candidate-jumps="v1" aria-label="장기 후보 목차">'
                   '<a href="#comparison">종목 탐색</a><a href="#validation">검증 결과</a><a href="#method">산정 기준</a></nav>')
            text = re.sub(r'(</section>)(\s*<div class="research-notice">)', lambda m: m.group(1) + row + m.group(2), text, count=1)
        if panel == "papers":
            text = re.sub(r'<nav class="lab-jumps" data-st-paper-jumps="v1".*?</nav>', '', text, flags=re.S)
            text = text.replace('<section class="paper-tracks"', '<section id="research-tracks" class="paper-tracks"')
            row = ('<nav class="lab-jumps" data-st-paper-jumps="v1" aria-label="논문 리서치 목차">'
                   '<a href="#research-tracks">연구 트랙</a><a href="#browse-title">논문 서재</a>'
                   '<a href="../research/index.html?view=latest">최신 실험</a></nav>')
            text = text.replace('<section id="research-tracks"', row + '<section id="research-tracks"', 1)
    return decorate_theme(text)

def comparison_chart(labels: list[str], values: list[float], lower: float, upper: float, precision: int) -> str:
    if len(labels) != len(values) or not lower <= 0 <= upper or lower >= upper or not all(lower <= n <= upper for n in values):
        raise ValueError("Invalid research chart scale or series")
    def position(value: float) -> float:
        return (value - lower) / (upper - lower) * 100
    rows = []
    for label, value in zip(labels, values):
        x = min(position(value), position(0))
        width = abs(position(value) - position(0))
        kind = " negative" if value < 0 else ""
        display = f"{value:+.{precision}f}%".replace("-", "−")
        rows.append(f'<li class="lab-bar-row"><span>{html.escape(label)}</span>'
                    f'<span aria-hidden="true" class="lab-track" style="--zero:{position(0):.3f}%;">'
                    f'<span class="lab-fill{kind}" style="--left:{x:.3f}%;--width:{width:.3f}%;"></span></span>'
                    f'<data value="{value:g}">{display}</data></li>')
    return '<ul class="lab-chart" aria-label="모의 수익률 비교">' + "".join(rows) + '</ul>'


def research_page() -> str:
    evidence = json.loads((ASSETS / "research-evidence.json").read_text(encoding="utf-8"))
    template = (ASSETS / "research.html").read_text(encoding="utf-8")
    accounts, year_end, coverage, universe = (evidence[key] for key in ("account_sample", "year_end", "us_data", "universe"))
    markets = []
    for market in evidence["sectors"]:
        chart = comparison_chart(market["labels"], market["values"], 0, 6, 3)
        markets.append(f'<article><h3>{html.escape(market["title"])}</h3>{chart}</article>')
    return (
        template.replace("@@DATE@@", html.escape(evidence["as_of"]))
        .replace("@@ORDERS_CHART@@", comparison_chart(accounts["labels"], accounts["values"], -8, 0, 2))
        .replace("@@ACCOUNT_COUNT@@", str(accounts["n"]))
        .replace("@@MISSED@@", f'{year_end["missed_better"]} / {year_end["states"]}')
        .replace("@@MARKET_CHARTS@@", "".join(markets))
        .replace("@@REFERENCE_CHART@@", comparison_chart(evidence["reference_b"]["labels"], evidence["reference_b"]["values"], -1, 5, 2))
        .replace("@@UNIVERSE@@", f'{universe["before"]:,} → {universe["after"]:,}')
        .replace("@@COVERAGE@@", f'{coverage["before"]/coverage["denominator"]:.2%} → {coverage["after"]/coverage["denominator"]:.2%}')
        .replace("@@DENOM@@", f'{coverage["denominator"]:,}')
        .replace("@@FIN_BEFORE@@", f'{coverage["before"]:,}')
        .replace("@@FIN_AFTER@@", f'{coverage["after"]:,}')
        .replace("@@RETRO@@", f'{coverage["retrospective_only"]:,}')
    )


def sync(root: Path) -> None:
    root.mkdir(parents=True, exist_ok=True)
    # A partial local bundle must not redirect to a page it does not contain.
    # The publication overlay runs this again after preserving the live portfolio.
    if not (root / "portfolio" / "index.html").is_file():
        return
    (root / "site-nav.css").write_bytes((ASSETS / "site-nav.css").read_bytes())
    (root / "research-evidence.css").write_bytes((ASSETS / "research-evidence.css").read_bytes())
    # Upgrade all existing HTML, including standalone experimental reports.
    for path in root.rglob("*.html"):
        rel = path.relative_to(root).as_posix()
        if rel == "index.html":
            continue
        original = path.read_text(encoding="utf-8")
        if 'data-investment-entry="v1"' in original:
            continue
        revised = decorate(original, rel)
        if revised != original:
            path.write_bytes(revised.encode("utf-8"))
    archive = root / "research" / "index.html"
    archive.parent.mkdir(exist_ok=True)
    archive.write_bytes(decorate(research_page(), "research/index.html").encode("utf-8"))
    (root / "index.html").write_bytes(root_entry().encode("utf-8"))
    for path in root.glob("lgbm_*/manifest.json"):
        manifest = json.loads(path.read_text(encoding="utf-8-sig"))
        for name in manifest.get("uiAssets", {}):
            asset = path.parent / name
            if asset.is_file():
                manifest["uiAssets"][name] = hashlib.sha256(asset.read_bytes()).hexdigest()
        path.write_bytes(json.dumps(manifest, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    sync(parser.parse_args().directory)

