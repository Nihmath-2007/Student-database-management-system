"""
Comprehensive Compatibility, Security, and Functional Verification Suite
for the Recruiter Showcase Mode and existing Student/Staff/HOD/Admin portals.

Uses an isolated temporary SQLite database in tempfile so production MySQL/SQLite
records and .env are never modified.
"""
import io
import os
import sys
import ast
import sqlite3
import tempfile
import unittest
from werkzeug.security import generate_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

# Import app first (loads .env), then point DB to isolated temp SQLite for tests
from app import app
import config.database as cfg_db


def _build_temp_test_db(db_path):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.executescript("""
    CREATE TABLE students (
        studentid INTEGER PRIMARY KEY,
        regno TEXT UNIQUE,
        name TEXT NOT NULL,
        department TEXT NOT NULL,
        year TEXT,
        section TEXT DEFAULT 'A',
        email TEXT NOT NULL,
        phone TEXT,
        dob TEXT
    );
    CREATE TABLE staff (
        staffid INTEGER PRIMARY KEY,
        name TEXT,
        subjects TEXT,
        department TEXT DEFAULT 'Information Technology',
        email TEXT,
        phone TEXT,
        designation TEXT DEFAULT 'Assistant Professor'
    );
    CREATE TABLE subjects (
        subject_code TEXT PRIMARY KEY,
        subject_name TEXT NOT NULL,
        semester INTEGER NOT NULL,
        staff_id INTEGER,
        subjectid INTEGER UNIQUE,
        department TEXT DEFAULT 'Information Technology',
        credit INTEGER DEFAULT 3
    );
    CREATE TABLE users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        role TEXT NOT NULL,
        student_id INTEGER,
        staff_id INTEGER,
        failed_attempts INTEGER NOT NULL DEFAULT 0,
        locked_until DATETIME
    );
    CREATE TABLE attendance (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER NOT NULL,
        subject_id INTEGER,
        date TEXT NOT NULL,
        status TEXT NOT NULL
    );
    CREATE TABLE internal_marks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER NOT NULL,
        subject_id INTEGER,
        test_number INTEGER NOT NULL,
        marks_obtained REAL,
        max_marks REAL NOT NULL,
        UNIQUE(student_id, subject_id, test_number)
    );
    CREATE TABLE timetable (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        day_of_week TEXT NOT NULL,
        period_number INTEGER NOT NULL,
        time_slot TEXT NOT NULL,
        subject_code TEXT NOT NULL,
        staff_id INTEGER,
        classroom TEXT NOT NULL,
        year TEXT NOT NULL DEFAULT 'Third year',
        section TEXT NOT NULL DEFAULT 'A',
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE notifications (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        message TEXT NOT NULL,
        audience TEXT NOT NULL DEFAULT 'everyone',
        priority TEXT NOT NULL DEFAULT 'medium',
        created_by INTEGER,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        expires_at TEXT NOT NULL,
        is_active INTEGER DEFAULT 1
    );
    CREATE TABLE notification_dismissals (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        notification_id INTEGER NOT NULL,
        user_id INTEGER NOT NULL,
        dismissed_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(notification_id, user_id)
    );
    CREATE TABLE notes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        subject_id INTEGER NOT NULL,
        staff_id INTEGER NOT NULL,
        title TEXT NOT NULL,
        filename TEXT NOT NULL,
        stored_path TEXT NOT NULL,
        uploaded_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE gallery (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        description TEXT,
        event_date TEXT,
        image_path TEXT NOT NULL,
        uploaded_by TEXT DEFAULT 'HOD',
        uploaded_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE upload_log (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        uploaded_by TEXT NOT NULL,
        subject_id INTEGER NOT NULL,
        test_number INTEGER NOT NULL,
        filename TEXT NOT NULL,
        rows_saved INTEGER NOT NULL DEFAULT 0,
        uploaded_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    """)

    # Canary production-like student (must NEVER leak into /recruiter/*)
    cur.execute(
        "INSERT INTO students VALUES (1, '911524205999', 'CANARY PRIVATE STUDENT', 'Information Technology', 'Third year', 'A', 'canary@example.com', '9999999999', '07-08-2007')"
    )
    cur.execute(
        "INSERT INTO staff VALUES (1, 'CANARY FACULTY', 'Cloud Computing', 'Information Technology', 'faculty@example.com', '8888888888', 'Professor')"
    )
    cur.execute(
        "INSERT INTO subjects VALUES ('CS3591', 'Cloud Computing', 5, 1, 1, 'Information Technology', 3)"
    )
    cur.execute(
        "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
        ('hod', generate_password_hash('hod123'), 'hod')
    )
    cur.execute(
        "INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
        ('admin', generate_password_hash('admin123'), 'admin')
    )
    cur.execute(
        "INSERT INTO users (username, password_hash, role, staff_id) VALUES (?, ?, ?, ?)",
        ('staff1', generate_password_hash('staff123'), 'staff', 1)
    )
    cur.execute(
        "INSERT INTO users (username, password_hash, role, student_id) VALUES (?, ?, ?, ?)",
        ('911524205999', generate_password_hash('07082007'), 'student', 1)
    )
    cur.execute(
        "INSERT INTO attendance (student_id, subject_id, date, status) VALUES (1, 1, '2026-08-01', 'Present')"
    )
    cur.execute(
        "INSERT INTO internal_marks (student_id, subject_id, test_number, marks_obtained, max_marks) VALUES (1, 1, 1, 88.0, 100.0)"
    )
    conn.commit()
    conn.close()


