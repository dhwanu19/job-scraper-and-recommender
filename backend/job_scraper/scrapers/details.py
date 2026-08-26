"""
Defines JobDetailsScraper, which extends BaseScraper to extract detailed information
from each job posting URL using Crawl4AI's AsyncWebCrawler and an LLM extraction strategy.

This module:
  - Loads job link data from a JSON file.
  - Configures and runs a headless browser-based crawler asynchronously.
  - Parses and validates extraction results against a Pydantic schema.
  - Saves consolidated job details to a JSON output file.

Environment Variables:
  OPENAI_API   API token for OpenAI LLM access
"""

import json
import os
from json import JSONDecodeError

from crawl4ai import AsyncWebCrawler
from dotenv import load_dotenv
from models.pydantic_schemas import JobListing
from scrapers.base import BaseScraper

load_dotenv()


class JobDetailsScraper(BaseScraper):
    """
    Scraper for fetching and processing detailed job data from individual job pages.

    Inherits from BaseScraper to utilize common LLM extraction and crawler configurations.

    Methods:
        scrape(instruction, output_file):
            Asynchronously crawl job URLs, extract content, and save to file.
    """

    def load_job_links_file(self):
        """
        Load the list of job link entries from the deterministic JSON file.

        Reads `<project_root>/data/job_links.json`, parses it,
        filters out any entries where `"error": True`, and returns a list of
        dictionaries with exactly:

        - "url": the Seek job URL (str)
        - "city": the city used in the original search (str or None)

        Returns:
            List[Dict[str, str]]: Cleaned job link records ready for detail scraping.
        """
        path = os.path.abspath(
            os.path.join(os.path.dirname(__file__), os.pardir, "data", "job_links.json")
        )
        with open(path, "r", encoding="utf-8") as f:
            job_links_data = json.load(f)

        job_urls = [
            {"url": entry["url"], "search_location": entry.get("city")}
            for entry in job_links_data
            if not entry.get("error", False)
        ]
        return job_urls

    async def scrape(self, instruction, output_file="job_listings.json"):
        """
        Crawl each job URL, apply LLM-based extraction, and persist results.

        Args:
            instruction (str): The prompt instructions guiding the LLM extraction strategy.
            output_file (str): Filename under <project_root>/data/ to save results.

        Side Effects:
            - Reads job links from data/job_links.json.
            - Prints progress and error messages to stdout.
            - Writes a JSON array of job detail dictionaries to the specified output file.
        """
        all_jobs = []
        llm_strategy = self.create_llm_strategy(
            instruction, 16384, JobListing.model_json_schema()
        )
        job_urls = self.load_job_links_file()
        print(f"Loaded {len(job_urls)} job URLs from job_links.json")

        crawl_config = self.get_crawler_config(llm_strategy)

        # We open one headless browser session here so that
        # all subsequent page loads reuse the same context.
        # This is more efficient than launching a new browser per URL.
        async with AsyncWebCrawler(config=self.get_browser_config()) as crawler:
            # Scrape each job link
            for idx, job_entry in enumerate(job_urls, 1):
                job_url = job_entry["url"]
                print(f"[{idx}/{len(job_urls)}] Scraping job details: {job_url}")

                try:
                    result = await crawler.arun(url=job_url, config=crawl_config)
                except TimeoutError as e:
                    print(f"[TIMEOUT] {job_url} took too long: {e}")
                    return None

                if result.success:
                    # Parse the JSON the LLM returned and attach the raw markdown
                    try:
                        extracted = json.loads(result.extracted_content)
                        job = (
                            extracted[0]
                            if isinstance(extracted, list)
                            else [extracted][0]
                        )
                        job["markdown_content"] = result.markdown
                    except JSONDecodeError as e:
                        print(f"[JSON ERROR] could not parse JSON for {job_url}: {e}")
                        return None
                    except IndexError as e:
                        print(
                            f"[PARSE ERROR] no items in extraction for {job_url}: {e}"
                        )
                        return None
                    except (TypeError, ValueError) as e:
                        print(f"[FORMAT ERROR] unexpected structure for {job_url}: {e}")
                        return None
                else:
                    print(f"Extraction failed for {job_url}: {result.error_message}")
                    return None

                # If everything succeeded, add the city tag and store
                if job:
                    job["search_location"] = job_entry["search_location"]
                    all_jobs.append(job)

            self.save_to_file(all_jobs, output_file)
            print(f"{len(all_jobs)} jobs saved to file.")
