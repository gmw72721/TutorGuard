"""Material routes."""

import json
from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from sqlalchemy import or_, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, joinedload

from app.core.config import Settings, get_settings
from app.db.models import Assignment, Course, Material, Question
from app.db.session import get_db
from app.schemas.material import (
    BlockedMaterialReason,
    FileSearchCitation,
    FileSearchPreviewRequest,
    FileSearchPreviewResponse,
    MaterialCreate,
    MaterialCreateWithCourse,
    MaterialRead,
    MaterialUpdate,
    MaterialUploadResponse,
    RetrievalStatusResponse,
)
from app.services.material_retrieval_policy import MaterialRetrievalPolicy
from app.services.mock_file_search import MockFileSearchService
from app.services.openai_file_search import FileSearchServiceError, OpenAIFileSearchService

router = APIRouter(tags=["materials"])
DbSession = Annotated[Session, Depends(get_db)]
AppSettings = Annotated[Settings, Depends(get_settings)]
FileUpload = Annotated[UploadFile, File()]
OptionalFormString = Annotated[str | None, Form()]
RequiredFormString = Annotated[str, Form()]
OptionalFormBool = Annotated[bool | None, Form()]
OptionalAssignmentIdQuery = Annotated[UUID | None, Query()]
OptionalCourseIdQuery = Annotated[UUID | None, Query()]
OptionalQuestionIdQuery = Annotated[UUID | None, Query()]


def _create_material(
    payload: MaterialCreate,
    db: Session,
    *,
    course_id: UUID | None = None,
    assignment_id: UUID | None = None,
    question_id: UUID | None = None,
) -> Material:
    material = Material(
        course_id=course_id,
        assignment_id=assignment_id,
        question_id=question_id,
        **payload.model_dump(mode="json", exclude={"course_id"}),
    )
    db.add(material)
    try:
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail="Could not create material") from exc
    db.refresh(material)
    return material


def _file_search_service(settings: Settings):
    if not settings.openai_file_search_enabled:
        raise FileSearchServiceError("OpenAI File Search is disabled.")
    if settings.llm_provider == "mock":
        return MockFileSearchService()
    return OpenAIFileSearchService(settings=settings)


def _parse_json_list(value: str | None, field_name: str) -> list | None:
    if value is None or not value.strip():
        return None
    try:
        parsed = json.loads(value)
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=422, detail=f"{field_name} must be valid JSON") from exc
    if not isinstance(parsed, list):
        raise HTTPException(status_code=422, detail=f"{field_name} must be a JSON list")
    return parsed


def _material_from_upload_form(
    *,
    file: UploadFile,
    file_bytes: bytes,
    title: str | None,
    material_type: str,
    visibility_scope: str | None,
    professor_approval_status: str | None,
    student_exposure_policy: str | None,
    allowed_help_levels_json: str | None,
    allowed_use_modes_json: str | None,
    retrieval_enabled: bool | None,
) -> MaterialCreate:
    raw_text = _decode_text(file_bytes)
    return MaterialCreate(
        title=title or file.filename or "Uploaded material",
        material_type=material_type,
        source_filename=file.filename,
        raw_text=raw_text or "Uploaded binary material.",
        visibility_scope=visibility_scope,
        professor_approval_status=professor_approval_status or "draft",
        student_exposure_policy=student_exposure_policy,
        allowed_help_levels_json=_parse_json_list(
            allowed_help_levels_json, "allowed_help_levels_json"
        ),
        allowed_use_modes_json=_parse_json_list(allowed_use_modes_json, "allowed_use_modes_json"),
        retrieval_enabled=bool(retrieval_enabled),
    )


def _decode_text(file_bytes: bytes) -> str:
    try:
        return file_bytes.decode("utf-8").strip()
    except UnicodeDecodeError:
        return ""


def _validate_material_retrieval_enabled(material: Material) -> None:
    if material.deleted_at is not None:
        raise HTTPException(status_code=400, detail="Cannot enable retrieval for deleted material.")
    if material.professor_approval_status != "approved":
        raise HTTPException(status_code=400, detail="Only approved materials can enable retrieval.")
    if material.material_type == "solution":
        raise HTTPException(
            status_code=400,
            detail="Solution materials default to never-expose and cannot enable retrieval safely.",
        )
    if material.material_type == "rubric" and material.student_exposure_policy in {
        "never_expose",
        "use_for_policy_but_do_not_quote",
    }:
        raise HTTPException(
            status_code=400,
            detail="Rubrics are normally policy-only and cannot be enabled for File Search.",
        )
    allowed_levels = material.allowed_help_levels_json or []
    allowed_modes = material.allowed_use_modes_json or []
    if not allowed_levels or not allowed_modes:
        raise HTTPException(
            status_code=400,
            detail="Material must allow at least one help level and use mode for retrieval.",
        )
    if material.student_exposure_policy == "never_expose":
        raise HTTPException(status_code=400, detail="Material exposure policy is never_expose.")
    if material.visibility_scope not in {"student_help_allowed", "student_visible"}:
        raise HTTPException(
            status_code=400,
            detail=f"Material visibility_scope={material.visibility_scope} cannot be searched.",
        )


