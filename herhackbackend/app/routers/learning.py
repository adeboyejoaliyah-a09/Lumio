from datetime import datetime
from typing import Any, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import and_, func
from sqlalchemy.orm import Session as DBSession

from app.database import get_db
from app.models.learning import Attempt, Question, Session as LearningSession
from app.models.student import User
from app.models.topic import Concept, Topic
from app.routers.auth import get_current_user


router = APIRouter(prefix="/api/v1/learning", tags=["learning"])


class LearningPath(BaseModel):
    id: UUID
    title: str
    description: Optional[str]
    level: str
    concept_count: int
    question_count: int
    answered_count: int
    correct_count: int


class SessionCreate(BaseModel):
    topic_id: UUID
    session_type: str = Field(default="practice", min_length=1, max_length=50)


class LearningSessionResponse(BaseModel):
    id: UUID
    topic_id: UUID
    session_type: str
    status: str
    started_at: datetime


class QuestionResponse(BaseModel):
    id: UUID
    prompt: str
    question_type: str
    options: Optional[Any]
    expected_response_time_sec: Optional[int]
    difficulty_level: Optional[int]
    concept_title: str


class AttemptCreate(BaseModel):
    question_id: UUID
    response: str = Field(min_length=1, max_length=255)
    response_time_ms: int = Field(ge=0, le=86_400_000)
    confidence_level: Optional[int] = Field(default=None, ge=1, le=5)


class AttemptResponse(BaseModel):
    id: UUID
    question_id: UUID
    is_correct: bool
    explanation: Optional[str]
    session_complete: bool


def _require_active_session(
    db: DBSession, session_id: UUID, student_id: UUID
) -> LearningSession:
    learning_session = (
        db.query(LearningSession)
        .filter(
            LearningSession.id == session_id,
            LearningSession.student_id == student_id,
        )
        .first()
    )
    if learning_session is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Learning session not found",
        )
    if learning_session.status != "in_progress":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Learning session is already complete",
        )
    return learning_session


@router.get("/paths", response_model=list[LearningPath])
async def list_learning_paths(
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
) -> list[dict[str, Any]]:
    topics = db.query(Topic).order_by(Topic.order_index, Topic.title).all()
    paths = []
    for topic in topics:
        concept_count = (
            db.query(func.count(Concept.id))
            .filter(Concept.topic_id == topic.id)
            .scalar()
        ) or 0
        question_count = (
            db.query(func.count(Question.id))
            .filter(Question.topic_id == topic.id)
            .scalar()
        ) or 0
        answered_count = (
            db.query(func.count(Attempt.id))
            .filter(
                Attempt.student_id == current_user.id,
                Attempt.question_id.in_(
                    db.query(Question.id).filter(Question.topic_id == topic.id)
                ),
            )
            .scalar()
        ) or 0
        correct_count = (
            db.query(func.count(Attempt.id))
            .filter(
                Attempt.student_id == current_user.id,
                Attempt.is_correct.is_(True),
                Attempt.question_id.in_(
                    db.query(Question.id).filter(Question.topic_id == topic.id)
                ),
            )
            .scalar()
        ) or 0
        paths.append(
            {
                "id": topic.id,
                "title": topic.title,
                "description": topic.description,
                "level": topic.level,
                "concept_count": concept_count,
                "question_count": question_count,
                "answered_count": answered_count,
                "correct_count": correct_count,
            }
        )
    return paths


@router.post(
    "/sessions",
    response_model=LearningSessionResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_learning_session(
    session_data: SessionCreate,
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
) -> LearningSession:
    topic = db.query(Topic).filter(Topic.id == session_data.topic_id).first()
    if topic is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Learning path not found"
        )
    has_questions = (
        db.query(Question.id).filter(Question.topic_id == topic.id).first()
        is not None
    )
    if not has_questions:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This learning path does not have any assessments yet",
        )

    learning_session = LearningSession(
        student_id=current_user.id,
        topic_id=topic.id,
        session_type=session_data.session_type,
    )
    db.add(learning_session)
    db.commit()
    db.refresh(learning_session)
    return learning_session


@router.get(
    "/sessions/{session_id}/questions/next", response_model=QuestionResponse
)
async def get_next_question(
    session_id: UUID,
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
) -> dict[str, Any]:
    learning_session = _require_active_session(db, session_id, current_user.id)
    question = (
        db.query(Question)
        .join(Concept, Question.concept_id == Concept.id)
        .filter(
            Question.topic_id == learning_session.topic_id,
            ~db.query(Attempt.id)
            .filter(
                Attempt.session_id == learning_session.id,
                Attempt.question_id == Question.id,
            )
            .exists(),
        )
        .order_by(Question.created_at, Question.id)
        .first()
    )
    if question is None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="No unanswered questions remain in this session",
        )
    return {
        "id": question.id,
        "prompt": question.prompt,
        "question_type": question.question_type,
        "options": question.options,
        "expected_response_time_sec": question.expected_response_time_sec,
        "difficulty_level": question.difficulty_level,
        "concept_title": question.concept.title,
    }


@router.post(
    "/sessions/{session_id}/attempts",
    response_model=AttemptResponse,
    status_code=status.HTTP_201_CREATED,
)
async def submit_attempt(
    session_id: UUID,
    attempt_data: AttemptCreate,
    current_user: User = Depends(get_current_user),
    db: DBSession = Depends(get_db),
) -> dict[str, Any]:
    learning_session = _require_active_session(db, session_id, current_user.id)
    question = (
        db.query(Question)
        .filter(
            Question.id == attempt_data.question_id,
            Question.topic_id == learning_session.topic_id,
        )
        .first()
    )
    if question is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Question not found in this learning path",
        )

    already_answered = (
        db.query(Attempt.id)
        .filter(
            Attempt.session_id == learning_session.id,
            Attempt.question_id == question.id,
        )
        .first()
    )
    if already_answered:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This question has already been answered in this session",
        )

    attempt = Attempt(
        session_id=learning_session.id,
        question_id=question.id,
        concept_id=question.concept_id,
        student_id=current_user.id,
        response_given=attempt_data.response.strip(),
        is_correct=(
            attempt_data.response.strip().casefold()
            == question.correct_answer.strip().casefold()
        ),
        response_time_ms=attempt_data.response_time_ms,
        attempt_number=1,
        confidence_level=attempt_data.confidence_level,
    )
    db.add(attempt)
    db.flush()

    has_unanswered = (
        db.query(Question.id)
        .filter(
            Question.topic_id == learning_session.topic_id,
            ~db.query(Attempt.id)
            .filter(
                Attempt.session_id == learning_session.id,
                Attempt.question_id == Question.id,
            )
            .exists(),
        )
        .first()
        is not None
    )
    if not has_unanswered:
        learning_session.status = "completed"
        learning_session.ended_at = datetime.utcnow()
    db.commit()
    db.refresh(attempt)

    return {
        "id": attempt.id,
        "question_id": question.id,
        "is_correct": attempt.is_correct,
        "explanation": question.explanation,
        "session_complete": not has_unanswered,
    }
