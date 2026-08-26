"""
Test suite for the LLMService class that handles LLM interactions and vector retrieval.
"""

import asyncio
import json
from unittest.mock import ANY, AsyncMock, MagicMock, call, patch

import numpy as np
import pytest
from openai import OpenAIError
from qdrant_client.models import ScoredPoint
from services.llm import QDRANT_API_KEY, LLMService

MOCK_MESSAGES = [
    {"role": "user", "content": "Tell me about clean energy jobs in Sydney"}
]

MOCK_JOB_RESULTS = {
    "results": [
        {
            "id": "job-123",
            "score": 0.95,
            "job": {
                "title": "Solar Panel Installer",
                "company": "Green Energy Co",
                "location": "Sydney",
                "seniority": "junior",
                "skills": ["Solar Installation", "Electrical Work"],
                "summary": "Install solar panels on residential buildings",
            },
        }
    ]
}

MOCK_COURSE_RESULTS = {
    "success": True,
    "results": [
        {
            "id": "course-456",
            "score": 0.88,
            "course": {
                "title": "Renewable Energy Engineering",
                "description": "Study sustainable energy systems",
                "study_level": "Undergraduate",
            },
        }
    ],
}


@pytest.fixture
def mock_openai_client():
    """Create a mock OpenAI client fixture."""
    with patch("services.llm.OpenAI") as mock_client:
        mock_instance = MagicMock()
        mock_client.return_value = mock_instance
        yield mock_instance


@pytest.fixture
def mock_qdrant_client():
    """Create a mock Qdrant client fixture."""
    with patch("services.llm.QdrantClient") as mock_client:
        mock_instance = MagicMock()
        mock_client.return_value = mock_instance
        yield mock_instance


@pytest.fixture
def mock_sentence_transformer():
    """Create a mock SentenceTransformer fixture."""
    with patch("services.llm.SentenceTransformer") as mock_transformer:
        mock_model = MagicMock()
        # Return a numpy array instead of a list to match real behavior
        mock_model.encode.return_value = np.array([[0.1, 0.2, 0.3]])
        mock_transformer.return_value = mock_model
        yield mock_transformer


@pytest.fixture
def llm_service(mock_openai_client, mock_qdrant_client):
    """Create an LLMService instance with mocked dependencies."""
    with patch("services.llm.create_system_prompt", return_value="Test system prompt"):
        service = LLMService(
            system_prompt="Test system prompt",
            model="test-model",
        )
        return service


def create_mock_completion(content="Test response"):
    """Helper to create a mock completion response."""
    mock_choice = MagicMock()
    mock_choice.message.content = content

    mock_completion = MagicMock()
    mock_completion.choices = [mock_choice]

    return mock_completion


def create_mock_stream_chunks(content_parts):
    """Helper to create mock streaming chunks."""
    chunks = []
    for part in content_parts:
        mock_delta = MagicMock()
        mock_delta.content = part

        mock_choice = MagicMock()
        mock_choice.delta = mock_delta

        mock_chunk = MagicMock()
        mock_chunk.choices = [mock_choice]
        chunks.append(mock_chunk)

    return chunks


# Create mocked ScoredPoint with the version field
def create_mock_scored_point(id_val, score_val, payload_val):
    """Helper to create a mock ScoredPoint that matches Qdrant's structure."""
    mock_point = MagicMock(spec=ScoredPoint)
    mock_point.id = id_val
    mock_point.score = score_val
    mock_point.payload = payload_val
    return mock_point


