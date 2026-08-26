"""
Defines SearchScraper, which extends BaseScraper to perform search-based web scraping
from job listing search pages (e.g., Seek) using Crawl4AI's AsyncWebCrawler and an LLM
extraction strategy.

This module:
  - Loads environment variables for authentication.
  - Constructs search URLs across specified cities and pages.
  - Extracts job links via LLM-guided scraping.
  - Filters and persists valid job URLs to a JSON file.

Environment Variables:
  OPENAI_API   API token for OpenAI LLM access
"""

import json

from crawl4ai import AsyncWebCrawler
from dotenv import load_dotenv
from models.pydantic_schemas import JobLink
from scrapers.base import BaseScraper

load_dotenv()


class SearchScraper(BaseScraper):
    """
    Scraper for gathering job posting URLs from search result pages.

    Inherits common LLM and crawler configuration from BaseScraper.

    Attributes:
        SEARCHES (list[str]): Base search URLs for different job categories.
        CITIES (list[str]): Cities to iterate through in constructing search URLs.
        NUM_PAGES (int): Number of pages to scrape per city.
    """

    SEARCHES = ["https://www.seek.com.au/Clean-Energy-jobs"]
    CITIES = [
        "Sydney",
        "Melbourne",
        "Brisbane",
        "Perth",
        "Adelaide",
        "Canberra",
        "Hobart",
    ]
    NUM_PAGES = 3

    def filter_jobs(self, jobs):
        """
        Filter a list of job link dictionaries, keeping only valid job URLs.

        Args:
            jobs (list[dict]): Raw job link records each containing a "url" key.

        Returns:
            list[dict]: Filtered list where each dict's "url" starts with the expected prefix.
        """
        return [
            job
            for job in jobs
            if job["url"] is not None
            and job["url"].startswith("https://www.seek.com.au/job/")
        ]

    async def scrape(self, instruction, filename="job_links.json"):
        """
        Execute search-based scraping across configured searches, cities, and pages.

        Args:
            instruction (str): LLM prompt instructions guiding extraction of JobLink schemas.
            filename (str): Output JSON filename under <project_root>/data/ to save job URLs.

        Side Effects:
            - Iterates through SEARCHES, CITIES, and pages to build URLs.
            - Uses AsyncWebCrawler to fetch and extract link data via LLM.
            - Filters out invalid URLs and saves to file using BaseScraper.save_to_file.
            - Prints progress, warnings, and summary statistics to stdout.
        """
        job_links = []
        llm_strategy = self.create_llm_strategy(
            instruction, 8000, JobLink.model_json_schema()
        )
        browser_config = self.get_browser_config()
        crawl_config = self.get_crawler_config(llm_strategy)

        # Open a single browser session so we can page through
        # all search result pages without restarting the browser.
        async with AsyncWebCrawler(config=browser_config) as crawler:
            for search in self.SEARCHES:
                print(f"\nStarting scrape for search: {search}")
                for city in self.CITIES:
                    print(f"\nStarting scrape for city: {city}")
                    for page in range(1, self.NUM_PAGES + 1):
                        url = f"{search}/in-{city}?page={page}"
                        print(f"\nStarting scrape for page: {city}. Url is {url}")

                        result = await crawler.arun(url=url, config=crawl_config)

                        if result.success:
                            data = json.loads(result.extracted_content)
                            # Collect only valid job dicts with a proper "url"
                            for job in data:
                                if (
                                    isinstance(job, dict)
                                    and "url" in job
                                    and not job.get("error", True)
                                ):
                                    job_links.append({"url": job["url"], "city": city})
                                else:
                                    print(f"[WARN] Skipping invalid job object: {job}")
                        else:
                            print(
                                f"Error on page {page} of {search}: {result.error_message}"
                            )

        job_links = self.filter_jobs(job_links)
        self.save_to_file(job_links, filename)
        print(f"\nScraping complete. Total jobs collected: {len(job_links)}")
        print("All data saved to job_links.json")
