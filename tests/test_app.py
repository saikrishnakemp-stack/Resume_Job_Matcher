"""Automated test suite for AI Resume-Job Description Matcher."""

import io
import os
import sys
import tempfile
import unittest
from unittest.mock import patch

import pymupdf  # PyMuPDF
from sqlalchemy.exc import OperationalError

# Ensure project root is importable
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from app import create_app
from models import db, User, Analysis
from nlp.text_preprocessor import preprocess_text, tokenize_text
from nlp.skills_analyzer import analyze_skills, extract_skills
from nlp.matcher import compute_match_analysis
from services.pdf_extractor import extract_text_from_pdf


def create_pdf_bytes(text: str) -> bytes:
    """Create a real text-based PDF in memory using PyMuPDF."""
    doc = pymupdf.open()
    page = doc.new_page()
    rect = pymupdf.Rect(50, 50, 550, 780)
    page.insert_textbox(rect, text, fontsize=11)
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


def create_blank_pdf_bytes() -> bytes:
    """Create a PDF with no selectable text (simulating a scanned/empty PDF)."""
    doc = pymupdf.open()
    doc.new_page()
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


class NLPModuleTests(unittest.TestCase):
    """Test NLP preprocessing, skills analysis, and TF-IDF cosine matching."""

    def test_tokenizer_preserves_tech_symbols_and_removes_stopwords(self):
        text = "We are looking for a developer skilled in C++, Node.js, CI/CD, and Python!"
        tokens = tokenize_text(text)
        self.assertIn("c++", tokens)
        self.assertIn("node.js", tokens)
        self.assertIn("ci/cd", tokens)
        self.assertIn("python", tokens)
        self.assertNotIn("the", tokens)
        self.assertNotIn("are", tokens)

    def test_skills_extraction_boundary_accuracy(self):
        # JavaScript must NOT falsely match Java; C++ must NOT falsely match C unless standalone
        text = "Experienced in JavaScript, React, C++, HTML, CSS, Git, and Natural Language Processing."
        skills = extract_skills(text)
        self.assertIn("JavaScript", skills)
        self.assertNotIn("Java", skills)
        self.assertIn("C++", skills)
        self.assertNotIn("C", skills)
        self.assertIn("NLP", skills)
        self.assertIn("React", skills)
        self.assertIn("Git", skills)

    def test_skills_extraction_standalone_c_and_java(self):
        text = "Languages: C, C++, Java, Python, SQL, DBMS, Operating Systems, Computer Networks."
        skills = extract_skills(text)
        for expected in ["C", "C++", "Java", "Python", "SQL", "DBMS", "Operating Systems", "Computer Networks"]:
            self.assertIn(expected, skills)

    def test_skills_analysis_matching_missing_additional(self):
        resume = "Skills: Python, Flask, SQL, MySQL, HTML, CSS, Git, React, MongoDB."
        jd = "Required: Python, Flask, MySQL, Docker, AWS, Data Structures, Algorithms."
        result = analyze_skills(resume, jd)

        self.assertEqual(result["matching_skills"], ["Flask", "MySQL", "Python"])
        self.assertEqual(result["missing_skills"], ["Algorithms", "AWS", "Data Structures", "Docker"])
        self.assertIn("React", result["additional_skills"])
        self.assertIn("MongoDB", result["additional_skills"])
        self.assertAlmostEqual(result["skill_match_rate"], round(3 / 7 * 100, 2), places=1)

    def test_tfidf_matching_scores_sensibly(self):
        jd = (
            "Seeking a Python Backend Engineer with experience in Flask, SQL, MySQL, REST API, "
            "NLP, Machine Learning, scikit-learn, Git, Data Structures, and Algorithms."
        )
        strong_resume = (
            "Software Engineer specializing in Python, Flask, MySQL, SQL, REST API design, "
            "NLP pipelines, Machine Learning models with scikit-learn, Git version control, "
            "Data Structures, and Algorithms. Built production Flask web applications backed by MySQL."
        )
        unrelated_resume = (
            "Pastry chef and culinary supervisor experienced in artisan bread baking, menu costing, "
            "kitchen sanitation, inventory scheduling, hospitality leadership, and event catering."
        )

        strong_match = compute_match_analysis(strong_resume, jd)
        weak_match = compute_match_analysis(unrelated_resume, jd)

        self.assertGreater(strong_match["similarity_score"], 30.0)
        self.assertLess(weak_match["similarity_score"], 10.0)
        self.assertGreater(strong_match["similarity_score"], weak_match["similarity_score"])
        self.assertTrue(len(strong_match["top_matching_terms"]) > 0)
        self.assertTrue(len(weak_match["skills"]["missing_skills"]) >= 5)
        self.assertIn("not represent", strong_match["disclaimer"].lower())