def _target_scope(settings: Settings, material: Material) -> tuple[str, UUID | None, UUID | None]:
    if settings.openai_vector_store_scope == "assignment" and material.assignment_id is not None:
        return "assignment", material.course_id, material.assignment_id
    return "course", material.course_id, None


def _get_or_create_vector_store(
    *,
    db: Session,
    settings: Settings,
    service,
    material: Material,
):
    from app.db.models import VectorStore

    scope, course_id, assignment_id = _target_scope(settings, material)
    stmt = select(VectorStore).where(
        VectorStore.provider == "openai",
        VectorStore.scope == scope,
        VectorStore.deleted_at.is_(None),
    )
    if scope == "assignment":
        stmt = stmt.where(VectorStore.assignment_id == assignment_id)
    else:
        stmt = stmt.where(VectorStore.course_id == course_id)
    existing = db.scalar(stmt)
    if existing is not None:
        return existing

    created = service.get_or_create_vector_store(
        scope, course_id=course_id, assignment_id=assignment_id
    )
    vector_store = VectorStore(
        course_id=course_id,
        assignment_id=assignment_id if scope == "assignment" else None,
        provider="openai",
        openai_vector_store_id=str(created["id"]),
        name=str(created.get("name") or f"TutorGuard {scope} vector store"),
        scope=scope,
    )
    db.add(vector_store)
    db.flush()
    return vector_store


def _sync_material_to_openai(
    material: Material,
    *,
    db: Session,
    settings: Settings,
    file_bytes: bytes | None = None,
):
    _validate_material_retrieval_enabled(material)
    service = _file_search_service(settings)
    vector_store = _get_or_create_vector_store(
        db=db, settings=settings, service=service, material=material
    )
    upload_bytes = file_bytes
    if upload_bytes is None:
        upload_bytes = (material.raw_text or "").encode("utf-8")
    filename = material.original_filename or material.source_filename or f"{material.id}.txt"
    mime_type = material.mime_type or "text/plain"

    attributes = {
        "material_id": str(material.id),
        "course_id": str(material.course_id) if material.course_id else "",
        "assignment_id": str(material.assignment_id) if material.assignment_id else "",
        "question_id": str(material.question_id) if material.question_id else "",
        "material_type": material.material_type,
        "visibility_scope": material.visibility_scope,
        "student_exposure_policy": material.student_exposure_policy,
    }
    try:
        if not material.openai_file_id:
            uploaded = service.upload_file_to_openai(upload_bytes, filename, mime_type)
            material.openai_file_id = str(uploaded["id"])
            material.upload_status = "uploaded"
        attached = service.attach_file_to_vector_store(
            vector_store.openai_vector_store_id,
            material.openai_file_id,
            attributes,
        )
        material.openai_vector_store_id = vector_store.openai_vector_store_id
        material.openai_vector_store_file_id = str(
            attached.get("id") or material.openai_vector_store_file_id or material.openai_file_id
        )
        material.processing_status = str(attached.get("status") or "completed")
        material.retrieval_last_synced_at = datetime.now(UTC)
        material.retrieval_error = None
        material.openai_attributes_json = attributes
    except FileSearchServiceError:
        raise
    except Exception as exc:
        material.processing_status = "failed"
        material.retrieval_error = str(exc)
        raise FileSearchServiceError(str(exc)) from exc
    return material


@router.post("/materials", response_model=MaterialRead)
def create_material(payload: MaterialCreateWithCourse, db: DbSession) -> Material:
    course = db.get(Course, payload.course_id)
    if course is None or course.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Course not found")
    return _create_material(payload, db, course_id=payload.course_id)


@router.post("/courses/{course_id}/materials", response_model=MaterialRead)
def create_course_material(course_id: UUID, payload: MaterialCreate, db: DbSession) -> Material:
    course = db.get(Course, course_id)
    if course is None or course.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Course not found")
    return _create_material(payload, db, course_id=course_id)


