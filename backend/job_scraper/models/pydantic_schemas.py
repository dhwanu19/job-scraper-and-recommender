"""
Defines Pydantic schemas for the job scraping and ingestion pipeline.

Classes:
    JobLink: Minimal model representing a URL for a job posting.
    JobListing: Comprehensive model capturing all relevant fields extracted from a job page.
"""

from pydantic import BaseModel


class JobLink(BaseModel):
    """
    Schema for a job listing URL.

    Attributes:
        url (str): The full URL pointing to a job posting page.
    """

    url: str


class JobListing(BaseModel):
    """
    Schema for detailed job listing data after extraction.

    Attributes:
        job_id (str): Unique identifier for the job posting.
        role_name (str): Title or name of the role.
        company_name (str): Name of the hiring company.
        url (str): URL of the job posting.
        field (str): Industry or functional field of the position (e.g., IT, Finance).
        locations (str): Location(s) where the job is based, comma-separated if multiple.
        salary (str): Salary range or compensation details as scraped.
        skills (str): Required skills or competencies for the role.
        seniority (str): Seniority level (e.g., graduate, junior, mid-level, senior).
        other_information (str): Any additional information or notes about the role.
        summary (str): Brief summary or description of the job.
        search_location (str): The original location parameter used when searching for this job.
        markdown_content (str): Raw markdown content extracted from the job page.
        Defaults to empty string.
    """

    job_id: str
    role_name: str
    company_name: str
    url: str
    field: str
    locations: str
    salary: str
    skills: str
    seniority: str
    other_information: str
    summary: str
    search_location: str
    markdown_content: str = ""
