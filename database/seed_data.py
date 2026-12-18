"""
Database Schema Initialization & Idempotent Seeder.

Works seamlessly across both Render Managed PostgreSQL ('postgres')
and Local SQLite ('sqlite') using portable database/seed_bundle.json.gz.
"""
import os
import sys
import gzip
import json

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from werkzeug.security import generate_password_hash
from config.database import get_db_connection

SEED_BUNDLE_PATH = os.path.join(BASE_DIR, 'database', 'seed_bundle.json.gz')


def _load_seed_bundle():
    if not os.path.isfile(SEED_BUNDLE_PATH):
        return None
    with gzip.open(SEED_BUNDLE_PATH, 'rt', encoding='utf-8') as gz:
        return json.load(gz)


def _create_tables_postgres(cursor):
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS students (
        studentid INT PRIMARY KEY,
        regno VARCHAR(20) UNIQUE,
        name VARCHAR(100) NOT NULL,
        department VARCHAR(50) NOT NULL DEFAULT 'Information Technology',
        year VARCHAR(30) DEFAULT 'Third year',
        section VARCHAR(10) DEFAULT 'A',
        email VARCHAR(100) NOT NULL DEFAULT '',
        phone VARCHAR(20),
        dob VARCHAR(20)
    );
    """)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS staff (
        staffid INT PRIMARY KEY,
        name VARCHAR(100),
        subjects VARCHAR(150),
        department VARCHAR(50) DEFAULT 'Information Technology',
        email VARCHAR(100),
        phone VARCHAR(20),
        designation VARCHAR(80) DEFAULT 'Assistant Professor'
    );
    """)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS subjects (
        subject_code VARCHAR(20) PRIMARY KEY,
        subject_name VARCHAR(150) NOT NULL,
        semester INT NOT NULL,
        staff_id INT REFERENCES staff(staffid) ON DELETE SET NULL,
        subjectid INT UNIQUE,
        department VARCHAR(50) DEFAULT 'Information Technology',
        credit INT DEFAULT 3
    );
    """)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id SERIAL PRIMARY KEY,
        username VARCHAR(100) UNIQUE NOT NULL,
        password_hash VARCHAR(255) NOT NULL,
        role VARCHAR(20) NOT NULL,
        student_id INT REFERENCES students(studentid) ON DELETE CASCADE,
        staff_id INT REFERENCES staff(staffid) ON DELETE CASCADE,
        failed_attempts INT NOT NULL DEFAULT 0,
        locked_until TIMESTAMP NULL
    );
    """)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS attendance (
        id SERIAL PRIMARY KEY,
        student_id INT NOT NULL REFERENCES students(studentid) ON DELETE CASCADE,
        subject_id INT,
        date DATE NOT NULL,
        status VARCHAR(20) NOT NULL
    );
    """)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS internal_marks (
        id SERIAL PRIMARY KEY,
        student_id INT NOT NULL REFERENCES students(studentid) ON DELETE CASCADE,
        subject_id INT REFERENCES subjects(subjectid) ON DELETE CASCADE,
        test_number INT NOT NULL DEFAULT 1,
        marks_obtained NUMERIC(6,2),
        max_marks NUMERIC(6,2) NOT NULL DEFAULT 100.00,
        UNIQUE(student_id, subject_id, test_number)
    );
    """)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS timetable (
        id SERIAL PRIMARY KEY,
        day_of_week VARCHAR(20) NOT NULL,
        period_number INT NOT NULL,
        time_slot VARCHAR(60) NOT NULL,
        subject_code VARCHAR(20) NOT NULL REFERENCES subjects(subject_code) ON DELETE CASCADE,
        staff_id INT REFERENCES staff(staffid) ON DELETE SET NULL,
        classroom VARCHAR(50) NOT NULL,
        year VARCHAR(20) NOT NULL DEFAULT 'Third year',
        section VARCHAR(10) NOT NULL DEFAULT 'A',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS notifications (
        id SERIAL PRIMARY KEY,
        title VARCHAR(150) NOT NULL,
        message TEXT NOT NULL,
        audience VARCHAR(50) NOT NULL DEFAULT 'everyone',
        priority VARCHAR(20) NOT NULL DEFAULT 'medium',
        created_by INT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        expires_at DATE NOT NULL,
        is_active INT DEFAULT 1
    );
    """)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS notification_dismissals (
        id SERIAL PRIMARY KEY,
        notification_id INT NOT NULL,
        user_id INT NOT NULL,
        dismissed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(notification_id, user_id)
    );
    """)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS notes (
        id SERIAL PRIMARY KEY,
        subject_id INT NOT NULL REFERENCES subjects(subjectid) ON DELETE CASCADE,
        staff_id INT NOT NULL REFERENCES staff(staffid) ON DELETE CASCADE,
        title VARCHAR(150) NOT NULL,
        filename VARCHAR(255) NOT NULL,
        stored_path VARCHAR(255) NOT NULL,
        uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS gallery (
        id SERIAL PRIMARY KEY,
        title VARCHAR(150) NOT NULL,
        description VARCHAR(500),
        event_date DATE,
        image_path VARCHAR(255) NOT NULL,
        uploaded_by VARCHAR(60) DEFAULT 'HOD',
        uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS upload_log (
        id SERIAL PRIMARY KEY,
        uploaded_by VARCHAR(100) NOT NULL,
        subject_id INT NOT NULL,
        test_number INT NOT NULL,
        filename VARCHAR(255) NOT NULL,
        rows_saved INT NOT NULL DEFAULT 0,
        uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)


def _create_tables_sqlite(cursor):
    cursor.executescript("""
    CREATE TABLE IF NOT EXISTS students (
        studentid INTEGER PRIMARY KEY,
        regno TEXT UNIQUE,
        name TEXT NOT NULL,
        department TEXT NOT NULL DEFAULT 'Information Technology',
        year TEXT DEFAULT 'Third year',
        section TEXT DEFAULT 'A',
        email TEXT NOT NULL DEFAULT '',
        phone TEXT,
        dob TEXT
    );
    CREATE TABLE IF NOT EXISTS staff (
        staffid INTEGER PRIMARY KEY,
        name TEXT,
        subjects TEXT,
        department TEXT DEFAULT 'Information Technology',
        email TEXT,
        phone TEXT,
        designation TEXT DEFAULT 'Assistant Professor'
    );
    CREATE TABLE IF NOT EXISTS subjects (
        subject_code TEXT PRIMARY KEY,
        subject_name TEXT NOT NULL,
        semester INTEGER NOT NULL,
        staff_id INTEGER REFERENCES staff(staffid) ON DELETE SET NULL,
        subjectid INTEGER UNIQUE,
        department TEXT DEFAULT 'Information Technology',
        credit INTEGER DEFAULT 3
    );
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        role TEXT NOT NULL,
        student_id INTEGER REFERENCES students(studentid) ON DELETE CASCADE,
        staff_id INTEGER REFERENCES staff(staffid) ON DELETE CASCADE,
        failed_attempts INTEGER NOT NULL DEFAULT 0,
        locked_until DATETIME
    );
    CREATE TABLE IF NOT EXISTS attendance (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER NOT NULL REFERENCES students(studentid) ON DELETE CASCADE,
        subject_id INTEGER,
        date TEXT NOT NULL,
        status TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS internal_marks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER NOT NULL REFERENCES students(studentid) ON DELETE CASCADE,
        subject_id INTEGER REFERENCES subjects(subjectid) ON DELETE CASCADE,
        test_number INTEGER NOT NULL DEFAULT 1,
        marks_obtained REAL,
        max_marks REAL NOT NULL DEFAULT 100.0,
        UNIQUE(student_id, subject_id, test_number)
    );
    CREATE TABLE IF NOT EXISTS timetable (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        day_of_week TEXT NOT NULL,
        period_number INTEGER NOT NULL,
        time_slot TEXT NOT NULL,
        subject_code TEXT NOT NULL REFERENCES subjects(subject_code) ON DELETE CASCADE,
        staff_id INTEGER REFERENCES staff(staffid) ON DELETE SET NULL,
        classroom TEXT NOT NULL,
        year TEXT NOT NULL DEFAULT 'Third year',
        section TEXT NOT NULL DEFAULT 'A',
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS notifications (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title VARCHAR(150) NOT NULL,
        message TEXT NOT NULL,
        audience VARCHAR(50) NOT NULL DEFAULT 'everyone',
        priority VARCHAR(20) NOT NULL DEFAULT 'medium',
        created_by INT NULL,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        expires_at DATE NOT NULL,
        is_active INT DEFAULT 1
    );
    CREATE TABLE IF NOT EXISTS notification_dismissals (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        notification_id INT NOT NULL,
        user_id INT NOT NULL,
        dismissed_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(notification_id, user_id)
    );
    CREATE TABLE IF NOT EXISTS notes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        subject_id INT NOT NULL,
        staff_id INT NOT NULL,
        title VARCHAR(150) NOT NULL,
        filename VARCHAR(255) NOT NULL,
        stored_path VARCHAR(255) NOT NULL,
        uploaded_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS gallery (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title VARCHAR(150) NOT NULL,
        description VARCHAR(500),
        event_date DATE,
        image_path VARCHAR(255) NOT NULL,
        uploaded_by VARCHAR(60) DEFAULT 'HOD',
        uploaded_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS upload_log (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        uploaded_by TEXT NOT NULL,
        subject_id INT NOT NULL,
        test_number INT NOT NULL,
        filename TEXT NOT NULL,
        rows_saved INT NOT NULL DEFAULT 0,
        uploaded_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    """)


def _ensure_indexes(cursor):
    index_stmts = [
        "CREATE INDEX IF NOT EXISTS idx_attendance_student_status ON attendance(student_id, status)",
        "CREATE INDEX IF NOT EXISTS idx_att_date ON attendance(date)",
        "CREATE INDEX IF NOT EXISTS idx_att_subj_stud ON attendance(subject_id, student_id)",
        "CREATE INDEX IF NOT EXISTS idx_internal_marks_student ON internal_marks(student_id)",
        "CREATE INDEX IF NOT EXISTS idx_internal_marks_subject ON internal_marks(subject_id)",
        "CREATE INDEX IF NOT EXISTS idx_marks_subj_test ON internal_marks(subject_id, test_number)",
        "CREATE INDEX IF NOT EXISTS idx_subjects_staff ON subjects(staff_id)",
        "CREATE INDEX IF NOT EXISTS idx_students_year ON students(year)",
        "CREATE INDEX IF NOT EXISTS idx_users_username ON users(username)",
        "CREATE INDEX IF NOT EXISTS idx_tt_lookup ON timetable(year, section, day_of_week, period_number)",
        "CREATE INDEX IF NOT EXISTS idx_notif_active_exp ON notifications(is_active, expires_at)",
    ]
    for stmt in index_stmts:
        try:
            cursor.execute(stmt)
        except Exception as e:
            print(f"Notice: index check skipped ({e})")


def _scalar_count(cursor, engine, table):
    cursor.execute(f"SELECT COUNT(*) AS cnt FROM {table}")
    row = cursor.fetchone()
    if row is None:
        return 0
    if isinstance(row, dict):
        return row['cnt']
    return row[0]


def _seed_academic_data(cursor, conn, engine):
    p = "%s" if engine == 'postgres' else "?"
    bundle = _load_seed_bundle()
    if not bundle:
        print("Notice: seed_bundle.json.gz not found; skipping initial dataset seed.")
        return

    # 1. Seed Staff
    if _scalar_count(cursor, engine, 'staff') == 0 and bundle.get('staff'):
        cursor.executemany(
            f"INSERT INTO staff (staffid, name, subjects, department, designation) VALUES ({p}, {p}, {p}, {p}, {p})",
            [(s['staffid'], s['name'], s['subjects'], s.get('department', 'Information Technology'), s.get('designation', 'Assistant Professor'))
             for s in bundle['staff']]
        )

    # 2. Seed Subjects
    if _scalar_count(cursor, engine, 'subjects') == 0 and bundle.get('subjects'):
        cursor.executemany(
            f"INSERT INTO subjects (subject_code, subject_name, semester, staff_id, subjectid, department, credit) VALUES ({p}, {p}, {p}, {p}, {p}, {p}, {p})",
            [(sub['subject_code'], sub['subject_name'], sub['semester'], sub['staff_id'], sub['subjectid'], sub.get('department', 'Information Technology'), sub.get('credit', 3))
             for sub in bundle['subjects']]
        )

    # 3. Seed Students
    if _scalar_count(cursor, engine, 'students') == 0 and bundle.get('students'):
        cursor.executemany(
            f"INSERT INTO students (studentid, regno, name, department, year, section, email, dob) VALUES ({p}, {p}, {p}, {p}, {p}, {p}, {p}, {p})",
            [(s['studentid'], s['regno'], s['name'], s.get('department', 'Information Technology'), s.get('year', 'Third year'), s.get('section', 'A'), s.get('email', ''), s.get('dob'))
             for s in bundle['students']]
        )

    # 4. Seed Attendance
    if _scalar_count(cursor, engine, 'attendance') == 0 and bundle.get('attendance'):
        cursor.executemany(
            f"INSERT INTO attendance (id, student_id, date, status) VALUES ({p}, {p}, {p}, {p})",
            [(a['id'], a['student_id'], a['date'], a['status']) for a in bundle['attendance']]
        )

    # 5. Seed Internal Marks
    if _scalar_count(cursor, engine, 'internal_marks') == 0 and bundle.get('internal_marks'):
        cursor.executemany(
            f"INSERT INTO internal_marks (id, student_id, subject_id, test_number, marks_obtained, max_marks) VALUES ({p}, {p}, {p}, {p}, {p}, {p})",
            [(m['id'], m['student_id'], m['subject_id'], m['test_number'], m['marks_obtained'], m['max_marks']) for m in bundle['internal_marks']]
        )

    # 6. Seed Users if empty
    if _scalar_count(cursor, engine, 'users') == 0:
        user_rows = [
            ('admin', generate_password_hash('admin123'), 'admin', None, None),
            ('hod', generate_password_hash('hod123'), 'hod', None, None),
        ]
        staff_hash = generate_password_hash('staff123')
        for st in bundle.get('staff', []):
            user_rows.append((f"staff{st['staffid']}", staff_hash, 'staff', None, st['staffid']))

        fallback_stud_hash = generate_password_hash('student123')
        for s in bundle.get('students', []):
            pw_hash = s.get('password_hash') or fallback_stud_hash
            user_rows.append((str(s['regno']).strip(), pw_hash, 'student', s['studentid'], None))

        cursor.executemany(
            f"INSERT INTO users (username, password_hash, role, student_id, staff_id) VALUES ({p}, {p}, {p}, {p}, {p})",
            user_rows
        )
        print(f"Seeded {len(user_rows)} user accounts into {engine} database.")

    # 7. Seed default Timetable if empty and Semester 5 subjects exist
    if _scalar_count(cursor, engine, 'timetable') == 0:
        cursor.execute("SELECT subject_code, staff_id FROM subjects WHERE semester = 5 ORDER BY subjectid")
        sem5 = cursor.fetchall()
        sem5_list = [(r['subject_code'] if isinstance(r, dict) else r[0], r['staff_id'] if isinstance(r, dict) else r[1]) for r in sem5]
        if sem5_list:
            days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday']
            time_windows = ['09:00 AM - 09:50 AM', '09:50 AM - 10:40 AM', '10:55 AM - 11:45 AM', '11:45 AM - 12:35 PM']
            tt_rows = []
            for d_idx, day in enumerate(days):
                for p_num, t_win in enumerate(time_windows, start=1):
                    code, st_id = sem5_list[(d_idx + p_num - 1) % len(sem5_list)]
                    tt_rows.append((day, p_num, t_win, code, st_id, 'IT-301', 'Third year', 'A'))
            cursor.executemany(
                f"INSERT INTO timetable (day_of_week, period_number, time_slot, subject_code, staff_id, classroom, year, section) VALUES ({p}, {p}, {p}, {p}, {p}, {p}, {p}, {p})",
                tt_rows
            )

    # 8. Seed initial announcements if empty
    if _scalar_count(cursor, engine, 'notifications') == 0:
        cursor.executemany(
            f"INSERT INTO notifications (title, message, audience, priority, expires_at, is_active) VALUES ({p}, {p}, {p}, {p}, {p}, 1)",
            [
                (
                    'Internal Assessment-II Exam Schedule Announced',
                    'IA-2 Examinations for all IT Department students will commence next week. Verify timetable and seating allocations.',
                    'everyone', 'urgent', '2027-12-31'
                ),
                (
                    'Academic Project Phase-1 Documentation Reminder',
                    'All 3rd Year and Final Year IT students must submit their project abstracts and guide approvals by 5:00 PM.',
                    'Third year', 'high', '2027-12-31'
                ),
            ]
        )

    # Reset PostgreSQL SERIAL sequences after explicit ID inserts
    if engine == 'postgres':
        for tbl in ('users', 'attendance', 'internal_marks', 'timetable', 'notifications', 'notes', 'gallery', 'upload_log'):
            try:
                cursor.execute(
                    f"SELECT setval(pg_get_serial_sequence('{tbl}', 'id'), COALESCE((SELECT MAX(id) FROM {tbl}), 1), (SELECT COUNT(*) > 0 FROM {tbl}))"
                )
            except Exception:
                pass

    conn.commit()


def init_db(force=False):
    """
    Initializes database schema, indexes, and initial seed data on PostgreSQL or SQLite.
    """
    conn, engine = get_db_connection()
    print(f"Connected to database engine: {engine}")

    try:
        cursor = conn.cursor()
        if engine == 'postgres':
            _create_tables_postgres(cursor)
        else:
            _create_tables_sqlite(cursor)
        _ensure_indexes(cursor)
        conn.commit()

        _seed_academic_data(cursor, conn, engine)

        if engine == 'sqlite':
            try:
                cursor.execute("PRAGMA table_info(students)")
                cols = [col[1] for col in cursor.fetchall()]
                if 'section' not in cols:
                    cursor.execute("ALTER TABLE students ADD COLUMN section VARCHAR(10) DEFAULT 'A'")
                    conn.commit()
            except Exception:
                pass

        cursor.close()
    finally:
        try:
            conn.close()
        except Exception:
            pass

    try:
        from services.correction_service import init_correction_tables
        init_correction_tables()
    except Exception as corr_err:
        print(f"Notice: init_correction_tables in init_db: {corr_err}")


if __name__ == '__main__':
    init_db()
