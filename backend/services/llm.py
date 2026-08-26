"""LLM file that serves to communicate between our vector db and LLM's"""

import json
import os
from typing import Any, AsyncGenerator, Dict, List, Optional, Union

from openai import OpenAI, OpenAIError
from qdrant_client import QdrantClient
from qdrant_client.models import FieldCondition, Filter, MatchValue
from sentence_transformers import SentenceTransformer
from services.system_prompt import create_system_prompt

QDRANT_API_KEY = os.environ.get("QDRANT_API_KEY")

class LLMService:
    """Service to interact with LLMs and retrieve vector-based job recommendations."""

    def __init__(
        self,
        system_prompt: str = create_system_prompt(),
        model: str = "openai/gpt-4.1",
    ):
        self.api_key = os.environ.get("OPENROUTER_API_KEY")
        self.model = model
        self.system_prompt = system_prompt
        self.client = OpenAI(
            base_url="https://openrouter.ai/api/v1", api_key=self.api_key
        )
        self.qd_client = QdrantClient(
            url=os.environ.get("QDRANT_URL"),
            api_key=os.environ.get("QDRANT_API_KEY"),
        )

    async def generate_title(self, messages: List[Dict[str, str]]) -> str:
        """Generate a short title for a conversation."""
        system_message = {
            "role": "system",
            "content": "You are to generate a title for the conversation. Max 5 words.",
        }
        full_messages = [system_message] + messages
        try:
            completion = self.client.chat.completions.create(
                model="openai/gpt-4.1", messages=full_messages, temperature=0.7
            )
            # if > 10 words, truncate
            title = completion.choices[0].message.content.strip()
            if len(title.split()) > 10:
                title = " ".join(title.split()[:10]) + "..."

            return title

        except (OpenAIError, AttributeError, TypeError) as e:
            return f"\nError during response generation: {str(e)}"
        except Exception as e:
            return f"Error generating response: {str(e)}"

    async def generate(
        self, messages: List[Dict[str, str]], stream: bool = False, system_prompt=None
    ) -> Union[str, AsyncGenerator[str, None]]:
        """Generate a response using the language model."""
        try:
            _sys_prompt = self.system_prompt if system_prompt is None else system_prompt
            system_content = (
                _sys_prompt
                + """
            When appropriate, end your response with one of these (never both).
            You should not be providing any additional information or text after these JSON objects.
            But you MUST provide 1 - 2 short sentence before them.

            When you are recommending jobs (provide 2 OR 3 options) provide it in the following format ONLY:
            {
                "job_recommendations": [
                    {
                        "id": 1,
                        "title": "Job Title",
                        "company": "Company Name",
                        "location": "Location",
                        "match": "Match Tier", (Low, Medium, High)
                        "field": "Field",
                        "salary": "Salary Range",
                        "experience": "Experience", (internship, entry level, mid level, senior)
                        "skills": ["Skill1", "Skill2"],
                        "postedDate": "Posted Date",
                        "summary": "Job Summary",
                        "url": "Job Link URL"
                    }
                ]
            }

            For follow-up suggestions (2-3 concise <= 5 word options):
            {
                "follow_ups": [
                    "I am interested in {Area of Interest]",
                    "I want to know about {Skills, Career, etc.}"
                ]
            }
            OR
            {
                "follow_ups": [
                    "I am studying {Area of Study}",
                    "I have experiences in {skills}"
                ]
            }
            YOUR FOLLOW-UPS MUST BE A EXPLICIT QUESTION OR STATEMENT THAT THE USER CAN ASK YOU!
            DO NOT INCLUDE THE {VARIABLES} IN THE FINAL OUTPUT.
            JUST PICK ONE VALUE AND FILL IT IN.

            Provide raw JSON only. No Markdown or code block formatting.
            """
            )
            full_messages = [{"role": "system", "content": system_content}] + messages
            completion = self.client.chat.completions.create(
                model=self.model, messages=full_messages, temperature=0.7, stream=stream
            )
            if stream:
                return self._process_stream(completion)
            return completion.choices[0].message.content
        except (OpenAIError, AttributeError, TypeError) as e:
            return f"\nError during generation: {str(e)}"
        except Exception as e:
            return f"Error generating response: {str(e)}"

    async def _process_stream(self, completion) -> AsyncGenerator[str, None]:
        """Helper to stream response content from the LLM."""
        collected_content = ""
        try:
            for chunk in completion:
                c_choice = chunk.choices[0]
                if hasattr(c_choice, "delta") and hasattr(c_choice.delta, "content"):
                    content = c_choice.delta.content
                    if content:
                        collected_content += content
                        yield content
        except (OpenAIError, AttributeError, TypeError) as e:
            yield f"\nError during streaming: {str(e)}"
        except Exception as e:  # pylint: disable=broad-exception-caught
            yield f"\nGeneral exception during streaming: {str(e)}"

    def recommend_jobs(
        self,
        k: int,
        query: str,
        location: Optional[str] = None,
        seniority: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Return top-k job recommendations from Qdrant."""
        model = SentenceTransformer("all-MiniLM-L6-v2")
        query_vector = model.encode([query])[0].tolist()

        conditions = []
        if location:
            conditions.append(
                FieldCondition(key="search_location", match=MatchValue(value=location))
            )
        if seniority:
            conditions.append(
                FieldCondition(
                    key="seniority", match=MatchValue(value=seniority.lower())
                )
            )  # double check the case if making changes to db...

        qdrant_filter = Filter(must=conditions) if conditions else None

        hits = self.qd_client.search(
            collection_name="jobs",
            query_vector=query_vector,
            limit=k,
            query_filter=qdrant_filter,
        )

        results = [
            {
                "id": hit.id,
                "score": hit.score,
                "job": {
                    k: v for k, v in hit.payload.items() if k != "markdown_content"
                },
            }
            for hit in hits
        ]

        return {"results": results}

    def recommend_courses(
        self,
        k: int,
        course_area_and_study_level: str,
    ) -> Dict[str, Any]:
        """Return top-k course recommendations from Qdrant based on semantic similarity."""
        try:
            model = SentenceTransformer("all-MiniLM-L6-v2")
            query_vector = model.encode([course_area_and_study_level])[0].tolist()

            hits = self.qd_client.search(
                collection_name="unsw_courses", query_vector=query_vector, limit=k
            )

            results = [
                {
                    "id": hit.id,
                    "score": hit.score,
                    "course": {
                        "title": hit.payload.get("title"),
                        "description": hit.payload.get("description"),
                        "study_level": hit.payload.get("study_level"),
                    },
                }
                for hit in hits
            ]

            return {"success": True, "results": results}

        except Exception as e:
            print(f"Error during course recommendation: {e}")
            return {"success": False, "error": str(e), "results": []}

    def gen_query(
        self, messages: List[Dict[str, str]]
    ) -> Optional[Dict[str, Optional[str]]]:
        """Infer search intent (job or course) and return structured search query fields including KG metadata."""
        system_message = {
            "role": "system",
            "content": """You are an AI trained to analyze conversations for:
    - clean energy job searches
    - university course searches

    Respond ONLY with a JSON object (no markdown) with the following fields:

    Shared knowledge graph fields (include for both job and course search):
    - "skill": string or null
    - "job_title": string or null
    - "qualification": string or null
    - "area": string or null

    Main flags:
    - "is_job_search": boolean
    - "is_course_search": boolean
    - "query": string

    If job search:
    - "location": one of ['Sydney', 'Melbourne', 'Brisbane', 'Perth', 'Adelaide', 'Canberra', 'Hobart', 'Darwin']
    - "seniority": one of ['Graduate', 'Junior', 'Mid-Level', 'Senior']

    If course search:
    - "course_area_and_study_level": string or null (e.g. "Undergraduate program in Computer Science")

    If a value is unknown or not mentioned, infer its values based on the chat history, never have None. Only output raw JSON. No explanations, no markdown.""",
        }

        full_messages = [system_message] + messages

        try:
            completion = self.client.chat.completions.create(
                model="openai/gpt-4.1", messages=full_messages, temperature=0.7
            )

            response_text = completion.choices[0].message.content.strip()

            # Clean LLM formatting if wrapped in code
            if response_text.startswith("```json"):
                response_text = response_text.replace("```json", "", 1)
            if response_text.endswith("```"):
                response_text = response_text[:-3]
            response_text = response_text.strip()

            response = json.loads(response_text)

            # Expand short queries
            query = response.get("query")
            if query and len(query.split()) < 10:
                expansion_message = [
                    {
                        "role": "system",
                        "content": (
                            "You are part of a backend API that supports semantic search. "
                            "Take this short search query and expand it into ONE detailed natural language sentence. "
                            "Do NOT include any explanations, alternatives, or instructions. "
                            "Only output the rewritten query directly: " + query
                        ),
                    }
                ]

                expansion = self.client.chat.completions.create(
                    model="openai/gpt-4.1", messages=expansion_message, temperature=0.7
                )
                query = expansion.choices[0].message.content.strip()
                response["query"] = query

            return response

        except (json.JSONDecodeError, KeyError) as e:
            print(f"⚠️ JSON error: {e}")
            print("Raw output:", response_text)
            return {
                "query": " ".join(
                    msg["content"] for msg in messages if msg["role"] == "user"
                )
            }

        except Exception as e:
            print(f"Unhandled error generating query: {str(e)}")
            return {
                "query": " ".join(
                    msg["content"] for msg in messages if msg["role"] == "user"
                )
            }
