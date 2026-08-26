"""Service for handling chat interactions with LLM and database storage."""

import asyncio
import json
from datetime import datetime, timezone
from typing import Any, AsyncGenerator, Dict, List, Optional, Union
from uuid import uuid4

from fastapi.responses import StreamingResponse
from models.chat import ChatResponse, Message
from services.knowledge_graph import KnowledgeGraphService
from services.llm import LLMService
from services.mongodb import MongoDBService
from services.system_prompt import create_system_prompt

class ChatService:
    """Handles chat interactions, storage, and system prompt generation."""

    def __init__(self):
        self.llm_service = LLMService()
        self.mongodb_client = MongoDBService()
        self.neo4j_client = KnowledgeGraphService()

    async def update_conversation_title(
        self, user_id: str, conversation_id: str, message: str
    ):
        """Generates and updates the title of a chat conversation."""
        title = await self.llm_service.generate_title(
            [{"role": "user", "content": message}]
        )
        self.mongodb_client.update_chat_title(
            user_id=user_id, chat_id=conversation_id, new_title=title
        )

    # pylint: disable=too-many-arguments, too-many-positional-arguments, too-many-locals
    async def process_message(
        self,
        message: str,
        conversation_id: Optional[str],
        user_id: str,
        user_context: Optional[Dict[str, Any]] = None,
        stream: bool = False,
    ) -> Union[ChatResponse, StreamingResponse]:
        """Processes a message and returns an LLM-generated response."""
        if conversation_id is None:
            conv_id = str(uuid4())
            self.mongodb_client.add_chat_metadata(
                user_id,
                chat_id=conv_id,
                chat_title="New Chat",
                user_context=user_context if user_context else None,
            )
            asyncio.create_task(
                self.update_conversation_title(user_id, conv_id, message)
            )
        else:
            conv_id = str(conversation_id)

        self.mongodb_client.add_message_to_chat(user_id, conv_id, message, True)
        chat_history = self.mongodb_client.get_chat_history(user_id, conv_id)

        search_info = self.llm_service.gen_query(chat_history)

        search_query = None
        is_course_search = False
        is_job_search = False
        if search_info is not None:
            search_query = search_info["query"]
            is_course_search = search_info.get("is_course_search", False)
            is_job_search = search_info.get("is_job_search", False)

        graph_data = self.enrich_with_knowledge_graph(search_info)

        jobs = []
        if is_job_search:
            jobs = self.llm_service.recommend_jobs(
                k=10,
                query=search_info["query"],
                location=search_info.get("location"),
                seniority=search_info.get("seniority"),
            )

        courses = []
        if is_course_search:

            courses = self.llm_service.recommend_courses(
                k=10,
                course_area_and_study_level=search_info["course_area_and_study_level"],
            )

        _sys_prompt = create_system_prompt(
            jobs_data=jobs if search_query else None,
            graph_data=graph_data,
            is_job_search=bool(search_query),
            query=search_query,
            courses_data=courses if is_course_search else None,
        )

        if stream:

            async def stream_response() -> AsyncGenerator[str, None]:
                full_response = ""
                try:
                    stream_generator = await self.llm_service.generate(
                        chat_history, stream=True, system_prompt=_sys_prompt
                    )

                    if isinstance(stream_generator, str):
                        yield f"{json.dumps({'error': stream_generator, 'done': True})}\n\n"
                        return

                    yield f"{json.dumps({'conversation_id': str(conv_id), 'done': False})}\n\n"

                    async for content in stream_generator:
                        full_response += content
                        yield f"{json.dumps({'content': content, 'done': False})}\n\n"

                finally:
                    self.mongodb_client.add_message_to_chat(
                        user_id, conv_id, full_response, False
                    )

            return StreamingResponse(stream_response(), media_type="text/event-stream")
        else:
            response = await self.llm_service.generate(
                chat_history, stream=False, system_prompt=_sys_prompt
            )

            created_at = datetime.now(timezone.utc)
            assistant_msg_id = str(uuid4())

            self.mongodb_client.add_message_to_chat(user_id, conv_id, response, False)

            response_message = Message(
                id=assistant_msg_id,
                role="assistant",
                content=response,
                created_at=created_at,
            )

            return ChatResponse(conversation_id=conv_id, message=response_message)

    async def get_conversation_history(
        self, user_id: str, conversation_id: str
    ) -> List[Message]:
        """Fetches full chat history for a conversation."""
        return self.mongodb_client.get_chat_history(user_id, conversation_id)

    async def get_user_chats(self, user_id: str):
        """Returns all chat metadata for a user."""
        return self.mongodb_client.get_user_chats(user_id)

    async def delete_all_chats(self, user_id: str) -> bool:
        """Deletes all chats for a user."""
        return self.mongodb_client.delete_all_chats(user_id)

    async def delete_chat(self, user_id: str, conversation_id: str) -> bool:
        """Deletes a specific chat."""
        return self.mongodb_client.delete_chat(user_id, conversation_id)

    async def get_chat_metadata(self, user_id: str, conversation_id: str):
        """Fetches chat metadata for a conversation."""
        return self.mongodb_client.get_chat_metadata(user_id, conversation_id)

    async def update_chat_metadata(
        self, user_id: str, conversation_id: str, user_context: Dict[str, Any]
    ):
        """Updates chat context information."""
        return self.mongodb_client.update_chat_user_context(
            user_id, conversation_id, user_context
        )

    def enrich_with_knowledge_graph(
        self, search_info: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Uses Neo4j to enrich job queries based on detected search info."""
        if not search_info:
            return {}

        graph_data = {}

        if skill := search_info.get("skill"):
            graph_data["roles_by_skill"] = self.neo4j_client.search_roles_by_skill(
                skill
            )
            graph_data["quals_by_skill"] = (
                self.neo4j_client.search_qualifications_by_skill(skill)
            )

        if job := search_info.get("job_title"):
            graph_data["skills_by_role"] = self.neo4j_client.search_skills_by_role(job)
            graph_data["quals_by_role"] = (
                self.neo4j_client.search_qualifications_by_role(job)
            )

        if area := search_info.get("area"):
            graph_data["roles_by_area"] = self.neo4j_client.search_roles_by_area(area)

        if qual := search_info.get("qualification"):
            graph_data["roles_by_qualification"] = (
                self.neo4j_client.search_roles_by_qualification(qual)
            )

        return graph_data
