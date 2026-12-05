# -*- coding: utf-8 -*-
import json
import re
from datetime import datetime, timezone

import scrapy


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
    # Keep Australia-based stories and global policy pieces that involve Australia.
    AUSTRALIA_RE = re.compile(
        r"(?:"
        r"\b(?:australia|australian|australians)\b|"
        r"\bcommonwealth of australia\b|"
        r"\bau\b|"
        r"\b(?:new south wales|nsw)\b|"
        r"\b(?:victoria|victorian)\b|"
        r"\b(?:queensland|qld)\b|"
        r"\b(?:western australia|wa)\b|"
        r"\b(?:south australia|sa)\b|"
        r"\b(?:tasmania|tasmanian|tas)\b|"
        r"\b(?:northern territory|nt)\b|"
        r"\b(?:australian capital territory|act)\b|"
        r"\b(?:canberra|sydney|melbourne|brisbane|perth|adelaide|hobart|darwin)\b|"
        r"\b(?:pilbara|kimberley)\b|"
        r"\bfederal government\b|"
        r"\balbanese\b|"
        r"\bparliament house\b"
        r")",
        re.IGNORECASE,
    )
    # Policy areas for dashboard filtering (matched against title + description + body).
    POLICY_CATEGORIES = {
        "healthcare": re.compile(
            r"\b(health(?:care)?|hospital|medicare|patient|medical|doctor|nurse|pharma(?:ceutical)?s?)\b",
            re.IGNORECASE,
        ),
        "jobs": re.compile(
            r"\b(jobs?|employment|workforce|unemployment|wages?|labou?r|workers?)\b",
            re.IGNORECASE,
        ),
        "housing": re.compile(
            r"\b(housing|rents?|mortgages?|landlords?|homebuyers?|property market)\b",
            re.IGNORECASE,
        ),
        "education": re.compile(
            r"\b(schools?|universit(?:y|ies)|students?|teachers?|curriculum|classrooms?)\b",
            re.IGNORECASE,
        ),
        "privacy": re.compile(
            r"\b(privacy|surveillance|personal data|facial recognition|tracking)\b",
            re.IGNORECASE,
        ),
        "climate": re.compile(
            r"\b(climate|emissions?|renewables?|net[- ]?zero|environment(?:al)?|carbon)\b",
            re.IGNORECASE,
        ),
        "finance": re.compile(
            r"\b(finance|banks?|economy|inflation|markets?|investments?|gdp)\b",
            re.IGNORECASE,
        ),
        "defence": re.compile(
            r"\b(defen[cs]e|military|national security|cyber[- ]?attacks?|warfare)\b",
            re.IGNORECASE,
        ),
    }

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
        author = None
        category = None
        if article:
            title = article.get("headline")
            description = article.get("description")
            author = self._authors(article.get("author"))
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
        if not self._is_australia_relevant(
            response, article, title, description, category, body
        ):
            return

        haystack = " ".join(part for part in (title, description, body) if part)
        categories = self._policy_categories(haystack)

        self.matched += 1
        yield {
            "url": response.url,
            "published": published.isoformat(),
            "title": title,
            "description": description,
            "author": author,
            "category": category,
            "categories": categories,
        }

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

    def _is_australia_relevant(
        self, response, article, title, description, category, body
    ):
        parts = [response.url, title, description, category, body]
        if article:
            for key in ("contentLocation", "spatialCoverage", "about", "keywords"):
                parts.append(self._jsonld_text(article.get(key)))
        haystack = " ".join(part for part in parts if part)
        return bool(haystack and self.AUSTRALIA_RE.search(haystack))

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

    def _policy_categories(self, text):
        if not text:
            return []
        return [
            label
            for label, pattern in self.POLICY_CATEGORIES.items()
            if pattern.search(text)
        ]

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

    def _authors(self, author):
        if not author:
            return None
        if isinstance(author, dict):
            author = [author]
        if isinstance(author, list):
            names = [
                person.get("name")
                for person in author
                if isinstance(person, dict) and person.get("name")
            ]
            return ", ".join(names) if names else None
        if isinstance(author, str):
            return author
        return None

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