class TestLLMServiceInit:
    """Tests for LLMService initialization."""

    def test_init_with_defaults(self):
        """Test initialization with default values."""
        with patch("services.llm.OpenAI") as mock_client, \
            patch("services.llm.QdrantClient") as mock_qdrant, \
            patch("services.llm.create_system_prompt", return_value="Default prompt"), \
            patch.dict("os.environ", {"QDRANT_URL": "https://YOUR_QDRANT_HOST.aws.cloud.qdrant.io:6333"}):

            service = LLMService(system_prompt="Default prompt")

            assert service.system_prompt == "Default prompt"
            assert service.model == "openai/gpt-4.1"
            mock_client.assert_called_once_with(
                base_url="https://openrouter.ai/api/v1", api_key=ANY
            )
            mock_qdrant.assert_called_once_with(
                url="https://YOUR_QDRANT_HOST.aws.cloud.qdrant.io:6333",
                api_key=QDRANT_API_KEY,
            )

    def test_init_with_custom_values(self):
        """Test initialization with custom values."""
        with patch.dict('os.environ', {'OPENROUTER_API_KEY': 'custom-api-key'}), \
            patch("services.llm.OpenAI") as mock_client, \
            patch("services.llm.QdrantClient") as mock_qdrant:
            
            service = LLMService(
                system_prompt="Custom prompt",
                model="custom-model",
            )
            assert service.system_prompt == "Custom prompt"
            assert service.model == "custom-model"
            mock_client.assert_called_once_with(
                base_url="https://openrouter.ai/api/v1", api_key="custom-api-key"
            )

    def test_init_with_env_var(self):
        """Test initialization with environment variable."""
        with patch("services.llm.OpenAI") as mock_client, patch(
            "services.llm.QdrantClient"
        ) as mock_qdrant, patch(
            "services.llm.os.environ.get", return_value="env-api-key"
        ):

            service = LLMService()

            assert service.api_key == "env-api-key"


class TestGenerateTitle:
    """Tests for generate_title method."""

    @pytest.mark.asyncio
    async def test_generate_title_success(self, llm_service, mock_openai_client):
        """Test successful title generation."""
        mock_completion = create_mock_completion("Test Title")
        mock_openai_client.chat.completions.create.return_value = mock_completion

        result = await llm_service.generate_title(MOCK_MESSAGES)

        assert result == "Test Title"
        mock_openai_client.chat.completions.create.assert_called_once_with(
            model="openai/gpt-4.1",
            messages=[
                {
                    "role": "system",
                    "content": "You are to generate a title for the conversation. Max 5 words.",
                },
                *MOCK_MESSAGES,
            ],
            temperature=0.7,
        )

    @pytest.mark.asyncio
    async def test_generate_title_truncation(self, llm_service, mock_openai_client):
        """Test title truncation when too long."""
        long_title = "This is a very long title that should be truncated according to requirements"
        mock_completion = create_mock_completion(long_title)
        mock_openai_client.chat.completions.create.return_value = mock_completion

        result = await llm_service.generate_title(MOCK_MESSAGES)

        assert result == "This is a very long title that should be truncated..."

    @pytest.mark.asyncio
    async def test_generate_title_openai_error(self, llm_service, mock_openai_client):
        """Test handling of OpenAI errors."""
        mock_openai_client.chat.completions.create.side_effect = OpenAIError(
            "Test error"
        )

        result = await llm_service.generate_title(MOCK_MESSAGES)

        assert "Error during response generation" in result
        assert "Test error" in result

    @pytest.mark.asyncio
    async def test_generate_title_attribute_error(
        self, llm_service, mock_openai_client
    ):
        """Test handling of attribute errors."""
        mock_openai_client.chat.completions.create.side_effect = AttributeError(
            "Test error"
        )

        result = await llm_service.generate_title(MOCK_MESSAGES)

        assert "Error during response generation" in result
        assert "Test error" in result

    @pytest.mark.asyncio
    async def test_generate_title_general_exception(
        self, llm_service, mock_openai_client
    ):
        """Test handling of general exceptions."""
        mock_openai_client.chat.completions.create.side_effect = Exception(
            "Unexpected error"
        )

        result = await llm_service.generate_title(MOCK_MESSAGES)

        assert "Error generating response" in result
        assert "Unexpected error" in result