@router.post("/courses/{course_id}/materials/upload", response_model=MaterialUploadResponse)
async def upload_course_material(
    course_id: UUID,
    db: DbSession,
    settings: AppSettings,
    file: FileUpload,
    material_type: RequiredFormString,
    title: OptionalFormString = None,
    visibility_scope: OptionalFormString = None,
    professor_approval_status: OptionalFormString = None,
    student_exposure_policy: OptionalFormString = None,
    allowed_help_levels_json: OptionalFormString = None,
    allowed_use_modes_json: OptionalFormString = None,
    retrieval_enabled: OptionalFormBool = None,
) -> Material:
    course = db.get(Course, course_id)
    if course is None or course.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Course not found")
    file_bytes = await file.read()
    payload = _material_from_upload_form(
        file=file,
        file_bytes=file_bytes,
        title=title,
        material_type=material_type,
        visibility_scope=visibility_scope,
        professor_approval_status=professor_approval_status,
        student_exposure_policy=student_exposure_policy,
        allowed_help_levels_json=allowed_help_levels_json,
        allowed_use_modes_json=allowed_use_modes_json,
        retrieval_enabled=retrieval_enabled,
    )
    material = Material(
        course_id=course_id,
        **payload.model_dump(mode="json", exclude={"course_id"}),
        file_size_bytes=len(file_bytes),
        mime_type=file.content_type,
        original_filename=file.filename,
    )
    db.add(material)
    if material.retrieval_enabled:
        try:
            _sync_material_to_openai(material, db=db, settings=settings, file_bytes=file_bytes)
        except FileSearchServiceError as exc:
            db.rollback()
            raise HTTPException(status_code=503, detail=str(exc)) from exc
    db.commit()
    db.refresh(material)
    return material


@router.post("/assignments/{assignment_id}/materials", response_model=MaterialRead)
def create_assignment_material(
    assignment_id: UUID, payload: MaterialCreate, db: DbSession
) -> Material:
    assignment = db.get(Assignment, assignment_id)
    if assignment is None or assignment.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Assignment not found")
    return _create_material(
        payload, db, course_id=assignment.course_id, assignment_id=assignment_id
    )


@router.post("/assignments/{assignment_id}/materials/upload", response_model=MaterialUploadResponse)
async def upload_assignment_material(
    assignment_id: UUID,
    db: DbSession,
    settings: AppSettings,
    file: FileUpload,
    material_type: RequiredFormString,
    title: OptionalFormString = None,
    visibility_scope: OptionalFormString = None,
    professor_approval_status: OptionalFormString = None,
    student_exposure_policy: OptionalFormString = None,
    allowed_help_levels_json: OptionalFormString = None,
    allowed_use_modes_json: OptionalFormString = None,
    retrieval_enabled: OptionalFormBool = None,
) -> Material:
    assignment = db.get(Assignment, assignment_id)
    if assignment is None or assignment.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Assignment not found")
    file_bytes = await file.read()
    payload = _material_from_upload_form(
        file=file,
        file_bytes=file_bytes,
        title=title,
        material_type=material_type,
        visibility_scope=visibility_scope,
        professor_approval_status=professor_approval_status,
        student_exposure_policy=student_exposure_policy,
        allowed_help_levels_json=allowed_help_levels_json,
        allowed_use_modes_json=allowed_use_modes_json,
        retrieval_enabled=retrieval_enabled,
    )
    material = Material(
        course_id=assignment.course_id,
        assignment_id=assignment_id,
        **payload.model_dump(mode="json", exclude={"course_id"}),
        file_size_bytes=len(file_bytes),
        mime_type=file.content_type,
        original_filename=file.filename,
    )
    db.add(material)
    if material.retrieval_enabled:
        try:
            _sync_material_to_openai(material, db=db, settings=settings, file_bytes=file_bytes)
        except FileSearchServiceError as exc:
            db.rollback()
            raise HTTPException(status_code=503, detail=str(exc)) from exc
    db.commit()
    db.refresh(material)
    return material


@router.post("/questions/{question_id}/materials", response_model=MaterialRead)
def create_question_material(question_id: UUID, payload: MaterialCreate, db: DbSession) -> Material:
    question = db.get(Question, question_id)
    if question is None or question.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Question not found")
    return _create_material(
        payload,
        db,
        course_id=question.assignment.course_id,
        assignment_id=question.assignment_id,
        question_id=question_id,
    )


