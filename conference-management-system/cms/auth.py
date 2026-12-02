from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from sqlalchemy import func
from .models import db, User

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        institution = request.form.get("institution", "").strip()
        department = request.form.get("department", "").strip()
        phone = request.form.get("phone", "").strip()

        if not all([name, email, password]):
            flash("Name, email and password are required.", "error")
        elif len(password) < 8:
            flash("Use a password with at least 8 characters.", "error")
        elif User.query.filter(func.lower(User.email) == email).first():
            flash("An account with this email already exists.", "error")
        else:
            user = User(
                name=name, email=email, role="participant",
                institution=institution, department=department, phone=phone
            )
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            session.clear()
            session["user_id"] = user.id
            flash("Your participant account has been created.", "success")
            return redirect(url_for("main.dashboard"))
    return render_template("register.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = User.query.filter(func.lower(User.email) == email).first()
        if user and user.check_password(password):
            session.clear()
            session["user_id"] = user.id
            flash(f"Welcome back, {user.name.split()[0]}.", "success")
            return redirect(url_for("main.dashboard"))
        flash("Invalid email or password.", "error")
    return render_template("login.html")


@auth_bp.post("/logout")
def logout():
    session.clear()
    flash("You have been signed out.", "success")
    return redirect(url_for("main.index"))
