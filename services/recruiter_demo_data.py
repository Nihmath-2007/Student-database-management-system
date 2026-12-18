"""
Isolated Fictional Demo Data Provider for the Recruiter Showcase Mode.

SECURITY GUARANTEE:
- This module NEVER imports config.database, db.py, sqlite3, or mysql.connector.
- It NEVER queries, mutates, or exposes production student, staff, or auth tables.
- All student names, register numbers (DEMO24IT*), faculty profiles, emails,
  marks, attendance, and timetable records are 100% fictional.
"""
import io
import os
import pandas as pd
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter


DEMO_MAX_UPLOAD_BYTES = 2 * 1024 * 1024  # 2 MB strict limit for demo uploads
DEMO_ALLOWED_EXTENSIONS = {'.xlsx', '.xls', '.csv'}

DEMO_SUBJECTS = [
    {
        'subjectid': 101,
        'subject_code': 'CS3591',
        'subject_name': 'Cloud Computing',
        'short_name': 'Cloud Comp',
        'semester': 5,
        'credits': 3,
        'staff_id': 1,
        'faculty_name': 'Dr. Kavitha Ramanathan',
        'total_hours': 48,
    },
    {
        'subjectid': 102,
        'subject_code': 'IT3501',
        'subject_name': 'Distributed Computing',
        'short_name': 'Dist Comp',
        'semester': 5,
        'credits': 3,
        'staff_id': 2,
        'faculty_name': 'Prof. Aravind Subramanian',
        'total_hours': 45,
    },
    {
        'subjectid': 103,
        'subject_code': 'CS3551',
        'subject_name': 'Embedded Systems and IoT',
        'short_name': 'IoT & Embed',
        'semester': 5,
        'credits': 3,
        'staff_id': 3,
        'faculty_name': 'Prof. Meenakshi Sundaram',
        'total_hours': 46,
    },
    {
        'subjectid': 104,
        'subject_code': 'AD3501',
        'subject_name': 'Foundations of Data Science',
        'short_name': 'Data Sci',
        'semester': 5,
        'credits': 4,
        'staff_id': 4,
        'faculty_name': 'Dr. Senthil Kumar V',
        'total_hours': 50,
    },
    {
        'subjectid': 105,
        'subject_code': 'IT3511',
        'subject_name': 'Full Stack Web Development',
        'short_name': 'Full Stack',
        'semester': 5,
        'credits': 4,
        'staff_id': 5,
        'faculty_name': 'Prof. Priya Dharshini R',
        'total_hours': 52,
    },
    {
        'subjectid': 106,
        'subject_code': '24CSVC08',
        'subject_name': 'UI & UX Designing',
        'short_name': 'UI/UX',
        'semester': 5,
        'credits': 3,
        'staff_id': 6,
        'faculty_name': 'Prof. Karthikeyan N',
        'total_hours': 42,
    },
]

DEMO_FACULTY = [
    {
        'staffid': 1,
        'faculty_code': 'DEMO-FAC-01',
        'name': 'Dr. Kavitha Ramanathan',
        'designation': 'Professor & Head of Department',
        'qualification': 'Ph.D. (Information & Communication Engg.)',
        'specialization': 'Cloud Architecture & Distributed Systems',
        'experience_years': 16,
        'email': 'kavitha.demo@msec-showcase.edu.in',
        'subjects': ['CS3591 - Cloud Computing'],
        'class_avg': 84.2,
        'avg_attendance': 89.4,
    },
    {
        'staffid': 2,
        'faculty_code': 'DEMO-FAC-02',
        'name': 'Prof. Aravind Subramanian',
        'designation': 'Associate Professor',
        'qualification': 'M.E. (Computer Science & Engineering)',
        'specialization': 'Distributed Algorithms & Fault Tolerance',
        'experience_years': 11,
        'email': 'aravind.demo@msec-showcase.edu.in',
        'subjects': ['IT3501 - Distributed Computing'],
        'class_avg': 79.8,
        'avg_attendance': 86.1,
    },
    {
        'staffid': 3,
        'faculty_code': 'DEMO-FAC-03',
        'name': 'Prof. Meenakshi Sundaram',
        'designation': 'Assistant Professor (Senior Grade)',
        'qualification': 'M.Tech. (Embedded & IoT Systems)',
        'specialization': 'Edge Computing & Sensor Networks',
        'experience_years': 9,
        'email': 'meenakshi.demo@msec-showcase.edu.in',
        'subjects': ['CS3551 - Embedded Systems and IoT'],
        'class_avg': 76.5,
        'avg_attendance': 84.8,
    },
    {
        'staffid': 4,
        'faculty_code': 'DEMO-FAC-04',
        'name': 'Dr. Senthil Kumar V',
        'designation': 'Associate Professor',
        'qualification': 'Ph.D. (Data Analytics & Machine Learning)',
        'specialization': 'Statistical Modeling & Applied AI',
        'experience_years': 13,
        'email': 'senthil.demo@msec-showcase.edu.in',
        'subjects': ['AD3501 - Foundations of Data Science'],
        'class_avg': 81.4,
        'avg_attendance': 88.2,
    },
    {
        'staffid': 5,
        'faculty_code': 'DEMO-FAC-05',
        'name': 'Prof. Priya Dharshini R',
        'designation': 'Assistant Professor',
        'qualification': 'M.E. (Software Engineering)',
        'specialization': 'Full Stack Web Engineering & APIs',
        'experience_years': 7,
        'email': 'priya.demo@msec-showcase.edu.in',
        'subjects': ['IT3511 - Full Stack Web Development'],
        'class_avg': 86.7,
        'avg_attendance': 91.0,
    },
    {
        'staffid': 6,
        'faculty_code': 'DEMO-FAC-06',
        'name': 'Prof. Karthikeyan N',
        'designation': 'Assistant Professor',
        'qualification': 'M.Tech. (Human-Computer Interaction)',
        'specialization': 'Design Systems & Usability Engineering',
        'experience_years': 6,
        'email': 'karthikeyan.demo@msec-showcase.edu.in',
        'subjects': ['24CSVC08 - UI & UX Designing'],
        'class_avg': 88.1,
        'avg_attendance': 90.3,
    },
]

