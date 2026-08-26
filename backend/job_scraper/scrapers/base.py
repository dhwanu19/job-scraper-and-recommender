"""
Provides the BaseScraper class for orchestrating web extraction tasks using Crawl4AI
and OpenAI's LLMs.

This module:
  - Loads environment variables for authentication.
  - Configures LLM extraction strategies.
  - Sets up headless browser and crawler configurations.
  - Saves extracted data to the project data directory.

Environment Variables:
  OPENAI_API   API token for OpenAI LLM access
"""

import json
import os

from crawl4ai import BrowserConfig, CacheMode, CrawlerRunConfig, LLMConfig
from crawl4ai.extraction_strategy import LLMExtractionStrategy
from dotenv import load_dotenv

load_dotenv()


class BaseScraper:
    """
    Base class for web scrapers leveraging Crawl4AI and OpenAI LLM strategies.

    Attributes:
        llm_model (str): Identifier for the LLM provider (e.g., "openai/gpt-4o").
        token (str): API token for the LLM provider loaded from the OPENAI_API environment variable.
    """

    def __init__(self, llm_model="openai/gpt-4o", token=os.getenv("OPENAI_API")):
        """
        Initialize the BaseScraper.

        Args:
            llm_model (str): LLM provider name or model identifier. Defaults to "openai/gpt-4o".
            token (str): API token for authenticating with the LLM provider.
                         If None, must be set via environment variable OPENAI_API.
        """
        self.llm_model = llm_model
        self.token = token

    def create_llm_strategy(self, instructions: str, max_tokens: int, schema):
        """
        Build an LLMExtractionStrategy for structured data extraction.

        Args:
            instructions (str): Prompt instructions guiding the extraction.
            max_tokens (int): Maximum tokens allowed in the LLM response.
            schema: Pydantic schema defining the expected output structure.

        Returns:
            LLMExtractionStrategy: Configured strategy for schema-based extraction.
        """
        llm_strategy = LLMExtractionStrategy(
            llm_config=LLMConfig(provider=self.llm_model, api_token=self.token),
            schema=schema,
            extraction_type="schema",
            instruction=instructions,
            chunk_token_threshold=1000,
            overlap_rate=0.0,
            apply_chunking=True,
            input_format="markdown",
            extra_args={"temperature": 0.1, "max_tokens": max_tokens},
            verbose=True,
        )

        return llm_strategy

    def get_browser_config(self):
        """
        Provide default browser settings for headless crawling.

        Returns:
            BrowserConfig: Configuration with headless mode enabled and minimal logging.
        """
        return BrowserConfig(headless=True, verbose=False)

    def get_crawler_config(self, llm_strategy):
        """
        Generate a crawler run configuration combining LLM strategy and crawl preferences.

        Args:
            llm_strategy (LLMExtractionStrategy): Strategy object for content extraction.

        Returns:
            CrawlerRunConfig: Configuration for controlling cache, iframe processing, and overlays.
        """
        return CrawlerRunConfig(
            extraction_strategy=llm_strategy,
            cache_mode=CacheMode.BYPASS,
            process_iframes=False,
            remove_overlay_elements=False,
            exclude_external_links=True,
        )

    def save_to_file(self, data, filename):
        """
        Persist data as a JSON file under the project's data directory.

        Args:
            data: JSON-serializable object to be written.
            filename (str): Filename (e.g., "jobs.json") to create in <project_root>/data/.

        Side Effects:
            - Creates the data directory if it does not exist.
            - Writes the JSON file with UTF-8 encoding and indentation.
        """
        project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
        data_dir = os.path.join(project_root, "data")
        os.makedirs(data_dir, exist_ok=True)

        path = os.path.join(data_dir, filename)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
