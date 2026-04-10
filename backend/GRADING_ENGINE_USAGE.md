"""
=== GPA CALCULATION SYSTEM ===

The system automatically calculates GPA at two levels:

1. SEMESTER GPA
   Formula: Σ(Grade Point × Credit Unit) ÷ Σ(Credit Units)
   
   Example:
   - Course 1: Grade A (4.0) × 3 credits = 12.0 points
   - Course 2: Grade B+ (3.5) × 4 credits = 14.0 points
   - Course 3: Grade C (2.0) × 3 credits = 6.0 points
   
   GPA = (12.0 + 14.0 + 6.0) ÷ (3 + 4 + 3) = 32.0 ÷ 10 = 3.20

2. CUMULATIVE GPA (CGPA)
   Formula: Average of all Semester GPAs
   
   Example:
   - Semester 1 GPA: 3.50
   - Semester 2 GPA: 3.20
   - Semester 3 GPA: 3.80
   
   CGPA = (3.50 + 3.20 + 3.80) ÷ 3 = 3.50

AUTOMATIC UPDATES:
- Semester GPA calculated when result published
- CGPA updated when any result published
- Benefits: No manual intervention needed
"""

"""
=== GRADING ENGINE - USAGE EXAMPLES ===

This document demonstrates how to use the comprehensive grading engine
built into SLUGHUB for automatic grading workflows.
"""

from results.models import CourseResult, SemesterResult
from accounts.models import StudentProfile
from core.grading_engine import GradingEngine
from core.gpa_calculator import GPACalculator, GPAValidator
from core.models import Notification, AuditLog


# ============================================================================
# GPA CALCULATION EXAMPLES
# ============================================================================

def calculate_semester_gpa_example():
    """Calculate semester GPA directly."""
    student = get_student_user()
    semester = get_semester()
    
    # Calculate using GPACalculator
    gpa_data = GPACalculator.calculate_semester_gpa(student, semester)
    
    print(f"GPA: {gpa_data['gpa']}")              # 3.20
    print(f"Total Points: {gpa_data['total_points']}")  # 32.00
    print(f"Total Credits: {gpa_data['total_credits']}")  # 10
    print(f"Courses: {gpa_data['courses_count']}")  # 3
    
    # Get course breakdown
    for course in gpa_data['graded_courses']:
        print(f"  {course['course_code']}: {course['grade']} ({course['grade_point']})")


def update_semester_gpa_example():
    """Update SemesterResult with calculated GPA."""
    student = get_student_user()
    semester = get_semester()
    
    # Update semester GPA
    result = GPACalculator.update_semester_gpa(student, semester)
    
    print(f"GPA Updated: {result['gpa']}")
    print(f"Total Credits: {result['total_credits']}")
    print(f"Created: {result['created']}")


def calculate_cgpa_example():
    """Calculate CGPA from all semesters."""
    student = get_student_user()
    
    # Calculate CGPA
    cgpa_data = GPACalculator.calculate_cgpa(student)
    
    print(f"CGPA: {cgpa_data['cgpa']}")
    print(f"Total Semesters: {cgpa_data['total_semesters']}")
    print(f"Total Credits: {cgpa_data['total_credits']}")
    
    # Get semester breakdown
    for sem in cgpa_data['semesters']:
        print(f"  {sem['semester']}: GPA {sem['gpa']} ({sem['credits']} credits)")


def update_cgpa_example():
    """Update StudentProfile CGPA."""
    student = get_student_user()
    
    # Update CGPA
    result = GPACalculator.update_cgpa(student)
    
    if result['updated']:
        print(f"CGPA Updated: {result['cgpa']}")
    else:
        print(f"Error: {result['error']}")


# ============================================================================
# GPA STATISTICS AND REPORTING
# ============================================================================

def get_gpa_statistics_example():
    """Get statistics for all students."""
    stats = GPACalculator.get_gpa_statistics()
    
    print("GPA Statistics:")
    print(f"  Average GPA: {stats['average_gpa']}")
    print(f"  Highest GPA: {stats['max_gpa']}")
    print(f"  Lowest GPA: {stats['min_gpa']}")
    print(f"  Total Students: {stats['total_students']}")
    
    print("\nGPA Distribution:")
    print(f"  Excellent (3.5-4.0): {stats['distribution']['excellent']}")
    print(f"  Very Good (3.0-3.49): {stats['distribution']['very_good']}")
    print(f"  Good (2.5-2.99): {stats['distribution']['good']}")
    print(f"  Fair (2.0-2.49): {stats['distribution']['fair']}")


def get_students_by_gpa_example():
    """Get students with specific GPA threshold."""
    
    # Honor students (GPA >= 3.5)
    honor_students = GPACalculator.get_students_by_gpa_threshold(3.5, comparison='gte')
    
    print(f"Honor students: {honor_students.count()}")
    for result in honor_students:
        print(f"  {result.student.username}: {result.gpa}")


# ============================================================================
# GPA VALIDATION AND ELIGIBILITY
# ============================================================================

def check_academic_standing_example():
    """Check student's academic standing."""
    student = get_student_user()
    
    standing = GPAValidator.check_academic_standing(student, min_gpa=2.0)
    
    print(f"Standing: {standing['status']}")
    print(f"CGPA: {standing['cgpa']}")
    print(f"Good Standing: {standing['is_good_standing']}")


def check_graduation_eligibility_example():
    """Check if student can graduate."""
    student = get_student_user()
    
    eligibility = GPAValidator.check_graduation_eligibility(
        student,
        min_cgpa=2.5,
        min_completed_courses=40
    )
    
    print(f"Eligible: {eligibility['eligible']}")
    print(f"CGPA: {eligibility['cgpa']}")
    
    if not eligibility['eligible']:
        print("Reasons:")
        for reason in eligibility['reasons']:
            print(f"  - {reason}")


# ============================================================================
# USING STUDENT PROFILE FOR GPA INFO
# ============================================================================

def student_profile_gpa_methods():
    """Use StudentProfile methods for GPA info."""
    student = get_student_user()
    profile = StudentProfile.objects.get(user=student)
    
    # Get current CGPA
    cgpa = profile.cgpa
    print(f"CGPA: {cgpa}")
    
    # Get semester breakdown
    breakdown = profile.get_cgpa_breakdown()
    for sem_info in breakdown:
        print(f"  {sem_info['semester']}: GPA {sem_info['gpa']}")
    
    # Get academic standing
    standing = profile.get_academic_standing()
    print(f"\nAcademic Standing: {standing['status']}")
    print(f"Good Standing: {standing['is_good_standing']}")
    
    # Check graduation
    can_graduate = profile.is_eligible_for_graduation(min_cgpa=2.5)
    print(f"Can Graduate: {can_graduate}")


# ============================================================================
# AUTOMATIC GPA UPDATES (SIGNALS)
# ============================================================================

"""
The system automatically updates GPA when:

1. Result Published
   - Queries: CourseResult.objects.filter(status='published')
   - Calculates: Semester GPA using formula
   - Updates: SemesterResult.gpa and SemesterResult.total_credits
   - Then: Recalculates CGPA in StudentProfile.cgpa

2. Workflow
   Lecturer submits scores
   → Lecturer grades calculated automatically
   ↓
   Exam Officer approves
   ↓
   Exam Officer publishes
   → Signal triggered: GPA calculation and update
   ↓
   Student notified with updated GPA info
   ↓
   Graduation eligibility checked

All updates are logged in AuditLog for audit trail.
"""


# ============================================================================
# EXAMPLE 1: AUTOMATIC GRADING ON SCORE ENTRY (Lecturer)
# ============================================================================