# 24 Fictional Student Profiles (tuples: name, year, section, base_att, base_mark, trend)
_FICTIONAL_ROSTER_SEED = [
    ('Aadhav Krishnan M', 'Third year', 'A', 94.5, 92.4, 'improving'),
    ('Divya Bharathi S', 'Third year', 'A', 96.0, 94.1, 'improving'),
    ('Harishankar R', 'Third year', 'A', 88.2, 84.6, 'steady'),
    ('Nandhini Balasubramanian', 'Third year', 'A', 91.8, 88.5, 'improving'),
    ('Pranav Venkatesh K', 'Third year', 'A', 72.4, 68.2, 'shortage'),
    ('Keerthana Selvam', 'Third year', 'A', 89.0, 82.0, 'steady'),
    ('Vigneshwaran T', 'Third year', 'A', 66.8, 44.5, 'critical'),
    ('Sowmya Narayanan', 'Third year', 'A', 93.2, 90.8, 'improving'),
    ('Deepak Rajendran', 'Third year', 'A', 81.5, 74.3, 'steady'),
    ('Aishwarya Murugan', 'Third year', 'A', 85.4, 79.2, 'steady'),
    ('Sanjay Prakash P', 'Third year', 'A', 70.5, 58.6, 'shortage'),
    ('Lavanya Ganesan', 'Third year', 'A', 90.4, 86.7, 'improving'),
    ('Gowtham Chandrasekhar', 'Third year', 'B', 78.6, 65.4, 'steady'),
    ('Pavithra Mohan', 'Third year', 'B', 95.1, 91.2, 'improving'),
    ('Raghul Natarajan', 'Third year', 'B', 64.2, 47.8, 'critical'),
    ('Janani Subhash', 'Third year', 'B', 87.3, 81.9, 'steady'),
    ('Bharathwaj S', 'Third year', 'B', 83.0, 76.5, 'steady'),
    ('Shruthi Velayutham', 'Third year', 'B', 92.6, 89.0, 'improving'),
    ('Manikandan D', 'Second year', 'A', 73.1, 48.2, 'critical'),
    ('Swetha Rajkumar', 'Second year', 'A', 88.9, 83.4, 'steady'),
    ('Karthikeya Varma', 'Second year', 'A', 80.2, 71.8, 'steady'),
    ('Monisha Senthil', 'Second year', 'A', 94.0, 91.6, 'improving'),
    ('Yuvaraj Arumugam', 'Second year', 'A', 69.0, 54.0, 'shortage'),
    ('Nithya Shree K', 'Second year', 'A', 86.7, 78.9, 'steady'),
]


def _classify_grade(pct):
    if pct is None:
        return 'No Data', 0, '#9ca3af'
    if pct >= 90:
        return 'O', 10, '#16a34a'
    if pct >= 80:
        return 'A+', 9, '#2563eb'
    if pct >= 70:
        return 'A', 8, '#0284c7'
    if pct >= 60:
        return 'B+', 7, '#d97706'
    if pct >= 50:
        return 'B', 6, '#ca8a04'
    return 'RA', 0, '#dc2626'


def _clamp(val, lo, hi):
    return round(max(lo, min(hi, val)), 1)


