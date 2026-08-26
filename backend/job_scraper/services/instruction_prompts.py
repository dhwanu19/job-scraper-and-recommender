"""
Defines instruction prompts for guiding the LLM-based scraping and extraction strategies.

Functions:
    job_details_instructions_prompt():
        Returns a detailed instruction string for extracting all relevant fields from an individual
        job post.
    search_instructions_prompt():
        Returns a concise instruction string for extracting job URLs from a search results page.
"""


def job_details_instructions_prompt():
    """
    Return the detailed extraction prompt for a single job page as JSON.

    The returned JSON must include keys: job_id, role_name, company_name, url, field,
    locations, salary, skills, seniority, other_information, and summary.
    """
    return (
        "Your role is to be identify all details on this markdown of an individual job post page. "
        "You will return this information as JSON with the following keys: "
        "job_id: str, role_name: str, company_name: str, url: str, field: str, locations: str,"
        "salary: str, skills: str, seniority: str, other_information: str, summary: str. "
        "First, you must extract the job_id: str, role_name: str, company_name: str,"
        "locations: str, url: str. "
        "These fields cannot be null. You must search extensively to identify"
        "these with high precision."
        "Next, you must extract the 'field' of the job. For example, the job field can be"
        "Engineering, Law, IT, etc ."
        "This must be inferred from the context. The job field must be less than 3 words. "
        "Make sure that you are focussing on the field of the job and not the company."
        "Never return null for field. "
        "Then, extract the 'skills' associated with the job. If the required skills"
        "are not directly specified, "
        "you must infer them from the job post; otherwise, return null. "
        "Then, extract the 'salary' information associated with the role. "
        "A numerical salary range is preferred. If this is not provided, then search"
        "for any description of salary information. "
        "If no salary information is provided at all, then return null. "
        "Then, infer the 'seniority' of the role. This must be either 'graduate',"
        "'junior', 'mid-level' or 'senior'. "
        "Do not return null for 'seniority'. Also do not return any values that are not"
        "either 'graduate', 'junior', 'mid-level' or 'senior'."
        "Then extract all additional information and include it under the key 'other_information'."
        "The other_information key should be detailed and descriptive, with at least 300 words."
        "It must include rich, well-structured insights about the following: "
        "1. What the company is looking for in a candidate. For example, this could be under"
        "something like an 'about you' section."
        "2. The skills and work experience requirements and expectations for the role."
        "For example, this could be under an 'about you', 'requirements' or 'skills' section. "
        "3. Any information about the candidate's interests. "
        "4. Information about the company and their culture. "
        "Then, pass through the whole job page again, summarise it and store it under"
        "the key 'summary'. Aim for 150 words. "
        "Finally, return this information as JSON with keys: "
        "job_id: str, role_name: str, company_name: str, url: str, field: str,"
        "locations: str, salary: str, skills: str, seniority: str,"
        "other_information: str, summary: str. "
    )


def search_instructions_prompt():
    """
    Return the extraction prompt for search result pages.

    Instructs the LLM to output a list of job URLs under the 'url' key, or null if none.
    """
    return (
        "Extract all job listing links from this Seek search results page. "
        "Return a JSON list of absolute job listing URLs (strings) with the key 'url'"
        "If there are no matching searches, then return None."
    )
