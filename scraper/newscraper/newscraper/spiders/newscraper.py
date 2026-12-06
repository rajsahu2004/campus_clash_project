# -*- coding: utf-8 -*-
import html as html_lib
import json
import re
from datetime import datetime, timezone
from urllib.parse import urlparse, urlunparse, parse_qs, urlencode

import scrapy

from newscraper.items import NewscraperItem


class NewscraperSpider(scrapy.Spider):
    name = "newscraper"
    allowed_domains = [
        "abc.net.au",
        "www.abc.net.au",
        "smh.com.au",
        "www.smh.com.au",
    ]
    SOURCE_FEEDS = {
        "abc": [
            "https://www.abc.net.au/sitemaps/sitemap-news-0.xml.gz",
        ],
        "smh": [
            "https://www.smh.com.au/sitemaps/news/brands/smh",
            "https://www.smh.com.au/rss/technology.xml",
        ],
    }
    custom_settings = {
        "CLOSESPIDER_ITEMCOUNT": 10,
        # Browser-like UA: some publishers return empty/403 to the default Scrapy UA.
        "USER_AGENT": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/131.0.0.0 Safari/537.36"
        ),
    }

    TITLE_KEYWORDS = re.compile(
        r"\b(ai|artificial intelligence|openai|anthropic|data centres?|data centers|sam altman?)\b",
        re.IGNORECASE,
    )
    # Prefetch only likely matches from the sitemap slug to avoid crawling everything.
    URL_KEYWORDS = re.compile(
        r"(?:^|[-/])(ai|artificial-intelligence|openai|anthropic|data-cent(?:er|re)s?)(?:[-/]|$)",
        re.IGNORECASE,
    )
    # Require an Australia signal — national terms, states, or major cities.
    AUSTRALIA_RE = re.compile(
        r"(?:"
        r"\b(?:australia|australian|australians)\b|"
        r"\bcommonwealth of australia\b|"
        r"\b(?:new south wales|nsw)\b|"
        r"\b(?:victoria|victorian)\b|"
        r"\b(?:queensland|qld)\b|"
        r"\b(?:western australia)\b|"
        r"\b(?:south australia)\b|"
        r"\b(?:tasmania|tasmanian)\b|"
        r"\b(?:northern territory)\b|"
        r"\b(?:australian capital territory)\b|"
        r"\b(?:canberra|sydney|melbourne|brisbane|perth|adelaide|hobart|darwin)\b|"
        r"\b(?:pilbara|kimberley)\b|"
        r"\balbanese\b|"
        r"\bparliament house\b"
        r")",
        re.IGNORECASE,
    )
    # Strong state/territory signals (names / abbreviations — not just a city).
    # Spelled-out names are case-insensitive; short codes stay case-sensitive
    # so "wa"/"sa" in running text do not false-trigger.
    STATE_NAME_PATTERNS = (
        ("New South Wales", re.compile(r"\b(?:new south wales|nsw)\b", re.I)),
        ("Victoria", re.compile(r"\b(?:victoria|victorian)\b", re.I)),
        ("Queensland", re.compile(r"\b(?:queensland|qld)\b", re.I)),
        (
            "Western Australia",
            re.compile(r"\bwestern australia\b", re.I),
        ),
        (
            "South Australia",
            re.compile(r"\bsouth australia\b", re.I),
        ),
        ("Tasmania", re.compile(r"\b(?:tasmania|tasmanian)\b", re.I)),
        (
            "Northern Territory",
            re.compile(r"\bnorthern territory\b", re.I),
        ),
        (
            "Australian Capital Territory",
            re.compile(r"\baustralian capital territory\b", re.I),
        ),
    )
    STATE_ABBREV_PATTERNS = (
        ("Western Australia", re.compile(r"\bWA\b")),
        ("South Australia", re.compile(r"\bSA\b")),
        ("Tasmania", re.compile(r"\bTAS\b")),
        ("Northern Territory", re.compile(r"\bNT\b")),
        ("Australian Capital Territory", re.compile(r"\bACT\b")),
        ("New South Wales", re.compile(r"\bNSW\b")),
        ("Queensland", re.compile(r"\bQLD\b")),
    )
    # City mentions map to a state, but alone they are weak (can be incidental).
    CITY_STATE_PATTERNS = (
        ("New South Wales", re.compile(r"\b(?:sydney|newcastle|wollongong)\b", re.I)),
        ("Victoria", re.compile(r"\b(?:melbourne|geelong|ballarat|footscray)\b", re.I)),
        (
            "Queensland",
            re.compile(r"\b(?:brisbane|gold coast|cairns|townsville)\b", re.I),
        ),
        (
            "Western Australia",
            re.compile(r"\b(?:perth|pilbara|kimberley|fremantle)\b", re.I),
        ),
        ("South Australia", re.compile(r"\b(?:adelaide)\b", re.I)),
        ("Tasmania", re.compile(r"\b(?:hobart|launceston)\b", re.I)),
        ("Northern Territory", re.compile(r"\b(?:darwin|alice springs)\b", re.I)),
        ("Australian Capital Territory", re.compile(r"\b(?:canberra)\b", re.I)),
    )
    # International / overseas focus → location "Global" when no strong AU state signal.
    # Keep this tighter than "mentions OpenAI once" so national AU stories stay local.
    GLOBAL_RE = re.compile(
        r"(?:"
        r"\b(?:iran|iranian|tehran)\b|"
        r"\b(?:foreign influence|influence operation|state[- ]based actors?)\b|"
        r"\b(?:geopolitics|geopolitical|middle east|strait of hormuz)\b|"
        r"\b(?:south korea|suneung|gaokao)\b"
        r")",
        re.IGNORECASE,
    )

    def __init__(self, limit=10, sources="abc,smh", *args, **kwargs):
        super(NewscraperSpider, self).__init__(*args, **kwargs)
        self.limit = int(limit)
        self.matched = 0
        self.seen_urls = set()
        self.enqueued_by_source = {"abc": 0, "smh": 0}
        # Cap prefetch per outlet so the huge ABC sitemap does not starve others.
        self.prefetch_cap = max(self.limit * 3, 15)
        requested = [
            part.strip().lower()
            for part in str(sources).split(",")
            if part.strip()
        ]
        self.active_sources = [
            name for name in requested if name in self.SOURCE_FEEDS
        ] or list(self.SOURCE_FEEDS)
        self.start_urls = [
            feed
            for name in self.active_sources
            for feed in self.SOURCE_FEEDS[name]
        ]

    def parse(self, response):
        """Parse sitemaps and RSS feeds, then enqueue likely AI article pages."""
        source = self._source_for_url(response.url)
        for url, title in self._iter_feed_entries(response):
            if self.matched >= self.limit:
                break
            if self.enqueued_by_source.get(source, 0) >= self.prefetch_cap:
                break
            url = self._clean_url(url)
            if not url or url in self.seen_urls:
                continue
            if not self._should_prefetch(url, title):
                continue
            self.seen_urls.add(url)
            self.enqueued_by_source[source] = self.enqueued_by_source.get(source, 0) + 1
            # Higher priority for non-ABC so mixed crawls stay balanced.
            priority = 0 if source == "abc" else 10
            yield scrapy.Request(
                url, callback=self.parse_article, priority=priority
            )

    def _source_for_url(self, url):
        host = urlparse(url).netloc.lower()
        if "abc.net.au" in host:
            return "abc"
        if "smh.com.au" in host:
            return "smh"
        return "other"

    def parse_article(self, response):
        if self.matched >= self.limit:
            return

        # Skip non-article pages that appear in feeds but are not article documents.
        article = self._news_article_from_jsonld(response)
        published_raw = None
        if article:
            published_raw = article.get("datePublished")
        if not published_raw:
            published_raw = response.css(
                'meta[property="article:published_time"]::attr(content)'
            ).get()
        published = self._parse_datetime(published_raw)
        if published is None:
            return

        title = None
        description = None
        category = None
        if article:
            title = article.get("headline")
            description = article.get("description")
            keywords = article.get("keywords")
            if isinstance(keywords, list):
                category = ", ".join(keywords)
            elif keywords:
                category = keywords

        if not title:
            title = response.css(
                'meta[property="og:title"]::attr(content)'
            ).get()
        if not title or not self.TITLE_KEYWORDS.search(title):
            return

        if not description:
            description = response.css(
                'meta[property="og:description"]::attr(content)'
            ).get() or response.css(
                'meta[name="description"]::attr(content)'
            ).get()
        if not category:
            category = response.css(
                'meta[property="article:section"]::attr(content)'
            ).get() or response.css(
                'meta[name="keywords"]::attr(content)'
            ).get()

        body = self._article_body(response, article)
        haystack = self._location_haystack(
            response, article, title, description, category, body
        )
        # Australia-only: drop anything that does not clearly relate to Australia.
        if not haystack or not self.AUSTRALIA_RE.search(haystack):
            return

        location = self._detect_location(haystack, title=title, url=response.url)

        self.matched += 1
        yield NewscraperItem(
            Title=title,
            Article=body,
            Timestamp=published,
            url=response.url,
            location=location,
            Topic=None,
        )

        if self.matched >= self.limit:
            self.crawler.engine.close_spider(self, "item_limit")

    def _iter_feed_entries(self, response):
        """Yield (url, optional_title) from a sitemap or RSS/Atom feed."""
        # Google News / standard sitemap url entries (may include news:title).
        for url_node in response.xpath("//*[local-name()='url']"):
            loc = url_node.xpath("./*[local-name()='loc']/text()").get()
            title = url_node.xpath(
                ".//*[local-name()='title']/text()"
            ).get()
            if loc:
                yield loc.strip(), (title.strip() if title else None)

        # Plain sitemap index / loc list without wrapping <url> (rare).
        if not response.xpath("//*[local-name()='url']"):
            for loc in response.xpath("//*[local-name()='loc']/text()").getall():
                yield loc.strip(), None

        # RSS 2.0 items
        for item in response.xpath("//item"):
            link = item.xpath("link/text()").get()
            title = item.xpath("title/text()").get()
            if link:
                yield link.strip(), (title.strip() if title else None)

        # Atom entries
        for entry in response.xpath("//*[local-name()='entry']"):
            link = entry.xpath(
                "./*[local-name()='link'][@rel='alternate']/@href | "
                "./*[local-name()='link']/@href"
            ).get()
            title = entry.xpath("./*[local-name()='title']/text()").get()
            if link:
                yield link.strip(), (title.strip() if title else None)

    def _should_prefetch(self, url, title):
        """Keep candidates that look AI-related from URL and/or feed title."""
        if self.URL_KEYWORDS.search(url):
            return True
        if title and self.TITLE_KEYWORDS.search(title):
            return True
        return False

    def _clean_url(self, url):
        """Drop RSS tracking params so the same article is not fetched twice."""
        if not url:
            return None
        parsed = urlparse(url.strip())
        if parsed.scheme not in ("http", "https"):
            return None
        query = parse_qs(parsed.query, keep_blank_values=False)
        for key in list(query):
            if key.lower() in {"ref", "utm_source", "utm_medium", "utm_campaign", "utm_content", "utm_term"}:
                query.pop(key, None)
        cleaned = parsed._replace(query=urlencode(query, doseq=True), fragment="")
        return urlunparse(cleaned)

    def _article_body(self, response, article=None):
        host = urlparse(response.url).netloc.lower()

        if "abc.net.au" in host:
            paragraphs = response.css(
                '[data-component="ArticleBody"] p::text'
            ).getall()
            if paragraphs:
                return self._join_paragraphs(paragraphs)

        if "smh.com.au" in host:
            smh_body = self._smh_body_from_apollo(response)
            if smh_body:
                return smh_body

        if article and isinstance(article.get("articleBody"), str):
            text = article["articleBody"].strip()
            if text:
                return text

        paragraphs = response.css("article p::text").getall()
        if paragraphs:
            return self._join_paragraphs(paragraphs)
        return ""

    def _smh_body_from_apollo(self, response):
        """SMH renders body client-side; copy lives in window.APOLLO_STATE."""
        for raw in response.css("script::text").getall():
            text = raw.strip()
            if not text.startswith("window.APOLLO_STATE"):
                continue
            blob = text.split("=", 1)[1].strip()
            if blob.endswith(";"):
                blob = blob[:-1]
            try:
                state = json.loads(blob)
            except ValueError:
                continue
            for node in state.values():
                if not isinstance(node, dict):
                    continue
                if node.get("__typename") != "ArticleAsset":
                    continue
                body = node.get("body") or {}
                blocks = body.get("blocks") if isinstance(body, dict) else None
                if not blocks:
                    continue
                chunks = []
                for block in blocks:
                    if not isinstance(block, dict):
                        continue
                    if block.get("type") != "MARKUP":
                        continue
                    markup = block.get("markup") or ""
                    # Replace link placeholders with their visible text when present.
                    for placeholder in block.get("placeholders") or []:
                        if not isinstance(placeholder, dict):
                            continue
                        key = placeholder.get("key")
                        label = placeholder.get("text") or ""
                        if key and label:
                            markup = markup.replace(
                                f'<x-placeholder id="{key}"></x-placeholder>',
                                label,
                            )
                    plain = re.sub(r"<[^>]+>", " ", markup)
                    plain = html_lib.unescape(plain)
                    plain = re.sub(r"\s+", " ", plain).strip()
                    if plain:
                        chunks.append(plain)
                if chunks:
                    return " ".join(chunks)
        return ""

    def _join_paragraphs(self, paragraphs):
        return " ".join(p.strip() for p in paragraphs if p and p.strip())

    def _location_haystack(
        self, response, article, title, description, category, body
    ):
        parts = [response.url, title, description, category, body]
        if article:
            for key in ("contentLocation", "spatialCoverage", "about", "keywords"):
                parts.append(self._jsonld_text(article.get(key)))
        return " ".join(part for part in parts if part)

    def _detect_location(self, haystack, title="", url=""):
        """Return state/territory, national 'Australia', or 'Global' for overseas focus.

        Incidental city mentions (e.g. one Sydney protest in an Iran influence story)
        must not force a state label when the piece is clearly international.
        """
        strong = [
            name
            for name, pattern in self.STATE_NAME_PATTERNS
            if pattern.search(haystack)
        ]
        strong.extend(
            name
            for name, pattern in self.STATE_ABBREV_PATTERNS
            if pattern.search(haystack)
        )
        if strong:
            return ", ".join(dict.fromkeys(strong))

        focus = f"{url} {title}"
        cities_in_focus = [
            name
            for name, pattern in self.CITY_STATE_PATTERNS
            if pattern.search(focus)
        ]
        if cities_in_focus:
            return ", ".join(dict.fromkeys(cities_in_focus))

        city_hits = []
        for name, pattern in self.CITY_STATE_PATTERNS:
            city_hits.extend(pattern.findall(haystack))
        city_states = [
            name
            for name, pattern in self.CITY_STATE_PATTERNS
            if pattern.search(haystack)
        ]
        global_hit = bool(self.GLOBAL_RE.search(haystack))

        # One-off city drop-ins in a global/international story → Global.
        if global_hit and len(city_hits) <= 2:
            return "Global"
        if city_states:
            return ", ".join(dict.fromkeys(city_states))
        if global_hit:
            return "Global"
        return "Australia"

    def _jsonld_text(self, value):
        if value is None:
            return ""
        if isinstance(value, str):
            return value
        if isinstance(value, list):
            return " ".join(
                text for item in value for text in [self._jsonld_text(item)] if text
            )
        if isinstance(value, dict):
            chunks = []
            for key in ("name", "alternateName", "description", "@id"):
                if value.get(key):
                    chunks.append(self._jsonld_text(value.get(key)))
            if not chunks:
                chunks.extend(self._jsonld_text(v) for v in value.values())
            return " ".join(chunk for chunk in chunks if chunk)
        return str(value)

    def _news_article_from_jsonld(self, response):
        for raw in response.css('script[type="application/ld+json"]::text').getall():
            try:
                data = json.loads(raw)
            except ValueError:
                continue
            for node in self._iter_jsonld_nodes(data):
                node_type = node.get("@type")
                types = node_type if isinstance(node_type, list) else [node_type]
                if "NewsArticle" in types or "Article" in types:
                    return node
        return None

    def _iter_jsonld_nodes(self, data):
        if isinstance(data, list):
            for entry in data:
                for node in self._iter_jsonld_nodes(entry):
                    yield node
            return
        if not isinstance(data, dict):
            return
        if "@graph" in data:
            for node in self._iter_jsonld_nodes(data["@graph"]):
                yield node
            return
        yield data

    def _parse_datetime(self, value):
        if not value:
            return None
        text = value.strip().replace("Z", "+00:00")
        parsed = None
        try:
            parsed = datetime.fromisoformat(text)
        except ValueError:
            match = re.search(r"/(\d{4})/([a-z]{3})/(\d{2})/", value)
            if match:
                try:
                    parsed = datetime.strptime(
                        "-".join(match.groups()), "%Y-%b-%d"
                    )
                except ValueError:
                    parsed = None
            if parsed is None:
                match = re.search(r"/news/(\d{4}-\d{2}-\d{2})/", value)
                if not match:
                    match = re.search(r"/(\d{4}-\d{2}-\d{2})-", value)
                if match:
                    parsed = datetime.strptime(match.group(1), "%Y-%m-%d")
        if parsed is None:
            return None
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed
