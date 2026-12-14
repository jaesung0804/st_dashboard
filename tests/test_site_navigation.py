import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from site_navigation import decorate, root_entry, sync

class NavigationTests(unittest.TestCase):
    def test_existing_shell_receives_papers_and_theme_without_touching_data(self):
        payload = '<script id="portfolio-data" type="application/json">{"private_field_not_read":"frozen"}</script>'
        original = '<html><head><meta charset="utf-8"><link rel="stylesheet" href="portfolio.css"></head><body>' + '<header id="st-site-header"><nav>old</nav><button id="theme">dark</button></header><main>unchanged</main>' + payload + '</body></html>'
        result = decorate(original, "portfolio/index.html")
        self.assertIn(payload, result)
        self.assertEqual(result.count('id="st-site-header"'), 1)
        self.assertEqual(result.count('data-st-theme="head"'), 1)
        self.assertIn('href="../papers/"', result)
        self.assertLess(result.index('data-st-theme="head"'), result.index('href="portfolio.css"'))
        self.assertEqual(decorate(result, "portfolio/index.html"), result)
        paper = decorate(original, "papers/index.html")
        self.assertIn('href="../papers/" aria-current="page"', paper)

    def test_partial_bundle_does_not_redirect_to_absent_portfolio(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "index.html").write_text("existing home")
            sync(root)
            self.assertEqual((root / "index.html").read_text(), "existing home")

    def test_shared_menu_preserves_theme_and_frozen_data(self):
        payload = '<script id="portfolio-data" type="application/json">{"frozen":"원본","value":1.2}</script>'
        source = '<html><head></head><body><header class="site-header"><nav>old</nav><button id="theme">dark</button></header><main id="main"></main>' + payload + '</body></html>'
        result = decorate(source, "portfolio/index.html")
        self.assertIn(payload, result)
        self.assertEqual(result.count('id="theme"'), 1)
        self.assertIn('href="../investment/"', result)
        self.assertIn('href="../research/index.html?view=latest"', result)
        self.assertEqual(decorate(result, "portfolio/index.html"), result)

    def test_latest_research_is_linked_and_rebuilt_without_touching_account_data(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            portfolio = root / "portfolio" / "index.html"
            portfolio.parent.mkdir()
            payload = '<script id="portfolio-data" type="application/json">{"frozen":"keep"}</script>'
            portfolio.write_text('<html><head></head><body><main>Existing</main>' + payload + '</body></html>', encoding="utf-8")
            sync(root)
            home = portfolio.read_text(encoding="utf-8")
            research = (root / "research/index.html").read_text(encoding="utf-8")
            self.assertIn(payload, home)
            self.assertEqual(home.count('data-st-lab-teaser="v1"'), 1)
            self.assertIn('이전 가상계좌 기록', home)
            menu = research.split('<nav class="st-primary"', 1)[1].split('</nav>', 1)[0]
            self.assertNotIn('href="../portfolio/"', menu)
            self.assertNotIn('href="portfolio/"', root_entry())
            self.assertIn('href="../portfolio/" data-archive="virtual-account"', research)
            self.assertIn('href="../research/index.html?view=latest" aria-current="page"', research)
            for anchor in ("model", "orders", "markets", "positions", "data", "value", "archive"):
                self.assertIn(f'href="#{anchor}"', research)
                self.assertIn(f'id="{anchor}"', research)
            self.assertNotIn("@@", research)
            self.assertIn("stock?'investment/':'research/'", root_entry())
            self.assertIn('C = 0.40 P + 0.35 G + 0.25 V', research)
            self.assertIn('기산텔레콤 5,842주', research)
            self.assertIn('−7.52%', research)
            self.assertIn('+5.785%', research)
            self.assertIn('46.80% → 46.84%', research)
            self.assertTrue((root / "research-evidence.css").is_file())
            sync(root)
            self.assertEqual(portfolio.read_text(encoding="utf-8"), home)
            self.assertEqual((root / "research/index.html").read_text(encoding="utf-8"), research)

    def test_public_tabs_share_a_panel_and_retire_detached_candidate_menu(self):
        fixture = ('<html><head></head><body><header class="site-header"><nav>old</nav></header>'
                   '<details class="st-section-nav"><summary>후보 선별 목차</summary><nav>old</nav></details>'
                   '<main id="main" class="investment-main"><section class="investment-intro"><h1>후보</h1></section>'
                   '<div class="research-notice">notice</div><section id="comparison">symbols</section></main></body></html>')
        rendered = decorate(fixture, "investment/index.html")
        self.assertIn('data-st-primary-panel="investment"', rendered)
        self.assertIn('class="investment-intro st-tab-hero"', rendered)
        self.assertEqual(rendered.count('data-st-candidate-jumps="v1"'), 1)
        self.assertNotIn('후보 선별 목차', rendered)
        self.assertLess(rendered.index('<main'), rendered.index('data-st-candidate-jumps'))
        self.assertIn('symbols', rendered)
        self.assertEqual(decorate(rendered, "investment/index.html"), rendered)
        papers = fixture.replace('investment-intro', 'papers-intro').replace('<div class="research-notice">notice</div>', '<section class="paper-tracks">tracks</section>')
        paper_page = decorate(papers, "papers/index.html")
        self.assertIn('class="papers-intro st-tab-hero"', paper_page)
        self.assertIn('data-st-paper-jumps="v1"', paper_page)
        self.assertEqual(decorate(paper_page, "papers/index.html"), paper_page)

    def test_reports_with_implicit_body_keep_their_content(self):
        source = '<html lang="ko"><meta charset="utf-8"><style>nav{display:flex}</style><main><h1>Report</h1><a href="./">Back</a></main>'
        result = decorate(source, "portfolio/return-risk.html")
        self.assertIn('<h1>Report</h1>', result)
        self.assertEqual(result.count('id="st-site-header"'), 1)
        self.assertLess(result.index('</style>'), result.index('site-nav.css'))

    def test_market_entry_redirects_and_forecasts_are_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "portfolio").mkdir()
            (root / "portfolio/index.html").write_text("<html><head></head><body><main>Portfolio</main></body></html>")
            market = root / "lgbm_warning_dashboard_macro_kr_latest"
            market.mkdir()
            (market / "index.html").write_text('<html data-investment-entry="v1">existing saved entry</html>')
            (market / "legacy.html").write_text('<html><head></head><body><main>Historical forecasts</main></body></html>')
            frozen = b'[{"ticker":"005930","upScore":35.33}]'
            (market / "rows.json").write_bytes(frozen)
            (market / "manifest.json").write_text(json.dumps({"uiAssets":{"legacy.html":"old","rows.json":hashlib.sha256(frozen).hexdigest()}}))
            sync(root)
            self.assertIn("existing saved entry", (market / "index.html").read_text())
            self.assertEqual((market / "rows.json").read_bytes(), frozen)
            manifest = json.loads((market / "manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["uiAssets"]["legacy.html"], hashlib.sha256((market / "legacy.html").read_bytes()).hexdigest())
            self.assertIn('data-portfolio-entry="v1"', (root / "index.html").read_text(encoding="utf-8"))
            self.assertTrue((root / "research/index.html").is_file())
            first = (market / "legacy.html").read_bytes()
            sync(root)
            self.assertEqual(first, (market / "legacy.html").read_bytes())

if __name__ == "__main__":
    unittest.main()

