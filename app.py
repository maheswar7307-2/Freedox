"""
Flask Application — Student Result Management System
=====================================================
- Dashboard with live DB statistics
- Student CRUD (Add, Update, Delete)
- Results browser with filters
- All numbers are computed from the database — nothing hardcoded
"""

from flask import Flask, jsonify, request, render_template
from models import get_db_connection, init_db

app = Flask(__name__)


# ═══════════════════════════════════════════════════════════════════════
# DATABASE QUERY HELPERS
# ═══════════════════════════════════════════════════════════════════════

def get_dashboard_stats():
    """Calculate all dashboard statistics from actual database records."""
    conn = get_db_connection()
    c = conn.cursor()
    stats = {}

    c.execute("SELECT COUNT(*) as cnt FROM students")
    stats["total_students"] = c.fetchone()["cnt"]

    c.execute("SELECT COUNT(*) as cnt FROM courses")
    stats["total_courses"] = c.fetchone()["cnt"]

    c.execute("SELECT COUNT(*) as cnt FROM semesters")
    stats["total_semesters"] = c.fetchone()["cnt"]

    c.execute("SELECT COUNT(*) as cnt FROM enrollments")
    stats["total_enrollments"] = c.fetchone()["cnt"]

    c.execute("SELECT COUNT(*) as cnt FROM results")
    stats["total_results"] = c.fetchone()["cnt"]

    c.execute("SELECT COUNT(*) as cnt FROM results WHERE status='PASS'")
    stats["pass_count"] = c.fetchone()["cnt"]

    c.execute("SELECT COUNT(*) as cnt FROM results WHERE status='FAIL'")
    stats["fail_count"] = c.fetchone()["cnt"]

    total = stats["pass_count"] + stats["fail_count"]
    stats["pass_rate"] = round(stats["pass_count"] / total * 100, 1) if total > 0 else 0
    stats["fail_rate"] = round(stats["fail_count"] / total * 100, 1) if total > 0 else 0

    c.execute("SELECT ROUND(AVG(percentage),1) as avg_pct FROM results")
    stats["avg_percentage"] = c.fetchone()["avg_pct"] or 0

    # Grade distribution
    c.execute("""
        SELECT grade, COUNT(*) as cnt,
               ROUND(COUNT(*)*100.0/(SELECT COUNT(*) FROM results),1) as pct
        FROM results GROUP BY grade
        ORDER BY CASE grade
            WHEN 'O' THEN 1 WHEN 'A+' THEN 2 WHEN 'A' THEN 3
            WHEN 'B+' THEN 4 WHEN 'B' THEN 5 WHEN 'C' THEN 6 WHEN 'F' THEN 7
        END
    """)
    stats["grade_distribution"] = [dict(r) for r in c.fetchall()]

    # Department-wise pass rate
    c.execute("""
        SELECT d.code as dept,
               COUNT(*) as total,
               SUM(CASE WHEN r.status='PASS' THEN 1 ELSE 0 END) as passed,
               ROUND(SUM(CASE WHEN r.status='PASS' THEN 1 ELSE 0 END)*100.0/COUNT(*),1) as pass_rate
        FROM results r
        JOIN enrollments e ON r.enrollment_id = e.id
        JOIN students s ON e.student_id = s.id
        JOIN departments d ON s.department_id = d.id
        GROUP BY d.code
    """)
    stats["dept_pass_rates"] = [dict(r) for r in c.fetchall()]

    # Course-wise average
    c.execute("""
        SELECT c.course_name, ROUND(AVG(r.percentage),1) as avg_pct
        FROM results r
        JOIN enrollments e ON r.enrollment_id = e.id
        JOIN courses c ON e.course_id = c.id
        GROUP BY c.id ORDER BY avg_pct DESC
    """)
    stats["course_averages"] = [dict(r) for r in c.fetchall()]

    # Semester-wise stats
    c.execute("""
        SELECT sem.name,
               COUNT(*) as total,
               SUM(CASE WHEN r.status='PASS' THEN 1 ELSE 0 END) as passed,
               ROUND(AVG(r.percentage),1) as avg_pct
        FROM results r
        JOIN enrollments e ON r.enrollment_id = e.id
        JOIN semesters sem ON e.semester_id = sem.id
        GROUP BY sem.id
    """)
    stats["semester_stats"] = [dict(r) for r in c.fetchall()]

    # Top 5 students by average percentage
    c.execute("""
        SELECT s.student_id, s.first_name || ' ' || s.last_name as name,
               d.code as dept, ROUND(AVG(r.percentage),1) as avg_pct
        FROM results r
        JOIN enrollments e ON r.enrollment_id = e.id
        JOIN students s ON e.student_id = s.id
        JOIN departments d ON s.department_id = d.id
        GROUP BY s.id ORDER BY avg_pct DESC LIMIT 5
    """)
    stats["top_students"] = [dict(r) for r in c.fetchall()]

    conn.close()
    return stats


