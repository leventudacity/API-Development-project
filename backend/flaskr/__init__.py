"""Flask application factory and Trivia API routes."""

import random

from flask import Flask, abort, jsonify, request
from flask_cors import CORS
from sqlalchemy.exc import SQLAlchemyError

from models import Category, Question, db, setup_db

QUESTIONS_PER_PAGE = 10


def create_app(test_config=None):
    """Configure the application and register API routes."""
    app = Flask(__name__)
    if test_config:
        app.config.update(test_config)
    setup_db(app, app.config.get('SQLALCHEMY_DATABASE_URI'))
    CORS(app, origins='*')

    with app.app_context():
        db.create_all()

    @app.after_request
    def set_response_headers(response):
        response.headers['Access-Control-Allow-Headers'] = (
            'Content-Type, Authorization'
        )
        response.headers['Access-Control-Allow-Methods'] = (
            'GET, POST, PUT, DELETE, OPTIONS'
        )
        return response

    def categories_dict():
        return {category.id: category.type for category in
                Category.query.order_by(Category.id).all()}

    def json_body():
        body = request.get_json(silent=True)
        if not isinstance(body, dict):
            abort(400)
        return body

    def integer(value, minimum=1):
        # HTML select elements send digit strings; reject booleans/floats.
        if isinstance(value, str) and value.isascii() and value.isdigit():
            try:
                value = int(value)
            except ValueError:
                abort(422)
        if (type(value) is not int
                or not minimum <= value <= 2147483647):
            abort(422)
        return value

    def question_fields(body):
        question = body.get('question')
        answer = body.get('answer')
        if not all(isinstance(text, str) and text.strip()
                   for text in (question, answer)):
            abort(422)
        difficulty = integer(body.get('difficulty'))
        category = integer(body.get('category'))
        if difficulty > 5 or db.session.get(Category, category) is None:
            abort(422)
        return dict(question=question.strip(), answer=answer.strip(),
                    difficulty=difficulty, category=category)

    def question_response(questions, total, current=None, **extra):
        return jsonify(success=True,
                       questions=[question.format() for question in questions],
                       total_questions=total, current_category=current,
                       **extra)

    @app.get('/categories')
    def get_categories():
        return jsonify(success=True, categories=categories_dict())

    @app.get('/questions')
    def get_questions():
        try:
            page = int(request.args.get('page', '1'))
        except ValueError:
            abort(400)
        if page < 1:
            abort(400)
        query = Question.query.order_by(Question.id)
        total = query.count()
        offset = (page - 1) * QUESTIONS_PER_PAGE
        if page > 1 and offset >= total:
            abort(404)
        questions = query.offset(offset).limit(QUESTIONS_PER_PAGE).all()
        return question_response(questions, total,
                                 categories=categories_dict())

    @app.route('/categories/<int:category_id>/questions',
               methods=['GET', 'POST'])
    def get_category_questions(category_id):
        category = db.session.get(Category, category_id)
        if category is None:
            abort(404)
        questions = Question.query.filter_by(category=category_id).order_by(
            Question.id).all()
        return question_response(questions, len(questions), category.type)

    @app.post('/questions')
    def create_or_search_questions():
        body = json_body()
        if 'searchTerm' in body:
            term = body['searchTerm']
            if not isinstance(term, str) or not term.strip():
                abort(422)
            # Treat SQL LIKE wildcard characters as literal search text.
            term = term.strip().replace('\\', '\\\\')
            term = term.replace('%', '\\%').replace('_', '\\_')
            questions = Question.query.filter(
                Question.question.ilike(f'%{term}%', escape='\\')
            ).order_by(Question.id).all()
            return question_response(questions, len(questions))
        question = Question(**question_fields(body))
        question.insert()
        return jsonify(success=True, created=question.id), 201

    @app.delete('/questions/<int:question_id>')
    def delete_question(question_id):
        question = db.session.get(Question, question_id)
        if question is None:
            abort(404)
        question.delete()
        return jsonify(success=True, deleted=question_id)

    @app.put('/questions/<int:question_id>')
    def update_question(question_id):
        question = db.session.get(Question, question_id)
        if question is None:
            abort(404)
        for field, value in question_fields(json_body()).items():
            setattr(question, field, value)
        question.update()
        return jsonify(success=True, question=question.format())

    @app.post('/quizzes')
    def play_quiz():
        body = json_body()
        previous = body.get('previous_questions')
        if not isinstance(previous, list):
            abort(422)
        previous = [integer(value) for value in previous]
        category = body.get('quiz_category')
        if not isinstance(category, dict) or 'id' not in category:
            abort(422)
        category_id = integer(category['id'], minimum=0)
        query = Question.query
        if category_id:
            if db.session.get(Category, category_id) is None:
                abort(404)
            query = query.filter_by(category=category_id)
        if previous:
            query = query.filter(Question.id.notin_(previous))
        remaining = query.all()
        question = random.choice(remaining).format() if remaining else None
        return jsonify(success=True, question=question)

    @app.errorhandler(SQLAlchemyError)
    def database_error(error):
        db.session.rollback()
        app.logger.error('Database operation failed: %s', type(error).__name__)
        return internal_error(error)

    def error_response(code, message):
        return jsonify(success=False, error=code, message=message), code

    @app.errorhandler(400)
    def bad_request(error):
        return error_response(400, 'bad request')

    @app.errorhandler(404)
    def not_found(error):
        return error_response(404, 'resource not found')

    @app.errorhandler(405)
    def method_not_allowed(error):
        response, status = error_response(405, 'method not allowed')
        response.headers['Allow'] = ', '.join(error.valid_methods or [])
        return response, status

    @app.errorhandler(422)
    def unprocessable(error):
        return error_response(422, 'unprocessable')

    @app.errorhandler(500)
    def internal_error(error):
        return error_response(500, 'internal server error')

    return app