def _build_demo_dataset():
    """Constructs deterministic, internally consistent fictional analytics."""
    students = []
    subject_marks_records = []
    attendance_records = []

    # Offsets per subject so every subject has varied distribution
    sub_mark_offsets = [2.4, -1.8, -3.5, 0.8, 3.9, 4.5]
    sub_att_offsets = [1.8, -1.2, -2.5, 1.0, 2.8, 2.1]

    for idx, (name, year, section, base_att, base_mark, trend) in enumerate(_FICTIONAL_ROSTER_SEED, start=1):
        regno = f"DEMO24IT{idx:03d}"
        slug = name.lower().split()[0]
        email = f"{slug}.it{idx:02d}@msec-demo.edu.in"

        student_subjects = []
        total_credits = 0
        weighted_gp = 0
        passed_count = 0
        failed_count = 0
        att_sum = 0.0
        mark_sum = 0.0

        for s_idx, sub in enumerate(DEMO_SUBJECTS):
            # Deterministic student-subject variation
            wave = ((idx * 7 + s_idx * 11) % 9) - 4  # -4..+4
            ia1_pct = _clamp(base_mark + sub_mark_offsets[s_idx] + wave * 0.9 - 1.5, 28, 99)
            ia2_pct = _clamp(base_mark + sub_mark_offsets[s_idx] + wave * 0.7 + (1.5 if trend == 'improving' else -0.5), 30, 100)
            model_pct = _clamp(base_mark + sub_mark_offsets[s_idx] + wave * 0.6 + (2.0 if trend == 'improving' else 0.0), 32, 99)

            # Intentional realistic missing entry for 1 student in 1 subject to show "No Data" handling
            if idx == 15 and s_idx == 2:
                model_pct = None

            if model_pct is not None:
                sub_avg = round((ia1_pct * 0.25) + (ia2_pct * 0.25) + (model_pct * 0.50), 1)
            else:
                sub_avg = round((ia1_pct + ia2_pct) / 2.0, 1)

            ia1_50 = round(ia1_pct / 2.0, 1)
            ia2_50 = round(ia2_pct / 2.0, 1)
            model_100 = round(model_pct, 1) if model_pct is not None else None

            grade, gp, color = _classify_grade(sub_avg)
            if sub_avg >= 50.0:
                passed_count += 1
            else:
                failed_count += 1

            total_credits += sub['credits']
            weighted_gp += gp * sub['credits']

            # Subject attendance
            sub_att_pct = _clamp(base_att + sub_att_offsets[s_idx] + (((idx + s_idx) % 5) - 2) * 1.1, 52.0, 99.0)
            total_hrs = sub['total_hours']
            attended_hrs = int(round((sub_att_pct / 100.0) * total_hrs))
            actual_att_pct = round((attended_hrs / total_hrs) * 100.0, 1)

            att_status = 'Good' if actual_att_pct >= 85 else ('Warning' if actual_att_pct >= 75 else 'Shortage')

            sub_record = {
                'studentid': idx,
                'regno': regno,
                'student_name': name,
                'year': year,
                'section': section,
                'subjectid': sub['subjectid'],
                'subject_code': sub['subject_code'],
                'subject_name': sub['subject_name'],
                'short_name': sub['short_name'],
                'faculty_name': sub['faculty_name'],
                'credits': sub['credits'],
                'ia1_marks': ia1_50,
                'ia1_max': 50,
                'ia1_pct': ia1_pct,
                'ia2_marks': ia2_50,
                'ia2_max': 50,
                'ia2_pct': ia2_pct,
                'model_marks': model_100,
                'model_max': 100,
                'avg_marks': sub_avg,
                'grade': grade,
                'grade_point': gp,
                'grade_color': color,
                'passed': sub_avg >= 50.0,
                'total_hours': total_hrs,
                'attended_hours': attended_hrs,
                'attendance_pct': actual_att_pct,
                'att_status': att_status,
            }
            student_subjects.append(sub_record)
            subject_marks_records.append(sub_record)
            attendance_records.append(sub_record)

            att_sum += actual_att_pct
            mark_sum += sub_avg

        overall_att = round(att_sum / len(DEMO_SUBJECTS), 1)
        overall_marks = round(mark_sum / len(DEMO_SUBJECTS), 1)
        gpa = round(weighted_gp / total_credits, 2) if total_credits else 0.0
        # Derive plausible prior-semester CGPA close to current GPA
        cgpa = round(min(10.0, max(4.5, gpa - 0.12 + ((idx % 4) * 0.05))), 2)
        overall_grade, _, overall_grade_color = _classify_grade(overall_marks)

        is_low_att = overall_att < 75.0
        is_low_marks = overall_marks < 50.0
        at_risk = is_low_att or is_low_marks or failed_count > 0

        if is_low_att and is_low_marks:
            risk_reason = 'Critical (Low Attendance & Low Marks)'
        elif is_low_att:
            risk_reason = 'Attendance Shortage (< 75%)'
        elif is_low_marks or failed_count > 0:
            risk_reason = f'Academic Support ({failed_count} RA Subject{"s" if failed_count != 1 else ""})'
        else:
            risk_reason = 'On Track'

        students.append({
            'studentid': idx,
            'regno': regno,
            'name': name,
            'department': 'Information Technology',
            'year': year,
            'semester': 5 if year == 'Third year' else 4,
            'section': section,
            'email': email,
            'attendance_pct': overall_att,
            'avg_marks': overall_marks,
            'gpa': gpa,
            'cgpa': cgpa,
            'overall_grade': overall_grade,
            'overall_grade_color': overall_grade_color,
            'passed_subjects': passed_count,
            'failed_subjects': failed_count,
            'at_risk': at_risk,
            'is_low_attendance': is_low_att,
            'is_low_marks': is_low_marks,
            'risk_reason': risk_reason,
            'subjects': student_subjects,
        })

    return students, subject_marks_records, attendance_records


DEMO_STUDENTS, DEMO_MARKS_RECORDS, DEMO_ATTENDANCE_RECORDS = _build_demo_dataset()

