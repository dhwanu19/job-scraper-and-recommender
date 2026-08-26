# This scraper was created by modifying the code/ method provided in the following sources:
# https://www.youtube.com/watch?v=JWfNLF_g_V0&ab_channel=ColeMedin
# https://www.youtube.com/watch?v=KAvuVUh0XU8&ab_channel=MervinPraison
# https://www.youtube.com/watch?v=WkLdLJJzV1k

"""
Entry point for executing the JobDetailsScraper.

This script:
  - Loads environment variables.
  - Imports instruction prompt template for detailed job extraction.
  - Initializes and runs JobDetailsScraper.

Usage:
    python3 run_job_details_scraper.py
"""

import asyncio

from dotenv import load_dotenv
from scrapers.details import JobDetailsScraper
from services.instruction_prompts import job_details_instructions_prompt

JOB_DETAILS_INSTRUCTIONS = job_details_instructions_prompt()

load_dotenv()


async def main():
    """
    Instantiate JobDetailsScraper and run the scraping process.

    This function creates a JobDetailsScraper instance and invokes its
    `scrape` method with the provided instruction prompt.
    """
    scraper = JobDetailsScraper()
    await scraper.scrape(JOB_DETAILS_INSTRUCTIONS)


if __name__ == "__main__":
    asyncio.run(main())