# ═══════════════════════════════════════════════════════════════════════
# PAGE ROUTES
# ═══════════════════════════════════════════════════════════════════════

@app.route("/")
def dashboard():
    return render_template("dashboard.html", active_page="dashboard")


@app.route("/students")
def students_page():
    return render_template("students.html", active_page="students")


@app.route("/results")
def results_page():
    return render_template("results.html", active_page="results")


@app.route("/courses")
def courses_page():
    return render_template("courses.html", active_page="courses")


@app.route("/enrollments")
def enrollments_page():
    return render_template("enrollments.html", active_page="enrollments")


@app.route("/assessments")
def assessments_page():
    return render_template("assessments.html", active_page="assessments")


@app.route("/reports")
def reports_page():
    return render_template("reports.html", active_page="reports")



# ═══════════════════════════════════════════════════════════════════════
# API: DASHBOARD
# ═══════════════════════════════════════════════════════════════════════

@app.route("/api/dashboard")
def api_dashboard():
    """JSON endpoint for dashboard stats — all from DB."""
    return jsonify(get_dashboard_stats())


# ═══════════════════════════════════════════════════════════════════════
# API: DEPARTMENTS
# ═══════════════════════════════════════════════════════════════════════

@app.route("/api/departments")
def api_departments():
    conn = get_db_connection()
    rows = conn.execute("SELECT * FROM departments ORDER BY code").fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


# ═══════════════════════════════════════════════════════════════════════
# API: STUDENTS — Full CRUD
# ═══════════════════════════════════════════════════════════════════════

@app.route("/api/students", methods=["GET"])
def api_students_list():
    conn = get_db_connection()
    rows = conn.execute("""
        SELECT s.*, d.name as dept_name, d.code as dept_code
        FROM students s JOIN departments d ON s.department_id = d.id
        ORDER BY s.student_id
    """).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@app.route("/api/students", methods=["POST"])
