from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

class Case(db.Model):
    __tablename__ = "cases"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    client_name = db.Column(db.String(100), nullable=False)

    def __repr__(self):
        return f"<Case {self.id}: {self.title}>"

class CaseHistory(db.Model):
    __tablename__ = "case_history"

    id = db.Column(db.Integer, primary_key=True)
    original_case_id = db.Column(db.Integer, nullable=False)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    client_name = db.Column(db.String(100), nullable=False)
    deleted_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<CaseHistory {self.id} (from Case {self.original_case_id})>"