class TestRecruiterAndCompatibility(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp_dir = tempfile.TemporaryDirectory()
        cls.db_path = os.path.join(cls._tmp_dir.name, "test_compat.db")
        _build_temp_test_db(cls.db_path)

        cls._orig_db_type = os.environ.get('DB_TYPE')
        cls._orig_db_fallback = os.environ.get('DB_FALLBACK')
        cls._orig_sqlite_path = cfg_db.SQLITE_DB_PATH

        os.environ['DB_TYPE'] = 'sqlite'
        os.environ['DB_FALLBACK'] = 'true'
        cfg_db.SQLITE_DB_PATH = cls.db_path

        from database.seed_data import init_db
        init_db()

    @classmethod
    def tearDownClass(cls):
        cfg_db.SQLITE_DB_PATH = cls._orig_sqlite_path
        if cls._orig_db_type is None:
            os.environ.pop('DB_TYPE', None)
        else:
            os.environ['DB_TYPE'] = cls._orig_db_type
        if cls._orig_db_fallback is None:
            os.environ.pop('DB_FALLBACK', None)
        else:
            os.environ['DB_FALLBACK'] = cls._orig_db_fallback
        cls._tmp_dir.cleanup()

    def setUp(self):
        app.config['TESTING'] = True
        self.client = app.test_client()

    # 1-4: Existing logins still work identically
    def test_01_existing_student_login_and_dashboard(self):
        res = self.client.post('/login', data={'username': '911524205999', 'password': '07082007'}, follow_redirects=False)
        self.assertEqual(res.status_code, 302)
        self.assertIn('/student/dashboard', res.headers.get('Location', ''))
        for route in ('/student/dashboard', '/student/attendance', '/student/marks', '/student/calculator', '/student/performance', '/student/queries'):
            r = self.client.get(route)
            self.assertEqual(r.status_code, 200, f"Failed route: {route}")
        api = self.client.get('/student/api/dashboard')
        self.assertEqual(api.status_code, 200)
        self.assertEqual(api.get_json()['profile']['regno'], '911524205999')

    def test_02_existing_staff_login_and_dashboard(self):
        res = self.client.post('/login', data={'username': 'staff1', 'password': 'staff123'}, follow_redirects=False)
        self.assertEqual(res.status_code, 302)
        self.assertIn('/staff/dashboard', res.headers.get('Location', ''))
        for route in ('/staff/dashboard', '/staff/subject-analytics', '/staff/students', '/staff/marks', '/staff/attendance', '/staff/queries'):
            r = self.client.get(route)
            self.assertEqual(r.status_code, 200, f"Failed route: {route}")
        api = self.client.get('/staff/api/dashboard')
        self.assertEqual(api.status_code, 200)

    def test_03_existing_hod_login_and_dashboard(self):
        res = self.client.post('/login', data={'username': 'hod', 'password': 'hod123'}, follow_redirects=False)
        self.assertEqual(res.status_code, 302)
        self.assertIn('/hod/dashboard', res.headers.get('Location', ''))
        for route in ('/hod/dashboard', '/hod/students', '/hod/subjects', '/hod/edit-details', '/hod/analytics', '/hod/reports', '/hod/csv-upload', '/marks/upload'):
            r = self.client.get(route)
            self.assertEqual(r.status_code, 200, f"Failed route: {route}")
        api = self.client.get('/hod/api/analytics')
        self.assertEqual(api.status_code, 200)

    def test_04_existing_admin_login_and_dashboard(self):
        res = self.client.post('/login', data={'username': 'admin', 'password': 'admin123'}, follow_redirects=False)
        self.assertEqual(res.status_code, 302)
        self.assertIn('/hod/dashboard', res.headers.get('Location', ''))
        self.assertEqual(self.client.get('/hod/edit-details').status_code, 200)

    # 5-6: Login page preserves form & adds Explore as Recruiter; passwordless entry
    def test_05_login_page_has_recruiter_option_and_passwordless_access(self):
        login_res = self.client.get('/login')
        self.assertEqual(login_res.status_code, 200)
        self.assertIn(b'Explore as Recruiter', login_res.data)
        self.assertIn(b'/recruiter/enter', login_res.data)
        self.assertIn(b'Log In to Student Portal', login_res.data)

        enter_res = self.client.get('/recruiter/enter', follow_redirects=True)
        self.assertEqual(enter_res.status_code, 200)
        self.assertIn(b'Recruiter Showcase Mode', enter_res.data)

    # 7: All recruiter pages & APIs work without credentials and never expose canary real PII
    def test_06_recruiter_pages_and_apis_isolated_from_real_db(self):
        pages = [
            '/recruiter/',
            '/recruiter/overview',
            '/recruiter/dashboard',
            '/recruiter/students',
            '/recruiter/attendance',
            '/recruiter/marks',
            '/recruiter/timetable',
            '/recruiter/faculty',
            '/recruiter/excel-demo',
            '/recruiter/documentation',
        ]
        for p in pages:
            r = self.client.get(p)
            self.assertEqual(r.status_code, 200, f"Recruiter page failed: {p}")
            self.assertNotIn(b'CANARY PRIVATE STUDENT', r.data)
            self.assertNotIn(b'911524205999', r.data)
            self.assertNotIn(b'CANARY FACULTY', r.data)

        apis = [
            '/recruiter/api/dashboard',
            '/recruiter/api/students',
            '/recruiter/api/students?search=Aadhav&risk=on_track&sort=gpa_desc',
            '/recruiter/api/students/1',
            '/recruiter/api/attendance',
            '/recruiter/api/attendance?status=Shortage',
            '/recruiter/api/marks?subject_id=101',
            '/recruiter/api/timetable?year=Third%20year&section=A',
            '/recruiter/api/faculty',
            '/recruiter/api/excel-demo/sample-preview',
        ]
        for a in apis:
            r = self.client.get(a)
            self.assertEqual(r.status_code, 200, f"Recruiter API failed: {a}")
            body = r.get_data(as_text=True)
            self.assertNotIn('911524205999', body)
            self.assertNotIn('CANARY PRIVATE STUDENT', body)
            self.assertNotIn('password_hash', body)
            self.assertNotIn('dob', body.lower())

        # Sample template download works
        tpl = self.client.get('/recruiter/api/excel-demo/sample-template')
        self.assertEqual(tpl.status_code, 200)
        self.assertTrue(tpl.data.startswith(b'PK\x03\x04'))

    # 8: Documentation has all 16 sections & all 8 screenshots exist on disk and load over HTTP
    def test_07_documentation_sections_and_screenshots_present(self):
        doc = self.client.get('/recruiter/documentation')
        self.assertEqual(doc.status_code, 200)
        html = doc.get_data(as_text=True)
        for sec in [
            'Project Overview', 'Problem Statement', 'Proposed Solution', 'Technology Stack',
            'System Architecture', 'Dual-Database Architecture', 'Authentication',
            'HOD Module', 'Staff Module', 'Student Module', 'Analytics',
            'Excel Data Ingestion', 'Database Design', 'Screenshots',
            'Challenges and Solutions', 'Future Enhancements'
        ]:
            self.assertIn(sec, html, f"Missing documentation section: {sec}")

        expected_images = [
            '01_login_page.png', '02_hod_dashboard.png', '03_staff_dashboard.png',
            '04_student_dashboard.png', '05_attendance_analytics.png',
            '06_marks_analytics.png', '07_excel_ingestion.png', '08_timetable.png'
        ]
        for img in expected_images:
            self.assertIn(img, html)
            with self.client.get(f'/static/images/showcase/{img}') as r:
                self.assertEqual(r.status_code, 200, f"Screenshot missing or unreachable: {img}")
                self.assertTrue(r.data.startswith(b'\x89PNG'))

    # 9: Strict read-only security & session isolation
    def test_08_recruiter_session_isolation_and_readonly_enforcement(self):
        # Log in as HOD first, then enter Recruiter mode -> auth session keys MUST be wiped
        self.client.post('/login', data={'username': 'hod', 'password': 'hod123'})
        self.client.get('/recruiter/enter')
        with self.client.session_transaction() as sess:
            self.assertTrue(sess.get('recruiter_demo'))
            self.assertNotIn('user_id', sess)
            self.assertNotIn('role', sess)
            self.assertNotIn('student_id', sess)
            self.assertNotIn('staff_id', sess)

        # Recruiter session cannot access any protected production endpoints or mutations
        for protected_api in ('/hod/api/students', '/hod/api/analytics', '/staff/api/dashboard', '/student/api/dashboard', '/api/me'):
            r = self.client.get(protected_api)
            self.assertEqual(r.status_code, 401, f"Protected API leaked to recruiter session: {protected_api}")

        for mutation_url in ('/hod/api/students', '/api/csv/import', '/api/notifications/create', '/staff/notes/upload'):
            r = self.client.post(mutation_url, json={'name': 'Hack'})
            self.assertIn(r.status_code, (302, 401), f"Mutation endpoint not blocked: {mutation_url}")

        # Recruiter endpoints reject POST/PUT/DELETE/PATCH
        for method in ('post', 'put', 'patch', 'delete'):
            r = getattr(self.client, method)('/recruiter/students', json={'name': 'Mutate'})
            self.assertIn(r.status_code, (403, 405))

        for method in ('put', 'patch', 'delete'):
            r = getattr(self.client, method)('/recruiter/api/excel-demo/preview', json={'name': 'Mutate'})
            self.assertIn(r.status_code, (403, 405))

        # Exiting recruiter demo clears recruiter_demo session flag
        exit_res = self.client.get('/recruiter/exit', follow_redirects=False)
        self.assertEqual(exit_res.status_code, 302)
        self.assertIn('/login', exit_res.headers.get('Location', ''))
        with self.client.session_transaction() as sess:
            self.assertNotIn('recruiter_demo', sess)

    # 10: Excel Demo upload validation & non-persistence
    def test_09_excel_demo_validation_and_zero_persistence(self):
        # Reject invalid extension
        r_bad_ext = self.client.post(
            '/recruiter/api/excel-demo/preview',
            data={'file': (io.BytesIO(b'print(1)'), 'evil.py')},
            content_type='multipart/form-data'
        )
        self.assertEqual(r_bad_ext.status_code, 400)

        # Reject spoofed xlsx magic bytes
        r_bad_magic = self.client.post(
            '/recruiter/api/excel-demo/preview',
            data={'file': (io.BytesIO(b'NOT_A_ZIP_HEADER'), 'fake.xlsx')},
            content_type='multipart/form-data'
        )
        self.assertEqual(r_bad_magic.status_code, 400)

        # Reject oversized file (> 2 MB)
        r_big = self.client.post(
            '/recruiter/api/excel-demo/preview',
            data={'file': (io.BytesIO(b'a' * (2 * 1024 * 1024 + 100)), 'big.csv')},
            content_type='multipart/form-data'
        )
        self.assertEqual(r_big.status_code, 413)

        # Valid CSV upload works in-memory without writing to disk or DB
        csv_bytes = b"register_no,student_name,subject,marks,attendance\nDEMO24IT001,Aadhav Krishnan M,CS3591,91,95\n"
        before_uploads = set(os.listdir(os.path.join(BASE_DIR, 'uploads')))
        r_ok = self.client.post(
            '/recruiter/api/excel-demo/preview',
            data={'file': (io.BytesIO(csv_bytes), 'valid_demo.csv')},
            content_type='multipart/form-data'
        )
        after_uploads = set(os.listdir(os.path.join(BASE_DIR, 'uploads')))
        self.assertEqual(r_ok.status_code, 200)
        payload = r_ok.get_json()
        self.assertTrue(payload['success'])
        self.assertEqual(payload['valid_count'], 1)
        self.assertEqual(before_uploads, after_uploads)  # Zero files stored

    # 11: Static architectural check (no DB imports in recruiter modules) & Procfile check
    def test_10_recruiter_modules_never_import_database_and_procfile_intact(self):
        forbidden_modules = {'config.database', 'db', 'sqlite3', 'mysql', 'services.erp_service', 'services.database_service', 'services.analytics'}
        for rel_path in ('routes/recruiter.py', 'services/recruiter_demo_data.py'):
            with open(os.path.join(BASE_DIR, rel_path), 'r', encoding='utf-8') as f:
                tree = ast.parse(f.read(), filename=rel_path)
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        self.assertNotIn(alias.name, forbidden_modules, f"Forbidden import {alias.name} in {rel_path}")
                elif isinstance(node, ast.ImportFrom) and node.module:
                    self.assertNotIn(node.module, forbidden_modules, f"Forbidden import {node.module} in {rel_path}")

        with open(os.path.join(BASE_DIR, 'Procfile'), 'r', encoding='utf-8') as f:
            self.assertIn('gunicorn app:app', f.read().strip())


if __name__ == '__main__':
    unittest.main(verbosity=2)