def api_student_create():
    """Create a new student."""
    data = request.get_json()
    required = ["student_id", "first_name", "last_name", "department_id", "program", "academic_year", "current_semester"]
    for field in required:
        if not data.get(field):
            return jsonify({"error": f"Missing required field: {field}"}), 400

    conn = get_db_connection()
    try:
        conn.execute(
            """INSERT INTO students (student_id, first_name, last_name, department_id, program, academic_year, current_semester, email)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (data["student_id"], data["first_name"], data["last_name"],
             data["department_id"], data["program"], data["academic_year"],
             data["current_semester"], data.get("email"))
        )
        conn.commit()
        return jsonify({"message": "Student created successfully"}), 201
    except Exception as e:
        conn.rollback()
        error_msg = str(e)
        if "UNIQUE constraint" in error_msg:
            return jsonify({"error": f"Student ID '{data['student_id']}' already exists"}), 409
        return jsonify({"error": error_msg}), 500
    finally:
        conn.close()


@app.route("/api/students/<int:id>", methods=["GET"])
def api_student_get(id):
    """Get a single student by internal ID."""
    conn = get_db_connection()
    row = conn.execute("""
        SELECT s.*, d.name as dept_name, d.code as dept_code
        FROM students s JOIN departments d ON s.department_id = d.id
        WHERE s.id = ?
    """, (id,)).fetchone()
    conn.close()
    if not row:
        return jsonify({"error": "Student not found"}), 404
    return jsonify(dict(row))


@app.route("/api/students/<int:id>", methods=["PUT"])
def api_student_update(id):
    """Update an existing student."""
    data = request.get_json()
    conn = get_db_connection()

    # Check exists
    existing = conn.execute("SELECT id FROM students WHERE id = ?", (id,)).fetchone()
    if not existing:
        conn.close()
        return jsonify({"error": "Student not found"}), 404

    try:
        conn.execute(
            """UPDATE students SET
               student_id = ?, first_name = ?, last_name = ?,
               department_id = ?, program = ?, academic_year = ?,
               current_semester = ?, email = ?
               WHERE id = ?""",
            (data["student_id"], data["first_name"], data["last_name"],
             data["department_id"], data["program"], data["academic_year"],
             data["current_semester"], data.get("email"), id)
        )
        conn.commit()
        return jsonify({"message": "Student updated successfully"})
    except Exception as e:
        conn.rollback()
        error_msg = str(e)
        if "UNIQUE constraint" in error_msg:
            return jsonify({"error": f"Student ID '{data['student_id']}' already in use"}), 409
        return jsonify({"error": error_msg}), 500
    finally:
        conn.close()


@app.route("/api/students/<int:id>", methods=["DELETE"])
def api_student_delete(id):
    """Delete a student and all related records (cascading)."""
    conn = get_db_connection()
    student = conn.execute("SELECT student_id, first_name, last_name FROM students WHERE id = ?", (id,)).fetchone()
    if not student:
        conn.close()
        return jsonify({"error": "Student not found"}), 404

    try:
        # Get all enrollment IDs for this student
        enrollments = conn.execute("SELECT id FROM enrollments WHERE student_id = ?", (id,)).fetchall()
        enrollment_ids = [e["id"] for e in enrollments]

        # Delete results and assessments for these enrollments
        if enrollment_ids:
            placeholders = ",".join("?" * len(enrollment_ids))
            conn.execute(f"DELETE FROM results WHERE enrollment_id IN ({placeholders})", enrollment_ids)
            conn.execute(f"DELETE FROM assessments WHERE enrollment_id IN ({placeholders})", enrollment_ids)

        # Delete enrollments
        conn.execute("DELETE FROM enrollments WHERE student_id = ?", (id,))

        # Delete the student
        conn.execute("DELETE FROM students WHERE id = ?", (id,))
        conn.commit()

        return jsonify({"message": f"Student {student['first_name']} {student['last_name']} deleted successfully"})
    except Exception as e:
        conn.rollback()
        return jsonify({"error": str(e)}), 500
    finally:
        conn.close()


# ═══════════════════════════════════════════════════════════════════════
# API: RESULTS
# ═══════════════════════════════════════════════════════════════════════

@app.route("/api/results")
def api_results():
    conn = get_db_connection()
    rows = conn.execute("""
        SELECT s.student_id, s.first_name || ' ' || s.last_name as student_name,
               c.course_code, c.course_name, sem.name as semester,
               r.total_marks, r.max_total_marks, r.percentage, r.grade, r.status
        FROM results r
        JOIN enrollments e ON r.enrollment_id = e.id
        JOIN students s ON e.student_id = s.id
        JOIN courses c ON e.course_id = c.id
        JOIN semesters sem ON e.semester_id = sem.id
        ORDER BY s.student_id, sem.semester_number, c.course_code
    """).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@app.route("/api/results/<student_id>")
def api_student_results(student_id):
    conn = get_db_connection()
    rows = conn.execute("""
        SELECT c.course_code, c.course_name, sem.name as semester,
               r.total_marks, r.max_total_marks, r.percentage, r.grade, r.status
        FROM results r
        JOIN enrollments e ON r.enrollment_id = e.id
        JOIN students s ON e.student_id = s.id
        JOIN courses c ON e.course_id = c.id
        JOIN semesters sem ON e.semester_id = sem.id
        WHERE s.student_id = ?
        ORDER BY sem.semester_number, c.course_code
    """, (student_id,)).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


# ═══════════════════════════════════════════════════════════════════════
# API: COURSES, ENROLLMENTS, ASSESSMENTS
# ═══════════════════════════════════════════════════════════════════════

@app.route("/api/courses")
def api_courses():
    conn = get_db_connection()
    rows = conn.execute("""
        SELECT 
            c.*, 
            d.code as dept_code,
            (SELECT COUNT(DISTINCT e.student_id) FROM enrollments e WHERE e.course_id = c.id) as students_enrolled,
            (
                SELECT ROUND(AVG(r.percentage), 1) 
                FROM results r 
                JOIN enrollments e ON r.enrollment_id = e.id 
                WHERE e.course_id = c.id
            ) as avg_marks_pct,
            (
                SELECT 
                    CASE 
                        WHEN COUNT(r.id) = 0 THEN 0 
                        ELSE ROUND(SUM(CASE WHEN r.status='PASS' THEN 1 ELSE 0 END)*100.0/COUNT(r.id), 1) 
                    END 
                FROM results r 
                JOIN enrollments e ON r.enrollment_id = e.id 
                WHERE e.course_id = c.id
            ) as pass_pct
        FROM courses c 
        JOIN departments d ON c.department_id = d.id 
        ORDER BY c.course_code
    """).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@app.route("/api/enrollments")
def api_enrollments():
    conn = get_db_connection()
    rows = conn.execute("""
        SELECT e.id, s.student_id, s.first_name || ' ' || s.last_name as student_name,
               c.course_code, c.course_name, sem.name as semester,
               COALESCE(r.status, 'Enrolled') as status
        FROM enrollments e
        JOIN students s ON e.student_id = s.id
        JOIN courses c ON e.course_id = c.id
        JOIN semesters sem ON e.semester_id = sem.id
        LEFT JOIN results r ON e.id = r.enrollment_id
        ORDER BY s.student_id, c.course_code
    """).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@app.route("/api/assessments")
def api_assessments():
    conn = get_db_connection()
    rows = conn.execute("""
        SELECT a.id, s.student_id, s.first_name || ' ' || s.last_name as student_name,
               c.course_code, a.assessment_type, a.marks_obtained, a.max_marks
        FROM assessments a
        JOIN enrollments e ON a.enrollment_id = e.id
        JOIN students s ON e.student_id = s.id
        JOIN courses c ON e.course_id = c.id
        ORDER BY c.course_code, s.student_id
    """).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


# ═══════════════════════════════════════════════════════════════════════
# MAIN
# ═══════════════════════════════════════════════════════════════════════

def get_local_ip():
    """Detect the laptop's local IPv4 address on the current network."""
    import socket
    try:
        # Connect to an external address to determine the local IP
        # (no data is actually sent)
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "Unable to detect"


if __name__ == "__main__":
    init_db()

    local_ip = get_local_ip()

    print("")
    print("=" * 54)
    print("  EduTrack Academic Result Management System")
    print("=" * 54)
    print("")
    print(f"  Local:     http://127.0.0.1:5000")
    print(f"  Network:   http://{local_ip}:5000")
    print("")
    print(f"  Other devices on the same Wi-Fi can open:")
    print(f"  http://{local_ip}:5000")
    print("")
    print("=" * 54)
    print("")

    app.run(host="0.0.0.0", debug=True, port=5000)
