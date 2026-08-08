"""
seed.py — Database Seeding Script for Student Result Management System
========================================================================

Generates realistic dummy data for the V07 Hackathon requirement:
  ✓ 30+ students with Indian-style names
  ✓ 5+ courses with proper course codes
  ✓ 2+ semesters
  ✓ Enrollment records across multiple semesters
  ✓ Assessment records (IA1, IA2, End Semester Exam)
  ✓ Results calculated from actual assessment marks
  ✓ Realistic mix of PASS (~80%) and FAIL (~20%)
  ✓ Variety: excellent, average, borderline, fail

Usage:
    python seed.py           # Seed the database
    python seed.py --reset   # Drop & recreate tables, then seed
"""

import sqlite3
import random
import sys
import os
from models import get_db_connection, init_db, DATABASE_PATH

# ═══════════════════════════════════════════════════════════════════════
# CONFIGURATION
# ═══════════════════════════════════════════════════════════════════════

RANDOM_SEED = 42  # For reproducibility

# ── Indian-style Names ───────────────────────────────────────────────
FIRST_NAMES_MALE = [
    "Aarav", "Rahul", "Vikram", "Arjun", "Karthik",
    "Siddharth", "Aditya", "Rohan", "Nikhil", "Pranav",
    "Deepak", "Suresh", "Manoj", "Amit", "Varun",
    "Harish", "Ganesh", "Ravi", "Sachin", "Akash",
    "Vishal", "Anand", "Pradeep", "Rajesh", "Naveen",
]

FIRST_NAMES_FEMALE = [
    "Ananya", "Priya", "Sneha", "Divya", "Kavya",
    "Meera", "Pooja", "Shreya", "Rithika", "Nandini",
    "Aishwarya", "Lakshmi", "Swathi", "Bhavana", "Pallavi",
]

LAST_NAMES = [
    "Sharma", "Patel", "Reddy", "Kumar", "Nair",
    "Iyer", "Shetty", "Hegde", "Gowda", "Rao",
    "Kulkarni", "Desai", "Joshi", "Menon", "Pillai",
    "Bhat", "Kamath", "Acharya", "Pai", "Naik",
    "Verma", "Gupta", "Singh", "Das", "Sinha",
]

# ── Departments ──────────────────────────────────────────────────────
DEPARTMENTS = [
    {"name": "Electronics & Communication Engineering", "code": "ECE"},
    {"name": "Computer Science Engineering", "code": "CSE"},
    {"name": "Information Science & Engineering", "code": "ISE"},
    {"name": "Electrical & Electronics Engineering", "code": "EEE"},
]

# ── Programs (mapped to departments) ────────────────────────────────
PROGRAMS = {
    "ECE": "B.E. Electronics & Communication Engineering",
    "CSE": "B.E. Computer Science Engineering",
    "ISE": "B.E. Information Science & Engineering",
    "EEE": "B.E. Electrical & Electronics Engineering",
}

# ── Courses ──────────────────────────────────────────────────────────
COURSES = [
    {"code": "CS101", "name": "C Programming",            "credits": 4, "dept": "CSE"},
    {"code": "EC201", "name": "Digital Electronics",       "credits": 4, "dept": "ECE"},
    {"code": "MA101", "name": "Engineering Mathematics",   "credits": 4, "dept": "CSE"},
    {"code": "EC301", "name": "Signals and Systems",       "credits": 3, "dept": "ECE"},
    {"code": "CS201", "name": "Data Structures",           "credits": 4, "dept": "CSE"},
    {"code": "CS301", "name": "Computer Networks",         "credits": 3, "dept": "CSE"},
    {"code": "EC202", "name": "Analog Electronics",        "credits": 3, "dept": "ECE"},
    {"code": "PH101", "name": "Engineering Physics",       "credits": 3, "dept": "EEE"},
]

