import io
import secrets
from functools import wraps
from flask import Blueprint, render_template, request, redirect, url_for, flash, session, abort, send_file
from sqlalchemy import func
from .models import db, User, Paper, Review

main_bp = Blueprint("main", __name__)


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            flash("Please sign in to continue.", "error")
            return redirect(url_for("auth.login", next=request.path))
        return view(*args, **kwargs)
    return wrapped


def role_required(*roles):
    def decorator(view):
        @wraps(view)
        @login_required
        def wrapped(*args, **kwargs):
            user = db.session.get(User, session.get("user_id"))
            if not user or user.role not in roles:
                abort(403)
            return view(*args, **kwargs)
        return wrapped
    return decorator


def make_code():
    return "CMS-" + secrets.token_hex(3).upper()


@main_bp.get("/")
def index():
    return render_template("index.html")


@main_bp.get("/dashboard")
@login_required
def dashboard():
    user = db.session.get(User, session["user_id"])
    if user.role == "admin":
        papers = Paper.query.order_by(Paper.created_at.desc()).all()
        stats = {
            "total": Paper.query.count(),
            "pending": Paper.query.filter_by(verification_status="Pending").count(),
            "verified": Paper.query.filter_by(verification_status="Verified").count(),
            "published": Paper.query.filter_by(published=True).count(),
        }
        judges = User.query.filter_by(role="judge").order_by(User.name).all()
        return render_template("admin_dashboard.html", papers=papers, stats=stats, judges=judges)
    if user.role == "judge":
        papers = (Paper.query.filter_by(verification_status="Verified", published=False)
                  .order_by(Paper.created_at.desc()).all())
        reviewed_ids = {r.paper_id for r in Review.query.filter_by(judge_id=user.id).all()}
        return render_template("judge_dashboard.html", papers=papers, reviewed_ids=reviewed_ids)
    papers = Paper.query.filter_by(participant_id=user.id).order_by(Paper.created_at.desc()).all()
    return render_template("participant_dashboard.html", papers=papers)


@main_bp.route("/submit", methods=["GET", "POST"])
@role_required("participant")
def submit_paper():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        abstract = request.form.get("abstract", "").strip()
        subject = request.form.get("subject", "").strip()
        upload = request.files.get("paper_file")
        if not all([title, abstract, subject, upload]):
            flash("Complete every field and attach your paper PDF.", "error")
        elif len(abstract) < 40:
            flash("Please provide an abstract of at least 40 characters.", "error")
        elif not upload.filename or not upload.filename.lower().endswith(".pdf"):
            flash("Only PDF files are accepted.", "error")
        else:
            content = upload.read()
            if not content.startswith(b"%PDF"):
                flash("The uploaded file does not appear to be a valid PDF.", "error")
            elif len(content) > 8 * 1024 * 1024:
                flash("The PDF must be 8 MB or smaller.", "error")
            else:
                paper = Paper(
                    paper_code=make_code(), title=title, abstract=abstract,
                    subject=subject, file_name=upload.filename[:255],
                    file_data=content, participant_id=session["user_id"]
                )
                db.session.add(paper)
                db.session.commit()
                flash(f"Paper submitted successfully. Your reference is {paper.paper_code}.", "success")
                return redirect(url_for("main.dashboard"))
    return render_template("submit.html")


@main_bp.get("/paper/<int:paper_id>/download")
@login_required
def download_paper(paper_id):
    paper = db.get_or_404(Paper, paper_id)
    user = db.session.get(User, session["user_id"])
    allowed = user.role == "admin" or paper.participant_id == user.id
    if user.role == "judge" and paper.verification_status == "Verified":
        allowed = True
    if not allowed:
        abort(403)
    return send_file(io.BytesIO(paper.file_data), mimetype="application/pdf",
                     as_attachment=True, download_name=paper.file_name)


@main_bp.post("/admin/paper/<int:paper_id>/verify")
@role_required("admin")
def verify_paper(paper_id):
    paper = db.get_or_404(Paper, paper_id)
    action = request.form.get("action")
    note = request.form.get("note", "").strip()
    if paper.published:
        flash("Published submissions cannot be changed.", "error")
    elif action in ("Verified", "Rejected"):
        paper.verification_status = action
        paper.admin_note = note or None
        db.session.commit()
        flash(f"{paper.paper_code} marked as {action.lower()}.", "success")
    else:
        flash("Invalid verification action.", "error")
    return redirect(url_for("main.dashboard"))


@main_bp.post("/admin/judge/create")
@role_required("admin")
def create_judge():
    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")
    if not all([name, email, password]) or len(password) < 8:
        flash("Enter a name, email and password of at least 8 characters.", "error")
    elif User.query.filter(func.lower(User.email) == email).first():
        flash("That email address is already registered.", "error")
    else:
        judge = User(name=name, email=email, role="judge")
        judge.set_password(password)
        db.session.add(judge)
        db.session.commit()
        flash(f"Judge account created for {name}. Share the login credentials securely.", "success")
    return redirect(url_for("main.dashboard"))


@main_bp.route("/judge/paper/<int:paper_id>/review", methods=["GET", "POST"])
@role_required("judge")
def review_paper(paper_id):
    paper = db.get_or_404(Paper, paper_id)
    if paper.verification_status != "Verified" or paper.published:
        abort(403)
    judge_id = session["user_id"]
    review = Review.query.filter_by(paper_id=paper.id, judge_id=judge_id).first()
    if request.method == "POST":
        try:
            score = int(request.form.get("score", ""))
        except ValueError:
            score = -1
        feedback = request.form.get("feedback", "").strip()
        if not 0 <= score <= 100 or len(feedback) < 10:
            flash("Enter a score from 0 to 100 and feedback of at least 10 characters.", "error")
        else:
            if not review:
                review = Review(paper_id=paper.id, judge_id=judge_id, score=score, feedback=feedback)
                db.session.add(review)
            else:
                review.score, review.feedback = score, feedback
            db.session.commit()
            flash("Your evaluation has been saved.", "success")
            return redirect(url_for("main.dashboard"))
    return render_template("review.html", paper=paper, review=review)


@main_bp.post("/admin/paper/<int:paper_id>/publish")
@role_required("admin")
def publish_result(paper_id):
    paper = db.get_or_404(Paper, paper_id)
    result = request.form.get("result")
    if paper.verification_status != "Verified":
        flash("Only verified papers can receive a final decision.", "error")
    elif paper.review_count == 0:
        flash("At least one judge review is required before publishing.", "error")
    elif result not in ("Selected", "Average", "Rejected"):
        flash("Choose a valid result.", "error")
    else:
        paper.result_status = result
        paper.published = True
        db.session.commit()
        flash(f"Final result for {paper.paper_code} has been published.", "success")
    return redirect(url_for("main.dashboard"))


@main_bp.get("/paper/<int:paper_id>")
@login_required
def paper_detail(paper_id):
    paper = db.get_or_404(Paper, paper_id)
    user = db.session.get(User, session["user_id"])
    if user.role == "participant" and paper.participant_id != user.id:
        abort(403)
    if user.role == "judge" and paper.verification_status != "Verified":
        abort(403)
    reviews = Review.query.filter_by(paper_id=paper.id).order_by(Review.created_at.desc()).all()
    return render_template("paper_detail.html", paper=paper, reviews=reviews)
