import os

from qdrant_client import QdrantClient
from qdrant_client.models import (FieldCondition, Filter, FilterSelector,
                                  MatchValue)

client = QdrantClient(
    url="https://YOUR_QDRANT_HOST.aws.cloud.qdrant.io:6333",
    api_key="YOUR_QDRANT_API_KEY",
)

delete_filter = Filter(
    must=[
        {
            "should": [
                FieldCondition(key="company_name", match=MatchValue(value="Unknown")),
                FieldCondition(key="company_name", match=MatchValue(value="SEEK")),
                FieldCondition(
                    key="company_name", match=MatchValue(value="Not specified")
                ),
            ]
        }
    ]
)

# Use FilterSelector to define which points to delete
client.delete(
    collection_name="jobs",  # Replace with your actual collection name
    points_selector=FilterSelector(filter=delete_filter),
)