# ── Semesters ────────────────────────────────────────────────────────
SEMESTERS = [
    {"name": "Semester 1 — 2025-26", "academic_year": "2025-26", "semester_number": 1,
     "start_date": "2025-08-01", "end_date": "2025-12-15", "is_active": 0},
    {"name": "Semester 2 — 2025-26", "academic_year": "2025-26", "semester_number": 2,
     "start_date": "2026-01-10", "end_date": "2026-05-30", "is_active": 1},
]

# ── Assessment Configuration ────────────────────────────────────────
ASSESSMENTS = [
    {"type": "Internal Assessment 1", "max_marks": 20},
    {"type": "Internal Assessment 2", "max_marks": 20},
    {"type": "End Semester Exam",     "max_marks": 60},
]

# ── Grade Scale ──────────────────────────────────────────────────────
def calculate_grade(percentage):
    """Calculate grade based on percentage (Indian university style)."""
    if percentage >= 90:
        return "O"    # Outstanding
    elif percentage >= 80:
        return "A+"
    elif percentage >= 70:
        return "A"
    elif percentage >= 60:
        return "B+"
    elif percentage >= 50:
        return "B"
    elif percentage >= 40:
        return "C"
    else:
        return "F"    # Fail

def calculate_status(percentage):
    """PASS if >= 40%, else FAIL."""
    return "PASS" if percentage >= 40 else "FAIL"


# ═══════════════════════════════════════════════════════════════════════
# MARK GENERATION — Realistic Distribution
# ═══════════════════════════════════════════════════════════════════════

def generate_marks_profile():
    """
    Returns a 'profile' that determines how a student performs.
    Profiles create realistic variety in marks.
    
    Distribution:
      - 15% Excellent (80-98%)
      - 30% Good (65-82%)
      - 30% Average (45-68%)
      - 10% Borderline (35-50%)
      - 15% Weak/Fail (15-38%)
    """
    roll = random.random()
    if roll < 0.15:
        return "excellent"
    elif roll < 0.45:
        return "good"
    elif roll < 0.75:
        return "average"
    elif roll < 0.85:
        return "borderline"
    else:
        return "fail"


def generate_marks(max_marks, profile):
    """Generate marks for a given assessment based on student profile."""
    ranges = {
        "excellent":   (0.80, 0.98),
        "good":        (0.65, 0.82),
        "average":     (0.45, 0.68),
        "borderline":  (0.35, 0.50),
        "fail":        (0.15, 0.38),
    }
    low, high = ranges[profile]
    # Add some per-assessment variance (±5%)
    low = max(0.0, low + random.uniform(-0.05, 0.05))
    high = min(1.0, high + random.uniform(-0.05, 0.05))
    if low > high:
        low, high = high, low
    
    fraction = random.uniform(low, high)
    marks = round(fraction * max_marks, 1)
    # Clamp
    marks = max(0, min(marks, max_marks))
    # Round to nearest 0.5 for realism
    marks = round(marks * 2) / 2
    return marks


# ═══════════════════════════════════════════════════════════════════════
# SEEDING FUNCTIONS
# ═══════════════════════════════════════════════════════════════════════

def seed_departments(cursor):
    """Insert department records."""
    for dept in DEPARTMENTS:
        cursor.execute(
            "INSERT OR IGNORE INTO departments (name, code) VALUES (?, ?)",
            (dept["name"], dept["code"])
        )
    print(f"  📁 Inserted {len(DEPARTMENTS)} departments")


def seed_courses(cursor):
    """Insert course records."""
    for course in COURSES:
        cursor.execute("SELECT id FROM departments WHERE code = ?", (course["dept"],))
        dept_row = cursor.fetchone()
        if dept_row:
            cursor.execute(
                "INSERT OR IGNORE INTO courses (course_code, course_name, credits, department_id) VALUES (?, ?, ?, ?)",
                (course["code"], course["name"], course["credits"], dept_row["id"])
            )
    print(f"  📚 Inserted {len(COURSES)} courses")


