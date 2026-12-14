"""SQLAlchemy models and database configuration."""

import os

from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import Column, ForeignKey, Integer, String

db = SQLAlchemy()


def setup_db(app, database_path=None):
    """Bind the application to a database configured outside source code."""
    app.config['SQLALCHEMY_DATABASE_URI'] = (
        database_path or os.environ.get('DATABASE_URL')
        or 'postgresql://localhost/trivia'
    )
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    db.init_app(app)


class Question(db.Model):
    """A trivia question belonging to a category."""

    __tablename__ = 'questions'

    id = Column(Integer, primary_key=True)
    question = Column(String, nullable=False)
    answer = Column(String, nullable=False)
    category = Column(Integer, ForeignKey('categories.id'), nullable=False)
    difficulty = Column(Integer, nullable=False)

    def insert(self):
        db.session.add(self)
        db.session.commit()

    def update(self):
        db.session.commit()

    def delete(self):
        db.session.delete(self)
        db.session.commit()

    def format(self):
        return {'id': self.id, 'question': self.question,
                'answer': self.answer, 'category': self.category,
                'difficulty': self.difficulty}


class Category(db.Model):
    """A named trivia category."""

    __tablename__ = 'categories'

    id = Column(Integer, primary_key=True)
    type = Column(String, nullable=False)

    def format(self):
        return {'id': self.id, 'type': self.type}
