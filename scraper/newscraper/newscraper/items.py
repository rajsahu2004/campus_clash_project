# -*- coding: utf-8 -*-

import scrapy


class NewscraperItem(scrapy.Item):
    Title = scrapy.Field()
    Article = scrapy.Field()
    Timestamp = scrapy.Field()
    url = scrapy.Field()
    location = scrapy.Field()  # state/territory, "Australia", or "Global"
    Topic = scrapy.Field()  # null until AI populates it
