# -*- coding: utf-8 -*-

BOT_NAME = 'newscraper'

SPIDER_MODULES = ['newscraper.spiders']
NEWSPIDER_MODULE = 'newscraper.spiders'

ROBOTSTXT_OBEY = True
HTTPCACHE_ENABLED = True

# Be polite when crawling ABC article pages.
DOWNLOAD_DELAY = 0.5
CONCURRENT_REQUESTS_PER_DOMAIN = 8

# The ABC news sitemap is larger than Scrapy's default active-response budget.
DOWNLOAD_MAXSIZE = 0
DOWNLOAD_WARNSIZE = 0
RESPONSE_MAX_ACTIVE_SIZE = 50_000_000