DEMO_TIMETABLE = [
    # Monday
    {'day': 'Monday', 'period': 1, 'time': '09:00 - 09:50', 'subject_code': 'CS3591', 'subject_name': 'Cloud Computing', 'short_name': 'Cloud Comp', 'faculty': 'Dr. Kavitha Ramanathan', 'room': 'IT-301', 'year': 'Third year', 'section': 'A'},
    {'day': 'Monday', 'period': 2, 'time': '09:50 - 10:40', 'subject_code': 'AD3501', 'subject_name': 'Foundations of Data Science', 'short_name': 'Data Sci', 'faculty': 'Dr. Senthil Kumar V', 'room': 'IT-301', 'year': 'Third year', 'section': 'A'},
    {'day': 'Monday', 'period': 3, 'time': '10:55 - 11:45', 'subject_code': 'IT3501', 'subject_name': 'Distributed Computing', 'short_name': 'Dist Comp', 'faculty': 'Prof. Aravind Subramanian', 'room': 'IT-301', 'year': 'Third year', 'section': 'A'},
    {'day': 'Monday', 'period': 4, 'time': '11:45 - 12:35', 'subject_code': 'CS3551', 'subject_name': 'Embedded Systems and IoT', 'short_name': 'IoT & Embed', 'faculty': 'Prof. Meenakshi Sundaram', 'room': 'IT-301', 'year': 'Third year', 'section': 'A'},
    {'day': 'Monday', 'period': 5, 'time': '01:30 - 02:20', 'subject_code': 'IT3511', 'subject_name': 'Full Stack Web Development', 'short_name': 'Full Stack', 'faculty': 'Prof. Priya Dharshini R', 'room': 'FSWD Lab', 'year': 'Third year', 'section': 'A'},
    {'day': 'Monday', 'period': 6, 'time': '02:20 - 03:10', 'subject_code': 'IT3511', 'subject_name': 'Full Stack Web Development', 'short_name': 'Full Stack', 'faculty': 'Prof. Priya Dharshini R', 'room': 'FSWD Lab', 'year': 'Third year', 'section': 'A'},
    # Tuesday
    {'day': 'Tuesday', 'period': 1, 'time': '09:00 - 09:50', 'subject_code': 'IT3501', 'subject_name': 'Distributed Computing', 'short_name': 'Dist Comp', 'faculty': 'Prof. Aravind Subramanian', 'room': 'IT-301', 'year': 'Third year', 'section': 'A'},
    {'day': 'Tuesday', 'period': 2, 'time': '09:50 - 10:40', 'subject_code': '24CSVC08', 'subject_name': 'UI & UX Designing', 'short_name': 'UI/UX', 'faculty': 'Prof. Karthikeyan N', 'room': 'Design Studio', 'year': 'Third year', 'section': 'A'},
    {'day': 'Tuesday', 'period': 3, 'time': '10:55 - 11:45', 'subject_code': 'CS3591', 'subject_name': 'Cloud Computing', 'short_name': 'Cloud Comp', 'faculty': 'Dr. Kavitha Ramanathan', 'room': 'IT-301', 'year': 'Third year', 'section': 'A'},
    {'day': 'Tuesday', 'period': 4, 'time': '11:45 - 12:35', 'subject_code': 'AD3501', 'subject_name': 'Foundations of Data Science', 'short_name': 'Data Sci', 'faculty': 'Dr. Senthil Kumar V', 'room': 'IT-301', 'year': 'Third year', 'section': 'A'},
    {'day': 'Tuesday', 'period': 5, 'time': '01:30 - 02:20', 'subject_code': 'CS3551', 'subject_name': 'Embedded Systems and IoT', 'short_name': 'IoT & Embed', 'faculty': 'Prof. Meenakshi Sundaram', 'room': 'IoT Lab', 'year': 'Third year', 'section': 'A'},
    {'day': 'Tuesday', 'period': 6, 'time': '02:20 - 03:10', 'subject_code': 'CS3551', 'subject_name': 'Embedded Systems and IoT', 'short_name': 'IoT & Embed', 'faculty': 'Prof. Meenakshi Sundaram', 'room': 'IoT Lab', 'year': 'Third year', 'section': 'A'},
    # Wednesday
    {'day': 'Wednesday', 'period': 1, 'time': '09:00 - 09:50', 'subject_code': 'AD3501', 'subject_name': 'Foundations of Data Science', 'short_name': 'Data Sci', 'faculty': 'Dr. Senthil Kumar V', 'room': 'IT-301', 'year': 'Third year', 'section': 'A'},
    {'day': 'Wednesday', 'period': 2, 'time': '09:50 - 10:40', 'subject_code': 'IT3511', 'subject_name': 'Full Stack Web Development', 'short_name': 'Full Stack', 'faculty': 'Prof. Priya Dharshini R', 'room': 'IT-301', 'year': 'Third year', 'section': 'A'},
    {'day': 'Wednesday', 'period': 3, 'time': '10:55 - 11:45', 'subject_code': 'CS3551', 'subject_name': 'Embedded Systems and IoT', 'short_name': 'IoT & Embed', 'faculty': 'Prof. Meenakshi Sundaram', 'room': 'IT-301', 'year': 'Third year', 'section': 'A'},
    {'day': 'Wednesday', 'period': 4, 'time': '11:45 - 12:35', 'subject_code': 'CS3591', 'subject_name': 'Cloud Computing', 'short_name': 'Cloud Comp', 'faculty': 'Dr. Kavitha Ramanathan', 'room': 'IT-301', 'year': 'Third year', 'section': 'A'},
    {'day': 'Wednesday', 'period': 5, 'time': '01:30 - 02:20', 'subject_code': 'CS3591', 'subject_name': 'Cloud Computing', 'short_name': 'Cloud Comp', 'faculty': 'Dr. Kavitha Ramanathan', 'room': 'Cloud Lab', 'year': 'Third year', 'section': 'A'},
    {'day': 'Wednesday', 'period': 6, 'time': '02:20 - 03:10', 'subject_code': 'CS3591', 'subject_name': 'Cloud Computing', 'short_name': 'Cloud Comp', 'faculty': 'Dr. Kavitha Ramanathan', 'room': 'Cloud Lab', 'year': 'Third year', 'section': 'A'},
    # Thursday
    {'day': 'Thursday', 'period': 1, 'time': '09:00 - 09:50', 'subject_code': '24CSVC08', 'subject_name': 'UI & UX Designing', 'short_name': 'UI/UX', 'faculty': 'Prof. Karthikeyan N', 'room': 'IT-301', 'year': 'Third year', 'section': 'A'},
    {'day': 'Thursday', 'period': 2, 'time': '09:50 - 10:40', 'subject_code': 'CS3591', 'subject_name': 'Cloud Computing', 'short_name': 'Cloud Comp', 'faculty': 'Dr. Kavitha Ramanathan', 'room': 'IT-301', 'year': 'Third year', 'section': 'A'},
    {'day': 'Thursday', 'period': 3, 'time': '10:55 - 11:45', 'subject_code': 'IT3511', 'subject_name': 'Full Stack Web Development', 'short_name': 'Full Stack', 'faculty': 'Prof. Priya Dharshini R', 'room': 'IT-301', 'year': 'Third year', 'section': 'A'},
    {'day': 'Thursday', 'period': 4, 'time': '11:45 - 12:35', 'subject_code': 'IT3501', 'subject_name': 'Distributed Computing', 'short_name': 'Dist Comp', 'faculty': 'Prof. Aravind Subramanian', 'room': 'IT-301', 'year': 'Third year', 'section': 'A'},
    {'day': 'Thursday', 'period': 5, 'time': '01:30 - 02:20', 'subject_code': 'AD3501', 'subject_name': 'Foundations of Data Science', 'short_name': 'Data Sci', 'faculty': 'Dr. Senthil Kumar V', 'room': 'Data Lab', 'year': 'Third year', 'section': 'A'},
    {'day': 'Thursday', 'period': 6, 'time': '02:20 - 03:10', 'subject_code': 'AD3501', 'subject_name': 'Foundations of Data Science', 'short_name': 'Data Sci', 'faculty': 'Dr. Senthil Kumar V', 'room': 'Data Lab', 'year': 'Third year', 'section': 'A'},
    # Friday
    {'day': 'Friday', 'period': 1, 'time': '09:00 - 09:50', 'subject_code': 'CS3551', 'subject_name': 'Embedded Systems and IoT', 'short_name': 'IoT & Embed', 'faculty': 'Prof. Meenakshi Sundaram', 'room': 'IT-301', 'year': 'Third year', 'section': 'A'},
    {'day': 'Friday', 'period': 2, 'time': '09:50 - 10:40', 'subject_code': 'AD3501', 'subject_name': 'Foundations of Data Science', 'short_name': 'Data Sci', 'faculty': 'Dr. Senthil Kumar V', 'room': 'IT-301', 'year': 'Third year', 'section': 'A'},
    {'day': 'Friday', 'period': 3, 'time': '10:55 - 11:45', 'subject_code': '24CSVC08', 'subject_name': 'UI & UX Designing', 'short_name': 'UI/UX', 'faculty': 'Prof. Karthikeyan N', 'room': 'Design Studio', 'year': 'Third year', 'section': 'A'},
    {'day': 'Friday', 'period': 4, 'time': '11:45 - 12:35', 'subject_code': 'IT3511', 'subject_name': 'Full Stack Web Development', 'short_name': 'Full Stack', 'faculty': 'Prof. Priya Dharshini R', 'room': 'IT-301', 'year': 'Third year', 'section': 'A'},
    {'day': 'Friday', 'period': 5, 'time': '01:30 - 02:20', 'subject_code': 'IT3501', 'subject_name': 'Distributed Computing', 'short_name': 'Dist Comp', 'faculty': 'Prof. Aravind Subramanian', 'room': 'IT-301', 'year': 'Third year', 'section': 'A'},
    {'day': 'Friday', 'period': 6, 'time': '02:20 - 03:10', 'subject_code': '24CSVC08', 'subject_name': 'UI & UX Designing', 'short_name': 'UI/UX', 'faculty': 'Prof. Karthikeyan N', 'room': 'Design Studio', 'year': 'Third year', 'section': 'A'},
    # Saturday
    {'day': 'Saturday', 'period': 1, 'time': '09:00 - 09:50', 'subject_code': 'IT3511', 'subject_name': 'Full Stack Web Development', 'short_name': 'Full Stack', 'faculty': 'Prof. Priya Dharshini R', 'room': 'FSWD Lab', 'year': 'Third year', 'section': 'A'},
    {'day': 'Saturday', 'period': 2, 'time': '09:50 - 10:40', 'subject_code': 'CS3591', 'subject_name': 'Cloud Computing', 'short_name': 'Cloud Comp', 'faculty': 'Dr. Kavitha Ramanathan', 'room': 'IT-301', 'year': 'Third year', 'section': 'A'},
    {'day': 'Saturday', 'period': 3, 'time': '10:55 - 11:45', 'subject_code': 'AD3501', 'subject_name': 'Foundations of Data Science', 'short_name': 'Data Sci', 'faculty': 'Dr. Senthil Kumar V', 'room': 'IT-301', 'year': 'Third year', 'section': 'A'},
    {'day': 'Saturday', 'period': 4, 'time': '11:45 - 12:35', 'subject_code': 'IT3501', 'subject_name': 'Distributed Computing', 'short_name': 'Dist Comp', 'faculty': 'Prof. Aravind Subramanian', 'room': 'IT-301', 'year': 'Third year', 'section': 'A'},
    # Section B sample slots
    {'day': 'Monday', 'period': 1, 'time': '09:00 - 09:50', 'subject_code': 'AD3501', 'subject_name': 'Foundations of Data Science', 'short_name': 'Data Sci', 'faculty': 'Dr. Senthil Kumar V', 'room': 'IT-302', 'year': 'Third year', 'section': 'B'},
    {'day': 'Monday', 'period': 2, 'time': '09:50 - 10:40', 'subject_code': 'CS3591', 'subject_name': 'Cloud Computing', 'short_name': 'Cloud Comp', 'faculty': 'Dr. Kavitha Ramanathan', 'room': 'IT-302', 'year': 'Third year', 'section': 'B'},
    {'day': 'Tuesday', 'period': 1, 'time': '09:00 - 09:50', 'subject_code': 'IT3511', 'subject_name': 'Full Stack Web Development', 'short_name': 'Full Stack', 'faculty': 'Prof. Priya Dharshini R', 'room': 'IT-302', 'year': 'Third year', 'section': 'B'},
    {'day': 'Wednesday', 'period': 1, 'time': '09:00 - 09:50', 'subject_code': 'CS3551', 'subject_name': 'Embedded Systems and IoT', 'short_name': 'IoT & Embed', 'faculty': 'Prof. Meenakshi Sundaram', 'room': 'IT-302', 'year': 'Third year', 'section': 'B'},
    {'day': 'Thursday', 'period': 1, 'time': '09:00 - 09:50', 'subject_code': 'IT3501', 'subject_name': 'Distributed Computing', 'short_name': 'Dist Comp', 'faculty': 'Prof. Aravind Subramanian', 'room': 'IT-302', 'year': 'Third year', 'section': 'B'},
    {'day': 'Friday', 'period': 1, 'time': '09:00 - 09:50', 'subject_code': '24CSVC08', 'subject_name': 'UI & UX Designing', 'short_name': 'UI/UX', 'faculty': 'Prof. Karthikeyan N', 'room': 'IT-302', 'year': 'Third year', 'section': 'B'},
]


