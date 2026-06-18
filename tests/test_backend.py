import unittest
import os
import json
from flask import session
from app import create_app, db
from app.models import Student, User

class StudentAnalyticsBackendTestCase(unittest.TestCase):
    def setUp(self):
        # Configure app for testing
        self.app = create_app()
        self.app.config['TESTING'] = True
        self.app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        self.app.config['WTF_CSRF_ENABLED'] = False
        
        self.client = self.app.test_client()
        
        with self.app.app_context():
            db.create_all()
            
            # Seed testing educator
            user = User(username="test_educator", name="Test Faculty", role="Educator")
            user.set_password("testpass123")
            db.session.add(user)
            
            # Seed a mock student
            student = Student(
                student_id="STU9999",
                name="Test Student",
                department="Computer Science",
                year=1,
                attendance_percentage=92.5,
                assignment_score=85.0,
                internal_marks=78.0,
                semester_marks=80.0,
                study_hours=15.0,
                participation_score=85.0,
                final_grade="B",
                risk_level="Excellent",
                opi=82.75,
                productivity_score=85.0,
                engagement_score=86.5
            )
            db.session.add(student)
            db.session.commit()
            
    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()
            
    def login_helper(self, username, password):
        return self.client.post('/login', data=dict(
            username=username,
            password=password
        ), follow_redirects=True)
        
    def logout_helper(self):
        return self.client.get('/logout', follow_redirects=True)
        
    # --- Tests ---
    
    def test_unauthorized_redirect(self):
        """Verify that pages redirect to login if user is not authenticated."""
        response = self.client.get('/', follow_redirects=True)
        self.assertIn(b'Sign in to access student predictive intelligence', response.data)
        
    def test_login_success(self):
        """Verify successful credentials authentication."""
        response = self.login_helper("test_educator", "testpass123")
        self.assertIn(b'Overview Dashboard', response.data)
        
    def test_login_failure(self):
        """Verify login fails with invalid credentials."""
        response = self.login_helper("test_educator", "wrongpassword")
        self.assertIn(b'Invalid username or password.', response.data)
        
    def test_dashboard_authenticated(self):
        """Verify authenticated user can load dashboard elements."""
        with self.client as c:
            with c.session_transaction() as sess:
                sess['user_id'] = 1
                sess['user_name'] = 'Test Faculty'
                sess['user_role'] = 'Educator'
                
            response = c.get('/')
            self.assertEqual(response.status_code, 200)
            self.assertIn(b'Academic Risk Profiles', response.data)
            
    def test_api_stats(self):
        """Verify API stats yields correct aggregate properties."""
        with self.client as c:
            with c.session_transaction() as sess:
                sess['user_id'] = 1
                
            response = c.get('/api/stats')
            self.assertEqual(response.status_code, 200)
            data = json.loads(response.data)
            self.assertEqual(data['total_students'], 1)
            self.assertEqual(data['avg_attendance'], 92.5)
            
    def test_api_students(self):
        """Verify API students lists user records."""
        with self.client as c:
            with c.session_transaction() as sess:
                sess['user_id'] = 1
                
            response = c.get('/api/students')
            self.assertEqual(response.status_code, 200)
            data = json.loads(response.data)
            self.assertEqual(len(data), 1)
            self.assertEqual(data[0]['student_id'], "STU9999")
            
    def test_reports_excel_generation(self):
        """Verify that downloading the Excel report runs successfully."""
        with self.client as c:
            with c.session_transaction() as sess:
                sess['user_id'] = 1
                
            response = c.get('/reports/download/excel')
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.headers['Content-Type'], 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')

if __name__ == '__main__':
    unittest.main()
