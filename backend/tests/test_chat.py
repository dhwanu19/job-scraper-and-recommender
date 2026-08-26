# backend/tests/services/test_chat_service.py
pytest_plugins = "pytest_asyncio"

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from models.chat import ChatResponse, Message
from services.chat import ChatService
from starlette.responses import StreamingResponse


@pytest.fixture
def chat_service():
    with patch("services.chat.LLMService") as MockLLMService, patch(
        "services.chat.MongoDBService"
    ) as MockMongoDBService, patch(
        "services.chat.KnowledgeGraphService"
    ) as MockKGService:
        llm_mock = MockLLMService.return_value
        mongo_mock = MockMongoDBService.return_value
        kg_mock = MockKGService.return_value

        service = ChatService()
        service.llm_service = llm_mock
        service.mongodb_client = mongo_mock
        service.neo4j_client = kg_mock
        return service


@pytest.mark.asyncio
async def test_update_conversation_title(chat_service):
    chat_service.llm_service.generate_title = AsyncMock(return_value="Test Title")
    chat_service.mongodb_client.update_chat_title = MagicMock()

    await chat_service.update_conversation_title("user123", "conv456", "Hello")
    chat_service.llm_service.generate_title.assert_awaited_once()
    chat_service.mongodb_client.update_chat_title.assert_called_once()


@pytest.mark.asyncio
async def test_process_message_new_conversation(chat_service):
    chat_service.llm_service.gen_query = MagicMock(return_value={"query": "test query"})
    chat_service.llm_service.recommend_jobs = MagicMock(return_value=[])
    chat_service.llm_service.recommend_courses = MagicMock(return_value=[])
    chat_service.llm_service.generate = AsyncMock(return_value="LLM response")
    chat_service.mongodb_client.get_chat_history = MagicMock(return_value=[])
    chat_service.mongodb_client.add_chat_metadata = MagicMock()
    chat_service.mongodb_client.add_message_to_chat = MagicMock()

    response = await chat_service.process_message(
        message="Hello",
        conversation_id=None,
        user_id="user123",
        user_context={"role": "student"},
        stream=False,
    )

    assert isinstance(response, ChatResponse)
    assert isinstance(response.message, Message)
    assert response.conversation_id is not None
    chat_service.mongodb_client.add_chat_metadata.assert_called_once()


@pytest.mark.asyncio
async def test_process_message_existing_conversation(chat_service):
    chat_service.llm_service.gen_query = MagicMock(return_value={"query": "test query"})
    chat_service.llm_service.recommend_jobs = MagicMock(return_value=[])
    chat_service.llm_service.recommend_courses = MagicMock(return_value=[])
    chat_service.llm_service.generate = AsyncMock(return_value="LLM response")
    chat_service.mongodb_client.get_chat_history = MagicMock(return_value=[])
    chat_service.mongodb_client.add_message_to_chat = MagicMock()

    response = await chat_service.process_message(
        message="Hello",
        conversation_id="3fa85f64-5717-4562-b3fc-2c963f66afa6",
        user_id="user123",
        user_context=None,
        stream=False,
    )

    assert isinstance(response, ChatResponse)
    assert isinstance(response.message, Message)
    assert str(response.conversation_id) == "3fa85f64-5717-4562-b3fc-2c963f66afa6"
    chat_service.mongodb_client.add_message_to_chat.assert_called()


@pytest.mark.asyncio
async def test_get_conversation_history(chat_service):
    chat_service.mongodb_client.get_chat_history = MagicMock(return_value=["history"])

    history = await chat_service.get_conversation_history("user123", "conv456")
    assert history == ["history"]
    chat_service.mongodb_client.get_chat_history.assert_called_once()


@pytest.mark.asyncio
async def test_get_user_chats(chat_service):
    chat_service.mongodb_client.get_user_chats = MagicMock(
        return_value=["chat1", "chat2"]
    )

    chats = await chat_service.get_user_chats("user123")
    assert chats == ["chat1", "chat2"]
    chat_service.mongodb_client.get_user_chats.assert_called_once()