@router.post("/questions/{question_id}/materials/upload", response_model=MaterialUploadResponse)
async def upload_question_material(
    question_id: UUID,
    db: DbSession,
    settings: AppSettings,
    file: FileUpload,
    material_type: RequiredFormString,
    title: OptionalFormString = None,
    visibility_scope: OptionalFormString = None,
    professor_approval_status: OptionalFormString = None,
    student_exposure_policy: OptionalFormString = None,
    allowed_help_levels_json: OptionalFormString = None,
    allowed_use_modes_json: OptionalFormString = None,
    retrieval_enabled: OptionalFormBool = None,
) -> Material:
    question = db.get(
        Question,
        question_id,
        options=(joinedload(Question.assignment).joinedload(Assignment.course),),
    )
    if question is None or question.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Question not found")
    file_bytes = await file.read()
    payload = _material_from_upload_form(
        file=file,
        file_bytes=file_bytes,
        title=title,
        material_type=material_type,
        visibility_scope=visibility_scope,
        professor_approval_status=professor_approval_status,
        student_exposure_policy=student_exposure_policy,
        allowed_help_levels_json=allowed_help_levels_json,
        allowed_use_modes_json=allowed_use_modes_json,
        retrieval_enabled=retrieval_enabled,
    )
    material = Material(
        course_id=question.assignment.course_id,
        assignment_id=question.assignment_id,
        question_id=question_id,
        **payload.model_dump(mode="json", exclude={"course_id"}),
        file_size_bytes=len(file_bytes),
        mime_type=file.content_type,
        original_filename=file.filename,
    )
    db.add(material)
    if material.retrieval_enabled:
        try:
            _sync_material_to_openai(material, db=db, settings=settings, file_bytes=file_bytes)
        except FileSearchServiceError as exc:
            db.rollback()
            raise HTTPException(status_code=503, detail=str(exc)) from exc
    db.commit()
    db.refresh(material)
    return material


@router.get("/courses/{course_id}/materials", response_model=list[MaterialRead])
def list_course_materials(
    course_id: UUID, db: DbSession, include_deleted: bool = Query(default=False)
) -> list[Material]:
    stmt = select(Material).where(Material.course_id == course_id)
    if not include_deleted:
        stmt = stmt.where(Material.deleted_at.is_(None))
    return list(db.scalars(stmt).all())


@router.get("/materials", response_model=list[MaterialRead])
def list_materials(
    db: DbSession,
    course_id: OptionalCourseIdQuery = None,
    assignment_id: OptionalAssignmentIdQuery = None,
    question_id: OptionalQuestionIdQuery = None,
    include_deleted: bool = Query(default=False),
) -> list[Material]:
    stmt = select(Material)
    if course_id is not None:
        stmt = stmt.where(Material.course_id == course_id)
    if assignment_id is not None:
        stmt = stmt.where(Material.assignment_id == assignment_id)
    if question_id is not None:
        stmt = stmt.where(Material.question_id == question_id)
    if not include_deleted:
        stmt = stmt.where(Material.deleted_at.is_(None))
    return list(db.scalars(stmt).all())


@router.get("/materials/{material_id}", response_model=MaterialRead)
def get_material(
    material_id: UUID, db: DbSession, include_deleted: bool = Query(default=False)
) -> Material:
    material = db.get(Material, material_id)
    if material is None or (material.deleted_at is not None and not include_deleted):
        raise HTTPException(status_code=404, detail="Material not found")
    return material


@router.post("/materials/{material_id}/enable-retrieval", response_model=MaterialRead)
def enable_material_retrieval(material_id: UUID, db: DbSession) -> Material:
    material = db.get(Material, material_id)
    if material is None or material.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Material not found")
    _validate_material_retrieval_enabled(material)
    material.retrieval_enabled = True
    db.commit()
    db.refresh(material)
    return material


@router.post("/materials/{material_id}/disable-retrieval", response_model=MaterialRead)
def disable_material_retrieval(material_id: UUID, db: DbSession) -> Material:
    material = db.get(Material, material_id)
    if material is None or material.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Material not found")
    material.retrieval_enabled = False
    db.commit()
    db.refresh(material)
    return material


@router.post("/materials/{material_id}/sync-to-openai", response_model=MaterialRead)
def sync_material_to_openai(
    material_id: UUID,
    db: DbSession,
    settings: AppSettings,
) -> Material:
    material = db.get(Material, material_id)
    if material is None or material.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Material not found")
    if not material.retrieval_enabled:
        raise HTTPException(status_code=400, detail="Enable retrieval before syncing material.")
    try:
        _sync_material_to_openai(material, db=db, settings=settings)
    except FileSearchServiceError as exc:
        db.commit()
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    db.commit()
    db.refresh(material)
    return material


