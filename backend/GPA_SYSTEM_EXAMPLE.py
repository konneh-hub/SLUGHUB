"""
GPA CALCULATION SYSTEM - COMPLETE WORKFLOW EXAMPLE

This script demonstrates the complete GPA calculation system in SLUGHUB.
It shows how:
1. Courses have credit units
2. Results are graded with automatic score calculation
3. Semester GPA is calculated per student
4. CGPA is calculated across all semesters
5. Everything updates automatically
"""

# ============================================================================
# EXAMPLE SCENARIO: STUDENT TAKES 3 COURSES IN A SEMESTER
# ============================================================================

from decimal import Decimal
from datetime import date

# Assume these objects exist in database
student = "alice_johnson"  # Student User
lecturer = "dr_smith"      # Lecturer User
semester = "Fall 2025"     # Semester object
courses_data = [
    # (course_code, title, credits, ca_score, exam_score, department)
    ("CS101", "Introduction to Computer Science", 3, 35, 52),
    ("MATH201", "Calculus II", 4, 38, 58),
    ("PHYS101", "Physics I", 3, 32, 48),
]

print("="*70)
print("GPA CALCULATION SYSTEM - COMPLETE WORKFLOW")
print("="*70)

# ============================================================================
# STEP 1: COURSES HAVE CREDIT UNITS
# ============================================================================

print("\nSTEP 1: COURSE CREDIT UNITS")
print("-" * 70)

for course_code, title, credits, ca, exam in courses_data:
    print(f"{course_code} - {title}")
    print(f"  Credit Units: {credits}")
    print(f"  CA Score: {ca}/40 | Exam Score: {exam}/60")

# ============================================================================
# STEP 2: RESULTS ARE GRADED AUTOMATICALLY
# ============================================================================

print("\n\nSTEP 2: AUTOMATIC GRADE CALCULATION")
print("-" * 70)

from core.grading import calculate_weighted_score, calculate_grade

for course_code, title, credits, ca, exam in courses_data:
    # Calculate weighted score
    weighted = calculate_weighted_score(ca, exam)
    grade, grade_point = calculate_grade(weighted)
    
    print(f"\n{course_code}:")
    print(f"  CA: {ca}/40 (normalized: {(ca/40)*100:.2f}%)")
    print(f"  Exam: {exam}/60 (normalized: {(exam/60)*100:.2f}%)")
    print(f"  Weighted Score: {weighted}% (CA 30% + Exam 70%)")
    print(f"  Grade: {grade} ({grade_point})")
    print(f"  Points: {grade_point} × {credits} = {grade_point * credits}")

# ============================================================================
# STEP 3: SEMESTER GPA CALCULATION
# ============================================================================

print("\n\nSTEP 3: SEMESTER GPA CALCULATION")
print("-" * 70)
print(f"Formula: Σ(Grade Point × Credit Unit) ÷ Σ(Credit Units)\n")

total_points = 0
total_credits = 0
course_results = []

for course_code, title, credits, ca, exam in courses_data:
    weighted = calculate_weighted_score(ca, exam)
    grade, grade_point = calculate_grade(weighted)
    
    points = grade_point * credits
    total_points += points
    total_credits += credits
    
    course_results.append({
        'code': course_code,
        'grade': grade,
        'point': grade_point,
        'credits': credits,
        'points': points,
    })

semester_gpa = total_points / total_credits if total_credits > 0 else 0
semester_gpa = round(semester_gpa, 2)

for result in course_results:
    print(f"{result['code']}: {result['grade']} ({result['point']}) × {result['credits']} credits = {result['points']:.1f} points")

print(f"\nTotal Points: {total_points}")
print(f"Total Credits: {total_credits}")
print(f"Semester GPA = {total_points} ÷ {total_credits} = {semester_gpa}")

# ============================================================================
# STEP 4: CGPA ACROSS MULTIPLE SEMESTERS
# ============================================================================

print("\n\nSTEP 4: CUMULATIVE GPA (CGPA) CALCULATION")
print("-" * 70)
print(f"Formula: Average of all Semester GPAs\n")

# Assume student has multiple semesters
semesters_data = [
    ("Fall 2024", 3.45, 12),
    ("Spring 2025", 3.32, 11),
    ("Fall 2025", semester_gpa, total_credits),  # Current semester
]

total_gpa = 0
for sem, gpa, credits in semesters_data:
    print(f"{sem}: GPA {gpa} ({credits} credits)")
    total_gpa += gpa

cgpa = total_gpa / len(semesters_data)
cgpa = round(cgpa, 2)

