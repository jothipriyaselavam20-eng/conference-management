from datetime import datetime, timezone
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()


def utcnow():
    return datetime.now(timezone.utc)


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(180), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="participant")
    institution = db.Column(db.String(180))
    department = db.Column(db.String(120))
    phone = db.Column(db.String(30))
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)

    papers = db.relationship("Paper", back_populates="participant", cascade="all, delete-orphan")
    reviews = db.relationship("Review", back_populates="judge", cascade="all, delete-orphan")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Paper(db.Model):
    __tablename__ = "papers"

    id = db.Column(db.Integer, primary_key=True)
    paper_code = db.Column(db.String(24), unique=True, nullable=False, index=True)
    title = db.Column(db.String(220), nullable=False)
    abstract = db.Column(db.Text, nullable=False)
    subject = db.Column(db.String(100), nullable=False)
    file_name = db.Column(db.String(255), nullable=False)
    file_data = db.Column(db.LargeBinary, nullable=False)
    participant_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    verification_status = db.Column(db.String(20), default="Pending", nullable=False)
    result_status = db.Column(db.String(20), default="Pending", nullable=False)
    admin_note = db.Column(db.Text)
    published = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = db.Column(db.DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    participant = db.relationship("User", back_populates="papers")
    reviews = db.relationship("Review", back_populates="paper", cascade="all, delete-orphan")

    @property
    def average_score(self):
        scores = [review.score for review in self.reviews if review.score is not None]
        return round(sum(scores) / len(scores), 1) if scores else None

    @property
    def review_count(self):
        return len([review for review in self.reviews if review.score is not None])


class Review(db.Model):
    __tablename__ = "reviews"
    __table_args__ = (db.UniqueConstraint("paper_id", "judge_id", name="unique_judge_paper_review"),)

    id = db.Column(db.Integer, primary_key=True)
    paper_id = db.Column(db.Integer, db.ForeignKey("papers.id"), nullable=False)
    judge_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    score = db.Column(db.Integer, nullable=False)
    feedback = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = db.Column(db.DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    paper = db.relationship("Paper", back_populates="reviews")
    judge = db.relationship("User", back_populates="reviews")
