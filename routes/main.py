"""Main application routes: Landing page, Dashboard, and Health check."""

from flask import Blueprint, flash, g, jsonify, render_template
from sqlalchemy import func, text
from sqlalchemy.exc import SQLAlchemyError

from models import db, Analysis
from routes.auth import login_required
from nlp.skills_analyzer import get_supported_skills_summary

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def index():
    total_skills, grouped_skills = get_supported_skills_summary()
    return render_template(
        "index.html",
        total_skills=total_skills,
        grouped_skills=grouped_skills,
    )


@main_bp.route("/dashboard")
@login_required
def dashboard():
    try:
        recent_analyses = (
            Analysis.query.filter_by(user_id=g.user.id)
            .order_by(Analysis.created_at.desc())
            .limit(6)
            .all()
        )

        stats_row = (
            db.session.query(
                func.count(Analysis.id),
                func.avg(Analysis.similarity_score),
                func.max(Analysis.similarity_score),
                func.avg(Analysis.skill_match_rate),
            )
            .filter(Analysis.user_id == g.user.id)
            .first()
        )

        total_analyses = int(stats_row[0] or 0)
        avg_score = round(float(stats_row[1] or 0.0), 1)
        best_score = round(float(stats_row[2] or 0.0), 1)
        avg_skill_rate = round(float(stats_row[3] or 0.0), 1)

        # Aggregate most common missing skills across user's own analyses
        all_user_analyses = (
            Analysis.query.filter_by(user_id=g.user.id)
            .order_by(Analysis.created_at.desc())
            .limit(30)
            .all()
        )
        missing_counter: dict[str, int] = {}
        for item in all_user_analyses:
            for skill in (item.missing_skills or []):
                missing_counter[skill] = missing_counter.get(skill, 0) + 1
        top_gaps = sorted(missing_counter.items(), key=lambda x: x[1], reverse=True)[:8]

        # Prepare chart trend data (oldest -> newest)
        trend_records = list(reversed(all_user_analyses[:10]))
        trend_labels = [
            f"{a.job_title[:16]}…" if len(a.job_title) > 16 else a.job_title
            for a in trend_records
        ]
        trend_scores = [round(a.similarity_score, 1) for a in trend_records]
        trend_skills = [round(a.skill_match_rate, 1) for a in trend_records]

        return render_template(
            "dashboard.html",
            recent_analyses=recent_analyses,
            total_analyses=total_analyses,
            avg_score=avg_score,
            best_score=best_score,
            avg_skill_rate=avg_skill_rate,
            top_gaps=top_gaps,
            trend_labels=trend_labels,
            trend_scores=trend_scores,
            trend_skills=trend_skills,
        )
    except SQLAlchemyError:
        db.session.rollback()
        flash("Could not load dashboard metrics due to a database error.", "danger")
        return render_template(
            "dashboard.html",
            recent_analyses=[],
            total_analyses=0,
            avg_score=0.0,
            best_score=0.0,
            avg_skill_rate=0.0,
            top_gaps=[],
            trend_labels=[],
            trend_scores=[],
            trend_skills=[],
        ), 503


@main_bp.route("/health")
def health():
    db_ok = False
    try:
        db.session.execute(text("SELECT 1"))
        db_ok = True
    except SQLAlchemyError:
        db_ok = False
    status_code = 200 if db_ok else 503
    return jsonify({"status": "ok" if db_ok else "degraded", "database_connected": db_ok}), status_code