class PDFExtractionTests(unittest.TestCase):
    """Test PyMuPDF extraction on valid, scanned, and invalid files."""

    def test_valid_pdf_extraction(self):
        sample_text = (
            "Aarav Sharma\nPython Developer\n"
            "Experienced with Python, Flask, Django, MySQL, MongoDB, SQL, HTML, CSS, JavaScript, "
            "React, Git, Machine Learning, Deep Learning, NLP, Data Structures, and Algorithms."
        )
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
            f.write(create_pdf_bytes(sample_text))
            path = f.name
        try:
            result = extract_text_from_pdf(path)
            self.assertTrue(result.success)
            self.assertIn(result.status, ("success", "low_text"))
            self.assertIn("Python", result.text)
            self.assertGreater(result.word_count, 15)
        finally:
            os.remove(path)

    def test_scanned_blank_pdf_detection(self):
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
            f.write(create_blank_pdf_bytes())
            path = f.name
        try:
            result = extract_text_from_pdf(path)
            self.assertFalse(result.success)
            self.assertEqual(result.status, "scanned_warning")
            self.assertIn("OCR", result.message)
        finally:
            os.remove(path)

    def test_fake_pdf_rejected(self):
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as f:
            f.write(b"This is actually plain text pretending to be a PDF.")
            path = f.name
        try:
            result = extract_text_from_pdf(path)
            self.assertFalse(result.success)
            self.assertEqual(result.status, "error")
        finally:
            os.remove(path)


