from html.parser import HTMLParser
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]

class InlineScripts(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.current = None
        self.external = False
    def handle_starttag(self, tag, attrs):
        if tag.lower() == "script":
            self.external = any(k.lower() == "src" for k, _ in attrs)
            self.current = [] if not self.external else None
    def handle_data(self, data):
        if self.current is not None:
            self.current.append(data)
    def handle_endtag(self, tag):
        if tag.lower() == "script":
            if self.current is not None:
                text = "".join(self.current).strip()
                if text:
                    self.parts.append(text)
            self.current = None
            self.external = False

def test_map_layer_selection_and_legend_colors():
    html = (ROOT / "docs/karta.html").read_text(encoding="utf-8")
    # The common consultation action must use the same purple in map and legend.
    assert '.samrad{border-color:#a21caf}' in html
    # Samrådsåtgärder use fixed, contrast-tested colors rather than adjacent palette slots.
    assert '["annan skogsbruksatgard","#d55e00"]' in html
    # The normalized source label "Annan skogsbruksåtgärd" retains the compound-s.
    assert '["annan skogsbrukatgard","#d55e00"]' not in html
    assert '["skogsgodsling","#0072b2"]' in html
    assert '["askaterforing","#009e73"]' in html
    assert 'const SAMRAD_ACTION_COLORS=new Map([' in html
    assert 'const CATEGORY_COLORS=["#0072b2","#d55e00","#009e73","#cc79a7","#e69f00","#6a3d9a","#d62728","#4d4d4d","#56b4e9","#8c6d31"];' in html
    assert 'wantPlanned:document.getElementById("showPlanned").checked' in html
    assert 'wantPerformed:document.getElementById("showPerformed").checked' in html
    assert 'const plannedPromise=wantPlanned' in html
    assert 'const performedPromise=wantPerformed' in html
    assert 'getLayerForView(PLANNED,' in html
    assert 'getLayerForView(PERFORMED,' in html
    # A Samråd-only selection must still enter the separate optional layer path.
    assert 'const samradPromise=wantSamrad?Promise.all([' in html
    # Samråd styles and category legend must refresh after its async data is added,
    # not only during the earlier first-paint refresh for planned/performed layers.
    assert 'samradAreaLayer.addData(samradAreas);' in html
    assert 'The first color refresh happens before optional Samråd finishes loading.' in html
    color_refresh_comment = html.index("The first color refresh happens before optional Samråd finishes loading.")
    assert color_refresh_comment < html.index("refreshPerformedColors();", color_refresh_comment)
    assert html.index("refreshPerformedColors();", color_refresh_comment) < html.index("// Samråd may finish after the first histogram render;", color_refresh_comment)
    assert 'document.getElementById("showSamrad").addEventListener("change",()=>{applyVisibility();load()})' in html


def test_inline_javascript_syntax():
    for relative in ("docs/karta.html", "docs/utforda.html", "docs/index.html", "docs/historik.html"):
        parser = InlineScripts()
        parser.feed((ROOT / relative).read_text(encoding="utf-8"))
        for i, source in enumerate(parser.parts):
            with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8") as f:
                f.write(source)
                f.flush()
                subprocess.run(["node", "--check", f.name], check=True, capture_output=True, text=True)

def test_project_manager_msal_dependency_is_pinned_and_integrity_checked():
    html = (ROOT / "docs/project-manager/index.html").read_text(encoding="utf-8")
    assert "https://alcdn.msftauth.net/browser/2.35.0/js/msal-browser.min.js" in html
    assert "integrity=\"sha384-PARf28kmic36Ve+O3DnUerRXFtOQ7ZDqRDGpLcbljly5/N39T2OV3kt3QsWOKeAX\"" in html
    assert "crossorigin=\"anonymous\"" in html
    assert "browser/2.39.0/" not in html

def test_project_manager_source_registry_section_is_present():
    html = (ROOT / "docs/project-manager/index.html").read_text(encoding="utf-8")
    app = (ROOT / "docs/project-manager/app.js").read_text(encoding="utf-8")
    assert 'id="source-registry-summary"' in html
    assert 'id="source-list"' in html
    assert 'data.source_registry' in app
    assert "Källregistret kunde inte hämtas komplett" in app
    assert "Ej operativt bedömd" in app
    assert 'id="priority-backlog-summary"' in html
    assert 'id="priority-backlog-list"' in html
    assert "data.priority_backlog" in app
    assert "Ingen verifierad prioriterad backlogg tillgänglig." in app

def test_project_manager_external_javascript_syntax():
    for relative in ("docs/project-manager/app.js", "docs/project-manager/auth-config.js"):
        subprocess.run(["node", "--check", str(ROOT / relative)], check=True, capture_output=True, text=True)

def test_project_manager_compact_backlog_render():
    subprocess.run(["node", str(ROOT / "tests/test_project_manager_backlog.js")], check=True, capture_output=True, text=True)


def test_project_manager_verified_polling():
    subprocess.run(["node", str(ROOT / "tests/test_project_manager_polling.js")], check=True, capture_output=True, text=True)


def test_project_manager_disclosure_cards():
    # The native summary is a keyboard-accessible control; no new script,
    # storage or auth dependency. Only dashboard cards may be collapsed.
    class CardLayout(HTMLParser):
        void = {"area", "base", "br", "col", "embed", "hr", "img", "input",
                "link", "meta", "param", "source", "track", "wbr"}

        def __init__(self):
            super().__init__()
            self.stack = []
            self.panels = []
            self.ids = {}

        def handle_starttag(self, tag, attrs):
            attrs = dict(attrs)
            parent = self.stack[-1] if self.stack else None
            panel = parent[2] if parent else None
            if tag == "details" and "dashboard-panel" in attrs.get("class", "").split():
                assert panel is None
                panel = {"attrs": attrs, "summaries": 0, "icons": 0, "body_ids": set()}
                self.panels.append(panel)
            if tag == "summary" and panel is not None:
                assert parent[0] == "details"
                panel["summaries"] += 1
            if "panel-toggle" in attrs.get("class", "").split():
                assert panel is not None and attrs.get("aria-hidden") == "true"
                assert any(frame[0] == "summary" for frame in self.stack)
                panel["icons"] += 1
            if "id" in attrs:
                assert attrs["id"] not in self.ids
                self.ids[attrs["id"]] = panel
                if panel is not None:
                    assert not any(frame[0] == "summary" for frame in self.stack)
                    panel["body_ids"].add(attrs["id"])
            if tag not in self.void:
                self.stack.append((tag, attrs, panel))

        def handle_endtag(self, tag):
            assert self.stack and self.stack[-1][0] == tag, tag
            self.stack.pop()

    html = (ROOT / "docs/project-manager/index.html").read_text(encoding="utf-8")
    page = CardLayout()
    page.feed(html)
    assert not page.stack
    assert len(page.panels) == 16
    assert sum("metric-panel" in p["attrs"]["class"].split() for p in page.panels) == 4
    for panel in page.panels:
        assert "open" in panel["attrs"]
        assert panel["summaries"] == 1 and panel["icons"] == 1
    for name in ("auth-panel", "auth-message", "dashboard-content", "access-state",
                 "login-button", "logout-button", "data-notice", "refresh-button", "refresh-notice"):
        assert page.ids[name] is None
    for name in ("metric-projects", "metric-work", "metric-failed", "metric-success",
                 "priority-backlog-summary", "priority-milestone-overview", "priority-backlog-list",
                 "work-list", "ai-review-summary", "ai-review-list", "runs-list", "scheduled-runs-list", "recovered-runs-list",
                 "failed-runs-list", "source-registry-summary", "source-list",
                 "source-evidence-summary", "source-evidence-list", "projects-list"):
        assert page.ids[name] is not None
    assert ".dashboard-panel>summary:focus-visible" in html
    assert '.panel-toggle::before{content:"+"}' in html
    assert '.dashboard-panel[open]>summary .panel-toggle::before{content:"−"}' in html
    assert 'id="refresh-button" class="secondary" type="button" aria-busy="false"' in html
    assert 'aria-describedby="refresh-notice"' in html
    assert '#refresh-button[aria-busy="true"]::before' in html
    assert '@keyframes refresh-spin' in html and 'prefers-reduced-motion:reduce' in html
    assert './app.js?v=20261219-isolated-review-inbox' in html
    assert 'href="https://github.com/dahlinrobert-lgtm/skogssikt-ai-reviews/pulls"' in html

if __name__ == "__main__":
    test_map_layer_selection_and_legend_colors()
    test_inline_javascript_syntax()
    test_project_manager_msal_dependency_is_pinned_and_integrity_checked()
    test_project_manager_source_registry_section_is_present()
    test_project_manager_external_javascript_syntax()
    test_project_manager_compact_backlog_render()
    test_project_manager_disclosure_cards()
    test_project_manager_verified_polling()
    print("Website and project manager JavaScript syntax checks passed.")
