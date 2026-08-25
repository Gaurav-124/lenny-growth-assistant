from app.agents.artifact_agent import sanitize_html


def test_sanitize_html_strips_script_tags():
    raw = "<div>Hello<script>alert('xss')</script></div>"
    clean = sanitize_html(raw)
    assert "<script" not in clean
    assert "alert" not in clean


def test_sanitize_html_strips_event_handlers():
    raw = '<button onclick="doEvil()">Click</button>'
    clean = sanitize_html(raw)
    assert "onclick" not in clean


def test_sanitize_html_strips_javascript_urls():
    raw = '<a href="javascript:alert(1)">link</a>'
    clean = sanitize_html(raw)
    assert "javascript:" not in clean


def test_sanitize_html_preserves_safe_markup():
    raw = "<h1>Title</h1><p>Some <strong>bold</strong> text.</p>"
    clean = sanitize_html(raw)
    assert "<h1>Title</h1>" in clean
    assert "<strong>bold</strong>" in clean
