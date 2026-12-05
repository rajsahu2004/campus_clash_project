# -*- coding: utf-8 -*-
import json
import re
from datetime import datetime, timezone

import scrapy

from newscraper.items import NewscraperItem


class NewscraperSpider(scrapy.Spider):
    name = "newscraper"
    allowed_domains = ["abc.net.au", "www.abc.net.au"]
    start_urls = [
        "https://www.abc.net.au/sitemaps/sitemap-news-0.xml.gz",
    ]
    custom_settings = {
        "CLOSESPIDER_ITEMCOUNT": 10,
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
    # Detect a specific state/territory for the location field.
    STATE_PATTERNS = (
        (
            "New South Wales",
            re.compile(
                r"\b(?:new south wales|nsw|sydney|newcastle|wollongong)\b",
                re.IGNORECASE,
            ),
        ),
        (
            "Victoria",
            re.compile(
                r"\b(?:victoria|victorian|melbourne|geelong|ballarat)\b",
                re.IGNORECASE,
            ),
        ),
        (
            "Queensland",
            re.compile(
                r"\b(?:queensland|qld|brisbane|gold coast|cairns|townsville)\b",
                re.IGNORECASE,
            ),
        ),
        (
            "Western Australia",
            re.compile(
                r"\b(?:western australia|perth|pilbara|kimberley|fremantle)\b|\bWA\b",
            ),
        ),
        (
            "South Australia",
            re.compile(
                r"\b(?:south australia|adelaide)\b|\bSA\b",
            ),
        ),
        (
            "Tasmania",
            re.compile(
                r"\b(?:tasmania|tasmanian|hobart|launceston)\b|\bTAS\b",
            ),
        ),
        (
            "Northern Territory",
            re.compile(
                r"\b(?:northern territory|darwin|alice springs)\b|\bNT\b",
            ),
        ),
        (
            "Australian Capital Territory",
            re.compile(
                r"\b(?:australian capital territory|canberra)\b|\bACT\b",
            ),
        ),
    )

    def __init__(self, limit=10, *args, **kwargs):
        super(NewscraperSpider, self).__init__(*args, **kwargs)
        self.limit = int(limit)
        self.matched = 0

    def parse(self, response):
        # ABC serves this sitemap as XML even though the URL ends in .gz.
        # Entries are roughly newest-first.
        for loc in response.xpath("//*[local-name()='loc']/text()").getall():
            if self.matched >= self.limit:
                break
            if not self.URL_KEYWORDS.search(loc):
                continue
            yield scrapy.Request(loc, callback=self.parse_article)

    def parse_article(self, response):
        if self.matched >= self.limit:
            return

        # Skip non-article pages (live streams, maps, etc.) that appear in
        # the news sitemap but are not NewsArticle documents.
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

        body = self._article_body(response)
        haystack = self._location_haystack(
            response, article, title, description, category, body
        )
        # Australia-only: drop anything that does not clearly relate to Australia.
        if not haystack or not self.AUSTRALIA_RE.search(haystack):
            return

        location = self._detect_location(haystack)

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

    def _article_body(self, response):
        paragraphs = response.css(
            '[data-component="ArticleBody"] p::text'
        ).getall()
        if not paragraphs:
            paragraphs = response.css("article p::text").getall()
        if not paragraphs:
            return ""
        return " ".join(p.strip() for p in paragraphs if p and p.strip())

    def _location_haystack(
        self, response, article, title, description, category, body
    ):
        parts = [response.url, title, description, category, body]
        if article:
            for key in ("contentLocation", "spatialCoverage", "about", "keywords"):
                parts.append(self._jsonld_text(article.get(key)))
        return " ".join(part for part in parts if part)

    def _detect_location(self, haystack):
        """Return matched Australian state/territory name(s), or national 'Australia'."""
        matched = [
            name for name, pattern in self.STATE_PATTERNS if pattern.search(haystack)
        ]
        if not matched:
            return "Australia"
        return ", ".join(matched)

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
                if "NewsArticle" in types:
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
        try:
            parsed = datetime.fromisoformat(text)
        except ValueError:
            match = re.search(r"/news/(\d{4}-\d{2}-\d{2})/", value)
            if not match:
                return None
            parsed = datetime.strptime(match.group(1), "%Y-%m-%d")
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed
