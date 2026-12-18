"""
Recruiter Showcase Blueprint (/recruiter).

Provides passwordless, strictly read-only interactive demo access and
project documentation backed exclusively by fictional in-memory data.
"""
from flask import (
    Blueprint, render_template, jsonify, request, session,
    redirect, url_for, send_file
)
from services.recruiter_demo_data import (
    DEMO_SUBJECTS,
    DEMO_FACULTY,
    DEMO_STUDENTS,
    DEMO_MARKS_RECORDS,
    DEMO_ATTENDANCE_RECORDS,
    DEMO_TIMETABLE,
    DEMO_MAX_UPLOAD_BYTES,
    get_dashboard_summary,
    get_screenshot_gallery,
    generate_sample_excel_bytes,
    parse_and_validate_demo_excel,
    get_builtin_sample_preview,
)

recruiter_bp = Blueprint('recruiter', __name__, url_prefix='/recruiter')

_AUTH_SESSION_KEYS = (
    'user_id',
    'username',
    'role',
    'student_id',
    'staff_id',
    'display_name',
    'last_activity',
    'cached_csv_valid_data',
)

_ALLOWED_POST_ENDPOINTS = {'recruiter.api_excel_demo_preview'}


@recruiter_bp.before_request
def enforce_recruiter_isolation_and_readonly():
    """
    1. Ensures recruiter sessions NEVER inherit authenticated student/staff/HOD sessions.
    2. Enforces strict backend read-only access (blocks mutations).
    """
    for key in _AUTH_SESSION_KEYS:
        session.pop(key, None)
    session['recruiter_demo'] = True

    if request.method not in ('GET', 'HEAD', 'OPTIONS'):
        if request.endpoint in _ALLOWED_POST_ENDPOINTS and request.method == 'POST':
            return None
        return jsonify({
            'error': 'Forbidden: Recruiter Showcase Mode is strictly read-only. Production mutations are disabled.',
            'read_only': True,
        }), 403
    return None


@recruiter_bp.route('/enter')
def enter_demo():
    return redirect(url_for('recruiter.overview'))


@recruiter_bp.route('/')
@recruiter_bp.route('/overview')
def overview():
    summary = get_dashboard_summary()
    screenshots = get_screenshot_gallery()
    return render_template(
        'recruiter/overview.html',
        summary=summary,
        screenshots=screenshots[:4],
    )


@recruiter_bp.route('/dashboard')
def dashboard():
    summary = get_dashboard_summary()
    return render_template('recruiter/dashboard.html', summary=summary, subjects=DEMO_SUBJECTS)


@recruiter_bp.route('/students')
def students():
    return render_template('recruiter/students.html', subjects=DEMO_SUBJECTS)


@recruiter_bp.route('/attendance')
def attendance():
    return render_template('recruiter/attendance.html', subjects=DEMO_SUBJECTS)


@recruiter_bp.route('/marks')
def marks():
    return render_template('recruiter/marks.html', subjects=DEMO_SUBJECTS)


@recruiter_bp.route('/timetable')
def timetable():
    return render_template('recruiter/timetable.html')


@recruiter_bp.route('/faculty')
def faculty():
    return render_template('recruiter/faculty.html', faculty_list=DEMO_FACULTY)


@recruiter_bp.route('/excel-demo')
def excel_demo():
    return render_template('recruiter/excel_demo.html', subjects=DEMO_SUBJECTS)


@recruiter_bp.route('/documentation')
def documentation():
    screenshots = get_screenshot_gallery()
    return render_template('recruiter/documentation.html', screenshots=screenshots)


@recruiter_bp.route('/exit')
def exit_demo():
    session.pop('recruiter_demo', None)
    return redirect(url_for('auth.login'))


# =========================================================================
# READ-ONLY DEMO API ENDPOINTS (FICTIONAL IN-MEMORY DATA ONLY)
# =========================================================================

@recruiter_bp.route('/api/dashboard')
def api_dashboard():
    return jsonify(get_dashboard_summary())


@recruiter_bp.route('/api/students')
def api_students():
    search = (request.args.get('search') or '').strip().lower()
    year = request.args.get('year') or 'All'
    section = request.args.get('section') or 'All'
    risk = request.args.get('risk') or 'all'
    sort_by = request.args.get('sort') or 'regno'

    filtered = []
    for s in DEMO_STUDENTS:
        if year != 'All' and s['year'] != year:
            continue
        if section != 'All' and s['section'] != section:
            continue
        if risk == 'at_risk' and not s['at_risk']:
            continue
        if risk == 'on_track' and s['at_risk']:
            continue
        if risk == 'shortage' and not s['is_low_attendance']:
            continue
        if search:
            haystack = f"{s['regno']} {s['name']} {s['email']} {s['risk_reason']}".lower()
            if search not in haystack:
                continue
        filtered.append({
            'studentid': s['studentid'],
            'regno': s['regno'],
            'name': s['name'],
            'department': s['department'],
            'year': s['year'],
            'semester': s['semester'],
            'section': s['section'],
            'email': s['email'],
            'attendance_pct': s['attendance_pct'],
            'avg_marks': s['avg_marks'],
            'gpa': s['gpa'],
            'cgpa': s['cgpa'],
            'overall_grade': s['overall_grade'],
            'overall_grade_color': s['overall_grade_color'],
            'passed_subjects': s['passed_subjects'],
            'failed_subjects': s['failed_subjects'],
            'at_risk': s['at_risk'],
            'risk_reason': s['risk_reason'],
        })

    if sort_by == 'name':
        filtered.sort(key=lambda x: x['name'])
    elif sort_by == 'marks_desc':
        filtered.sort(key=lambda x: x['avg_marks'], reverse=True)
    elif sort_by == 'marks_asc':
        filtered.sort(key=lambda x: x['avg_marks'])
    elif sort_by == 'att_asc':
        filtered.sort(key=lambda x: x['attendance_pct'])
    elif sort_by == 'gpa_desc':
        filtered.sort(key=lambda x: x['gpa'], reverse=True)
    else:
        filtered.sort(key=lambda x: x['regno'])

    return jsonify({'students': filtered, 'total': len(filtered)})


@recruiter_bp.route('/api/students/<int:student_id>')
def api_student_detail(student_id):
    student = next((s for s in DEMO_STUDENTS if s['studentid'] == student_id), None)
    if not student:
        return jsonify({'error': 'Demo student not found.'}), 404
    return jsonify({'student': student})


@recruiter_bp.route('/api/attendance')
def api_attendance():
    subject_id = request.args.get('subject_id', 'All')
    status = request.args.get('status', 'All')
    search = (request.args.get('search') or '').strip().lower()

    summary = get_dashboard_summary()
    records = []
    for rec in DEMO_ATTENDANCE_RECORDS:
        if subject_id != 'All' and str(rec['subjectid']) != str(subject_id):
            continue
        if status != 'All' and rec['att_status'].lower() != status.lower():
            continue
        if search:
            haystack = f"{rec['regno']} {rec['student_name']} {rec['subject_code']} {rec['subject_name']}".lower()
            if search not in haystack:
                continue
        records.append({
            'regno': rec['regno'],
            'student_name': rec['student_name'],
            'year': rec['year'],
            'section': rec['section'],
            'subject_code': rec['subject_code'],
            'subject_name': rec['subject_name'],
            'short_name': rec['short_name'],
            'attended_hours': rec['attended_hours'],
            'total_hours': rec['total_hours'],
            'attendance_pct': rec['attendance_pct'],
            'att_status': rec['att_status'],
        })

    return jsonify({
        'subject_summary': summary['subject_analytics'],
        'distribution': summary['attendance_distribution'],
        'records': records,
    })


