"""Soft delete model tests."""

from app.db.models import Assignment, Course, Question


def test_course_soft_delete_marks_child_assignments_and_questions() -> None:
    question = Question(title="Q1", body="Solve x + 1 = 2")
    assignment = Assignment(title="A1", default_help_level=3, questions=[question])
    course = Course(title="Course", assignments=[assignment])

    course.soft_delete("cleanup")

    assert course.deleted_at is not None
    assert assignment.deleted_at is not None
    assert question.deleted_at is not None
    assert question.deleted_reason == "cleanup"


def test_soft_deleted_course_hidden_by_default_and_includable(client) -> None:
    course = client.post("/api/v1/courses", json={"title": "Course"}).json()

    client.delete(f"/api/v1/courses/{course['id']}?deleted_reason=test")

    assert client.get("/api/v1/courses").json() == []
    assert len(client.get("/api/v1/courses?include_deleted=true").json()) == 1


def test_deleting_question_preserves_interaction_logs(client) -> None:
    course = client.post("/api/v1/courses", json={"title": "Course"}).json()
    assignment = client.post(
        f"/api/v1/courses/{course['id']}/assignments",
        json={"title": "Assignment", "default_help_level": 3},
    ).json()
    question = client.post(
        f"/api/v1/assignments/{assignment['id']}/questions",
        json={"title": "Question", "body": "Solve x + 1 = 2."},
    ).json()
    client.post(
        f"/api/v1/questions/{question['id']}/test-as-student",
        json={"student_prompt": "I am stuck.", "conversation_history": []},
    )

    client.delete(f"/api/v1/questions/{question['id']}")
    interactions = client.get(f"/api/v1/questions/{question['id']}/interactions").json()

    assert len(interactions) == 1
