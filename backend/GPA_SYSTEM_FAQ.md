"""
GPA SYSTEM - FREQUENTLY ASKED QUESTIONS & TROUBLESHOOTING

This document answers common questions about GPA calculation in SLUGHUB.
"""

# ============================================================================
# SECTION 1: GPA CALCULATION QUESTIONS
# ============================================================================

"""
Q1: What is the exact GPA formula?
A: GPA = Σ(Grade Point × Credit Unit) ÷ Σ(Credit Units)

Example:
- Course A: Grade A (4.0) × 3 credits = 12.0 points
- Course B: Grade B+ (3.5) × 4 credits = 14.0 points
- Course C: Grade B (3.0) × 3 credits = 9.0 points

Semester GPA = (12.0 + 14.0 + 9.0) ÷ (3 + 4 + 3)
             = 35.0 ÷ 10
             = 3.5

---

Q2: How is CGPA (Cumulative GPA) calculated?
A: CGPA is the average of all semester GPAs.

CGPA = (Semester 1 GPA + Semester 2 GPA + Semester 3 GPA) ÷ 3

Example (3 semesters):
- Fall 2024: 3.45
- Spring 2025: 3.32
- Fall 2025: 3.67

CGPA = (3.45 + 3.32 + 3.67) ÷ 3 = 3.48

---

Q3: What grade scale is used?
A: 
Grade Scale:
- A    (70-100):  4.0 points
- B+   (65-69):   3.5 points
- B    (60-64):   3.0 points
- C+   (55-59):   2.5 points
- C    (50-54):   2.0 points
- D+   (45-49):   1.5 points
- D    (40-44):   1.0 points
- F    (0-39):    0.0 points

---

Q4: How is the final score calculated from CA and Exam?
A: Final Score = (CA normalized × 0.30) + (Exam normalized × 0.70)

Where:
- CA normalized = (CA score / 40) × 100
- Exam normalized = (Exam score / 60) × 100

Example:
- CA: 35/40 = normalized to (35/40)×100 = 87.5%
- Exam: 52/60 = normalized to (52/60)×100 = 86.67%

Final Score = (87.5 × 0.30) + (86.67 × 0.70)
           = 26.25 + 60.67
           = 86.92%
           ≈ 87% (Grade A = 4.0)

---

Q5: Can a course with 0 credit units affect GPA?
A: No. The formula only includes courses with credit_units > 0.
   Courses with 0 credits are excluded from GPA calculation.

Example:
- Course A: 3 credits (included)
- Course B: 4 credits (included)
- Audit Course: 0 credits (EXCLUDED from GPA)

---

Q6: What happens if a student has no published results?
A: GPA defaults to 0.0, and SemesterResult is not created.

---

Q7: What if total credit units is 0?
A: Division by zero is prevented - GPA returns 0.0.

---

Q8: How many decimal places for GPA?
A: 2 decimal places (rounded).
   E.g., 3.456 becomes 3.46

---

Q9: When is GPA updated?
A: When a CourseResult status changes to 'published'.
   This happens automatically via Django signal:
   - SemesterResult.gpa is updated
   - StudentProfile.cgpa is updated
   - Notifications are sent
   - Audit log is created

---

Q10: Can students edit their GPA?
A: No. GPA is calculated automatically and read-only.
   GPA can only change if:
   - New results are published
   - Existing results are updated/republished
   - Courses are removed/rebated
"""

# ============================================================================
# SECTION 2: TROUBLESHOOTING
# ============================================================================

