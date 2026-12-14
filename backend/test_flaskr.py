import os
import unittest
from unittest.mock import patch

from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from flaskr import create_app
from models import Category, Question, db


class TriviaTestCase(unittest.TestCase):
    """Exercise the HTTP API and verify persisted changes."""

    def setUp(self):

        database_url = os.environ.get(
            'TEST_DATABASE_URL', 'postgresql://localhost/trivia_test'
        )

        url = make_url(database_url)

        if not (url.get_backend_name() == 'sqlite'
                and url.database == ':memory:') and not (
                    url.get_backend_name() == 'postgresql'
                    and (url.database or '').endswith('_test')):
            raise ValueError(
                'Use a dedicated *_test database or SQLite memory'
            )
        self.app = create_app({
            'SQLALCHEMY_DATABASE_URI': database_url,
            'TESTING': True,
            'PROPAGATE_EXCEPTIONS': False,
        })
        self.client = self.app.test_client()
        with self.app.app_context():
            db.drop_all()
            db.create_all()
            db.session.add_all([
                Category(id=1, type='Science'),
                Category(id=2, type='Art'),
                Category(id=3, type='Empty'),
            ])
            db.session.commit()
            db.session.add_all([
                Question(id=i, question=f'Science fact {i}', answer='Answer',
                         category=1, difficulty=2)
                for i in range(1, 12)
            ] + [Question(id=12, question='Art 100%_real?', answer='Art',
                          category=2, difficulty=3)])
            db.session.commit()
            # PostgreSQL sequences do not advance when explicit IDs are used.
            if db.engine.dialect.name == 'postgresql':
                db.session.execute(text(
                    "SELECT setval(pg_get_serial_sequence('questions', 'id'),"
                    " (SELECT max(id) FROM questions))"
                ))
                db.session.commit()
        self.new_question = dict(question='New question?', answer='Yes',
                                 category=2, difficulty=4)

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()
            db.engine.dispose()

    def assert_error(self, response, code):
        self.assertEqual(response.status_code, code)
        data = response.get_json()
        self.assertFalse(data['success'])
        self.assertEqual(data['error'], code)
        self.assertTrue(data['message'])

    def test_categories(self):
        response = self.client.get('/categories')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()['categories'], {
            '1': 'Science', '2': 'Art', '3': 'Empty'
        })

    def test_categories_database_failure(self):
        with patch.object(Session, 'execute', side_effect=SQLAlchemyError):
            self.assert_error(self.client.get('/categories'), 500)

    def test_unexpected_error_is_json(self):
        with patch.object(Session, 'execute', side_effect=RuntimeError):
            self.assert_error(self.client.get('/categories'), 500)

    def test_questions_pagination(self):
        first = self.client.get('/questions')
        second = self.client.get('/questions?page=2')
        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 200)
        a, b = first.get_json(), second.get_json()
        self.assertEqual(a['total_questions'], 12)
        self.assertEqual(len(a['questions']), 10)
        self.assertEqual([q['id'] for q in b['questions']], [11, 12])
        self.assertEqual(a['categories']['1'], 'Science')
        self.assertIsNone(a['current_category'])

    def test_questions_invalid_page(self):
        for page in ('0', '-1', 'abc', '1.5'):
            with self.subTest(page=page):
                self.assert_error(self.client.get(f'/questions?page={page}'),
                                  400)
        self.assert_error(self.client.get('/questions?page=99'), 404)

    def test_empty_questions_first_page(self):
        with self.app.app_context():
            Question.query.delete()
            db.session.commit()
        response = self.client.get('/questions')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()['questions'], [])
        self.assertEqual(response.get_json()['total_questions'], 0)

    def test_category_questions_get_and_post(self):
        for method in ('GET', 'POST'):
            with self.subTest(method=method):
                response = self.client.open('/categories/1/questions',
                                            method=method)
                self.assertEqual(response.status_code, 200)
                data = response.get_json()
                self.assertEqual(data['total_questions'], 11)
                self.assertEqual(data['current_category'], 'Science')
                self.assertTrue(all(q['category'] == 1
                                    for q in data['questions']))

    def test_unknown_category_get_and_post(self):
        for method in ('GET', 'POST'):
            self.assert_error(self.client.open('/categories/99/questions',
                                               method=method), 404)

    def test_empty_category(self):
        response = self.client.get('/categories/3/questions')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()['questions'], [])

    def test_create_persists(self):
        payload = dict(self.new_question, category='2', difficulty='4')
        response = self.client.post('/questions', json=payload)
        self.assertEqual(response.status_code, 201)
        created = response.get_json()['created']
        with self.app.app_context():
            question = db.session.get(Question, created)
            self.assertIsNotNone(question)
            self.assertEqual(question.question, payload['question'])
            self.assertEqual(question.answer, payload['answer'])
            self.assertEqual(question.category, 2)
            self.assertEqual(question.difficulty, 4)
        self.assertEqual(self.client.get('/questions').get_json()[
            'total_questions'], 13)

    def test_create_invalid_fields(self):
        for field, value in [('question', ' '), ('answer', None),
                             ('category', 99), ('difficulty', 6),
                             ('difficulty', True), ('category', 1.5)]:
            with self.subTest(field=field, value=value):
                payload = dict(self.new_question, **{field: value})
                self.assert_error(self.client.post('/questions', json=payload),
                                  422)
        self.assert_error(self.client.post('/questions', json={}), 422)
        self.assertEqual(self.client.get('/questions').get_json()[
            'total_questions'], 12)

    def test_invalid_json(self):
        self.assert_error(self.client.post('/questions', data='{',
                                           content_type='application/json'),
                          400)
        self.assert_error(self.client.post('/questions', json=[]), 400)

    def test_search_case_insensitive(self):
        response = self.client.post('/questions', json={'searchTerm': 'FACT'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()['total_questions'], 11)
        self.assertEqual(len(response.get_json()['questions']), 11)

    def test_search_no_match_and_literal_wildcards(self):
        for term, count in [('unmatched', 0), ('%_', 1)]:
            response = self.client.post('/questions',
                                        json={'searchTerm': term})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.get_json()['total_questions'], count)

    def test_search_invalid_term(self):
        for term in (' ', None, 123):
            self.assert_error(self.client.post('/questions',
                                               json={'searchTerm': term}), 422)

    def test_delete_persists(self):
        response = self.client.delete('/questions/12')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()['deleted'], 12)
        with self.app.app_context():
            self.assertIsNone(db.session.get(Question, 12))
        self.assertEqual(self.client.get('/questions').get_json()[
            'total_questions'], 11)
        self.assert_error(self.client.delete('/questions/12'), 404)

    def test_delete_unknown_question(self):
        self.assert_error(self.client.delete('/questions/999'), 404)

    def test_update_persists(self):
        response = self.client.put('/questions/1', json=self.new_question)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()['question']['id'], 1)
        with self.app.app_context():
            question = db.session.get(Question, 1)
            for field, value in self.new_question.items():
                self.assertEqual(getattr(question, field), value)

    def test_update_invalid_or_missing(self):
        self.assert_error(self.client.put('/questions/999',
                                          json=self.new_question), 404)
        self.assert_error(self.client.put('/questions/1', json={}), 422)
        with self.app.app_context():
            self.assertEqual(db.session.get(Question, 1).question,
                             'Science fact 1')

    def quiz(self, category, previous):
        return self.client.post('/quizzes', json={
            'quiz_category': {'id': category}, 'previous_questions': previous
        })

    def test_quiz_category_without_repeats(self):
        previous = []
        for _ in range(11):
            response = self.quiz('1', previous)
            self.assertEqual(response.status_code, 200)
            question = response.get_json()['question']
            self.assertEqual(question['category'], 1)
            self.assertNotIn(question['id'], previous)
            previous.append(question['id'])
        self.assertIsNone(self.quiz(1, previous).get_json()['question'])

    def test_quiz_all_categories(self):
        response = self.quiz(0, list(range(1, 12)))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()['question']['id'], 12)
        exhausted = self.quiz(0, list(range(1, 13)))
        self.assertEqual(exhausted.status_code, 200)
        self.assertIsNone(exhausted.get_json()['question'])

    def test_quiz_empty_category(self):
        response = self.quiz(3, [])
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.get_json()['question'])

    def test_quiz_invalid_payload(self):
        self.assert_error(self.quiz(99, []), 404)
        self.assert_error(self.quiz(1, '1'), 422)
        self.assert_error(self.quiz(1, [False]), 422)
        self.assert_error(self.client.post('/quizzes', json={}), 422)
        self.assert_error(self.client.post('/quizzes', data='invalid'), 400)

    def test_database_write_failure_rolls_back(self):
        def failed_insert(question):
            db.session.add(question)
            db.session.flush()
            raise SQLAlchemyError('Simulated failure before commit')

        with patch.object(Question, 'insert', failed_insert):
            self.assert_error(self.client.post('/questions',
                                               json=self.new_question), 500)
        self.assertEqual(self.client.get('/questions').get_json()[
            'total_questions'], 12)

    def test_cors_preflight(self):
        response = self.client.options('/questions', headers={
            'Origin': 'http://localhost:3000',
            'Access-Control-Request-Method': 'POST',
            'Access-Control-Request-Headers': 'Content-Type',
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn(response.headers['Access-Control-Allow-Origin'],
                      ('*', 'http://localhost:3000'))
        self.assertIn('POST', response.headers['Access-Control-Allow-Methods'])

    def test_unknown_route_and_method(self):
        self.assert_error(self.client.get('/missing'), 404)
        self.assert_error(self.client.delete('/categories'), 405)


if __name__ == '__main__':
    unittest.main()