def get_dashboard_summary():
    """Returns aggregated KPIs, charts, grade distribution, and at-risk analytics for the demo dataset."""
    total_students = len(DEMO_STUDENTS)
    total_faculty = len(DEMO_FACULTY)
    active_subjects = len(DEMO_SUBJECTS)

    class_avg = round(sum(s['avg_marks'] for s in DEMO_STUDENTS) / total_students, 1)
    avg_attendance = round(sum(s['attendance_pct'] for s in DEMO_STUDENTS) / total_students, 1)
    avg_gpa = round(sum(s['gpa'] for s in DEMO_STUDENTS) / total_students, 2)

    below_75 = sum(1 for s in DEMO_STUDENTS if s['attendance_pct'] < 75.0)
    between_75_85 = sum(1 for s in DEMO_STUDENTS if 75.0 <= s['attendance_pct'] <= 85.0)
    above_85 = sum(1 for s in DEMO_STUDENTS if s['attendance_pct'] > 85.0)

    at_risk_students = [s for s in DEMO_STUDENTS if s['at_risk']]
    passed_students = sum(1 for s in DEMO_STUDENTS if s['avg_marks'] >= 50.0)
    pass_rate = round((passed_students / total_students) * 100.0, 1)

    # 6-Grade Distribution across all student-subject evaluations
    grade_counts = {'O': 0, 'A+': 0, 'A': 0, 'B+': 0, 'B': 0, 'RA': 0}
    for rec in DEMO_MARKS_RECORDS:
        g = rec['grade']
        if g in grade_counts:
            grade_counts[g] += 1

    # Subject-wise analytics
    subject_analytics = []
    for sub in DEMO_SUBJECTS:
        recs = [r for r in DEMO_MARKS_RECORDS if r['subjectid'] == sub['subjectid']]
        sub_avg = round(sum(r['avg_marks'] for r in recs) / len(recs), 1)
        sub_att = round(sum(r['attendance_pct'] for r in recs) / len(recs), 1)
        sub_pass = round((sum(1 for r in recs if r['passed']) / len(recs)) * 100.0, 1)
        sub_shortage = sum(1 for r in recs if r['attendance_pct'] < 75.0)
        ia1_avg = round(sum(r['ia1_pct'] for r in recs) / len(recs), 1)
        ia2_avg = round(sum(r['ia2_pct'] for r in recs) / len(recs), 1)
        model_vals = [r['model_marks'] for r in recs if r['model_marks'] is not None]
        model_avg = round(sum(model_vals) / len(model_vals), 1) if model_vals else 0.0

        subject_analytics.append({
            'subjectid': sub['subjectid'],
            'subject_code': sub['subject_code'],
            'subject_name': sub['subject_name'],
            'short_name': sub['short_name'],
            'faculty_name': sub['faculty_name'],
            'credits': sub['credits'],
            'avg_marks': sub_avg,
            'avg_attendance': sub_att,
            'pass_rate': sub_pass,
            'shortage_count': sub_shortage,
            'ia1_avg': ia1_avg,
            'ia2_avg': ia2_avg,
            'model_avg': model_avg,
        })

    top_performers = sorted(DEMO_STUDENTS, key=lambda x: x['avg_marks'], reverse=True)[:5]
    at_risk_sorted = sorted(at_risk_students, key=lambda x: (x['attendance_pct'], x['avg_marks']))

    return {
        'kpis': {
            'total_students': total_students,
            'total_faculty': total_faculty,
            'active_subjects': active_subjects,
            'class_average': class_avg,
            'avg_attendance': avg_attendance,
            'avg_gpa': avg_gpa,
            'at_risk_count': len(at_risk_students),
            'below_75_count': below_75,
            'above_75_count': total_students - below_75,
            'pass_rate': pass_rate,
        },
        'attendance_distribution': {
            'below_75': below_75,
            'between_75_85': between_75_85,
            'above_85': above_85,
        },
        'grade_distribution': grade_counts,
        'subject_analytics': subject_analytics,
        'top_performers': top_performers,
        'at_risk_students': at_risk_sorted,
    }