class TestGenerate:
    """Tests for generate method."""

    @pytest.mark.asyncio
    async def test_generate_success(self, llm_service, mock_openai_client):
        """Test successful response generation."""
        mock_completion = create_mock_completion("Generated response")
        mock_openai_client.chat.completions.create.return_value = mock_completion

        result = await llm_service.generate(MOCK_MESSAGES)

        assert result == "Generated response"
        mock_openai_client.chat.completions.create.assert_called_once_with(
            model="test-model",
            messages=ANY,  # Full message validation is done in a separate test
            temperature=0.7,
            stream=False,
        )

    @pytest.mark.asyncio
    async def test_generate_with_custom_system_prompt(
        self, llm_service, mock_openai_client
    ):
        """Test generation with custom system prompt."""
        mock_completion = create_mock_completion("Generated response")
        mock_openai_client.chat.completions.create.return_value = mock_completion

        result = await llm_service.generate(
            MOCK_MESSAGES, system_prompt="Custom system prompt"
        )

        # Verify that the first message in the call is the system message with custom prompt
        args, kwargs = mock_openai_client.chat.completions.create.call_args
        messages = kwargs.get("messages", [])
        assert messages[0]["role"] == "system"
        assert messages[0]["content"].startswith("Custom system prompt")

    @pytest.mark.asyncio
    async def test_generate_openai_error(self, llm_service, mock_openai_client):
        """Test handling of OpenAI errors."""
        mock_openai_client.chat.completions.create.side_effect = OpenAIError(
            "API error"
        )

        result = await llm_service.generate(MOCK_MESSAGES)

        assert "Error during generation" in result
        assert "API error" in result

    @pytest.mark.asyncio
    async def test_generate_attribute_error(self, llm_service, mock_openai_client):
        """Test handling of attribute errors."""
        mock_openai_client.chat.completions.create.side_effect = AttributeError(
            "Missing attribute"
        )

        result = await llm_service.generate(MOCK_MESSAGES)

        assert "Error during generation" in result
        assert "Missing attribute" in result

    @pytest.mark.asyncio
    async def test_generate_general_exception(self, llm_service, mock_openai_client):
        """Test handling of general exceptions."""
        mock_openai_client.chat.completions.create.side_effect = Exception(
            "Unexpected error"
        )

        result = await llm_service.generate(MOCK_MESSAGES)

        assert "Error generating response" in result
        assert "Unexpected error" in result

    @pytest.mark.asyncio
    async def test_generate_streaming(self, llm_service, mock_openai_client):
        """Test streaming response generation."""
        # Set up the mock to return a generator that simulates a stream
        chunks = create_mock_stream_chunks(["Hello", " world", "!"])
        mock_openai_client.chat.completions.create.return_value = chunks

        # Call generate with stream=True
        stream_gen = await llm_service.generate(MOCK_MESSAGES, stream=True)

        # Check that the stream generator is returned
        assert hasattr(stream_gen, "__anext__")

        # Verify API call was made with stream=True
        mock_openai_client.chat.completions.create.assert_called_once_with(
            model="test-model", messages=ANY, temperature=0.7, stream=True
        )


class TestProcessStream:
    """Tests for _process_stream method."""

    @pytest.mark.asyncio
    async def test_process_stream_success(self, llm_service):
        """Test successful stream processing."""
        chunks = create_mock_stream_chunks(["Hello", " world", "!"])

        with patch.object(
            llm_service, "_process_stream", return_value=chunks, wraps=None
        ):
            response_stream = await llm_service.generate(MOCK_MESSAGES, stream=True)
            assert response_stream == chunks

    @pytest.mark.asyncio
    async def test_process_stream_openai_error(self, llm_service):
        """Test handling OpenAI errors during streaming."""

        async def error_stream():
            yield create_mock_stream_chunks(["Hello"])[0]
            raise OpenAIError("Stream error")

        collected = ""
        async for chunk in llm_service._process_stream(error_stream()):
            collected += chunk

        assert "Error during streaming" in collected

    @pytest.mark.asyncio
    async def test_process_stream_attribute_error(self, llm_service):
        """Test handling attribute errors during streaming."""
        bad_chunk = MagicMock()
        bad_chunk.choices = [MagicMock(spec=[])]  # Will cause AttributeError

        with patch.object(
            llm_service.client.chat.completions,
            "create",
            return_value=[create_mock_stream_chunks(["Hello"])[0], bad_chunk],
        ):
            stream = await llm_service.generate(MOCK_MESSAGES, stream=True)
            assert stream is not None

    @pytest.mark.asyncio
    async def test_process_stream_general_exception(self, llm_service):
        """Test handling general exceptions during streaming."""
        with patch.object(
            llm_service.client.chat.completions,
            "create",
            side_effect=Exception("Unexpected streaming error"),
        ):
            result = await llm_service.generate(MOCK_MESSAGES, stream=True)
            assert "Error generating response" in result
            assert "Unexpected streaming error" in result