"""
TROUBLESHOOTING GPA ISSUES

-----

PROBLEM 1: GPA shows 0.0 but student has grades
SOLUTION:
1. Check if results status is 'published'
   - Query: CourseResult.objects.filter(student=student, status='published')
   - If empty, results not yet published
   - Fix: Exam Officer must publish results

2. Check if courses have credit_units
   - Query: Course.objects.filter(code='CS101').values('credit_units')
   - If 0 or NULL, set correct value in Course model

3. Check if result is for correct semester
   - Query: CourseResult.objects.filter(student=student, semester=semester)
   - Verify semester matches SemesterResult.semester

4. Check signal registration
   - Query: django.db.models.signals.post_save
   - Verify signal handler is registered in apps.py

-----

PROBLEM 2: CGPA seems to exclude certain semesters
SOLUTION:
1. Check SemesterResult records exist
   - Query: SemesterResult.objects.filter(student=student)
   - If missing semesters, publish results for those semesters

2. Check if gpa field is populated
   - Query: SemesterResult.objects.filter(student=student).values('semester', 'gpa')
   - If NULL, GPA not calculated for that semester
   - Fix: Re-publish results to trigger GPA calculation

3. Check if semester is included in query
   - CGPA formula: avg(all semester GPAs)
   - If semester excluded, recalculate

-----

PROBLEM 3: GPA doesn't update after result publication
SOLUTION:
1. Verify signal was triggered
   - Query: AuditLog.objects.filter(object_type='CourseResult', action='published')
   - Check timestamp matches your publication time

2. Verify signal handler ran
   - Check AuditLog for 'gpa_updated' action
   - If missing, signal didn't execute

3. Restart Django development server
   - Command: python manage.py runserver
   - Signals must be loaded on server start

4. Check for errors in signal handler
   - Look at Django console output for exceptions
   - Check error logs in AuditLog with action='error'

5. Manually recalculate if needed
   - Code: GPACalculator.update_semester_gpa(student, semester)
   - Code: GPACalculator.update_cgpa(student)

-----

PROBLEM 4: GPA calculation is inaccurate (wrong decimal places)
SOLUTION:
1. Check if using Decimal type in database
   - Field definition should be: models.DecimalField(max_digits=5, decimal_places=2)
   - Python code should use: Decimal('value')

2. Verify rounding
   - All GPA values should be rounded to 2 decimal places
   - Query: SemesterResult.objects.filter(student=student).values('gpa')
   - Check format: X.XX (e.g., 3.45, not 3.454)

3. Check grade_point precision
   - Should be Decimal with 2 decimal places
   - Query: CourseResult.objects.filter(student=student).values('grade_point')

4. Verify calculation in code
   - Check GPACalculator.calculate_semester_gpa() uses Decimal
   - Line: return round(gpa, 2)

-----

PROBLEM 5: Academic standing shows wrong status
SOLUTION:
1. Verify CGPA is correct
   - Query: StudentProfile.objects.filter(user=student).values('cgpa')
   - Compare with manual calculation

2. Check academic standing thresholds
   - Excellent: CGPA >= 3.5
   - Good: CGPA >= 3.0
   - Satisfactory: CGPA >= 2.0
   - Probation: CGPA < 2.0

3. Verify get_academic_standing() method
   - Code location: accounts/models.py StudentProfile.get_academic_standing()
   - Ensure logic matches thresholds

-----

PROBLEM 6: Graduation eligibility shows False incorrectly
SOLUTION:
1. Check minimum CGPA requirement
   - Default: 2.0
   - Method: check_graduation_eligibility(student, min_cgpa=2.0)
   - Query: StudentProfile.objects.filter(user=student).values('cgpa')

2. Check for failed courses
   - Failed courses: Grade F
   - Query: CourseResult.objects.filter(student=student, grade='F')
   - If exists, mark student as ineligible

3. Check total completed courses
   - Default: 120 courses required
   - Query: CourseResult.objects.filter(student=student, status='published').count()

4. Verify all semesters included
   - Query: SemesterResult.objects.filter(student=student).count()
   - All semesters should be included in CGPA

-----

PROBLEM 7: Decimal precision causing rounding errors
SOLUTION:
Always use Decimal for financial/academic calculations:

WRONG:
    gpa = float(total_points) / float(total_credits)  # Float precision issues

CORRECT:
    from decimal import Decimal
    total_points = Decimal('35.0')
    total_credits = Decimal('10')
    gpa = total_points / total_credits  # Decimal precision
    gpa_rounded = round(float(gpa), 2)  # Round to 2 places

-----

PROBLEM 8: Getting 'ZeroDivisionError' in GPA calculation
SOLUTION:
Always check total_credits before division:

WRONG:
    gpa = total_points / total_credits

CORRECT:
    if total_credits > 0:
        gpa = total_points / total_credits
    else:
        gpa = 0.0

This is already handled in GPACalculator.calculate_semester_gpa()

-----

QUICK DEBUG COMMANDS

# Check all student GPAs
from results.models import SemesterResult
SemesterResult.objects.filter(student__user__username='alice').values('semester__name', 'gpa')

# Manually recalculate GPA
from core.gpa_calculator import GPACalculator
GPACalculator.update_semester_gpa(student, semester)

# Check signal status
from django.core.management import call_command
call_command('check')  # Should return 0 issues

# View latest audit logs
from core.models import AuditLog
AuditLog.objects.filter(object_type='StudentProfile').order_by('-timestamp')[:10]

# Force GPA recalculation for all students
from accounts.models import StudentProfile
for profile in StudentProfile.objects.all():
    GPACalculator.update_cgpa(profile.user)

# Check database field precision
from django.db import connection
with connection.cursor() as cursor:
    cursor.execute("PRAGMA table_info(results_semesterresult);")
    print(cursor.fetchall())
"""