def submit_result_example():
    """
    Lecturer enters CA and Exam scores.
    Grades are automatically calculated.
    """
    student = get_student_user()
    course = get_course()
    semester = get_semester()
    lecturer = get_lecturer_user()
    
    # Create result with scores
    result = CourseResult.objects.create(
        student=student,
        course=course,
        semester=semester,
        ca_score=35,           # 0-40
        exam_score=52,         # 0-60
        entered_by=lecturer,
        status='draft'
    )
    
    # Automatic in save():
    # - Calculates weighted_score (35/40)*0.30 + (52/60)*0.70 = 86.92
    # - Assigns grade 'A' (since 86.92 >= 70)
    # - Assigns grade_point 4.0
    # - triggers post_save signal which:
    #   - creates notification for student
    #   - creates audit log
    
    print(f"Grade: {result.grade}")              # A
    print(f"Grade Point: {result.grade_point}")  # 4.0
    print(f"Weighted Score: {result.weighted_score}")  # 86.92


# ============================================================================
# EXAMPLE 2: WORKFLOW - REVIEW BY HOD
# ============================================================================

def review_result_example():
    """
    HOD reviews results submitted by lecturers.
    """
    result = CourseResult.objects.filter(status='draft').first()
    hod = get_hod_user()
    
    # Mark as reviewed
    result.mark_reviewed(hod)
    
    # This automatically:
    # - Updates status to 'reviewed'
    # - Sets reviewed_by = hod
    # - Sets reviewed_date = now()
    # - Saves changes (triggers post-save signal)
    
    print(f"Result status: {result.status}")  # 'reviewed'


# ============================================================================
# EXAMPLE 3: WORKFLOW - APPROVAL BY EXAM OFFICER
# ============================================================================

def approve_result_example():
    """
    Exam Officer approves reviewed results.
    """
    result = CourseResult.objects.filter(status='reviewed').first()
    exam_officer = get_exam_officer_user()
    
    # Mark as approved
    result.mark_approved(exam_officer)
    
    # This automatically:
    # - Updates status to 'approved'
    # - Sets approved_by = exam_officer
    # - Sets approved_date = now()
    # - Saves changes (triggers post-save signal)
    # - Creates audit log entry
    
    print(f"Result status: {result.status}")  # 'approved'
    
    # Audit log created automatically
    audit = AuditLog.objects.latest('id')
    print(f"Action logged: {audit.action}")  # 'approve'


# ============================================================================
# EXAMPLE 4: WORKFLOW - PUBLISHING RESULTS
# ============================================================================

def publish_result_example():
    """
    Exam Officer publishes approved results.
    Students can now see their grades and scores.
    """
    result = CourseResult.objects.filter(status='approved').first()
    exam_officer = get_exam_officer_user()
    
    # Publish result
    result.publish(exam_officer)
    
    # This automatically:
    # - Updates status to 'published'
    # - Sets approved_date if not already set
    # - Saves changes (triggers post-save signal)
    # - Creates audit log
    # - Creates notification for student
    # - Updates semester GPA
    
    # Student receives notification
    notification = Notification.objects.filter(user=result.student).latest('id')
    print(f"Notification: {notification.title}")  # 'Result Published'
    print(f"Message: {notification.message}")
    
    # Semester GPA updated
    semester_result = result.semester_results.get(student=result.student)
    print(f"Semester GPA: {semester_result.gpa}")


# ============================================================================
# EXAMPLE 5: USING THE GRADING ENGINE DIRECTLY
# ============================================================================

