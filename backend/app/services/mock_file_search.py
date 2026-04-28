"""Deterministic mock OpenAI File Search service for tests and demos."""

from __future__ import annotations

import hashlib
from typing import Any


class MockFileSearchService:
    provider = "mock"

    def create_vector_store_for_course(self, course_id: object) -> dict[str, Any]:
        return self._vector_store(f"course_{course_id}", f"TutorGuard course {course_id}")

    def create_vector_store_for_assignment(self, assignment_id: object) -> dict[str, Any]:
        return self._vector_store(
            f"assignment_{assignment_id}", f"TutorGuard assignment {assignment_id}"
        )

    def get_or_create_vector_store(
        self,
        scope: str,
        *,
        course_id: object | None = None,
        assignment_id: object | None = None,
    ) -> dict[str, Any]:
        if scope == "assignment":
            return self.create_vector_store_for_assignment(assignment_id)
        return self.create_vector_store_for_course(course_id)

    def upload_file_to_openai(
        self, file_bytes: bytes, filename: str, mime_type: str | None
    ) -> dict[str, Any]:
        digest = _digest(file_bytes + filename.encode("utf-8"))
        return {
            "id": f"file_mock_{digest}",
            "filename": filename,
            "bytes": len(file_bytes),
            "mime_type": mime_type,
            "status": "uploaded",
        }

    def attach_file_to_vector_store(
        self, vector_store_id: str, openai_file_id: str, attributes: dict[str, Any]
    ) -> dict[str, Any]:
        digest = _digest(f"{vector_store_id}:{openai_file_id}".encode())
        return {
            "id": f"vsf_mock_{digest}",
            "file_id": openai_file_id,
            "vector_store_id": vector_store_id,
            "status": "completed",
            "attributes": attributes,
        }

    def poll_vector_store_file_status(self, vector_store_id: str, file_id: str) -> dict[str, Any]:
        return {
            "id": file_id,
            "file_id": file_id,
            "vector_store_id": vector_store_id,
            "status": "completed",
            "last_error": None,
        }

    def list_vector_store_files(self, vector_store_id: str) -> list[dict[str, Any]]:
        return [
            {
                "id": f"file_mock_list_{_digest(vector_store_id.encode())}",
                "status": "completed",
            }
        ]

    def remove_file_from_vector_store(self, vector_store_id: str, file_id: str) -> dict[str, Any]:
        return {"id": file_id, "vector_store_id": vector_store_id, "deleted": True}

    def delete_openai_file(self, file_id: str) -> dict[str, Any]:
        return {"id": file_id, "deleted": True}

    def build_file_search_tool(
        self, vector_store_ids: list[str], max_results: int
    ) -> dict[str, Any]:
        return {
            "type": "file_search",
            "vector_store_ids": vector_store_ids,
            "max_num_results": max_results,
        }

    def parse_file_search_results(self, response: dict[str, Any]) -> list[dict[str, Any]]:
        return list(response.get("file_search_results") or [])

    def search_preview(
        self,
        query: str,
        *,
        vector_store_ids: list[str],
        max_results: int,
        include_results: bool = True,
    ) -> list[dict[str, Any]]:
        if not include_results:
            return []
        results = []
        for index, vector_store_id in enumerate(vector_store_ids[:max_results]):
            digest = _digest(f"{query}:{vector_store_id}:{index}".encode())
            results.append(
                {
                    "file_id": f"file_mock_{digest}",
                    "filename": f"mock_material_{index + 1}.txt",
                    "snippet": f"Mock snippet for {query}",
                    "score": round(0.9 - index * 0.05, 2),
                }
            )
        return results[:max_results]

    @staticmethod
    def _vector_store(seed: str, name: str) -> dict[str, Any]:
        return {
            "id": f"vs_mock_{_digest(seed.encode())}",
            "name": name,
            "status": "completed",
        }


def _digest(value: bytes) -> str:
    return hashlib.sha1(value).hexdigest()[:12]