class FlaskFullStackTests(unittest.TestCase):
    """End-to-end integration tests for auth, upload, NLP analysis, history, and security."""

    def setUp(self):
        self.app = create_app("testing")
        self.client = self.app.test_client()
        self.app_ctx = self.app.app_context()
        self.app_ctx.push()
        db.create_all()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_ctx.pop()

    def register_user(self, name="Alice Tester", email="alice@example.com", password="Password123!"):
        return self.client.post(
            "/register",
            data={
                "name": name,
                "email": email,
                "password": password,
                "confirm_password": password,
            },
            follow_redirects=True,
        )

    def login_user(self, email="alice@example.com", password="Password123!"):
        return self.client.post(
            "/login",
            data={"email": email, "password": password},
            follow_redirects=True,
        )

    def logout_user(self):
        return self.client.post("/logout", follow_redirects=True)

    def test_landing_and_health(self):
        res = self.client.get("/")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Resu", res.data)

        health = self.client.get("/health")
        self.assertEqual(health.status_code, 200)
        self.assertTrue(health.get_json()["database_connected"])

    def test_auth_lifecycle_and_validation(self):
        # Unauthenticated dashboard redirects to login
        res = self.client.get("/dashboard", follow_redirects=False)
        self.assertEqual(res.status_code, 302)
        self.assertIn("/login", res.headers["Location"])

        # Weak password rejected
        res = self.client.post(
            "/register",
            data={"name": "Alice", "email": "a@example.com", "password": "short", "confirm_password": "short"},
        )
        self.assertEqual(res.status_code, 400)

        # Register successfully
        res = self.register_user()
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Welcome", res.data)

        # Logout
        res = self.logout_user()
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"logged out", res.data.lower())

        # Duplicate email rejected
        res = self.client.post(
            "/register",
            data={
                "name": "Alice Two",
                "email": "alice@example.com",
                "password": "Password123!",
                "confirm_password": "Password123!",
            },
        )
        self.assertEqual(res.status_code, 409)

        # Wrong password rejected
        res = self.client.post("/login", data={"email": "alice@example.com", "password": "WrongPassword!"})
        self.assertEqual(res.status_code, 401)

        # Correct login succeeds
        res = self.login_user()
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Welcome back", res.data)

    def test_end_to_end_upload_preview_analyze_and_cleanup(self):
        self.register_user()

        resume_text = (
            "Alice Tester\nSoftware Engineer\n"
            "Summary: Final-year computer science student passionate about backend web development and NLP.\n"
            "Technical Skills: Python, Flask, Django, SQL, MySQL, HTML, CSS, JavaScript, Git, "
            "Machine Learning, NLP, Data Structures, Algorithms, DBMS, Operating Systems.\n"
            "Projects: Built an AI Resume Matcher web application using Flask, MySQL, scikit-learn TF-IDF, "
            "cosine similarity, NLTK, and PyMuPDF for PDF text extraction."
        )
        jd_text = (
            "We are hiring a Python & Flask Backend Developer. Required skills: Python, Flask, MySQL, "
            "SQL, REST API, Git, Docker, AWS, Data Structures, Algorithms, DBMS, and NLP experience "
            "building reliable scalable backend services."
        )

        # Test preview endpoint
        pdf_bytes = create_pdf_bytes(resume_text)
        preview = self.client.post(
            "/api/extract-preview",
            data={"resume": (io.BytesIO(pdf_bytes), "alice_resume.pdf")},
            content_type="multipart/form-data",
        )
        self.assertEqual(preview.status_code, 200)
        preview_json = preview.get_json()
        self.assertTrue(preview_json["success"])
        self.assertIn("Python", preview_json["text"])

        # Test full analysis submission
        res = self.client.post(
            "/analyze",
            data={
                "job_title": "Python Backend Developer",
                "company_name": "TechNova Labs",
                "job_description": jd_text,
                "resume": (io.BytesIO(pdf_bytes), "alice_resume.pdf"),
            },
            content_type="multipart/form-data",
        )
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Python Backend Developer", res.data)
        self.assertIn(b"TechNova Labs", res.data)
        self.assertIn(b"Docker", res.data)  # Missing skill should appear

        # Verify DB persistence
        analyses = Analysis.query.all()
        self.assertEqual(len(analyses), 1)
        record = analyses[0]
        self.assertGreater(record.similarity_score, 0)
        self.assertIn("Python", record.matching_skills)
        self.assertIn("Flask", record.matching_skills)
        self.assertIn("Docker", record.missing_skills)

        # Verify uploaded PDF was cleaned up (no .pdf left in uploads/)
        leftover_pdfs = [
            f for f in os.listdir(self.app.config["UPLOAD_FOLDER"]) if f.endswith(".pdf")
        ]
        self.assertEqual(leftover_pdfs, [])

        # Verify History search & sort
        hist = self.client.get("/history?q=TechNova&sort=highest")
        self.assertEqual(hist.status_code, 200)
        self.assertIn(b"Python Backend Developer", hist.data)

    def test_invalid_inputs_and_scanned_pdf(self):
        self.register_user()

        # Empty JD
        res = self.client.post(
            "/analyze",
            data={
                "job_title": "SWE",
                "company_name": "Corp",
                "job_description": "",
                "resume": (io.BytesIO(create_pdf_bytes("Python Flask SQL")), "r.pdf"),
            },
            content_type="multipart/form-data",
        )
        self.assertEqual(res.status_code, 400)

        # Invalid extension (.txt)
        res = self.client.post(
            "/analyze",
            data={
                "job_title": "SWE",
                "company_name": "Corp",
                "job_description": "A valid job description requiring Python, Flask, MySQL, and Git skills for backend development.",
                "resume": (io.BytesIO(b"hello world"), "resume.txt"),
            },
            content_type="multipart/form-data",
        )
        self.assertEqual(res.status_code, 400)

        # Scanned/blank PDF returns 422 with OCR explanation
        res = self.client.post(
            "/analyze",
            data={
                "job_title": "SWE",
                "company_name": "Corp",
                "job_description": "A valid job description requiring Python, Flask, MySQL, and Git skills for backend development.",
                "resume": (io.BytesIO(create_blank_pdf_bytes()), "scanned.pdf"),
            },
            content_type="multipart/form-data",
        )
        self.assertEqual(res.status_code, 422)
        self.assertIn(b"OCR", res.data)

    def test_multi_user_isolation(self):
        # User A creates an analysis
        self.register_user(name="User A", email="usera@example.com")
        resume_pdf = create_pdf_bytes(
            "User A Resume\nSoftware Developer\n"
            "Experienced with Python, Flask, MySQL, SQL, HTML, CSS, Git, Data Structures, Algorithms, "
            "and building full-stack web applications with REST APIs and relational databases."
        )
        jd_text = (
            "Software Engineer role requiring Python, Flask, MySQL, Git, REST API, and Data Structures "
            "for developing maintainable web applications."
        )
        self.client.post(
            "/analyze",
            data={
                "job_title": "User A Private Role",
                "company_name": "SecretCorp",
                "job_description": jd_text,
                "resume": (io.BytesIO(resume_pdf), "usera.pdf"),
            },
            content_type="multipart/form-data",
        )
        analysis_a = Analysis.query.first()
        self.assertIsNotNone(analysis_a)
        self.logout_user()

        # User B registers and tries to view / API-fetch / delete User A's record
        self.register_user(name="User B", email="userb@example.com")

        hist_b = self.client.get("/history")
        self.assertNotIn(b"User A Private Role", hist_b.data)

        view_res = self.client.get(f"/results/{analysis_a.id}", follow_redirects=True)
        self.assertIn(b"not found", view_res.data.lower())

        api_res = self.client.get(f"/api/analyses/{analysis_a.id}")
        self.assertEqual(api_res.status_code, 404)

        self.client.post(f"/history/{analysis_a.id}/delete", follow_redirects=True)
        # User A's record MUST still exist
        self.assertIsNotNone(db.session.get(Analysis, analysis_a.id))

    def test_database_connection_failure_handled_gracefully(self):
        with patch.object(db.session, "execute", side_effect=OperationalError("stmt", {}, Exception("down"))):
            res = self.client.get("/health")
            self.assertEqual(res.status_code, 503)
            self.assertFalse(res.get_json()["database_connected"])

        with patch("routes.auth.User") as mock_user:
            mock_user.query.filter_by.side_effect = OperationalError("stmt", {}, Exception("down"))
            res = self.client.post(
                "/login",
                data={"email": "alice@example.com", "password": "Password123!"},
            )
            self.assertEqual(res.status_code, 503)
            self.assertIn(b"database", res.data.lower())


if __name__ == "__main__":
    unittest.main()
