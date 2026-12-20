"""Resume upload, NLP matching analysis, results view, and history routes."""

from flask import (
    Blueprint,
    current_app,
    flash,
    g,
    jsonify,
    redirect,
    render_template,
    request,
    url_for,
)
from sqlalchemy import or_
from sqlalchemy.exc import SQLAlchemyError

from models import db, Analysis
from routes.auth import login_required
from services.file_service import validate_upload, temporary_pdf_upload
from services.pdf_extractor import extract_text_from_pdf
from services.recommendation_service import generate_recommendations
from nlp.matcher import compute_match_analysis, SCORE_DISCLAIMER
from nlp.skills_analyzer import analyze_skills, get_supported_skills_summary

analysis_bp = Blueprint("analysis", __name__)


@analysis_bp.route("/api/extract-preview", methods=["POST"])
@login_required
def extract_preview():
    """AJAX endpoint: Extract text from uploaded PDF for user review before matching.

    The uploaded PDF is stored only temporarily under a UUID name and deleted immediately.
    """
    pdf_file = request.files.get("resume")
    is_valid, err_msg, display_name = validate_upload(
        pdf_file,
        current_app.config["ALLOWED_EXTENSIONS"],
        current_app.config["MAX_CONTENT_LENGTH"],
    )
    if not is_valid:
        return jsonify({"success": False, "status": "error", "message": err_msg}), 400

    with temporary_pdf_upload(pdf_file, current_app.config["UPLOAD_FOLDER"]) as temp_path:
        result = extract_text_from_pdf(temp_path)

    return (
        jsonify(
            {
                "success": result.success,
                "status": result.status,
                "filename": display_name,
                "page_count": result.page_count,
                "word_count": result.word_count,
                "char_count": result.char_count,
                "text": result.text,
                "message": result.message,
            }
        ),
        200 if result.success else 422,
    )


@analysis_bp.route("/analyze", methods=["GET", "POST"])
@login_required
def analyze():
    total_skills, grouped_skills = get_supported_skills_summary()

    if request.method == "POST":
        job_title = (request.form.get("job_title") or "").strip()
        company_name = (request.form.get("company_name") or "").strip()
        job_description = (request.form.get("job_description") or "").strip()
        pdf_file = request.files.get("resume")

        form_data = {
            "job_title": job_title,
            "company_name": company_name,
            "job_description": job_description,
        }

        min_jd = current_app.config["MIN_JD_LENGTH"]
        max_jd = current_app.config["MAX_JD_LENGTH"]

        errors = []
        if not job_title or len(job_title) < 2 or len(job_title) > 180:
            errors.append("Please enter a valid Job Title (2–180 characters).")
        if not company_name or len(company_name) < 2 or len(company_name) > 180:
            errors.append("Please enter a valid Company Name (2–180 characters).")
        if not job_description:
            errors.append("Please paste a Job Description to compare against.")
        elif len(job_description) < min_jd:
            errors.append(
                f"Job Description is too short. Please provide at least {min_jd} characters for meaningful NLP analysis."
            )
        elif len(job_description) > max_jd:
            errors.append(
                f"Job Description exceeds the maximum allowed length of {max_jd:,} characters."
            )

        file_valid, file_err, display_name = validate_upload(
            pdf_file,
            current_app.config["ALLOWED_EXTENSIONS"],
            current_app.config["MAX_CONTENT_LENGTH"],
        )
        if not file_valid:
            errors.append(file_err)

        if errors:
            for err in errors:
                flash(err, "danger")
            return (
                render_template(
                    "analyze.html",
                    form_data=form_data,
                    total_skills=total_skills,
                    grouped_skills=grouped_skills,
                ),
                400,
            )

        # Securely extract text and immediately delete the temporary PDF
        with temporary_pdf_upload(pdf_file, current_app.config["UPLOAD_FOLDER"]) as temp_path:
            extraction = extract_text_from_pdf(temp_path)

        if not extraction.success:
            flash(extraction.message, "warning" if extraction.status == "scanned_warning" else "danger")
            return (
                render_template(
                    "analyze.html",
                    form_data=form_data,
                    total_skills=total_skills,
                    grouped_skills=grouped_skills,
                    extraction_error=extraction,
                ),
                422,
            )

        # Execute genuine NLP matching & skills analysis
        match_data = compute_match_analysis(extraction.text, job_description)
        skills_data = match_data["skills"]

        recommendations = generate_recommendations(
            similarity_score=match_data["similarity_score"],
            skills_result=skills_data,
            top_missing_terms=match_data["top_missing_terms"],
            resume_word_count=match_data["resume_word_count"],
            jd_word_count=match_data["jd_word_count"],
            extraction_status=extraction.status,
        )

        # Persist only non-sensitive derived analysis data in MySQL
        record = Analysis(
            user_id=g.user.id,
            job_title=job_title,
            company_name=company_name,
            similarity_score=match_data["similarity_score"],
            skill_match_rate=skills_data["skill_match_rate"],
            matching_skills=skills_data["matching_skills"],
            missing_skills=skills_data["missing_skills"],
            additional_skills=skills_data["additional_skills"],
            resume_filename=display_name,
            extraction_status=extraction.status,
            resume_word_count=match_data["resume_word_count"],
            jd_word_count=match_data["jd_word_count"],
            page_count=extraction.page_count,
            top_matching_terms=match_data["top_matching_terms"],
            top_missing_terms=match_data["top_missing_terms"],
            recommendations=recommendations,
        )

        try:
            db.session.add(record)
            db.session.commit()
        except SQLAlchemyError:
            db.session.rollback()
            flash(
                "Analysis completed, but could not be saved to the database. Please check MySQL connectivity.",
                "danger",
            )
            return render_template(
                "results.html",
                analysis=record,
                category_breakdown=skills_data["category_breakdown"],
                extracted_text=extraction.text,
                extraction_message=extraction.message,
                disclaimer=SCORE_DISCLAIMER,
                is_saved=False,
            ), 503

        flash("Resume analysis complete and saved to your history.", "success")
        return render_template(
            "results.html",
            analysis=record,
            category_breakdown=skills_data["category_breakdown"],
            extracted_text=extraction.text,
            extraction_message=extraction.message,
            disclaimer=SCORE_DISCLAIMER,
            is_saved=True,
        )

    return render_template(
        "analyze.html",
        form_data={},
        total_skills=total_skills,
        grouped_skills=grouped_skills,
    )


