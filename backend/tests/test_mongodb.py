from datetime import datetime, timezone
from unittest.mock import MagicMock, patch

import pytest
from pymongo import errors
from services.mongodb import MongoDBService


@pytest.fixture
def mongo_service():
    with patch("services.mongodb.MongoClient") as MockClient:
        mock_client = MagicMock()
        MockClient.return_value = mock_client
        service = MongoDBService()
        service.client = mock_client
        yield service


def test_init_success(mongo_service):
    assert mongo_service.client is not None


def test_init_failure():
    with patch(
        "services.mongodb.MongoClient",
        side_effect=errors.PyMongoError("connection error"),
    ):
        service = MongoDBService()
        assert service.client is None


def test_ping_success(mongo_service):
    mongo_service.client.admin.command.return_value = {"ok": 1}
    mongo_service.client.list_database_names.return_value = ["pacebot"]
    db = mongo_service.client["pacebot"]
    db["chat_metadata"].find_one.side_effect = [
        None,
        {"user_id": "sample_user", "chats": []},
    ]
    db["chat_metadata"].insert_one.return_value = None

    assert mongo_service.ping() is True


def test_ping_failure(mongo_service):
    mongo_service.client.admin.command.side_effect = errors.PyMongoError("ping failed")
    assert mongo_service.ping() is False


def test_ping_db_listing_error(mongo_service):
    mongo_service.client.admin.command.return_value = {"ok": 1}
    mongo_service.client.list_database_names.side_effect = errors.PyMongoError(
        "list failed"
    )
    assert mongo_service.ping() is False


def test_wipe_chat_metadata_success(mongo_service):
    db = mongo_service.client["pacebot"]
    result_mock = MagicMock()
    result_mock.deleted_count = 5
    db["chat_metadata"].delete_many.return_value = result_mock
    deleted = mongo_service.wipe_chat_metadata()
    assert deleted == 5


def test_wipe_chat_metadata_failure(mongo_service):
    db = mongo_service.client["pacebot"]
    db["chat_metadata"].delete_many.side_effect = errors.PyMongoError("delete failed")
    deleted = mongo_service.wipe_chat_metadata()
    assert deleted == 0


def test_add_chat_metadata_new_user(mongo_service):
    db = mongo_service.client["pacebot"]
    db["chat_metadata"].find_one.return_value = None
    chat_id = mongo_service.add_chat_metadata("user123")
    assert isinstance(chat_id, str)


def test_add_chat_metadata_existing_user(mongo_service):
    db = mongo_service.client["pacebot"]
    db["chat_metadata"].find_one.return_value = {"user_id": "user123"}
    chat_id = mongo_service.add_chat_metadata("user123")
    assert isinstance(chat_id, str)


def test_add_chat_metadata_failure(mongo_service):
    db = mongo_service.client["pacebot"]
    db["chat_metadata"].find_one.side_effect = errors.PyMongoError("find error")
    chat_id = mongo_service.add_chat_metadata("user123")
    assert chat_id is None


def test_chat_exists_true(mongo_service):
    db = mongo_service.client["pacebot"]
    db["chat_metadata"].find_one.return_value = {"chats": [{"id": "chat123"}]}
    assert mongo_service.chat_exists("user123", "chat123") is True


def test_chat_exists_false(mongo_service):
    db = mongo_service.client["pacebot"]
    db["chat_metadata"].find_one.return_value = None
    assert mongo_service.chat_exists("user123", "chat123") is False


def test_update_chat_title_success(mongo_service):
    db = mongo_service.client["pacebot"]
    result_mock = MagicMock()
    result_mock.modified_count = 1
    db["chat_metadata"].update_one.return_value = result_mock
    assert mongo_service.update_chat_title("user123", "chat123", "New Title") is True


def test_update_chat_title_failure(mongo_service):
    db = mongo_service.client["pacebot"]
    result_mock = MagicMock()
    result_mock.modified_count = 0
    db["chat_metadata"].update_one.return_value = result_mock
    assert mongo_service.update_chat_title("user123", "chat123", "New Title") is False


def test_get_chat_metadata_success(mongo_service):
    db = mongo_service.client["pacebot"]
    db["chat_metadata"].find_one.return_value = {"chats": [{"id": "chat123"}]}
    metadata = mongo_service.get_chat_metadata("user123", "chat123")
    assert metadata is not None


def test_get_chat_metadata_not_found(mongo_service):
    db = mongo_service.client["pacebot"]
    db["chat_metadata"].find_one.return_value = None
    metadata = mongo_service.get_chat_metadata("user123", "chat123")
    assert metadata is None


def test_update_chat_user_context_success(mongo_service):
    db = mongo_service.client["pacebot"]
    result_mock = MagicMock()
    result_mock.modified_count = 1
    db["chat_metadata"].update_one.return_value = result_mock
    db["chat_metadata"].find_one.return_value = {
        "chats": [{"id": "chat123", "user_context": "context"}]
    }
    result = mongo_service.update_chat_user_context("user123", "chat123", "new_context")
    assert isinstance(result, dict)


