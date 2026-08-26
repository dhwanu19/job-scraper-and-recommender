# This scraper was created by modifying the code/ method provided in the following sources:
# https://www.youtube.com/watch?v=JWfNLF_g_V0&ab_channel=ColeMedin
# https://www.youtube.com/watch?v=KAvuVUh0XU8&ab_channel=MervinPraison
# https://www.youtube.com/watch?v=WkLdLJJzV1k

"""
Entry point for executing the SearchScraper.

This script:
  - Loads environment variables for API access.
  - Imports instruction prompt for extracting job URLs from search result pages.
  - Initializes and runs SearchScraper.

Usage:
    python run_search_scraper.py
"""

import asyncio

from dotenv import load_dotenv
from scrapers.search import SearchScraper
from services.instruction_prompts import search_instructions_prompt

SEARCH_INSTRUCTION = search_instructions_prompt()

load_dotenv()


async def main():
    """
    Instantiate SearchScraper and run the search scraping process.

    Creates a SearchScraper instance and invokes its `scrape` method
    with the provided instruction prompt to collect job URLs.
    """
    scraper = SearchScraper()
    await scraper.scrape(SEARCH_INSTRUCTION)


if __name__ == "__main__":
    asyncio.run(main())