def using_grading_engine_example():
    """
    Use the GradingEngine class for advanced grading operations.
    """
    
    # Calculate grade information from scores
    grade_info = GradingEngine.calculate_grade_from_scores(
        ca_score=35,
        exam_score=52
    )
    
    print("Grade Information:")
    print(f"  Weighted Score: {grade_info['weighted_score']}")  # 86.92
    print(f"  Grade: {grade_info['grade']}")                    # A
    print(f"  Grade Point: {grade_info['grade_point']}")        # 4.0
    print(f"  Is Passing: {grade_info['is_passing']}")          # True
    print(f"  Description: {grade_info['description']}")        # Excellent
    
    # Score breakdown
    breakdown = grade_info['breakdown']
    print("\nScore Breakdown:")
    print(f"  CA Raw: {breakdown['ca_raw']}")                   # 35
    print(f"  CA Normalized: {breakdown['ca_normalized']}")     # 87.5
    print(f"  CA Weighted: {breakdown['ca_weighted']}")         # 26.25
    print(f"  Exam Raw: {breakdown['exam_raw']}")               # 52
    print(f"  Exam Normalized: {breakdown['exam_normalized']}") # 86.67
    print(f"  Exam Weighted: {breakdown['exam_weighted']}")     # 60.67


# ============================================================================
# EXAMPLE 6: GET SEMESTER GRADING STATUS
# ============================================================================

def get_grading_status_example():
    """
    Get overall grading status for a semester.
    """
    semester = get_semester()
    
    status = GradingEngine.get_semester_grading_status(semester)
    
    print("Semester Grading Status:")
    print(f"  Total Results: {status['total']}")        # 150
    print(f"  Draft: {status['draft']}")                 # 20
    print(f"  Reviewed: {status['reviewed']}")           # 40
    print(f"  Approved: {status['approved']}")           # 50
    print(f"  Published: {status['published']}")         # 40
    print(f"  Pending Approval: {status['pending']}")    # 110


# ============================================================================
# EXAMPLE 7: GET STUDENT RESULTS SUMMARY
# ============================================================================

def get_student_summary_example():
    """
    Get a student's grade summary.
    """
    student = get_student_user()
    
    summary = GradingEngine.get_student_results_summary(student)
    
    print(f"Total Results: {summary['total_results']}")
    print(f"GPA: {summary['gpa']}")
    
    print("\nCourses:")
    for course in summary['courses']:
        print(f"  {course['course']}: {course['grade']} ({course['grade_point']})")


# ============================================================================
# EXAMPLE 8: DIRECT WORKFLOW METHODS
# ============================================================================

def workflow_methods_example():
    """
    Use the GradingEngine workflow methods directly.
    """
    result = CourseResult.objects.filter(status='draft').first()
    
    # Submit result
    response = GradingEngine.process_result_submission(result, submitted_by=result.entered_by)
    print(f"Submission: {response['message']}")
    print(f"Grade assigned: {response['grade_info']['grade']}")
    
    # Review result
    hod = get_hod_user()
    response = GradingEngine.process_result_review(result, reviewed_by=hod)
    print(f"Review: {response['message']}")
    
    # Approve result
    exam_officer = get_exam_officer_user()
    response = GradingEngine.process_result_approval(result, approved_by=exam_officer)
    print(f"Approval: {response['message']}")
    
    # Publish result
    response = GradingEngine.publish_result(result, published_by=exam_officer)
    print(f"Publishing: {response['message']}")
    print(f"Updated semester GPA: {response['semester_gpa']}")


# ============================================================================
# AUTOMATIC WORKFLOWS (SIGNALS)
# ============================================================================

"""
The system automatically handles:

1. RESULT SUBMISSION (Lecturer enters scores)
   - Automatic Actions:
     * Calculates weighted_score from CA and Exam
     * Assigns grade and grade_point
     * Creates notification (optional)
     * Creates audit log

2. STATUS CHANGES (approved, published, etc.)
   - Automatic Actions:
     * Creates notifications for students
     * Logs all actions in audit trail
     * Updates semester GPA when published
     * Maintains complete history

All workflows are triggered by Django signals in:
- results/signals.py

The signal handlers monitor model changes and automatically:
1. Detect score entries → calculate grades
2. Detect status changes → notify stakeholders
3. Detect publications → update GPA
4. Log all activities for audit trail
"""
