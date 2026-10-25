from sqlalchemy import func, select

from backend.database import ChatRecord, Database, ReviewRecord
from backend.schemas import ChatTurn, HistoryResponse, ReviewResponse, ReviewSummary


class ReviewRepository:
    def __init__(self, database: Database):
        self.database = database

    def save(self, review: ReviewResponse) -> ReviewResponse:
        with self.database.session() as session:
            session.add(
                ReviewRecord(
                    id=review.id,
                    filename=review.filename,
                    content_hash=review.content_hash,
                    payload=review.model_dump(mode="json"),
                )
            )
        return review

    def get(self, review_id: str) -> ReviewResponse:
        with self.database.session() as session:
            record = session.get(ReviewRecord, review_id)
            if record is None:
                raise KeyError("Review not found.")
            return ReviewResponse.model_validate(record.payload)

    def history(
        self, limit: int = 50, offset: int = 0, filename: str | None = None
    ) -> HistoryResponse:
        query = select(ReviewRecord)
        count = select(func.count()).select_from(ReviewRecord)
        if filename:
            query = query.where(ReviewRecord.filename == filename)
            count = count.where(ReviewRecord.filename == filename)
        with self.database.session() as session:
            records = session.scalars(
                query.order_by(ReviewRecord.created_at.desc(), ReviewRecord.id.desc())
                .offset(offset)
                .limit(limit)
            ).all()
            summaries = []
            for record in records:
                data = record.payload
                summaries.append(
                    ReviewSummary(
                        id=record.id,
                        created_at=data["created_at"],
                        filename=record.filename,
                        language=data["language"],
                        score=data["score"],
                        origin=data["origin"],
                        finding_count=len(data["findings"]),
                        content_hash=record.content_hash,
                        high_count=sum(
                            f["severity"] in ("high", "critical")
                            for f in data["findings"]
                        ),
                    )
                )
            return HistoryResponse(reviews=summaries, total=session.scalar(count) or 0)

    def chat_history(self, review_id: str) -> list[ChatTurn]:
        self.get(review_id)
        with self.database.session() as session:
            records = session.scalars(
                select(ChatRecord)
                .where(ChatRecord.review_id == review_id)
                .order_by(ChatRecord.id.desc())
                .limit(20)
            ).all()
            return [
                ChatTurn(
                    question=r.question,
                    answer=r.answer,
                    created_at=r.created_at.isoformat(),
                )
                for r in reversed(records)
            ]

    def add_chat(self, review_id: str, question: str, answer: str) -> ChatTurn:
        self.get(review_id)
        with self.database.session() as session:
            record = ChatRecord(review_id=review_id, question=question, answer=answer)
            session.add(record)
            session.flush()
            return ChatTurn(
                question=question,
                answer=answer,
                created_at=record.created_at.isoformat(),
            )