def test_update_chat_user_context_failure(mongo_service):
    db = mongo_service.client["pacebot"]
    result_mock = MagicMock()
    result_mock.modified_count = 0
    db["chat_metadata"].update_one.return_value = result_mock
    assert (
        mongo_service.update_chat_user_context("user123", "chat123", "new_context")
        is False
    )


def test_add_message_to_chat_new_chat(mongo_service):
    db = mongo_service.client["pacebot"]
    db["chat_history"].find_one.return_value = None
    chat_id = mongo_service.add_message_to_chat("user123", "chat123", "Hello!", True)
    assert chat_id == "chat123"


def test_add_message_to_chat_existing_chat(mongo_service):
    db = mongo_service.client["pacebot"]
    db["chat_history"].find_one.return_value = {"messages": []}
    chat_id = mongo_service.add_message_to_chat("user123", "chat123", "Hello!", True)
    assert chat_id == "chat123"


def test_get_chat_history_success(mongo_service):
    db = mongo_service.client["pacebot"]
    db["chat_history"].find_one.return_value = {"messages": [{"content": "Hello"}]}
    history = mongo_service.get_chat_history("user123", "chat123")
    assert isinstance(history, list)


def test_get_chat_history_not_found(mongo_service):
    db = mongo_service.client["pacebot"]
    db["chat_history"].find_one.return_value = None
    history = mongo_service.get_chat_history("user123", "chat123")
    assert history is None


def test_get_user_chats_success(mongo_service):
    db = mongo_service.client["pacebot"]
    db["chat_metadata"].count_documents.return_value = 1
    db["chat_metadata"].aggregate.return_value = [
        {"id": "chat123", "title": "Test Chat"}
    ]
    result = mongo_service.get_user_chats("user123")
    assert "metadatas" in result
    assert isinstance(result["metadatas"], list)


def test_get_user_chats_no_user(mongo_service):
    db = mongo_service.client["pacebot"]
    db["chat_metadata"].count_documents.return_value = 0
    result = mongo_service.get_user_chats("user123")
    assert result == {"metadatas": []}


def test_delete_all_chats_success(mongo_service):
    db = mongo_service.client["pacebot"]
    assert mongo_service.delete_all_chats("user123") is True


def test_delete_all_chats_failure(mongo_service):
    db = mongo_service.client["pacebot"]
    db["chat_metadata"].delete_one.side_effect = errors.PyMongoError("delete error")
    db["chat_history"].delete_many.side_effect = errors.PyMongoError("delete error")
    assert mongo_service.delete_all_chats("user123") is False


def test_delete_chat_success(mongo_service):
    db = mongo_service.client["pacebot"]
    assert mongo_service.delete_chat("user123", "chat123") is True


def test_delete_chat_failure(mongo_service):
    db = mongo_service.client["pacebot"]
    db["chat_metadata"].update_one.side_effect = errors.PyMongoError("update error")
    assert mongo_service.delete_chat("user123", "chat123") is False


def test_ping_admin_command_error(mongo_service):
    mongo_service.client.admin.command.side_effect = errors.PyMongoError(
        "admin ping error"
    )
    assert mongo_service.ping() is False


def test_ping_list_database_names_error(mongo_service):
    mongo_service.client.admin.command.return_value = {"ok": 1}
    mongo_service.client.list_database_names.side_effect = errors.PyMongoError(
        "list error"
    )
    assert mongo_service.ping() is False


def test_ping_insert_or_update_error(mongo_service):
    mongo_service.client.admin.command.return_value = {"ok": 1}
    mongo_service.client.list_database_names.return_value = ["pacebot"]
    db = mongo_service.client["pacebot"]
    db["chat_metadata"].find_one.side_effect = [
        None,
        {"user_id": "sample_user", "chats": []},
    ]
    db["chat_metadata"].insert_one.side_effect = errors.PyMongoError("insert error")
    assert mongo_service.ping() is False


def test_wipe_chat_metadata_error(mongo_service):
    db = mongo_service.client["pacebot"]
    db["chat_metadata"].delete_many.side_effect = errors.PyMongoError(
        "delete many error"
    )
    assert mongo_service.wipe_chat_metadata() == 0


def test_add_chat_metadata_exception(mongo_service):
    db = mongo_service.client["pacebot"]
    db["chat_metadata"].find_one.side_effect = errors.PyMongoError("find_one error")
    assert mongo_service.add_chat_metadata("user123") is None


def test_chat_exists_exception(mongo_service):
    db = mongo_service.client["pacebot"]
    db["chat_metadata"].find_one.side_effect = errors.PyMongoError("find error")
    assert mongo_service.chat_exists("user123", "chat123") is False


def test_update_chat_title_exception(mongo_service):
    db = mongo_service.client["pacebot"]
    db["chat_metadata"].update_one.side_effect = errors.PyMongoError("update error")
    assert mongo_service.update_chat_title("user123", "chat123", "New Title") is False


