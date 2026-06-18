from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()

class User(db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    role = db.Column(db.String(50), default='Educator') # Educator, Admin

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        return {
            "id": self.id,
            "username": self.username,
            "name": self.name,
            "role": self.role
        }


class Student(db.Model):
    __tablename__ = 'students'
    
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.String(20), unique=True, nullable=False, index=True)
    name = db.Column(db.String(100), nullable=False)
    department = db.Column(db.String(100), nullable=False)
    year = db.Column(db.Integer, nullable=False)
    
    # Core Metrics
    attendance_percentage = db.Column(db.Float, nullable=False)
    assignment_score = db.Column(db.Float, nullable=False)
    internal_marks = db.Column(db.Float, nullable=False)
    semester_marks = db.Column(db.Float, nullable=False)
    study_hours = db.Column(db.Float, nullable=False)
    participation_score = db.Column(db.Float, nullable=False)
    
    # Target / Labels / Predictions
    final_grade = db.Column(db.String(5), nullable=False)
    risk_level = db.Column(db.String(20), nullable=False) # Excellent, Good, Average, At Risk
    
    # Analytics-Driven Scores
    opi = db.Column(db.Float, nullable=False) # Overall Performance Index
    productivity_score = db.Column(db.Float, nullable=False)
    engagement_score = db.Column(db.Float, nullable=False)

    def to_dict(self):
        return {
            "id": self.id,
            "student_id": self.student_id,
            "name": self.name,
            "department": self.department,
            "year": self.year,
            "attendance_percentage": self.attendance_percentage,
            "assignment_score": self.assignment_score,
            "internal_marks": self.internal_marks,
            "semester_marks": self.semester_marks,
            "study_hours": self.study_hours,
            "participation_score": self.participation_score,
            "final_grade": self.final_grade,
            "risk_level": self.risk_level,
            "opi": round(self.opi, 2) if self.opi else None,
            "productivity_score": round(self.productivity_score, 2) if self.productivity_score else None,
            "engagement_score": round(self.engagement_score, 2) if self.engagement_score else None
        }
