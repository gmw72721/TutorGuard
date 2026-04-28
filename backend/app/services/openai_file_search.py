"""OpenAI File Search and Vector Store service."""

from __future__ import annotations

from typing import Any

from app.core.config import Settings, get_settings


class FileSearchServiceError(RuntimeError):
    """Raised when OpenAI File Search cannot complete a requested operation."""


class OpenAIFileSearchService:
    provider = "openai"

    def __init__(self, settings: Settings | None = None, client: Any | None = None):
        self.settings = settings or get_settings()
        if client is not None:
            self.client = client
            return
        if not self.settings.openai_api_key:
            raise FileSearchServiceError(
                "OPENAI_API_KEY is required to sync materials to OpenAI File Search."
            )
        try:
            from openai import OpenAI
        except ImportError as exc:
            raise FileSearchServiceError(
                "The openai package is required for OpenAI File Search operations."
            ) from exc
        self.client = OpenAI(api_key=self.settings.openai_api_key)

    def create_vector_store_for_course(self, course_id: object) -> dict[str, Any]:
        return _to_dict(
            self.client.vector_stores.create(
                name=f"TutorGuard course {course_id}",
                metadata={"scope": "course", "course_id": str(course_id)},
            )
        )

    def create_vector_store_for_assignment(self, assignment_id: object) -> dict[str, Any]:
        return _to_dict(
            self.client.vector_stores.create(
                name=f"TutorGuard assignment {assignment_id}",
                metadata={"scope": "assignment", "assignment_id": str(assignment_id)},
            )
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
        file_tuple = (filename, file_bytes, mime_type or "application/octet-stream")
        return _to_dict(self.client.files.create(file=file_tuple, purpose="assistants"))

    def attach_file_to_vector_store(
        self, vector_store_id: str, openai_file_id: str, attributes: dict[str, Any]
    ) -> dict[str, Any]:
        return _to_dict(
            self.client.vector_stores.files.create(
                vector_store_id=vector_store_id,
                file_id=openai_file_id,
                attributes=attributes,
            )
        )

    def poll_vector_store_file_status(self, vector_store_id: str, file_id: str) -> dict[str, Any]:
        return _to_dict(
            self.client.vector_stores.files.retrieve(
                vector_store_id=vector_store_id,
                file_id=file_id,
            )
        )

    def list_vector_store_files(self, vector_store_id: str) -> list[dict[str, Any]]:
        page = self.client.vector_stores.files.list(vector_store_id=vector_store_id)
        return [_to_dict(item) for item in getattr(page, "data", [])]

    def remove_file_from_vector_store(self, vector_store_id: str, file_id: str) -> dict[str, Any]:
        return _to_dict(
            self.client.vector_stores.files.delete(
                vector_store_id=vector_store_id,
                file_id=file_id,
            )
        )

    def delete_openai_file(self, file_id: str) -> dict[str, Any]:
        return _to_dict(self.client.files.delete(file_id))

    def build_file_search_tool(
        self, vector_store_ids: list[str], max_results: int
    ) -> dict[str, Any]:
        return {
            "type": "file_search",
            "vector_store_ids": vector_store_ids,
            "max_num_results": max_results,
        }

    def search_preview(
        self,
        query: str,
        *,
        vector_store_ids: list[str],
        max_results: int,
        include_results: bool = True,
    ) -> list[dict[str, Any]]:
        kwargs: dict[str, Any] = {
            "model": self.settings.openai_file_search_model,
            "input": query,
            "tools": [self.build_file_search_tool(vector_store_ids, max_results)],
            "store": False,
        }
        if include_results:
            kwargs["include"] = ["file_search_call.results"]
        response = self.client.responses.create(**kwargs)
        return self.parse_file_search_results(_to_dict(response))

    def parse_file_search_results(self, response: dict[str, Any]) -> list[dict[str, Any]]:
        results: list[dict[str, Any]] = []
        for item in response.get("output", []) or []:
            if item.get("type") != "file_search_call":
                continue
            for result in item.get("results") or []:
                results.append(_normalize_result(result))
        return results


def _normalize_result(result: dict[str, Any]) -> dict[str, Any]:
    text = result.get("text") or result.get("content") or result.get("snippet")
    if isinstance(text, list):
        text = " ".join(str(part.get("text") or "") for part in text if isinstance(part, dict))
    return {
        "file_id": result.get("file_id") or result.get("id"),
        "filename": result.get("filename"),
        "snippet": str(text or "")[:800],
        "score": result.get("score"),
        "attributes": result.get("attributes") or {},
    }


def _to_dict(value: Any) -> dict[str, Any]:
    if isinstance(value, dict):
        return value
    if hasattr(value, "model_dump"):
        return value.model_dump(mode="json")
    if hasattr(value, "to_dict"):
        return value.to_dict()
    return dict(value)