# ============================================================================
# SECTION 3: COMMON GOTCHAS
# ============================================================================

"""
GOTCHA 1: Forgetting to publish results
Students: "Why can't I see my GPA?"
Solution: Ensure results are published, not just approved.
Status: 'published' != 'approved' (different statuses)

GOTCHA 2: Credit units not set on courses
Symptoms: GPA always 0.0
Solution: Verify all courses have credit_units > 0

GOTCHA 3: Using float instead of Decimal
Symptoms: GPA shows 3.4500000000001 instead of 3.45
Solution: Use Decimal fields and Decimal('value') in Python

GOTCHA 4: Signals not working after code change
Symptoms: GPA not updating even after publication
Solution: Restart Django server to reload signals

GOTCHA 5: Querying before GPA is calculated
Symptoms: GPA shows 0.0 immediately after save
Solution: Test after signal completes (use post_save signal)

GOTCHA 6: Different credit unit weights per department
SLUGHUB uses uniform credit weighting (no special weights).
If needed, extend GPACalculator to support custom weights.

GOTCHA 7: Retaking courses
Current system: All attempts count in GPA
Enhancement: Could implement "grade replacement" policy

GOTCHA 8: Incomplete results (missing CA or Exam)
Current system: Requires both CA and Exam scores
Status: If either is missing, course cannot be graded

GOTCHA 9: Audit courses with non-numeric grades
Current system: Only numeric grades supported
Status: Audit courses should have credit_units = 0
"""

# ============================================================================
# SECTION 4: OPTIMIZATION TIPS
# ============================================================================

"""
For large institutions with thousands of students:

1. Cache GPA calculations on StudentProfile
   - CGPA stored on save, no recalculation on query
   - Current implementation: StudentProfile.cgpa field

2. Use database triggers for SemesterResult updates
   - Faster than Python signals
   - Status: Currently using Python signals (more flexible)

3. Batch process GPA calculations
   - For end-of-semester: Process all students at once
   - Code: for profile in StudentProfile.objects.all(): GPACalculator.update_cgpa(profile.user)

4. Add indexes for common queries
   - Index: (student, semester, status='published')
   - SQL: CREATE INDEX idx_course_result_gpa ON results_courseresult(student_id, semester_id, status);

5. Archive old results periodically
   - Keep active semesters, archive completed years
   - Reduces query load

6. Use database views for GPA statistics
   - Pre-calculate department/program GPA averages
   - Much faster than calculating on-demand
"""

print(__doc__)