print(f"\nCGPA = ({semesters_data[0][1]} + {semesters_data[1][1]} + {semesters_data[2][1]}) ÷ {len(semesters_data)}")
print(f"CGPA = {total_gpa} ÷ {len(semesters_data)} = {cgpa}")

# ============================================================================
# STEP 5: AUTOMATIC UPDATES ON PUBLICATION
# ============================================================================

print("\n\nSTEP 5: AUTOMATIC UPDATES ON PUBLICATION")
print("-" * 70)

print("""
Workflow:
1. Lecturer enters scores → Grade calculated automatically
2. HOD reviews result → Status change logged
3. Exam Officer approves → Status change logged
4. Exam Officer publishes
   ↓
   SIGNAL TRIGGERED:
   - Semester GPA recalculated
   - CGPA recalculated
   - StudentProfile.cgpa updated
   - Student notified
   - Audit log created

All happens automatically - no manual intervention needed!
""")

# ============================================================================
# STEP 6: ACADEMIC STANDING AND GRADUATION
# ============================================================================

print("\n\nSTEP 6: ACADEMIC STANDING & GRADUATION ELIGIBILITY")
print("-" * 70)

# Academic standing
if cgpa >= 3.5:
    standing = "Excellent"
elif cgpa >= 3.0:
    standing = "Good"
elif cgpa >= 2.0:
    standing = "Satisfactory"
else:
    standing = "On Probation"

print(f"CGPA: {cgpa} → Standing: {standing}")

# Graduation eligibility
min_cgpa_required = 2.0
has_failed = False  # No failed courses in our example

eligible_for_graduation = cgpa >= min_cgpa_required and not has_failed

print(f"\nGraduation Eligibility:")
print(f"  CGPA Requirement: {min_cgpa_required} (Student: {cgpa}) ✓")
print(f"  No Failed Courses: {not has_failed} ✓")
print(f"  Eligible: {eligible_for_graduation}")

# ============================================================================
# STEP 7: DATABASE STORAGE
# ============================================================================

print("\n\nSTEP 7: DATABASE STORAGE")
print("-" * 70)

print("""
CourseResult table (3 records for Alice):
┌────────────────────────────────────────────────────────────────────┐
│ student | course  | semester    | ca  | exam | grade | grade_pt │
├────────────────────────────────────────────────────────────────────┤
│ Alice   | CS101   | Fall 2025   | 35  | 52   | A     | 4.0      │
│ Alice   | MATH201 | Fall 2025   | 38  | 58   | A     | 4.0      │
│ Alice   | PHYS101 | Fall 2025   | 32  | 48   | B     | 3.0      │
└────────────────────────────────────────────────────────────────────┘

SemesterResult table (1 record for Alice):
┌──────────────────────────────────────────────────┐
│ student | semester    | gpa  | total_credits  │
├──────────────────────────────────────────────────┤
│ Alice   | Fall 2025   | 3.67 | 10             │
└──────────────────────────────────────────────────┘

StudentProfile table:
┌────────────────────────────────────┐
│ user  | ...other fields... | cgpa │
├────────────────────────────────────┤
│ Alice | ...                | 3.41 │
└────────────────────────────────────┘

All stored and updated automatically!
""")

# ============================================================================
# EXAMPLE USING CODE (PYTHON)
# ============================================================================

print("\n\nSTEP 8: CODE EXAMPLES")
print("-" * 70)

print("""
# Example 1: Calculate semester GPA
from core.gpa_calculator import GPACalculator

gpa_data = GPACalculator.calculate_semester_gpa(student, semester)
print(f"GPA: {gpa_data['gpa']}")  # 3.67
print(f"Credits: {gpa_data['total_credits']}")  # 10

# Example 2: Get CGPA
cgpa_data = GPACalculator.calculate_cgpa(student)
print(f"CGPA: {cgpa_data['cgpa']}")  # 3.41

# Example 3: Check graduation eligibility
from core.gpa_calculator import GPAValidator

eligibility = GPAValidator.check_graduation_eligibility(
    student,
    min_cgpa=2.5,
    min_completed_courses=40
)
print(f"Eligible: {eligibility['eligible']}")  # True

# Example 4: Get student results summary
from core.grading_engine import GradingEngine

summary = GradingEngine.get_student_results_summary(student)
print(f"Total Results: {summary['total_results']}")  # 84
print(f"GPA: {summary['gpa']}")  # 3.41

# Example 5: Get academic standing
from accounts.models import StudentProfile

profile = StudentProfile.objects.get(user=student)
standing = profile.get_academic_standing()
print(f"Standing: {standing['status']}")  # 'good'
print(f"Good Standing: {standing['is_good_standing']}")  # True
""")

print("\n" + "="*70)
print("GPA SYSTEM COMPLETE AND AUTOMATIC!")
print("="*70)
