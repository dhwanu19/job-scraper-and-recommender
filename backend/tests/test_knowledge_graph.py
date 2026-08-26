# test_services.knowledge_graph.py

from unittest import mock

import pytest
from services.knowledge_graph import KnowledgeGraphService


@pytest.fixture
def kg_service():
    service = KnowledgeGraphService()
    yield service
    service.close()


@pytest.fixture
def mock_session():
    with mock.patch("services.knowledge_graph.GraphDatabase.driver") as mock_driver:
        mock_session = mock.MagicMock()
        mock_driver.return_value.session.return_value.__enter__.return_value = (
            mock_session
        )
        yield mock_session


def test_search_roles_by_skill(mock_session, kg_service):
    # Arrange
    mock_tx = mock.Mock()
    mock_session.execute_read.side_effect = lambda func, params: func(mock_tx, params)
    mock_tx.run.return_value = [
        {
            "role_name": "Data Scientist",
            "role_level": "Mid",
            "relevance_score": 0.9,
            "matched_skills": ["Python"],
        }
    ]

    # Act
    results = kg_service.search_roles_by_skill("Python")

    # Assert
    assert len(results) == 1
    assert results[0]["role_name"] == "Data Scientist"
    assert results[0]["role_level"] == "Mid"


def test_search_skills_by_role(mock_session, kg_service):
    mock_tx = mock.Mock()
    mock_session.execute_read.side_effect = lambda func, params: func(mock_tx, params)
    mock_tx.run.return_value = [
        {"skill_name": "Python", "skill_type": "Technical"},
        {"skill_name": "Data Analysis", "skill_type": "Technical"},
    ]

    results = kg_service.search_skills_by_role("Data Scientist")

    assert len(results) == 2
    assert any(skill["skill_name"] == "Python" for skill in results)


def test_search_qualifications_by_role(mock_session, kg_service):
    mock_tx = mock.Mock()
    mock_session.execute_read.side_effect = lambda func, params: func(mock_tx, params)
    mock_tx.run.return_value = [
        {
            "qual_name": "Bachelor of Computer Science",
            "qual_level": "Bachelor",
            "qual_field": "CS",
        },
        {"qual_name": "Master of AI", "qual_level": "Master", "qual_field": "AI"},
    ]

    results = kg_service.search_qualifications_by_role("Data Scientist")

    assert len(results) == 2
    assert results[0]["qual_name"] == "Bachelor of Computer Science"


def test_search_roles_by_qualification(mock_session, kg_service):
    mock_tx = mock.Mock()
    mock_session.execute_read.side_effect = lambda func, params: func(mock_tx, params)
    mock_tx.run.return_value = [
        {
            "role_name": "Data Scientist",
            "role_level": "Mid",
            "matched_qualification_name": "Bachelor of CS",
        },
        {
            "role_name": "ML Engineer",
            "role_level": "Senior",
            "matched_qualification_name": "Master of AI",
        },
    ]

    results = kg_service.search_roles_by_qualification("Bachelor")

    assert len(results) == 2
    assert any(r["role_name"] == "Data Scientist" for r in results)


def test_find_skill_gap(mock_session, kg_service):
    mock_tx = mock.Mock()
    mock_session.execute_read.side_effect = lambda func, params: func(mock_tx, params)
    mock_tx.run.return_value = [
        {"skill_name": "Deep Learning", "skill_type": "Technical"},
    ]

    results = kg_service.find_skill_gap("Junior Data Analyst", "Senior ML Engineer")

    assert len(results) == 1
    assert results[0]["skill_name"] == "Deep Learning"


def test_search_related_skills(mock_session, kg_service):
    mock_tx = mock.Mock()
    mock_session.execute_read.side_effect = lambda func, params: func(mock_tx, params)
    mock_tx.run.return_value = [
        {"related_skill_name": "Machine Learning", "related_skill_type": "Technical"},
        {"related_skill_name": "Deep Learning", "related_skill_type": "Technical"},
    ]

    results = kg_service.search_related_skills("Data Science")

    assert len(results) == 2
    assert results[0]["related_skill_name"] in ["Machine Learning", "Deep Learning"]


