# -*- coding: utf-8 -*-

import scrapy


class NewscraperItem(scrapy.Item):
    Title = scrapy.Field()
    Article = scrapy.Field()
    Timestamp = scrapy.Field()
    url = scrapy.Field()
    location = scrapy.Field()  # Australian state/territory, or "Australia"
    Topic = scrapy.Field()  # null until AI populates it