class TestRecommendJobs:
    """Tests for recommend_jobs method."""

    def test_recommend_jobs_no_filters(
        self, llm_service, mock_qdrant_client, mock_sentence_transformer
    ):
        """Test job recommendations with no filters."""
        mock_point = create_mock_scored_point(
            id_val="job-1",
            score_val=0.95,
            payload_val={
                "title": "Solar Engineer",
                "company": "Green Corp",
                "location": "Sydney",
                "seniority": "mid-level",
                "skills": ["Solar", "Engineering"],
                "summary": "Design solar systems",
            },
        )
        mock_qdrant_client.search.return_value = [mock_point]

        result = llm_service.recommend_jobs(k=1, query="solar engineer jobs")

        assert len(result["results"]) == 1
        assert result["results"][0]["id"] == "job-1"
        assert result["results"][0]["score"] == 0.95
        assert result["results"][0]["job"]["title"] == "Solar Engineer"

        mock_qdrant_client.search.assert_called_once_with(
            collection_name="jobs",
            query_vector=[0.1, 0.2, 0.3],
            limit=1,
            query_filter=None,
        )

    def test_recommend_jobs_with_location_filter(
        self, llm_service, mock_qdrant_client, mock_sentence_transformer
    ):
        """Test job recommendations with location filter."""
        mock_point = create_mock_scored_point(
            id_val="job-1",
            score_val=0.9,
            payload_val={"title": "Solar Job", "location": "Sydney"},
        )
        mock_qdrant_client.search.return_value = [mock_point]

        result = llm_service.recommend_jobs(k=5, query="solar jobs", location="Sydney")

        call_args = mock_qdrant_client.search.call_args
        query_filter = call_args[1]["query_filter"]
        assert query_filter is not None

    def test_recommend_jobs_with_seniority_filter(
        self, llm_service, mock_qdrant_client, mock_sentence_transformer
    ):
        """Test job recommendations with seniority filter."""
        mock_point = create_mock_scored_point(
            id_val="job-1",
            score_val=0.9,
            payload_val={"title": "Solar Job", "seniority": "senior"},
        )
        mock_qdrant_client.search.return_value = [mock_point]

        result = llm_service.recommend_jobs(k=5, query="solar jobs", seniority="Senior")

        call_args = mock_qdrant_client.search.call_args
        query_filter = call_args[1]["query_filter"]
        assert query_filter is not None

    def test_recommend_jobs_with_all_filters(
        self, llm_service, mock_qdrant_client, mock_sentence_transformer
    ):
        """Test job recommendations with all filters."""
        mock_point = create_mock_scored_point(
            id_val="job-1",
            score_val=0.9,
            payload_val={
                "title": "Solar Job",
                "location": "Melbourne",
                "seniority": "junior",
            },
        )
        mock_qdrant_client.search.return_value = [mock_point]

        result = llm_service.recommend_jobs(
            k=10,
            query="renewable energy jobs",
            location="Melbourne",
            seniority="Junior",
        )

        call_args = mock_qdrant_client.search.call_args
        query_filter = call_args[1]["query_filter"]
        assert query_filter is not None
        assert call_args[1]["limit"] == 10
        assert call_args[1]["collection_name"] == "jobs"