@analysis_bp.route("/results/<int:analysis_id>")
@login_required
def view_result(analysis_id: int):
    try:
        record = Analysis.query.filter_by(id=analysis_id, user_id=g.user.id).first()
    except SQLAlchemyError:
        db.session.rollback()
        flash("Database error while loading analysis record.", "danger")
        return redirect(url_for("analysis.history"))

    if record is None:
        flash("Analysis record not found or you do not have permission to view it.", "warning")
        return redirect(url_for("analysis.history"))

    # Rebuild category breakdown from saved skill lists for charts
    from nlp.skills_dictionary import get_skill_category_map, SKILLS_BY_CATEGORY

    category_map = get_skill_category_map()
    matching = record.matching_skills or []
    missing = record.missing_skills or []
    additional = record.additional_skills or []

    breakdown = []
    for category in SKILLS_BY_CATEGORY.keys():
        cat_match = sorted(s for s in matching if category_map.get(s) == category)
        cat_miss = sorted(s for s in missing if category_map.get(s) == category)
        cat_add = sorted(s for s in additional if category_map.get(s) == category)
        if cat_match or cat_miss or cat_add:
            breakdown.append(
                {
                    "category": category,
                    "required_count": len(cat_match) + len(cat_miss),
                    "matching_count": len(cat_match),
                    "missing_count": len(cat_miss),
                    "additional_count": len(cat_add),
                    "matching": cat_match,
                    "missing": cat_miss,
                    "additional": cat_add,
                }
            )

    return render_template(
        "results.html",
        analysis=record,
        category_breakdown=breakdown,
        extracted_text=None,
        extraction_message=None,
        disclaimer=SCORE_DISCLAIMER,
        is_saved=True,
    )


@analysis_bp.route("/history")
@login_required
def history():
    search_query = (request.args.get("q") or "").strip()
    sort_by = (request.args.get("sort") or "newest").strip()

    try:
        query = Analysis.query.filter_by(user_id=g.user.id)

        if search_query:
            like_term = f"%{search_query}%"
            query = query.filter(
                or_(
                    Analysis.job_title.ilike(like_term),
                    Analysis.company_name.ilike(like_term),
                )
            )

        if sort_by == "highest":
            query = query.order_by(Analysis.similarity_score.desc())
        elif sort_by == "lowest":
            query = query.order_by(Analysis.similarity_score.asc())
        elif sort_by == "oldest":
            query = query.order_by(Analysis.created_at.asc())
        else:
            query = query.order_by(Analysis.created_at.desc())

        analyses = query.all()
    except SQLAlchemyError:
        db.session.rollback()
        flash("Unable to load analysis history due to a database error.", "danger")
        analyses = []

    return render_template(
        "history.html",
        analyses=analyses,
        search_query=search_query,
        sort_by=sort_by,
    )


@analysis_bp.route("/history/<int:analysis_id>/delete", methods=["POST"])
@login_required
def delete_analysis(analysis_id: int):
    try:
        record = Analysis.query.filter_by(id=analysis_id, user_id=g.user.id).first()
        if record is None:
            flash("Analysis record not found or unauthorized.", "warning")
            return redirect(url_for("analysis.history"))

        db.session.delete(record)
        db.session.commit()
        flash("Analysis record deleted successfully.", "success")
    except SQLAlchemyError:
        db.session.rollback()
        flash("Failed to delete the analysis record. Please try again.", "danger")

    next_target = request.form.get("next")
    if next_target == "dashboard":
        return redirect(url_for("main.dashboard"))
    return redirect(url_for("analysis.history"))


@analysis_bp.route("/api/analyses/<int:analysis_id>", methods=["GET"])
@login_required
def api_get_analysis(analysis_id: int):
    """Protected JSON endpoint returning a single user-owned analysis record."""
    try:
        record = Analysis.query.filter_by(id=analysis_id, user_id=g.user.id).first()
    except SQLAlchemyError:
        return jsonify({"error": "Database unavailable"}), 503

    if record is None:
        return jsonify({"error": "Analysis not found"}), 404
    return jsonify(record.to_dict()), 200
