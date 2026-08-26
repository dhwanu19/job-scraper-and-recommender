"""
This script loads job listings from a local JSON file, filters out invalid entries,
generates sentence embeddings for each job description using SentenceTransformer,
and upserts the resulting vectors along with their payloads into a Qdrant
vector database collection.

Environment Variables:
    QDRANT_API   API key for authenticating with the Qdrant cluster
"""

import json
import os
import uuid

from dotenv import load_dotenv
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, PointStruct, VectorParams
from sentence_transformers import SentenceTransformer

# Load environment variables from .env file
load_dotenv()

# Initialize Qdrant client for vector storage
client = QdrantClient(
    url="https://YOUR_QDRANT_HOST.aws.cloud.qdrant.io:6333",
    api_key=os.getenv("QDRANT_API"),
)

# Path to the JSON file containing raw job listings
project_dir = os.path.dirname(os.path.abspath(__file__))
path = os.path.join(project_dir, "job_listings.json")
with open(path, "r", encoding="utf-8") as f:
    job_data = json.load(f)

# Valid categories for filtering job data
valid_seniorities = ["graduate", "junior", "mid-level", "senior"]
valid_locations = [
    "sydney",
    "melbourne",
    "brisbane",
    "perth",
    "adelaide",
    "canberra",
    "hobart",
    "darwin",
]


def is_valid(job):
    """
    Check if a job listing contains required fields and valid values for seniority and location.

    Args:
        job (dict): A dictionary representing a single job listing. Expected keys include:
            - job_id (str)
            - role_name (str)
            - company_name (str)
            - url (str)
            - seniority (str)
            - search_location (str)

    Returns:
        bool: True if the job has all required non-empty fields and its 'seniority' and
              'search_location' values are within the allowed lists. False otherwise.
    """
    required_fields = ["job_id", "role_name", "company_name", "url"]
    if not all(job.get(field) for field in required_fields):
        return False
    if job.get("seniority", "").lower() not in valid_seniorities:
        return False
    if job.get("search_location", "").lower() not in valid_locations:
        return False
    return True


filtered_jobs = []
for job in job_data:
    if is_valid(job):
        job["seniority"] = job["seniority"].lower()
        job["search_location"] = job["search_location"].lower()
        filtered_jobs.append(job)

model = SentenceTransformer("all-MiniLM-L6-v2")
job_summary = [job["other_information"] for job in filtered_jobs]
embeddings = model.encode(job_summary, show_progress_bar=True)

client.recreate_collection(
    collection_name="jobs",
    vectors_config=VectorParams(size=384, distance=Distance.COSINE),
)

points = [
    PointStruct(id=str(uuid.uuid4()), vector=embeddings[i], payload=filtered_jobs[i])
    for i in range(len(filtered_jobs))
]

client.upsert(collection_name="jobs", points=points)