def seed_semesters(cursor):
    """Insert semester records."""
    for sem in SEMESTERS:
        cursor.execute(
            "INSERT OR IGNORE INTO semesters (name, academic_year, semester_number, start_date, end_date, is_active) VALUES (?, ?, ?, ?, ?, ?)",
            (sem["name"], sem["academic_year"], sem["semester_number"],
             sem["start_date"], sem["end_date"], sem["is_active"])
        )
    print(f"  📅 Inserted {len(SEMESTERS)} semesters")


def seed_students(cursor, count=35):
    """Generate and insert student records."""
    used_names = set()
    students_created = 0
    
    all_first_names = FIRST_NAMES_MALE + FIRST_NAMES_FEMALE
    dept_codes = [d["code"] for d in DEPARTMENTS]
    
    for i in range(count):
        # Pick a unique name combination
        attempts = 0
        while attempts < 100:
            first = random.choice(all_first_names)
            last = random.choice(LAST_NAMES)
            full = f"{first} {last}"
            if full not in used_names:
                used_names.add(full)
                break
            attempts += 1
        
        dept_code = dept_codes[i % len(dept_codes)]
        cursor.execute("SELECT id FROM departments WHERE code = ?", (dept_code,))
        dept_id = cursor.fetchone()["id"]
        
        program = PROGRAMS[dept_code]
        academic_year = "2025-26"
        current_semester = random.choice([1, 2, 3, 4])
        
        # Generate student ID like: 1AY25ECE01
        student_id = f"1AY25{dept_code}{str(i + 1).zfill(3)}"
        
        email = f"{first.lower()}.{last.lower()}@college.edu.in"
        
        cursor.execute(
            """INSERT OR IGNORE INTO students 
               (student_id, first_name, last_name, program, department_id, academic_year, current_semester, email)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (student_id, first, last, program, dept_id, academic_year, current_semester, email)
        )
        students_created += 1
    
    print(f"  🎓 Inserted {students_created} students")


def seed_enrollments(cursor):
    """
    Create enrollment records:
    - Each student is enrolled in 3-5 courses per semester
    - Students are enrolled in both semesters
    - Prevents duplicate enrollment (same student + course + semester)
    """
    cursor.execute("SELECT id FROM students")
    student_ids = [row["id"] for row in cursor.fetchall()]
    
    cursor.execute("SELECT id FROM semesters")
    semester_ids = [row["id"] for row in cursor.fetchall()]
    
    cursor.execute("SELECT id FROM courses")
    course_ids = [row["id"] for row in cursor.fetchall()]
    
    enrollment_count = 0
    
    for student_id in student_ids:
        for semester_id in semester_ids:
            # Each student enrolls in 3-5 courses per semester
            num_courses = random.randint(3, min(5, len(course_ids)))
            chosen_courses = random.sample(course_ids, num_courses)
            
            for course_id in chosen_courses:
                try:
                    cursor.execute(
                        "INSERT INTO enrollments (student_id, course_id, semester_id) VALUES (?, ?, ?)",
                        (student_id, course_id, semester_id)
                    )
                    enrollment_count += 1
                except sqlite3.IntegrityError:
                    pass  # Duplicate — skip
    
    print(f"  📋 Inserted {enrollment_count} enrollments")


def seed_assessments_and_results(cursor):
    """
    For each enrollment:
    1. Assign a performance profile to the student for that course
    2. Generate assessment marks based on the profile
    3. Calculate total, percentage, grade, and status
    4. Insert assessment and result records
    
    This ensures results are ALWAYS consistent with assessment marks.
    """
    cursor.execute("SELECT id FROM enrollments")
    enrollment_ids = [row["id"] for row in cursor.fetchall()]
    
    assessment_count = 0
    result_count = 0
    pass_count = 0
    fail_count = 0
    
    for enrollment_id in enrollment_ids:
        profile = generate_marks_profile()
        
        total_obtained = 0.0
        total_max = 0.0
        
        # ── Insert assessments ──
        for assessment in ASSESSMENTS:
            max_marks = assessment["max_marks"]
            marks = generate_marks(max_marks, profile)
            
            cursor.execute(
                "INSERT INTO assessments (enrollment_id, assessment_type, max_marks, marks_obtained) VALUES (?, ?, ?, ?)",
                (enrollment_id, assessment["type"], max_marks, marks)
            )
            
            total_obtained += marks
            total_max += max_marks
            assessment_count += 1
        
        # ── Calculate result ──
        percentage = round((total_obtained / total_max) * 100, 2) if total_max > 0 else 0.0
        grade = calculate_grade(percentage)
        status = calculate_status(percentage)
        
        cursor.execute(
            """INSERT INTO results 
               (enrollment_id, total_marks, max_total_marks, percentage, grade, status)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (enrollment_id, total_obtained, total_max, percentage, grade, status)
        )
        result_count += 1
        
        if status == "PASS":
            pass_count += 1
        else:
            fail_count += 1
    
    total = pass_count + fail_count
    pass_pct = round(pass_count / total * 100, 1) if total > 0 else 0
    fail_pct = round(fail_count / total * 100, 1) if total > 0 else 0
    
    print(f"  📝 Inserted {assessment_count} assessment records")
    print(f"  📊 Inserted {result_count} result records")
    print(f"     ├── ✅ PASS: {pass_count} ({pass_pct}%)")
    print(f"     └── ❌ FAIL: {fail_count} ({fail_pct}%)")


