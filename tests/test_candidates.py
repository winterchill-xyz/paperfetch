from paperfetch.candidates import candidates


def test_drops_paywall_hosts():
    out = candidates([
        "https://ieeexplore.ieee.org/document/123",
        "https://onlinelibrary.wiley.com/doi/10.1/x",
        "https://arxiv.org/abs/2502.07868",
    ])
    assert all("ieee" not in u and "wiley" not in u for u in out)
    assert "https://arxiv.org/pdf/2502.07868" in out


def test_canonicalizes_arxiv_abs_and_html_to_pdf():
    out = candidates(["https://arxiv.org/abs/2502.07868v1", "http://arxiv.org/html/2408.10932"])
    assert out and all(u.startswith("https://arxiv.org/pdf/") for u in out)


def test_direct_pdf_prioritised_over_landing():
    out = candidates(["https://repo.example.edu/item/123", "https://repo.example.edu/item/123.pdf"])
    assert out[0].endswith(".pdf")


def test_dedupe():
    out = candidates(["https://x.org/a.pdf", "https://x.org/a.pdf", "https://x.org/a.pdf"])
    assert out == ["https://x.org/a.pdf"]
