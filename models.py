from datetime import datetime, timezone
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()


def utc_now():
    return datetime.now(timezone.utc)


class User(db.Model):
    """Registered user account."""

    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(180), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=utc_now, nullable=False)

    analyses = db.relationship(
        "Analysis",
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="dynamic",
        order_by="Analysis.created_at.desc()",
    )

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(
            password, method="pbkdf2:sha256", salt_length=16
        )

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }

    def __repr__(self) -> str:
        return f"<User {self.id}: {self.email}>"


class Analysis(db.Model):
    """Saved resume vs job description NLP analysis result.

    Note: Intentionally stores only derived matching metrics and skill lists,
    avoiding persistent storage of raw resume files or sensitive personal data.
    """

    __tablename__ = "analyses"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    job_title = db.Column(db.String(180), nullable=False)
    company_name = db.Column(db.String(180), nullable=False)
    similarity_score = db.Column(db.Float, nullable=False)
    skill_match_rate = db.Column(db.Float, nullable=False, default=0.0)

    matching_skills = db.Column(db.JSON, nullable=False, default=list)
    missing_skills = db.Column(db.JSON, nullable=False, default=list)
    additional_skills = db.Column(db.JSON, nullable=False, default=list)

    # Non-sensitive metadata for rich history view
    resume_filename = db.Column(db.String(255), nullable=True)
    extraction_status = db.Column(db.String(40), nullable=False, default="success")
    resume_word_count = db.Column(db.Integer, nullable=False, default=0)
    jd_word_count = db.Column(db.Integer, nullable=False, default=0)
    page_count = db.Column(db.Integer, nullable=False, default=1)
    top_matching_terms = db.Column(db.JSON, nullable=False, default=list)
    top_missing_terms = db.Column(db.JSON, nullable=False, default=list)
    recommendations = db.Column(db.JSON, nullable=False, default=list)

    created_at = db.Column(db.DateTime, default=utc_now, nullable=False, index=True)

    user = db.relationship("User", back_populates="analyses")

    @property
    def alignment_label(self) -> str:
        if self.similarity_score >= 70:
            return "Strong Textual Alignment"
        if self.similarity_score >= 45:
            return "Moderate Textual Alignment"
        if self.similarity_score >= 25:
            return "Low Textual Alignment"
        return "Very Low Textual Alignment"

    @property
    def alignment_badge_class(self) -> str:
        if self.similarity_score >= 70:
            return "score-strong"
        if self.similarity_score >= 45:
            return "score-moderate"
        if self.similarity_score >= 25:
            return "score-low"
        return "score-very-low"

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "job_title": self.job_title,
            "company_name": self.company_name,
            "similarity_score": round(self.similarity_score, 2),
            "skill_match_rate": round(self.skill_match_rate, 2),
            "matching_skills": self.matching_skills or [],
            "missing_skills": self.missing_skills or [],
            "additional_skills": self.additional_skills or [],
            "resume_filename": self.resume_filename,
            "extraction_status": self.extraction_status,
            "resume_word_count": self.resume_word_count,
            "jd_word_count": self.jd_word_count,
            "page_count": self.page_count,
            "top_matching_terms": self.top_matching_terms or [],
            "top_missing_terms": self.top_missing_terms or [],
            "recommendations": self.recommendations or [],
            "alignment_label": self.alignment_label,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }

    def __repr__(self) -> str:
        return f"<Analysis {self.id}: {self.job_title} ({self.similarity_score:.1f}%)>"