# ═══════════════════════════════════════════════════════════════════════
# VERIFICATION
# ═══════════════════════════════════════════════════════════════════════

def verify_seed(cursor):
    """Verify that all hackathon requirements are met."""
    print("\n" + "═" * 60)
    print("🔍 VERIFICATION — V07 Hackathon Requirements")
    print("═" * 60)
    
    all_passed = True
    
    # 1. At least 30 students
    cursor.execute("SELECT COUNT(*) as cnt FROM students")
    student_count = cursor.fetchone()["cnt"]
    ok = student_count >= 30
    icon = "✅" if ok else "❌"
    print(f"  {icon} Students: {student_count} (required ≥ 30)")
    all_passed &= ok
    
    # 2. At least 5 courses
    cursor.execute("SELECT COUNT(*) as cnt FROM courses")
    course_count = cursor.fetchone()["cnt"]
    ok = course_count >= 5
    icon = "✅" if ok else "❌"
    print(f"  {icon} Courses: {course_count} (required ≥ 5)")
    all_passed &= ok
    
    # 3. At least 2 semesters
    cursor.execute("SELECT COUNT(*) as cnt FROM semesters")
    sem_count = cursor.fetchone()["cnt"]
    ok = sem_count >= 2
    icon = "✅" if ok else "❌"
    print(f"  {icon} Semesters: {sem_count} (required ≥ 2)")
    all_passed &= ok
    
    # 4. Enrollments exist for both semesters
    cursor.execute("""
        SELECT s.name, COUNT(e.id) as cnt 
        FROM semesters s 
        LEFT JOIN enrollments e ON s.id = e.semester_id 
        GROUP BY s.id
    """)
    for row in cursor.fetchall():
        ok = row["cnt"] > 0
        icon = "✅" if ok else "❌"
        print(f"  {icon} Enrollments in '{row['name']}': {row['cnt']}")
        all_passed &= ok
    
    # 5. Results exist
    cursor.execute("SELECT COUNT(*) as cnt FROM results")
    result_count = cursor.fetchone()["cnt"]
    ok = result_count > 0
    icon = "✅" if ok else "❌"
    print(f"  {icon} Results: {result_count}")
    all_passed &= ok
    
    # 6. Both PASS and FAIL results exist
    cursor.execute("SELECT status, COUNT(*) as cnt FROM results GROUP BY status")
    statuses = {row["status"]: row["cnt"] for row in cursor.fetchall()}
    
    has_pass = statuses.get("PASS", 0) > 0
    has_fail = statuses.get("FAIL", 0) > 0
    
    icon = "✅" if has_pass else "❌"
    print(f"  {icon} PASS results: {statuses.get('PASS', 0)}")
    all_passed &= has_pass
    
    icon = "✅" if has_fail else "❌"
    print(f"  {icon} FAIL results: {statuses.get('FAIL', 0)}")
    all_passed &= has_fail
    
    # 7. Grade distribution
    print("\n  📊 Grade Distribution:")
    cursor.execute("""
        SELECT grade, COUNT(*) as cnt, 
               ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM results), 1) as pct
        FROM results 
        GROUP BY grade 
        ORDER BY 
            CASE grade 
                WHEN 'O' THEN 1 
                WHEN 'A+' THEN 2 
                WHEN 'A' THEN 3 
                WHEN 'B+' THEN 4 
                WHEN 'B' THEN 5 
                WHEN 'C' THEN 6 
                WHEN 'F' THEN 7 
            END
    """)
    for row in cursor.fetchall():
        bar = "█" * int(row["pct"] / 2)
        print(f"     {row['grade']:>3s}: {row['cnt']:>4d} ({row['pct']:>5.1f}%) {bar}")
    
    # 8. Sample result detail
    print("\n  📋 Sample Result (first student, first enrollment):")
    cursor.execute("""
        SELECT 
            s.first_name || ' ' || s.last_name as student_name,
            s.student_id,
            c.course_name,
            r.total_marks,
            r.max_total_marks,
            r.percentage,
            r.grade,
            r.status
        FROM results r
        JOIN enrollments e ON r.enrollment_id = e.id
        JOIN students s ON e.student_id = s.id
        JOIN courses c ON e.course_id = c.id
        LIMIT 1
    """)
    sample = cursor.fetchone()
    if sample:
        print(f"     Student : {sample['student_name']} ({sample['student_id']})")
        print(f"     Course  : {sample['course_name']}")
        print(f"     Total   : {sample['total_marks']}/{sample['max_total_marks']}")
        print(f"     Percent : {sample['percentage']}%")
        print(f"     Grade   : {sample['grade']}")
        print(f"     Status  : {sample['status']}")
        
        # Show assessments for this enrollment
        cursor.execute("""
            SELECT assessment_type, marks_obtained, max_marks
            FROM assessments
            WHERE enrollment_id = (
                SELECT e.id FROM enrollments e
                JOIN students s ON e.student_id = s.id
                WHERE s.student_id = ?
                LIMIT 1
            )
        """, (sample['student_id'],))
        print("     Assessments:")
        for a in cursor.fetchall():
            print(f"       • {a['assessment_type']}: {a['marks_obtained']}/{a['max_marks']}")
    
    print("\n" + "═" * 60)
    if all_passed:
        print("🎉 ALL V07 HACKATHON REQUIREMENTS SATISFIED!")
    else:
        print("⚠️  Some requirements not met. Check above.")
    print("═" * 60)
    
    return all_passed


# ═══════════════════════════════════════════════════════════════════════
# MAIN
# ═══════════════════════════════════════════════════════════════════════

def reset_database():
    """Drop the database and recreate it."""
    if os.path.exists(DATABASE_PATH):
        os.remove(DATABASE_PATH)
        print("🗑️  Removed existing database.")
    init_db()


def seed():
    """Run the full seeding process."""
    random.seed(RANDOM_SEED)
    
    print("\n" + "═" * 60)
    print("🌱 SEEDING DATABASE — Student Result Management System")
    print("═" * 60 + "\n")
    
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        seed_departments(cursor)
        seed_courses(cursor)
        seed_semesters(cursor)
        seed_students(cursor, count=35)
        seed_enrollments(cursor)
        seed_assessments_and_results(cursor)
        
        conn.commit()
        print("\n✅ Database seeded successfully!")
        
        # Verify
        verify_seed(cursor)
        
    except Exception as e:
        conn.rollback()
        print(f"\n❌ Seeding failed: {e}")
        raise
    finally:
        conn.close()


if __name__ == "__main__":
    if "--reset" in sys.argv:
        reset_database()
    else:
        # Initialize schema if not exists
        init_db()
    
    seed()
    print(f"\n📂 Database file: {DATABASE_PATH}")