class TestRecommendCourses:
    """Tests for recommend_courses method."""

    def test_recommend_courses_success(
        self, llm_service, mock_qdrant_client, mock_sentence_transformer
    ):
        """Test successful course recommendations."""
        mock_point = create_mock_scored_point(
            id_val="course-1",
            score_val=0.92,
            payload_val={
                "title": "Renewable Energy Systems",
                "description": "Study of sustainable energy technologies",
                "study_level": "Undergraduate",
            },
        )
        mock_qdrant_client.search.return_value = [mock_point]

        result = llm_service.recommend_courses(
            k=1, course_area_and_study_level="Undergraduate renewable energy"
        )

        assert result["success"] is True
        assert len(result["results"]) == 1
        assert result["results"][0]["id"] == "course-1"
        assert result["results"][0]["score"] == 0.92
        assert result["results"][0]["course"]["title"] == "Renewable Energy Systems"

    def test_recommend_courses_exception(
        self, llm_service, mock_qdrant_client, mock_sentence_transformer
    ):
        """Test error handling in course recommendations."""
        mock_qdrant_client.search.side_effect = Exception("Database connection error")

        with patch("builtins.print"):
            result = llm_service.recommend_courses(
                k=3, course_area_and_study_level="Postgraduate clean energy"
            )

        assert result["success"] is False
        assert "error" in result
        assert result["results"] == []


class TestGenQuery:
    """Tests for gen_query method."""

    def test_gen_query_success(self, llm_service, mock_openai_client):
        """Test successful query generation."""
        query_response = """{
            "is_job_search": true,
            "is_course_search": false,
            "query": "clean energy jobs in Sydney",
            "location": "Sydney",
            "seniority": "Mid-Level",
            "skill": "solar installation",
            "job_title": "Renewable Energy Engineer",
            "qualification": "Bachelor of Engineering",
            "area": "Clean Energy"
        }"""

        completion1 = create_mock_completion(query_response)
        completion2 = create_mock_completion("Expanded clean energy jobs in Sydney")
        mock_openai_client.chat.completions.create.side_effect = [
            completion1,
            completion2,
        ]

        result = llm_service.gen_query(MOCK_MESSAGES)

        assert result["is_job_search"] is True
        assert result["is_course_search"] is False
        assert "Sydney" in result["location"]
        assert result["seniority"] == "Mid-Level"

        assert mock_openai_client.chat.completions.create.call_count == 2

    def test_gen_query_with_json_formatting(self, llm_service, mock_openai_client):
        """Test handling of JSON formatting in response."""
        query_response = """```json
        {
            "is_job_search": true,
            "is_course_search": false,
            "query": "renewable energy courses",
            "skill": "renewable energy",
            "job_title": null,
            "qualification": null,
            "area": "energy"
        }
        ```"""

        completion = create_mock_completion(query_response)
        mock_openai_client.chat.completions.create.return_value = completion

        result = llm_service.gen_query(MOCK_MESSAGES)

        assert result["is_job_search"] is True
        assert result["is_course_search"] is False
        assert "renewable energy courses" in result["query"]

    def test_gen_query_json_decode_error(self, llm_service, mock_openai_client):
        """Test handling of JSON decode errors."""
        invalid_json = "This is not valid JSON"
        completion = create_mock_completion(invalid_json)
        mock_openai_client.chat.completions.create.return_value = completion

        with patch("builtins.print"):
            result = llm_service.gen_query(MOCK_MESSAGES)

        assert "query" in result
        assert MOCK_MESSAGES[0]["content"] in result["query"]

    def test_gen_query_general_exception(self, llm_service, mock_openai_client):
        """Test handling of general exceptions."""
        mock_openai_client.chat.completions.create.side_effect = Exception(
            "Unexpected error"
        )

        with patch("builtins.print"):
            result = llm_service.gen_query(MOCK_MESSAGES)

        assert "query" in result
        assert MOCK_MESSAGES[0]["content"] in result["query"]