@router.get("/materials/{material_id}/retrieval-status", response_model=RetrievalStatusResponse)
def material_retrieval_status(material_id: UUID, db: DbSession) -> RetrievalStatusResponse:
    material = db.get(Material, material_id)
    if material is None or material.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Material not found")
    return RetrievalStatusResponse(
        material_id=material.id,
        retrieval_enabled=material.retrieval_enabled,
        upload_status=material.upload_status,
        processing_status=material.processing_status,
        openai_file_id=material.openai_file_id,
        openai_vector_store_id=material.openai_vector_store_id,
        openai_vector_store_file_id=material.openai_vector_store_file_id,
        retrieval_last_synced_at=material.retrieval_last_synced_at,
        retrieval_error=material.retrieval_error,
    )


@router.post(
    "/questions/{question_id}/file-search-preview",
    response_model=FileSearchPreviewResponse,
)
def file_search_preview(
    question_id: UUID,
    payload: FileSearchPreviewRequest,
    db: DbSession,
    settings: AppSettings,
) -> FileSearchPreviewResponse:
    question = db.get(
        Question,
        question_id,
        options=(joinedload(Question.assignment).joinedload(Assignment.course),),
    )
    if question is None or question.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Question not found")
    assignment = question.assignment
    applied_help_level = (
        payload.applied_help_level or question.help_level_override or assignment.default_help_level
    )
    requested_modes = [str(mode) for mode in payload.use_modes]
    requested_types = (
        [str(item) for item in payload.material_types] if payload.material_types else None
    )
    stmt = select(Material).where(
        or_(
            Material.course_id == assignment.course_id,
            Material.assignment_id == assignment.id,
            Material.question_id == question.id,
        )
    )
    materials = list(db.scalars(stmt).all())
    policy = MaterialRetrievalPolicy()
    allowed, blocked = policy.filter_materials(
        materials,
        applied_help_level=applied_help_level,
        requested_use_modes=requested_modes,
        material_types=requested_types,
    )
    vector_store_ids = sorted(
        {
            material.openai_vector_store_id
            for material in allowed
            if material.openai_vector_store_id
        }
    )
    results: list[FileSearchCitation] = []
    if vector_store_ids and payload.include_results:
        try:
            service = _file_search_service(settings)
            raw_results = service.search_preview(
                payload.query,
                vector_store_ids=vector_store_ids,
                max_results=payload.max_results or settings.openai_file_search_max_results,
                include_results=payload.include_results,
            )
        except FileSearchServiceError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        results = _citations_from_results(raw_results, allowed)
    return FileSearchPreviewResponse(
        question_id=question.id,
        vector_store_ids=vector_store_ids,
        allowed_material_ids=[material.id for material in allowed],
        blocked_materials=[
            BlockedMaterialReason(
                material_id=decision.material.id,
                title=decision.material.title,
                reason=decision.reason or "blocked",
            )
            for decision in blocked
        ],
        results=results,
    )


def _citations_from_results(
    raw_results: list[dict[str, object]], allowed_materials: list[Material]
) -> list[FileSearchCitation]:
    by_file_id = {
        material.openai_file_id: material
        for material in allowed_materials
        if material.openai_file_id
    }
    fallback = allowed_materials[0] if allowed_materials else None
    citations: list[FileSearchCitation] = []
    for raw in raw_results:
        file_id = str(raw.get("file_id") or "") or None
        material = by_file_id.get(file_id) or fallback
        citations.append(
            FileSearchCitation(
                file_id=file_id,
                filename=str(raw.get("filename") or material.original_filename or "")
                if material
                else str(raw.get("filename") or ""),
                material_id=material.id if material else None,
                title=material.title if material else None,
                snippet=str(raw.get("snippet") or "")[:800],
                score=raw.get("score") if isinstance(raw.get("score"), float | int) else None,
            )
        )
    return citations


@router.put("/materials/{material_id}", response_model=MaterialRead)
def update_material(material_id: UUID, payload: MaterialUpdate, db: DbSession) -> Material:
    material = db.get(Material, material_id)
    if material is None or material.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Material not found")
    for key, value in payload.model_dump(mode="json", exclude_unset=True).items():
        setattr(material, key, value)
    db.commit()
    db.refresh(material)
    return material


@router.delete("/materials/{material_id}", response_model=MaterialRead)
def delete_material(
    material_id: UUID,
    db: DbSession,
    deleted_reason: str | None = Query(default=None),
) -> Material:
    material = db.get(Material, material_id)
    if material is None or material.deleted_at is not None:
        raise HTTPException(status_code=404, detail="Material not found")
    material.soft_delete(deleted_reason)
    db.commit()
    db.refresh(material)
    return material
