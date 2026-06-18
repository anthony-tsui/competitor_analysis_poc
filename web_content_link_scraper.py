"""
Modern webpage scraper (2026) for links + readable content.

Reference style:
- scraper.py -> fetch_website_contents(), fetch_website_links()
- tagging_scraper.py -> modern browser automation style
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
import subprocess
import sys
import tempfile
from typing import Iterable
from urllib.parse import parse_qs, unquote, urljoin, urlparse

from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright


DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/137.0.0.0 Safari/537.36"
)


@dataclass
class PageScrapeResult:
    url: str
    title: str
    content: str
    links: list[str]


@dataclass
class CreditCardOffer:
    product: str
    card_name: str
    hot_reward: str
    reward_value: str
    card_benefit: str
    minimum_annual_income: str
    annual_fee: str
    apply_url: str
    product_url: str
    row_text: str


def _normalize_links(base_url: str, links: Iterable[str]) -> list[str]:
    normalized: list[str] = []
    seen: set[str] = set()

    for link in links:
        if not link:
            continue
        link = link.strip()
        if not link or link.startswith(("javascript:", "mailto:", "tel:", "#")):
            continue
        absolute = urljoin(base_url, link)
        parsed = urlparse(absolute)
        if parsed.scheme not in ("http", "https"):
            continue
        cleaned = absolute.split("#")[0]
        if cleaned in seen:
            continue
        seen.add(cleaned)
        normalized.append(cleaned)

    return normalized


def _expand_moneyhero_offers(page) -> None:
    """
    Expand potentially hidden/lazy content on MoneyHero best-deals pages.
    """
    candidates = (
        "button:has-text('Show All Cards')",
        "a:has-text('Show All Cards')",
        "button:has-text('show all cards')",
        "a:has-text('show all cards')",
        "button:has-text('show more')",
        "a:has-text('show more')",
    )
    for selector in candidates:
        try:
            items = page.locator(selector)
            count = items.count()
            for i in range(count):
                btn = items.nth(i)
                if btn.is_visible():
                    btn.click(timeout=2500)
                    page.wait_for_timeout(800)
        except Exception:
            continue


def _auto_scroll(page, loops: int = 8, step_ms: int = 900) -> None:
    """
    Scroll to trigger lazy-loaded sections/cards.
    """
    for _ in range(loops):
        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        page.wait_for_timeout(step_ms)


def _fetch_page_html_sync(
    url: str,
    wait_until: str = "networkidle",
    timeout_ms: int = 45000,
    *,
    expand_credit_card_offers: bool = False,
) -> str:
    """
    Fetch fully rendered HTML using Playwright (works for JavaScript-heavy pages).
    """
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(user_agent=DEFAULT_USER_AGENT)
        page = context.new_page()
        page.goto(url, wait_until=wait_until, timeout=timeout_ms)
        page.wait_for_timeout(1500)
        if expand_credit_card_offers:
            _expand_moneyhero_offers(page)
            _auto_scroll(page)
            _expand_moneyhero_offers(page)
        html = page.content()
        browser.close()
        return html


def _fetch_page_html_via_subprocess(
    url: str,
    wait_until: str = "networkidle",
    timeout_ms: int = 45000,
    *,
    expand_credit_card_offers: bool = False,
) -> str:
    """
    Fallback for notebook/Windows event-loop edge cases:
    render with Playwright in a clean subprocess, then read the HTML back.
    """
    script = r"""
import sys
from playwright.sync_api import sync_playwright

url = sys.argv[1]
wait_until = sys.argv[2]
timeout_ms = int(sys.argv[3])
expand = sys.argv[4] == "1"
out_path = sys.argv[5]

def expand_moneyhero(page):
    candidates = (
        "button:has-text('Show All Cards')",
        "a:has-text('Show All Cards')",
        "button:has-text('show all cards')",
        "a:has-text('show all cards')",
        "button:has-text('show more')",
        "a:has-text('show more')",
    )
    for selector in candidates:
        try:
            items = page.locator(selector)
            for i in range(items.count()):
                btn = items.nth(i)
                if btn.is_visible():
                    btn.click(timeout=2500)
                    page.wait_for_timeout(800)
        except Exception:
            pass
    for _ in range(8):
        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        page.wait_for_timeout(900)

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    context = browser.new_context(
        user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/137.0.0.0 Safari/537.36"
    )
    page = context.new_page()
    page.goto(url, wait_until=wait_until, timeout=timeout_ms)
    page.wait_for_timeout(1500)
    if expand:
        expand_moneyhero(page)
        expand_moneyhero(page)
    html = page.content()
    browser.close()

