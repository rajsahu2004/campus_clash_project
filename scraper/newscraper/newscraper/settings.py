# -*- coding: utf-8 -*-

from pathlib import Path

BOT_NAME = 'newscraper'

SPIDER_MODULES = ['newscraper.spiders']
NEWSPIDER_MODULE = 'newscraper.spiders'

ROBOTSTXT_OBEY = True
HTTPCACHE_ENABLED = True
# Do not cache hard failures — a one-off 403 would otherwise stick forever.
HTTPCACHE_IGNORE_HTTP_CODES = [400, 401, 403, 404, 407, 408, 429, 500, 502, 503, 504]

# Be polite when crawling article pages.
DOWNLOAD_DELAY = 0.5
CONCURRENT_REQUESTS_PER_DOMAIN = 8

# The ABC news sitemap is larger than Scrapy's default active-response budget.
DOWNLOAD_MAXSIZE = 0
DOWNLOAD_WARNSIZE = 0
RESPONSE_MAX_ACTIVE_SIZE = 50_000_000

# Default input for topic discovery, relative to the repository root.
RAW_NEWS_CSV = Path(__file__).resolve().parents[3] / "data" / "raw" / "news.csv"
FEEDS = {
    RAW_NEWS_CSV.as_uri(): {
        "format": "csv",
        "overwrite": True,
        "encoding": "utf-8",
    },
}
