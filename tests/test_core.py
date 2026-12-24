from lead_agent.cleaner import build_context, parse_html
from lead_agent.discovery import rank_subpages
from lead_agent.extractors import decode_cfemail, filter_emails, normalize_linkedin
from lead_agent.grounding import match_profile, profile_from_results

HTML = """<html><body><nav><a href="/about">About</a></nav>
<script>var secret = "x";</script><svg><text>icon</text></svg>
<main><h1>Acme</h1><p>Jane Roe, CEO <a href="https://linkedin.com/in/jane-roe?x=1"></a></p></main>
<footer><a href="mailto:Sales@acme.com?subject=hi">Mail</a></footer></body></html>"""


def test_cleaner_strips_noise_but_keeps_footer_contacts():
    page = parse_html("https://acme.com", HTML)
    assert "secret" not in page.markdown and "icon" not in page.markdown
    assert "https://www.linkedin.com/in/jane-roe" in page.markdown
    assert filter_emails(page.emails, "acme.com") == ["sales@acme.com"]
    assert ("https://acme.com/about", "About") in page.links


def test_context_respects_budget():
    pages = [parse_html(f"https://acme.com/{i}", "<p>" + "word " * 2000 + "</p>") for i in range(3)]
    assert len(build_context(pages, 3000)) <= 3010


def test_email_filter_rejects_placeholders_and_other_domains():
    found = ["you@acme.com", "hi@gmail.com", "logo@2x.png", "help@eu.acme.com"]
    assert filter_emails(found, "acme.com") == ["help@eu.acme.com"]


def test_cloudflare_email_decoding():
    encoded = "2a" + "".join(f"{ord(c) ^ 0x2a:02x}" for c in "a@acme.com")
    assert decode_cfemail(encoded) == "a@acme.com"
    assert decode_cfemail("zz") == ""


def test_linkedin_normalisation():
    assert normalize_linkedin("http://uk.linkedin.com/in/Bob/") == "https://www.linkedin.com/in/bob"
    assert normalize_linkedin("https://evil-linkedin.com/in/bob") is None


def test_subpage_ranking():
    links = [("https://acme.com/blog/about-ai", "About AI"), ("https://acme.com/company/about", "About"),
             ("https://other.com/about", "About")]
    ranked = rank_subpages(links, "https://acme.com", "acme.com", 4)
    assert ranked[0] == "https://acme.com/company/about"
    assert all("blog" not in u and "other.com" not in u for u in ranked)


def test_profile_matching_needs_name_and_company():
    profiles = {"https://www.linkedin.com/in/jane-roe"}
    assert match_profile("Jane Roe", profiles)
    assert match_profile("John Roe", profiles) is None
    hit = {"url": "https://linkedin.com/in/jane-roe", "title": "Jane Roe - CEO", "content": "Other Corp"}
    assert profile_from_results("Jane Roe", "Acme", [hit]) is None
    hit["content"] = "CEO at Acme"
    assert profile_from_results("Jane Roe", "Acme", [hit])


def test_plain_text_footer_email_is_found_but_code_samples_are_not():
    html = "<pre>admin@acme.com</pre><footer>Write to support@acme.com</footer>"
    assert filter_emails(parse_html("https://acme.com", html).emails, "acme.com") == ["support@acme.com"]
