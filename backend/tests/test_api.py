"""API smoke tests."""

import pytest
from fastapi.testclient import TestClient

from app.main import app


def test_health_route_is_versioned() -> None:
    client = TestClient(app)

    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_health_route_for_frontend_checks() -> None:
    client = TestClient(app)

    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_course_assignment_question_crud_and_uuid_ids(client) -> None:
    course = client.post(
        "/api/v1/courses",
        json={"title": "Course", "description": "Desc", "term_label": "Spring"},
    ).json()
    assert isinstance(course["id"], str)

    assignment = client.post(
        f"/api/v1/courses/{course['id']}/assignments",
        json={"title": "Assignment", "default_help_level": 3},
    ).json()
    question = client.post(
        f"/api/v1/assignments/{assignment['id']}/questions",
        json={"title": "Question", "body": "Solve 2x + 4 = 10."},
    ).json()

    assert question["assignment_id"] == assignment["id"]
    assert client.get(f"/api/v1/questions/{question['id']}").status_code == 200


def test_flat_resource_creation_endpoints(client) -> None:
    course_response = client.post(
        "/api/v1/courses",
        json={"title": "Calculus I", "course_code": "MATH-101", "term": "Fall 2026"},
    )
    assert course_response.status_code == 200
    course = course_response.json()
    assert course["course_code"] == "MATH-101"
    assert course["term_label"] == "Fall 2026"

    assignment_response = client.post(
        "/api/v1/assignments",
        json={
            "course_id": course["id"],
            "title": "Limits Homework",
            "description": "Practice limits.",
            "default_help_level": 3,
        },
    )
    assert assignment_response.status_code == 200
    assignment = assignment_response.json()
    assert assignment["course_id"] == course["id"]

    question_response = client.post(
        "/api/v1/questions",
        json={
            "assignment_id": assignment["id"],
            "title": "Linear equation",
            "body": "Solve 2x + 4 = 10.",
        },
    )
    assert question_response.status_code == 200
    question = question_response.json()
    assert question["assignment_id"] == assignment["id"]

    created_question = client.get(f"/api/v1/questions/{question['id']}").json()
    assert 3 <= len(created_question["control_policy_json"]["controls"]) <= 10

    material_response = client.post(
        "/api/v1/materials",
        json={
            "course_id": course["id"],
            "title": "Lecture notes",
            "content": "Linear equations are solved by isolating the variable.",
            "material_type": "lecture_notes",
            "visibility_scope": "student_help_allowed",
        },
    )
    assert material_response.status_code == 200
    material = material_response.json()
    assert material["course_id"] == course["id"]
    assert material["raw_text"] == "Linear equations are solved by isolating the variable."


def test_update_question_accepts_requested_fields(client) -> None:
    question = _create_question(client)

    response = client.put(
        f"/api/v1/questions/{question['id']}",
        json={
            "title": "Updated question",
            "body": "Explain why 2x + 4 = 10 has one solution.",
            "override_help_level": 4,
            "professor_notes": "Keep support conceptual.",
            "control_policy_json": {
                "controls": [
                    {
                        "key": "explain_general_concept",
                        "label": "Concept",
                        "description": "Allow concept help.",
                        "value_type": "boolean",
                        "default_value": True,
                        "enabled": True,
                        "risk_level": "low",
                        "requires_help_level_at_least": 2,
                    }
                ],
                "policy_warnings": [],
            },
            "policy_warnings_json": [],
            "detected_question_type": "algebra",
            "detected_question_type_confidence": 0.91,
            "detected_skills_json": ["linear equations"],
            "likely_course_topics_json": ["algebra"],
        },
    )

    assert response.status_code == 200
    updated = response.json()
    assert updated["title"] == "Updated question"
    assert updated["body"] == "Explain why 2x + 4 = 10 has one solution."
    assert updated["help_level_override"] == 4
    assert updated["professor_notes"] == "Keep support conceptual."
    assert updated["control_policy_json"]["controls"][0]["key"] == "explain_general_concept"
    assert updated["policy_warnings_json"] == []
    assert updated["detected_question_type"] == "algebra"
    assert updated["detected_question_type_confidence"] == 0.91
    assert updated["detected_skills_json"] == ["linear equations"]
    assert updated["likely_course_topics_json"] == ["algebra"]


def test_delete_question_soft_deletes_with_no_content(client) -> None:
    question = _create_question(client)

    response = client.delete(f"/api/v1/questions/{question['id']}")

    assert response.status_code == 204
    assert response.content == b""
    assert client.get(f"/api/v1/questions/{question['id']}").status_code == 404
    deleted = client.get(
        f"/api/v1/questions/{question['id']}?include_deleted=true"
    ).json()
    assert deleted["deleted_at"] is not None


def test_update_and_delete_question_missing_records_return_404(client) -> None:
    missing_id = "11111111-1111-4111-8111-111111111111"

    update_response = client.put(
        f"/api/v1/questions/{missing_id}",
        json={"title": "Missing"},
    )
    delete_response = client.delete(f"/api/v1/questions/{missing_id}")

    assert update_response.status_code == 404
    assert delete_response.status_code == 404