def get_screenshot_gallery():
    """Returns metadata for real application screenshots stored in static/images/showcase/."""
    return [
        {
            'id': 'login',
            'title': 'Secure Multi-Role Login Portal',
            'module': 'Authentication & Access Gateway',
            'image': 'images/showcase/01_login_page.png',
            'caption': 'Official MSEC login interface supporting Student, Staff, and HOD portals alongside passwordless Recruiter Showcase entry.',
            'badge': 'Live Route: /login',
            'is_demo_data': False,
        },
        {
            'id': 'hod_dashboard',
            'title': 'HOD Executive Analytics Dashboard',
            'module': 'HOD Governance Panel',
            'image': 'images/showcase/02_hod_dashboard.png',
            'caption': 'Department-wide KPI summary, subject average performance Chart.js bars, attendance distribution doughnut, and at-risk tracking (captured with sanitized demo data).',
            'badge': 'Sample Data Capture: /hod/dashboard',
            'is_demo_data': True,
        },
        {
            'id': 'staff_dashboard',
            'title': 'Faculty / Staff Subject Dashboard',
            'module': 'Faculty Academic Portal',
            'image': 'images/showcase/03_staff_dashboard.png',
            'caption': 'Subject-level marks visualization, assigned course switcher, and study notes upload manager (captured with sanitized demo data).',
            'badge': 'Sample Data Capture: /staff/dashboard',
            'is_demo_data': True,
        },
        {
            'id': 'student_dashboard',
            'title': 'Student Academic Performance Dashboard',
            'module': 'Student Self-Service Portal',
            'image': 'images/showcase/04_student_dashboard.png',
            'caption': 'Personal attendance KPIs, pass/fail breakdown, short-name subject chart, and quick link to GPA/CGPA calculator (captured with sanitized demo data).',
            'badge': 'Sample Data Capture: /student/dashboard',
            'is_demo_data': True,
        },
        {
            'id': 'attendance_analytics',
            'title': 'Attendance Analytics & Shortage Monitor',
            'module': 'Attendance Management',
            'image': 'images/showcase/05_attendance_analytics.png',
            'caption': '75% statutory attendance threshold monitoring, distribution chart, and shortage intervention table (captured with sanitized demo data).',
            'badge': 'Sample Data Capture: /hod/attendance',
            'is_demo_data': True,
        },
        {
            'id': 'marks_analytics',
            'title': '6-Grade Marks & Assessment Analytics',
            'module': 'Internal Marks Engine',
            'image': 'images/showcase/06_marks_analytics.png',
            'caption': '6-grade color-coded distribution (O, A+, A, B+, B, RA) with class average and 50% pass threshold reference lines (captured with sanitized demo data).',
            'badge': 'Sample Data Capture: /staff/subject-analytics',
            'is_demo_data': True,
        },
        {
            'id': 'excel_ingestion',
            'title': 'Excel / CSV Validation & Ingestion Workflow',
            'module': 'Automated Data Pipeline',
            'image': 'images/showcase/07_excel_ingestion.png',
            'caption': 'Automated Pandas/OpenPyXL validation preview catching duplicates, missing columns, and invalid score ranges prior to commit.',
            'badge': 'Live Route: /hod/csv-upload',
            'is_demo_data': True,
        },
        {
            'id': 'timetable',
            'title': 'Department Weekly Timetable Matrix',
            'module': 'Timetable Management',
            'image': 'images/showcase/08_timetable.png',
            'caption': 'Day-by-day and period-by-period academic schedule with classroom, lab, and faculty allocation filters (captured from interactive demo timetable).',
            'badge': 'Demo Showcase: /recruiter/timetable',
            'is_demo_data': True,
        },
    ]