def test_get_chat_metadata_exception(mongo_service):
    db = mongo_service.client["pacebot"]
    db["chat_metadata"].find_one.side_effect = errors.PyMongoError("find error")
    assert mongo_service.get_chat_metadata("user123", "chat123") is None


def test_update_chat_user_context_exception(mongo_service):
    db = mongo_service.client["pacebot"]
    db["chat_metadata"].update_one.side_effect = errors.PyMongoError("update error")
    assert (
        mongo_service.update_chat_user_context("user123", "chat123", "context") is False
    )


def test_add_message_to_chat_exception(mongo_service):
    db = mongo_service.client["pacebot"]
    db["chat_history"].find_one.side_effect = errors.PyMongoError("find error")
    chat_id = mongo_service.add_message_to_chat("user123", "chat123", "Hello!", True)
    assert chat_id is None


def test_get_chat_history_exception(mongo_service):
    db = mongo_service.client["pacebot"]
    db["chat_history"].find_one.side_effect = errors.PyMongoError("find error")
    assert mongo_service.get_chat_history("user123", "chat123") is None


def test_get_user_chats_exception(mongo_service):
    db = mongo_service.client["pacebot"]
    db["chat_metadata"].count_documents.return_value = 1
    db["chat_metadata"].aggregate.side_effect = errors.PyMongoError("aggregate error")
    result = mongo_service.get_user_chats("user123")
    assert result == {"metadatas": []}


def test_delete_all_chats_exception(mongo_service):
    db = mongo_service.client["pacebot"]
    db["chat_metadata"].delete_one.side_effect = errors.PyMongoError("delete error")
    db["chat_history"].delete_many.side_effect = errors.PyMongoError("delete error")
    assert mongo_service.delete_all_chats("user123") is False


def test_delete_chat_exception(mongo_service):
    db = mongo_service.client["pacebot"]
    db["chat_metadata"].update_one.side_effect = errors.PyMongoError("update error")
    assert mongo_service.delete_chat("user123", "chat123") is False


def test_get_user_chats_db_access_exception(mongo_service):
    mongo_service.client.__getitem__.side_effect = errors.PyMongoError("access error")
    result = mongo_service.get_user_chats("user123")
    assert result == {"metadatas": []}


def test_ping_db_access_error(mongo_service):
    mongo_service.client.__getitem__.side_effect = errors.PyMongoError(
        "db access error"
    )
    assert mongo_service.ping() is False


def test_wipe_chat_metadata_db_access_error(mongo_service):
    mongo_service.client.__getitem__.side_effect = errors.PyMongoError(
        "db access error"
    )
    deleted = mongo_service.wipe_chat_metadata()
    assert deleted == 0


def test_add_chat_metadata_db_access_error(mongo_service):
    mongo_service.client.__getitem__.side_effect = errors.PyMongoError(
        "db access error"
    )
    chat_id = mongo_service.add_chat_metadata("user123")
    assert chat_id is None


def test_chat_exists_db_access_error(mongo_service):
    mongo_service.client.__getitem__.side_effect = errors.PyMongoError(
        "db access error"
    )
    exists = mongo_service.chat_exists("user123", "chat123")
    assert exists is False


def test_update_chat_title_db_access_error(mongo_service):
    mongo_service.client.__getitem__.side_effect = errors.PyMongoError(
        "db access error"
    )
    success = mongo_service.update_chat_title("user123", "chat123", "New Title")
    assert success is False


def test_get_chat_metadata_db_access_error(mongo_service):
    mongo_service.client.__getitem__.side_effect = errors.PyMongoError(
        "db access error"
    )
    metadata = mongo_service.get_chat_metadata("user123", "chat123")
    assert metadata is None


def test_update_chat_user_context_db_access_error(mongo_service):
    mongo_service.client.__getitem__.side_effect = errors.PyMongoError(
        "db access error"
    )
    result = mongo_service.update_chat_user_context("user123", "chat123", "context")
    assert result is False


def test_add_message_to_chat_db_access_error(mongo_service):
    mongo_service.client.__getitem__.side_effect = errors.PyMongoError(
        "db access error"
    )
    chat_id = mongo_service.add_message_to_chat("user123", "chat123", "Hello!", True)
    assert chat_id is None


def test_get_chat_history_db_access_error(mongo_service):
    mongo_service.client.__getitem__.side_effect = errors.PyMongoError(
        "db access error"
    )
    history = mongo_service.get_chat_history("user123", "chat123")
    assert history is None


def test_get_user_chats_db_access_error(mongo_service):
    mongo_service.client.__getitem__.side_effect = errors.PyMongoError(
        "db access error"
    )
    result = mongo_service.get_user_chats("user123")
    assert result == {"metadatas": []}


def test_delete_all_chats_db_access_error(mongo_service):
    mongo_service.client.__getitem__.side_effect = errors.PyMongoError(
        "db access error"
    )
    assert mongo_service.delete_all_chats("user123") is False


def test_delete_chat_db_access_error(mongo_service):
    mongo_service.client.__getitem__.side_effect = errors.PyMongoError(
        "db access error"
    )
    assert mongo_service.delete_chat("user123", "chat123") is False
