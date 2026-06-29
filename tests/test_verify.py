from paperfetch.verify import slugify, title_matches

TITLE = "The Drivers and Implications of Retail Margin Trading"
AUTHORS = "Jiangze Bian; Zhi Da"


def test_exact_title_substring_accepts():
    body = "Header\nThe Drivers and Implications of Retail Margin Trading\nJiangze Bian, Zhi Da"
    ok, why = title_matches(body, TITLE, AUTHORS)
    assert ok and why == "exact_title_substring"


def test_title_broken_across_lines_still_matches():
    # alnum normalisation collapses the line break inside the title
    body = "The Drivers and Implications of\nRetail Margin Trading — abstract follows"
    ok, _ = title_matches(body, TITLE)
    assert ok


def test_high_token_plus_author_accepts():
    body = "Drivers, implications, retail, margin, trading discussed by Bian and Da about markets."
    ok, why = title_matches(body, TITLE, AUTHORS)
    assert ok and "author" in why


def test_wrong_paper_rejected():
    body = "A Modern Paradigm for Algorithmic Trading and Margin in Markets, by Someone Else."
    ok, _ = title_matches(body, TITLE, AUTHORS)
    assert not ok


def test_generic_keyword_overlap_without_author_rejected():
    title = "Comparing Algorithmic Trading Strategies By Analogies to Machine Learning"
    authors = "Xiang Zhang; Eugene Pinsky"
    body = "Deep reinforcement learning for algorithmic trading strategies and machine learning in markets."
    ok, _ = title_matches(body, title, authors)
    assert not ok


def test_empty_text_rejected():
    ok, why = title_matches("", TITLE)
    assert not ok and why == "no_extractable_text"


def test_slugify():
    assert slugify("Hello, World! v2") == "Hello_World_v2"
    assert slugify("") == "paper"
    assert slugify("10.1145/3772326.3774721") == "10.1145_3772326.3774721"