def generate_sample_excel_bytes():
    """Generates a styled sample .xlsx workbook in memory for the Excel Ingestion Demo."""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Sample_Marks_Upload"

    headers = ["register_no", "student_name", "subject", "marks", "attendance"]
    ws.append(headers)

    sample_rows = [
        ["DEMO24IT001", "Aadhav Krishnan M", "CS3591", 92, 95],
        ["DEMO24IT002", "Divya Bharathi S", "CS3591", 94, 96],
        ["DEMO24IT003", "Harishankar R", "CS3591", 84, 88],
        ["DEMO24IT004", "Nandhini Balasubramanian", "CS3591", 88, 92],
        ["DEMO24IT005", "Pranav Venkatesh K", "CS3591", 68, 72],
        ["DEMO24IT007", "Vigneshwaran T", "CS3591", 44, 67],
    ]
    for r in sample_rows:
        ws.append(r)

    header_fill = PatternFill(start_color="0B1A30", end_color="0B1A30", fill_type="solid")
    header_font = Font(name="Arial", size=11, bold=True, color="FFFFFF")
    thin_border = Border(
        left=Side(style='thin', color='E2E8F0'),
        right=Side(style='thin', color='E2E8F0'),
        top=Side(style='thin', color='E2E8F0'),
        bottom=Side(style='thin', color='E2E8F0'),
    )

    for cell in ws[1]:
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = thin_border
    ws.row_dimensions[1].height = 24

    for row in ws.iter_rows(min_row=2, max_row=ws.max_row):
        for cell in row:
            cell.border = thin_border

    for col in ws.columns:
        col_letter = get_column_letter(col[0].column)
        max_len = max(len(str(c.value or '')) for c in col)
        ws.column_dimensions[col_letter].width = max(max_len + 4, 15)

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf


def _validate_dataframe(df):
    """Validates an uploaded DataFrame strictly against the fictional demo dataset (zero DB access)."""
    df.columns = [str(c).strip().lower() for c in df.columns]

    col_map = {}
    for c in ['register_no', 'regno', 'reg_no', 'register number', 'register no']:
        if c in df.columns:
            col_map['register_no'] = c
            break
    for c in ['student_name', 'name', 'student name']:
        if c in df.columns:
            col_map['student_name'] = c
            break
    for c in ['subject', 'subject_code', 'subject_name', 'course']:
        if c in df.columns:
            col_map['subject'] = c
            break
    for c in ['marks', 'marks_obtained', 'mark', 'score']:
        if c in df.columns:
            col_map['marks'] = c
            break
    for c in ['attendance', 'attendance_pct', 'attendance_percentage', 'att_pct']:
        if c in df.columns:
            col_map['attendance'] = c
            break

    missing_cols = [req for req in ('register_no', 'subject', 'marks') if req not in col_map]
    if missing_cols:
        return {
            'success': False,
            'errors': [
                f"Missing required column(s): {', '.join(missing_cols)}. "
                "Expected columns: register_no, student_name, subject, marks, attendance."
            ],
        }

    demo_reg_map = {s['regno'].upper(): s for s in DEMO_STUDENTS}
    demo_sub_map = {}
    for sub in DEMO_SUBJECTS:
        demo_sub_map[sub['subject_code'].lower()] = sub
        demo_sub_map[sub['subject_name'].lower()] = sub
        demo_sub_map[sub['short_name'].lower()] = sub

    preview_rows = []
    errors = []
    valid_count = 0
    invalid_count = 0
    seen_keys = set()

    for idx, row in df.head(200).iterrows():
        row_num = idx + 1
        row_errors = []

        regno = str(row.get(col_map['register_no'], '')).strip()
        if regno.lower() == 'nan':
            regno = ''
        name_val = str(row.get(col_map.get('student_name', ''), '')).strip() if 'student_name' in col_map else ''
        if name_val.lower() == 'nan':
            name_val = ''
        subj_val = str(row.get(col_map['subject'], '')).strip()
        if subj_val.lower() == 'nan':
            subj_val = ''
        marks_raw = row.get(col_map['marks'], None)
        att_raw = row.get(col_map['attendance'], None) if 'attendance' in col_map else None

        matched_student = demo_reg_map.get(regno.upper()) if regno else None
        if not regno:
            row_errors.append(f"Row {row_num}: Missing register_no.")
        elif not matched_student:
            row_errors.append(f"Row {row_num}: Register '{regno}' not in demo roster (try DEMO24IT001–DEMO24IT024).")
        elif not name_val:
            name_val = matched_student['name']

        matched_subject = demo_sub_map.get(subj_val.lower()) if subj_val else None
        if not subj_val:
            row_errors.append(f"Row {row_num}: Missing subject code or name.")
        elif not matched_subject:
            row_errors.append(f"Row {row_num}: Subject '{subj_val}' not found in Semester 5 demo curriculum.")

        marks_num = None
        try:
            if pd.isna(marks_raw):
                raise ValueError("Empty marks")
            marks_num = float(marks_raw)
            if marks_num < 0 or marks_num > 100:
                row_errors.append(f"Row {row_num}: Marks '{marks_num}' out of valid range (0–100).")
        except (ValueError, TypeError):
            row_errors.append(f"Row {row_num}: Non-numeric marks value '{marks_raw}'.")

        att_num = None
        if att_raw is not None and not pd.isna(att_raw) and str(att_raw).strip() != '':
            try:
                att_num = float(att_raw)
                if att_num < 0 or att_num > 100:
                    row_errors.append(f"Row {row_num}: Attendance '{att_num}%' must be between 0 and 100.")
            except (ValueError, TypeError):
                row_errors.append(f"Row {row_num}: Non-numeric attendance '{att_raw}'.")

        dup_key = (regno.upper(), subj_val.lower())
        if dup_key in seen_keys and regno and subj_val:
            row_errors.append(f"Row {row_num}: Duplicate entry for ({regno}, {subj_val}).")
        else:
            seen_keys.add(dup_key)

        is_valid = len(row_errors) == 0
        if is_valid:
            valid_count += 1
        else:
            invalid_count += 1
            errors.extend(row_errors)

        grade, _, _ = _classify_grade(marks_num if is_valid else None)
        preview_rows.append({
            'row_num': row_num,
            'regno': regno or '—',
            'student_name': name_val or (matched_student['name'] if matched_student else '—'),
            'subject': matched_subject['subject_name'] if matched_subject else (subj_val or '—'),
            'subject_code': matched_subject['subject_code'] if matched_subject else '—',
            'marks': marks_num if marks_num is not None else str(marks_raw),
            'attendance': att_num if att_num is not None else ('—' if att_raw is None or pd.isna(att_raw) else str(att_raw)),
            'grade': grade if is_valid else 'ERR',
            'is_valid': is_valid,
            'errors': row_errors,
        })

    return {
        'success': True,
        'total_rows': len(preview_rows),
        'valid_count': valid_count,
        'invalid_count': invalid_count,
        'errors': errors,
        'preview_rows': preview_rows,
        'read_only_notice': 'SANDBOX DRY-RUN: Validated in memory only. Zero records written to production database.',
    }


def parse_and_validate_demo_excel(file_bytes, filename):
    """
    Validates uploaded Excel/CSV bytes strictly in memory.
    Enforces extension, size, and magic-byte header checks.
    """
    if not filename or '.' not in filename:
        return {'success': False, 'errors': ['Missing or invalid filename.']}

    _, ext = os.path.splitext(filename)
    ext = ext.lower()
    if ext not in DEMO_ALLOWED_EXTENSIONS:
        return {'success': False, 'errors': [f"Unsupported file type '{ext}'. Allowed: .xlsx, .xls, .csv"]}

    if not file_bytes:
        return {'success': False, 'errors': ['Uploaded file is empty.']}

    if len(file_bytes) > DEMO_MAX_UPLOAD_BYTES:
        return {'success': False, 'errors': ['File exceeds the 2 MB demo upload limit.']}

    # Magic-byte verification
    if ext == '.xlsx' and not file_bytes.startswith(b'PK\x03\x04'):
        return {'success': False, 'errors': ['Invalid .xlsx file header (expected ZIP/OpenXML signature).']}
    if ext == '.xls' and not file_bytes.startswith(b'\xD0\xCF\x11\xE0'):
        return {'success': False, 'errors': ['Invalid .xls file header.']}

    buf = io.BytesIO(file_bytes)
    try:
        if ext == '.csv':
            df = pd.read_csv(buf)
        elif ext == '.xlsx':
            df = pd.read_excel(buf, engine='openpyxl')
        else:
            df = pd.read_excel(buf)
    except Exception as exc:
        return {'success': False, 'errors': [f'Failed to parse spreadsheet: {str(exc)}']}

    if df.empty:
        return {'success': False, 'errors': ['The uploaded spreadsheet contains no data rows.']}

    return _validate_dataframe(df)


def get_builtin_sample_preview():
    """Returns a deterministic sample validation run showcasing valid, out-of-range, and duplicate rows."""
    df = pd.DataFrame([
        {'register_no': 'DEMO24IT001', 'student_name': 'Aadhav Krishnan M', 'subject': 'CS3591', 'marks': 92, 'attendance': 95},
        {'register_no': 'DEMO24IT002', 'student_name': 'Divya Bharathi S', 'subject': 'CS3591', 'marks': 94, 'attendance': 96},
        {'register_no': 'DEMO24IT005', 'student_name': 'Pranav Venkatesh K', 'subject': 'CS3591', 'marks': 68, 'attendance': 72},
        {'register_no': 'DEMO24IT007', 'student_name': 'Vigneshwaran T', 'subject': 'CS3591', 'marks': 44, 'attendance': 67},
        {'register_no': 'DEMO24IT001', 'student_name': 'Aadhav Krishnan M', 'subject': 'CS3591', 'marks': 92, 'attendance': 95},
        {'register_no': 'DEMO24IT009', 'student_name': 'Deepak Rajendran', 'subject': 'CS3591', 'marks': 112, 'attendance': 81},
        {'register_no': 'UNKNOWN999', 'student_name': 'Test Unmatched', 'subject': 'CS3591', 'marks': 75, 'attendance': 85},
    ])
    return _validate_dataframe(df)