@recruiter_bp.route('/api/marks')
def api_marks():
    subject_id = request.args.get('subject_id', '101')
    grade_filter = request.args.get('grade', 'All')
    search = (request.args.get('search') or '').strip().lower()
    sort_by = request.args.get('sort', 'marks_desc')

    records = []
    for rec in DEMO_MARKS_RECORDS:
        if subject_id != 'All' and str(rec['subjectid']) != str(subject_id):
            continue
        if grade_filter != 'All' and rec['grade'] != grade_filter:
            continue
        if search:
            haystack = f"{rec['regno']} {rec['student_name']} {rec['subject_code']} {rec['subject_name']}".lower()
            if search not in haystack:
                continue
        records.append(rec)

    if sort_by == 'regno':
        records.sort(key=lambda x: x['regno'])
    elif sort_by == 'marks_asc':
        records.sort(key=lambda x: x['avg_marks'])
    else:
        records.sort(key=lambda x: x['avg_marks'], reverse=True)

    grade_counts = {'O': 0, 'A+': 0, 'A': 0, 'B+': 0, 'B': 0, 'RA': 0}
    for r in records:
        if r['grade'] in grade_counts:
            grade_counts[r['grade']] += 1

    avg_score = round(sum(r['avg_marks'] for r in records) / len(records), 1) if records else 0.0
    pass_pct = round((sum(1 for r in records if r['passed']) / len(records)) * 100.0, 1) if records else 0.0

    summary = get_dashboard_summary()
    return jsonify({
        'records': records,
        'grade_distribution': grade_counts,
        'selected_avg': avg_score,
        'selected_pass_rate': pass_pct,
        'subject_analytics': summary['subject_analytics'],
        'overall_grade_distribution': summary['grade_distribution'],
    })


@recruiter_bp.route('/api/timetable')
def api_timetable():
    year = request.args.get('year', 'Third year')
    section = request.args.get('section', 'A')
    day = request.args.get('day', 'All')

    slots = [
        slot for slot in DEMO_TIMETABLE
        if (year == 'All' or slot['year'] == year)
        and (section == 'All' or slot['section'] == section)
        and (day == 'All' or slot['day'] == day)
    ]
    return jsonify({'slots': slots})


@recruiter_bp.route('/api/faculty')
def api_faculty():
    search = (request.args.get('search') or '').strip().lower()
    items = DEMO_FACULTY
    if search:
        items = [
            f for f in DEMO_FACULTY
            if search in f"{f['name']} {f['designation']} {f['specialization']} {' '.join(f['subjects'])}".lower()
        ]
    return jsonify({'faculty': items})


@recruiter_bp.route('/api/excel-demo/sample-preview')
def api_excel_demo_sample_preview():
    return jsonify(get_builtin_sample_preview())


@recruiter_bp.route('/api/excel-demo/sample-template')
def api_excel_demo_sample_template():
    buf = generate_sample_excel_bytes()
    return send_file(
        buf,
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        as_attachment=True,
        download_name='msec_demo_marks_template.xlsx',
    )


@recruiter_bp.route('/api/excel-demo/preview', methods=['POST'])
def api_excel_demo_preview():
    if request.content_length and request.content_length > DEMO_MAX_UPLOAD_BYTES + 4096:
        return jsonify({
            'success': False,
            'errors': ['File size exceeds the 2 MB demo upload limit.'],
        }), 413

    if 'file' not in request.files:
        return jsonify({'success': False, 'errors': ['No file selected for validation.']}), 400

    uploaded = request.files['file']
    if not uploaded or not uploaded.filename:
        return jsonify({'success': False, 'errors': ['Please select a valid .xlsx, .xls, or .csv file.']}), 400

    file_bytes = uploaded.read(DEMO_MAX_UPLOAD_BYTES + 1)
    if len(file_bytes) > DEMO_MAX_UPLOAD_BYTES:
        return jsonify({
            'success': False,
            'errors': ['File size exceeds the 2 MB demo upload limit.'],
        }), 413

    result = parse_and_validate_demo_excel(file_bytes, uploaded.filename)
    status_code = 200 if result.get('success') else 400
    return jsonify(result), status_code