with open(out_path, "w", encoding="utf-8") as f:
    f.write(html)
"""
    with tempfile.NamedTemporaryFile(delete=False, suffix=".html") as tmp:
        out_path = tmp.name

    try:
        subprocess.run(
            [
                sys.executable,
                "-c",
                script,
                url,
                wait_until,
                str(timeout_ms),
                "1" if expand_credit_card_offers else "0",
                out_path,
            ],
            check=True,
        )
        with open(out_path, "r", encoding="utf-8") as f:
            return f.read()
    finally:
        try:
            import os

            os.remove(out_path)
        except Exception:
            pass


def fetch_page_html(
    url: str,
    wait_until: str = "networkidle",
    timeout_ms: int = 45000,
    *,
    expand_credit_card_offers: bool = False,
) -> str:
    """
    Fetch fully rendered HTML using Playwright.
    Safe for normal scripts and Jupyter notebooks (with running asyncio loop).
    """
    try:
        loop = asyncio.get_running_loop()
        loop_is_running = loop.is_running()
    except RuntimeError:
        loop_is_running = False

    if not loop_is_running:
        return _fetch_page_html_sync(
            url,
            wait_until=wait_until,
            timeout_ms=timeout_ms,
            expand_credit_card_offers=expand_credit_card_offers,
        )

    # Jupyter/IPython on Windows can fail with sync Playwright inside the active loop.
    # Use subprocess fallback to avoid loop/subprocess transport limitations.
    return _fetch_page_html_via_subprocess(
        url,
        wait_until=wait_until,
        timeout_ms=timeout_ms,
        expand_credit_card_offers=expand_credit_card_offers,
    )


def fetch_website_contents(url: str, max_chars: int = 5000) -> str:
    """
    Return title + readable body text (truncated).
    Similar to week1/scraper.py, but with rendered HTML from Playwright.
    """
    html = fetch_page_html(url, expand_credit_card_offers=True)
    soup = BeautifulSoup(html, "html.parser")

    title = soup.title.string.strip() if soup.title and soup.title.string else "No title found"
    if soup.body:
        for irrelevant in soup.body(["script", "style", "img", "input", "noscript", "svg"]):
            irrelevant.decompose()
        text = soup.body.get_text(separator="\n", strip=True)
    else:
        text = ""

    return (title + "\n\n" + text)[:max_chars]


def fetch_website_links(url: str) -> list[str]:
    """
    Return unique absolute links from the page.
    Similar to week1/scraper.py's interface.
    """
    html = fetch_page_html(url, expand_credit_card_offers=True)
    soup = BeautifulSoup(html, "html.parser")
    raw_links = [a.get("href", "") for a in soup.find_all("a")]
    return _normalize_links(url, raw_links)


def scrape_page(url: str, max_chars: int = 5000) -> PageScrapeResult:
    """
    Convenience function to fetch both content and links in one call.
    """
    html = fetch_page_html(url, expand_credit_card_offers=True)
    soup = BeautifulSoup(html, "html.parser")

    title = soup.title.string.strip() if soup.title and soup.title.string else "No title found"
    if soup.body:
        for irrelevant in soup.body(["script", "style", "img", "input", "noscript", "svg"]):
            irrelevant.decompose()
        text = soup.body.get_text(separator="\n", strip=True)
    else:
        text = ""

    raw_links = [a.get("href", "") for a in soup.find_all("a")]
    links = _normalize_links(url, raw_links)
    content = (title + "\n\n" + text)[:max_chars]

    return PageScrapeResult(url=url, title=title, content=content, links=links)


def fetch_credit_card_offers(url: str) -> list[CreditCardOffer]:
    """
    Fetch all credit card offers from MoneyHero best-deals style table rows.
    Ensures "Show All Cards" and lazy-loaded content are expanded.
    """
    html = fetch_page_html(url, expand_credit_card_offers=True)
    soup = BeautifulSoup(html, "html.parser")
    offers: list[CreditCardOffer] = []
    seen_offer_keys: set[tuple[str, str]] = set()

    for row in soup.find_all("tr"):
        text_items = [item.strip() for item in row.stripped_strings if item.strip()]
        if not text_items:
            continue
        row_text = " ".join(text_items)
        if "Apply" not in row_text:
            continue
        # Skip header row
        if row_text.lower().startswith("product credit card hot reward reward value"):
            continue

        tds = row.find_all("td")
        if len(tds) < 8:
            continue

        product = tds[0].get_text(" ", strip=True)
        if not product:
            product_img = tds[0].find("img")
            if product_img:
                product = (product_img.get("alt") or "").strip()
        card_name = tds[1].get_text(" ", strip=True)
        hot_reward = tds[3].get_text(" ", strip=True)
        reward_value = tds[4].get_text(" ", strip=True)
        card_benefit = tds[5].get_text(" ", strip=True)
        minimum_annual_income = tds[6].get_text(" ", strip=True)
        annual_fee = tds[7].get_text(" ", strip=True)

        raw_hrefs = [a.get("href", "").strip() for a in row.find_all("a")]
        apply_href = ""
        product_url = ""
        for href in raw_hrefs:
            if not href:
                continue
            absolute = urljoin(url, href)
            lower_absolute = absolute.lower()
            # Extract product page from modal hash links when possible.
            if "#cms_modalproducturlalias=" in lower_absolute:
                decoded = unquote(absolute)
                query_part = decoded.split("#", 1)[-1]
                params = parse_qs(query_part)
                alias = params.get("cms_modalProductUrlAlias", [""])[0]
                if alias.startswith("/"):
                    product_url = urljoin(url, alias)
                continue
            if "/apply/" in lower_absolute or "moneyhero.link/" in lower_absolute:
                apply_href = absolute
                break

        offer_key = (card_name, apply_href)
        if offer_key in seen_offer_keys:
            continue
        seen_offer_keys.add(offer_key)

        offers.append(
            CreditCardOffer(
                product=product,
                card_name=card_name,
                hot_reward=hot_reward,
                reward_value=reward_value,
                card_benefit=card_benefit,
                minimum_annual_income=minimum_annual_income,
                annual_fee=annual_fee,
                apply_url=apply_href,
                product_url=product_url,
                row_text=row_text,
            )
        )

    return offers


if __name__ == "__main__":
    test_url = "https://www.moneyhero.com.hk/en/credit-card/best-deals"
    result = scrape_page(test_url)
    offers = fetch_credit_card_offers(test_url)

    print("URL:", result.url)
    print("Title:", result.title)
    print("Content preview:\n")
    preview = result.content[:1200]
    safe_preview = preview.encode("cp1252", errors="ignore").decode("cp1252")
    print(safe_preview)
    print("\n---")
    print(f"Total links found: {len(result.links)}")
    print("First 20 links:")
    for link in result.links[:20]:
        print("-", link)
    print("\n---")
    print(f"Total credit card offers found: {len(offers)}")
    print("First 5 offers with full fields:")
    for offer in offers[:5]:
        card = offer.card_name.encode("cp1252", errors="ignore").decode("cp1252")
        product = offer.product.encode("cp1252", errors="ignore").decode("cp1252")
        hot_reward = offer.hot_reward.encode("cp1252", errors="ignore").decode("cp1252")
        reward_value = offer.reward_value.encode("cp1252", errors="ignore").decode("cp1252")
        card_benefit = offer.card_benefit.encode("cp1252", errors="ignore").decode("cp1252")
        annual_income = offer.minimum_annual_income.encode("cp1252", errors="ignore").decode("cp1252")
        annual_fee = offer.annual_fee.encode("cp1252", errors="ignore").decode("cp1252")
        apply = offer.apply_url or "(apply url not directly visible in HTML)"
        print(f"- Product: {product}")
        print(f"  Credit Card: {card}")
        print(f"  Hot Reward: {hot_reward}")
        print(f"  Reward Value: {reward_value}")
        print(f"  Card Benefit: {card_benefit}")
        print(f"  Minimum Annual Income: {annual_income}")
        print(f"  Annual Fee: {annual_fee}")
        print(f"  Apply URL: {apply}")