@pytest.mark.asyncio
async def test_delete_all_chats(chat_service):
    chat_service.mongodb_client.delete_all_chats = MagicMock(return_value=True)

    result = await chat_service.delete_all_chats("user123")
    assert result is True
    chat_service.mongodb_client.delete_all_chats.assert_called_once()


@pytest.mark.asyncio
async def test_delete_chat(chat_service):
    chat_service.mongodb_client.delete_chat = MagicMock(return_value=True)

    result = await chat_service.delete_chat("user123", "conv456")
    assert result is True
    chat_service.mongodb_client.delete_chat.assert_called_once()


@pytest.mark.asyncio
async def test_get_chat_metadata(chat_service):
    chat_service.mongodb_client.get_chat_metadata = MagicMock(
        return_value={"title": "Test Chat"}
    )

    metadata = await chat_service.get_chat_metadata("user123", "conv456")
    assert metadata == {"title": "Test Chat"}
    chat_service.mongodb_client.get_chat_metadata.assert_called_once()


@pytest.mark.asyncio
async def test_update_chat_metadata(chat_service):
    chat_service.mongodb_client.update_chat_user_context = MagicMock(return_value=True)

    result = await chat_service.update_chat_metadata(
        "user123", "conv456", {"role": "admin"}
    )
    assert result is True
    chat_service.mongodb_client.update_chat_user_context.assert_called_once()


def test_enrich_with_knowledge_graph(chat_service):
    chat_service.neo4j_client.search_roles_by_skill = MagicMock(
        return_value=["Engineer"]
    )
    chat_service.neo4j_client.search_qualifications_by_skill = MagicMock(
        return_value=["Degree"]
    )
    chat_service.neo4j_client.search_skills_by_role = MagicMock(return_value=["Python"])
    chat_service.neo4j_client.search_qualifications_by_role = MagicMock(
        return_value=["Bachelor"]
    )
    chat_service.neo4j_client.search_roles_by_area = MagicMock(
        return_value=["Finance Roles"]
    )
    chat_service.neo4j_client.search_roles_by_qualification = MagicMock(
        return_value=["Electrical Engineer"]
    )

    search_info = {
        "skill": "python",
        "job_title": "Engineer",
        "area": "finance",
        "qualification": "Bachelor's Degree",
    }

    graph_data = chat_service.enrich_with_knowledge_graph(search_info)

    assert "roles_by_skill" in graph_data
    assert "skills_by_role" in graph_data
    assert "roles_by_area" in graph_data


@pytest.mark.asyncio
async def test_process_message_streaming(chat_service):
    async def fake_stream_generator():
        yield "First chunk "
        yield "Second chunk"

    chat_service.llm_service.gen_query = MagicMock(return_value={"query": "test query"})
    chat_service.llm_service.recommend_jobs = MagicMock(return_value=[])
    chat_service.llm_service.recommend_courses = MagicMock(return_value=[])
    chat_service.llm_service.generate = AsyncMock(return_value=fake_stream_generator())
    chat_service.llm_service.generate_title = AsyncMock(return_value="Dummy title")
    chat_service.mongodb_client.get_chat_history = MagicMock(return_value=[])
    chat_service.mongodb_client.add_chat_metadata = MagicMock()
    chat_service.mongodb_client.add_message_to_chat = MagicMock()

    response = await chat_service.process_message(
        message="Hello Streaming",
        conversation_id=None,
        user_id="user456",
        user_context={"role": "student"},
        stream=True,
    )

    assert isinstance(response, StreamingResponse)

    body = []
    async for chunk in response.body_iterator:
        body.append(chunk)

    body_text = "".join(body)
    assert '"conversation_id"' in body_text
    assert "First chunk" in body_text or "Second chunk" in body_text
