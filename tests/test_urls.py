from paperfetch.resolvers.urls import (
    aaai_pdf_url, acl_pdf_url, arxiv_pdf_url, doi_from_url, is_pdf, openreview_pdf_url,
)


def test_arxiv_pdf_url():
    assert arxiv_pdf_url("https://arxiv.org/abs/2502.07868") == "https://arxiv.org/pdf/2502.07868"
    assert arxiv_pdf_url("https://arxiv.org/abs/2502.07868v2") == "https://arxiv.org/pdf/2502.07868v2"
    assert arxiv_pdf_url("https://example.com/x") is None


def test_doi_from_url():
    assert doi_from_url("https://doi.org/10.1145/3772326.3774721") == "10.1145/3772326.3774721"
    assert doi_from_url("https://example.com/page") is None


def test_openreview():
    assert openreview_pdf_url("https://openreview.net/forum?id=AbC123") == "https://openreview.net/pdf?id=AbC123"
    assert openreview_pdf_url("https://example.com") is None


def test_acl():
    assert acl_pdf_url("https://aclanthology.org/2023.acl-long.1/") == "https://aclanthology.org/2023.acl-long.1.pdf"
    assert acl_pdf_url("https://aclanthology.org/2023.acl-long.1.pdf") == "https://aclanthology.org/2023.acl-long.1.pdf"


def test_aaai():
    assert (
        aaai_pdf_url("https://ojs.aaai.org/index.php/AAAI/article/view/40166")
        == "https://ojs.aaai.org/index.php/AAAI/article/download/40166"
    )


def test_is_pdf():
    assert is_pdf("application/pdf", b"")
    assert is_pdf("text/html; charset=utf-8", b"%PDF-1.7")
    assert not is_pdf("text/html", b"<html>")