def test_search_related_skills_no_deduplication(mock_session, kg_service):
    mock_tx = mock.Mock()
    mock_session.execute_read.side_effect = lambda func, params: func(mock_tx, params)

    mock_tx.run.return_value = [
        {
            "matched_skill_name": "Python",
            "related_skill_name": "Machine Learning",
            "related_skill_type": "Technical",
        },
        {
            "matched_skill_name": "Python",
            "related_skill_name": "Deep Learning",
            "related_skill_type": "Technical",
        },
        {
            "matched_skill_name": "Python",
            "related_skill_name": "Machine Learning",
            "related_skill_type": "Technical",
        },  # duplicate
    ]

    results = kg_service.search_related_skills("Python", unique_skills=False, limit=5)

    assert len(results) == 2
    assert any(r["related_skill_name"] == "Machine Learning" for r in results)
    assert any(r["related_skill_name"] == "Deep Learning" for r in results)


def test_search_qualifications_by_skill_no_deduplication(mock_session, kg_service):
    mock_tx = mock.Mock()
    mock_session.execute_read.side_effect = lambda func, params: func(mock_tx, params)

    mock_tx.run.return_value = [
        {"qual_name": "Bachelor of Science", "matched_skill_name": "Python"},
        {
            "qual_name": "Bachelor of Science",
            "matched_skill_name": "Python",
        },  # duplicate
        {
            "qual_name": "Master of Data Science",
            "matched_skill_name": "Machine Learning",
        },
    ]

    results = kg_service.search_qualifications_by_skill(
        "Python", unique_quals=False, limit=5
    )

    assert len(results) == 2
    assert any(r["qual_name"] == "Bachelor of Science" for r in results)
    assert any(r["qual_name"] == "Master of Data Science" for r in results)


def test_execute_read_query_client_error(mock_session, kg_service):
    mock_session.execute_read.side_effect = Exception("Unable to find index")

    results = kg_service._execute_read_query("dummy query", {}, "dummy operation")
    assert results == []  # Should recover and return empty list


def test_execute_read_query_service_unavailable(mock_session, kg_service):
    from neo4j.exceptions import ServiceUnavailable

    mock_session.execute_read.side_effect = ServiceUnavailable("Service Unavailable")

    results = kg_service._execute_read_query("dummy query", {}, "dummy operation")
    assert results == []  # Should recover and return empty list


def test_execute_read_query_generic_exception(mock_session, kg_service):
    mock_session.execute_read.side_effect = Exception("Some other error")

    results = kg_service._execute_read_query("dummy query", {}, "dummy operation")
    assert results == []  # Should recover and return empty list


def test_init_auth_error(monkeypatch):
    from neo4j.exceptions import AuthError

    with mock.patch(
        "services.knowledge_graph.GraphDatabase.driver",
        side_effect=AuthError("Auth failed"),
    ):
        with pytest.raises(AuthError):
            KnowledgeGraphService()


def test_init_service_unavailable(monkeypatch):
    from neo4j.exceptions import ServiceUnavailable

    with mock.patch(
        "services.knowledge_graph.GraphDatabase.driver",
        side_effect=ServiceUnavailable("Service unavailable"),
    ):
        with pytest.raises(ServiceUnavailable):
            KnowledgeGraphService()


def test_init_generic_exception(monkeypatch):
    with mock.patch(
        "services.knowledge_graph.GraphDatabase.driver",
        side_effect=Exception("Random error"),
    ):
        with pytest.raises(Exception):
            KnowledgeGraphService()


def test_execute_read_query_missing_index(mock_session, kg_service):
    from neo4j.exceptions import ClientError

    error = ClientError("Unable to find index on field")
    mock_session.execute_read.side_effect = error

    results = kg_service._execute_read_query("dummy query", {}, "dummy operation")

    assert results == []
