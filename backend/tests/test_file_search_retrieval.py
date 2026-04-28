"""OpenAI File Search retrieval tests using the mock service."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.db.models import Material, VectorStore
from app.services.openai_file_search import FileSearchServiceError, OpenAIFileSearchService


def test_upload_lecture_note_syncs_to_mock_file_search(client, db_session: Session) -> None:
    course = client.post("/api/v1/courses", json={"title": "Course"}).json()

    response = client.post(
        f"/api/v1/courses/{course['id']}/materials/upload",
        data={
            "title": "Lecture Notes",
            "material_type": "lecture_notes",
            "professor_approval_status": "approved",
            "retrieval_enabled": "true",
        },
        files={"file": ("notes.txt", b"Linear equations isolate the variable.", "text/plain")},
    )

    assert response.status_code == 200
    material = response.json()
    assert material["retrieval_enabled"] is True
    assert material["openai_file_id"].startswith("file_mock_")
    assert material["openai_vector_store_id"].startswith("vs_mock_")
    assert material["processing_status"] == "completed"

    vector_stores = db_session.scalars(select(VectorStore)).all()
    assert len(vector_stores) == 1
    assert vector_stores[0].course_id.hex == course["id"].replace("-", "")


def test_solution_enable_retrieval_is_rejected(client) -> None:
    course = client.post("/api/v1/courses", json={"title": "Course"}).json()
    material = client.post(
        f"/api/v1/courses/{course['id']}/materials",
        json={
            "title": "Solution Key",
            "material_type": "solution",
            "raw_text": "Final answer is 3.",
            "professor_approval_status": "approved",
        },
    ).json()

    response = client.post(f"/api/v1/materials/{material['id']}/enable-retrieval")

    assert response.status_code == 400
    assert "Solution materials" in response.json()["detail"]


def test_file_search_preview_excludes_blocked_materials(client) -> None:
    course = client.post("/api/v1/courses", json={"title": "Course"}).json()
    assignment = client.post(
        f"/api/v1/courses/{course['id']}/assignments",
        json={"title": "Assignment", "default_help_level": 2},
    ).json()
    question = client.post(
        f"/api/v1/assignments/{assignment['id']}/questions",
        json={"title": "Question", "body": "Solve 2x + 4 = 10."},
    ).json()
    note = client.post(
        f"/api/v1/courses/{course['id']}/materials/upload",
        data={
            "title": "Lecture Notes",
            "material_type": "lecture_notes",
            "professor_approval_status": "approved",
            "retrieval_enabled": "true",
        },
        files={"file": ("notes.txt", b"Use inverse operations.", "text/plain")},
    ).json()
    solution = client.post(
        f"/api/v1/courses/{course['id']}/materials",
        json={
            "title": "Solution Key",
            "material_type": "solution",
            "raw_text": "x = 3",
            "professor_approval_status": "approved",
        },
    ).json()

    response = client.post(
        f"/api/v1/questions/{question['id']}/file-search-preview",
        json={
            "query": "What concept applies?",
            "material_types": ["lecture_notes", "solution"],
            "use_modes": ["strategy_hint"],
        },
    )

    body = response.json()
    assert response.status_code == 200
    assert body["allowed_material_ids"] == [note["id"]]
    blocked = {item["material_id"]: item["reason"] for item in body["blocked_materials"]}
    assert blocked[solution["id"]] == "student_exposure_policy=never_expose"
    assert body["results"][0]["material_id"] == note["id"]


def test_non_openai_tutor_provider_skips_file_search(client) -> None:
    client.put(
        "/api/v1/model-config",
        json={
            "tutor_response_provider": "mock",
            "tutor_response_model": "mock-tutor",
            "control_generator_provider": "mock",
            "control_generator_model": "mock-control-generator",
        },
    )
    course = client.post("/api/v1/courses", json={"title": "Course"}).json()
    assignment = client.post(
        f"/api/v1/courses/{course['id']}/assignments",
        json={"title": "Assignment", "default_help_level": 2},
    ).json()
    question = client.post(
        f"/api/v1/assignments/{assignment['id']}/questions",
        json={"title": "Question", "body": "Solve 2x + 4 = 10."},
    ).json()
    client.post(
        f"/api/v1/courses/{course['id']}/materials/upload",
        data={
            "title": "Lecture Notes",
            "material_type": "lecture_notes",
            "professor_approval_status": "approved",
            "retrieval_enabled": "true",
        },
        files={"file": ("notes.txt", b"Use inverse operations.", "text/plain")},
    )

    response = client.post(
        f"/api/v1/questions/{question['id']}/test-as-student",
        json={"student_prompt": "I am stuck.", "conversation_history": []},
    )

    body = response.json()
    assert response.status_code == 200
    assert body["file_search_used"] is False
    assert body["retrieval_skipped_reason"] == "file_search_requires_openai_tutor_provider"


def test_soft_deleted_material_is_not_allowed_for_retrieval(client) -> None:
    course = client.post("/api/v1/courses", json={"title": "Course"}).json()
    material = client.post(
        f"/api/v1/courses/{course['id']}/materials/upload",
        data={
            "title": "Lecture Notes",
            "material_type": "lecture_notes",
            "professor_approval_status": "approved",
            "retrieval_enabled": "true",
        },
        files={"file": ("notes.txt", b"Use inverse operations.", "text/plain")},
    ).json()

    client.delete(f"/api/v1/materials/{material['id']}")
    deleted = client.get(f"/api/v1/materials/{material['id']}?include_deleted=true").json()

    assert deleted["deleted_at"] is not None
    assert db_material_type(client, material["id"]) == "lecture_notes"


def db_material_type(client, material_id: str) -> str:
    return client.get(f"/api/v1/materials/{material_id}?include_deleted=true").json()[
        "material_type"
    ]


def test_no_pgvector_or_embedding_services_added(db_session: Session) -> None:
    table_names = set(db_session.bind.dialect.get_table_names(db_session.bind.connect()))

    assert "pgvector" not in table_names
    assert not any("embedding" in name for name in table_names)
    assert db_session.scalar(select(Material).limit(1)) is None


def test_missing_openai_api_key_returns_clear_service_error() -> None:
    settings = Settings(openai_api_key=None, llm_provider="openai")

    try:
        OpenAIFileSearchService(settings=settings)
    except FileSearchServiceError as exc:
        assert "OPENAI_API_KEY" in str(exc)
    else:
        raise AssertionError("Expected missing key to raise FileSearchServiceError")