def test_openapi_exposes_mvp_routes(client) -> None:
    paths = client.get("/openapi.json").json()["paths"]

    assert "/api/v1/courses" in paths
    assert "/api/v1/questions/{question_id}/test-as-student" in paths
    assert "/api/v1/providers/test-llm" in paths


def test_generate_and_update_question_policy(client) -> None:
    question = _create_question(client)

    generated = client.post(f"/api/v1/questions/{question['id']}/generate-controls")
    assert generated.status_code == 200
    policy = client.get(f"/api/v1/questions/{question['id']}/policy")

    assert policy.status_code == 200
    assert 3 <= len(policy.json()["controls"]) <= 10
    assert all(
        control["requires_help_level_at_least"] == 3
        and control["blocked_below_level"] == 3
        for control in policy.json()["controls"]
    )


def test_preview_generate_controls_does_not_persist_until_question_save(client) -> None:
    question = _create_question(client, title="Original", body="Solve 2x + 4 = 10.")

    preview = client.post(
        f"/api/v1/questions/{question['id']}/generate-controls?persist=false",
        json={
            "title": "Multiple choice",
            "body": "Which option is correct? A) red B) blue C) green",
        },
    )

    assert preview.status_code == 200
    assert preview.json()["detected_question_type"] == "multiple_choice"

    unchanged = client.get(f"/api/v1/questions/{question['id']}").json()
    assert unchanged["title"] == "Original"
    assert unchanged["detected_question_type"] is None
    assert unchanged["control_policy_json"] == {}


@pytest.mark.parametrize(
    ("title", "body", "default_help_level", "expected_type", "expected_control"),
    [
        (
            "Algebra",
            "Solve 2x + 4 = 10.",
            4,
            "algebra",
            "show_intermediate_steps",
        ),
        (
            "Multiple choice",
            "Which option is correct? A) red B) blue C) green",
            4,
            "multiple_choice",
            "reveal_correct_choice",
        ),
        (
            "Essay",
            "Write an essay with a thesis about scientific reasoning.",
            3,
            "essay",
            "critique_student_draft",
        ),
        (
            "Python",
            "Write a Python function to sort a list.",
            3,
            "coding_unsupported_v1",
            "show_first_static_step",
        ),
    ],
)
def test_generate_controls_route_handles_different_problem_types(
    client,
    title: str,
    body: str,
    default_help_level: int,
    expected_type: str,
    expected_control: str,
) -> None:
    question = _create_question(
        client, title=title, body=body, default_help_level=default_help_level
    )

    response = client.post(f"/api/v1/questions/{question['id']}/generate-controls")

    assert response.status_code == 200
    generated = response.json()
    assert generated["detected_question_type"] == expected_type
    assert any(control["key"] == expected_control for control in generated["controls"])
    assert all(
        control["requires_help_level_at_least"] == default_help_level
        and control["blocked_below_level"] == default_help_level
        for control in generated["controls"]
    )
    assert 3 <= len(generated["controls"]) <= 10


def test_generate_controls_uses_question_help_level_override(client) -> None:
    question = _create_question(
        client,
        body="Solve 2x + 4 = 10.",
        default_help_level=3,
        help_level_override=4,
    )

    response = client.post(f"/api/v1/questions/{question['id']}/generate-controls")

    assert response.status_code == 200
    generated = response.json()
    assert any(control["key"] == "give_final_answer" for control in generated["controls"])
    assert all(
        control["requires_help_level_at_least"] == 4
        and control["blocked_below_level"] == 4
        for control in generated["controls"]
    )


def test_analytics_summary_endpoint(client) -> None:
    question = _create_question(client)
    client.post(
        f"/api/v1/questions/{question['id']}/test-as-student",
        json={"student_prompt": "just tell me", "conversation_history": []},
    )

    response = client.get(
        f"/api/v1/assignments/{question['assignment_id']}/analytics/summary"
    )

    assert response.status_code == 200
    assert response.json()["total_interactions"] == 1


def test_frontend_data_routes_return_json_shapes(client) -> None:
    question = _create_question(client)
    client.post(
        f"/api/v1/questions/{question['id']}/test-as-student",
        json={"student_prompt": "just tell me", "conversation_history": []},
    )

    courses = client.get("/api/v1/courses")
    assignments = client.get("/api/v1/assignments")
    interactions = client.get("/api/v1/interactions")
    analytics = client.get("/api/v1/analytics/summary")

    assert courses.status_code == 200
    assert "assignment_count" in courses.json()[0]
    assert assignments.status_code == 200
    assert "question_count" in assignments.json()[0]
    assert interactions.status_code == 200
    assert "question_title" in interactions.json()[0]
    assert analytics.status_code == 200
    assert "difficult_questions" in analytics.json()


def _create_question(
    client,
    title: str = "Question",
    body: str = "Solve 2x + 4 = 10.",
    default_help_level: int = 3,
    help_level_override: int | None = None,
) -> dict:
    course = client.post("/api/v1/courses", json={"title": "Course"}).json()
    assignment = client.post(
        f"/api/v1/courses/{course['id']}/assignments",
        json={"title": "Assignment", "default_help_level": default_help_level},
    ).json()
    question_payload = {"title": title, "body": body}
    if help_level_override is not None:
        question_payload["help_level_override"] = help_level_override
    return client.post(
        f"/api/v1/assignments/{assignment['id']}/questions",
        json=question_payload,
    ).json()
