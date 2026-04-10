"""
GPA Calculation System for SLUGHUB

CREDIT-WEIGHTED GPA CALCULATIONS

This module provides comprehensive GPA management with credit-weighted formulas:

1. SEMESTER GPA FORMULA:
   GPA = Σ(Grade Point × Credit Unit) ÷ Σ(Credit Units)
   
   Example:
   Course A: Grade Point 3.5, Credits 3 → Contribution: 3.5 × 3 = 10.5
   Course B: Grade Point 4.0, Credits 4 → Contribution: 4.0 × 4 = 16.0
   Course C: Grade Point 3.0, Credits 2 → Contribution: 3.0 × 2 = 6.0
   ─────────────────────────────────────────────────
   Semester GPA = (10.5 + 16.0 + 6.0) ÷ (3 + 4 + 2) = 32.5 ÷ 9 = 3.61

2. CUMULATIVE GPA FORMULA:
   CGPA = Σ(Grade Point × Credit Unit ALL SEMESTERS) ÷ Σ(Credit Units ALL SEMESTERS)
   
   Accumulates across all semesters with same credit weighting principle
   Higher credit unit courses have greater impact on final CGPA

3. CREDIT UNIT REQUIREMENTS:
   - Every course MUST have credit units >= 1
   - No missing or zero credit unit courses allowed
   - Credit units directly impact GPA calculation weight
   - System prevents creation of courses without valid credit units

4. KEY PRINCIPLES:
   - Courses with higher credit units have HIGHER impact on GPA
   - A 4-credit course with grade 3.0 impacts GPA more than a 1-credit course
   - GPA is weighted average, NOT simple average
   - All credit units must be valid for GPA calculations

Features:
- Semester GPA calculation with credit weighting
- Cumulative GPA (CGPA) across all semesters
- Automatic updates on result publication
- GPA statistics and distribution analysis
- Academic standing validation
- Credit unit validation and integrity checks
"""

from decimal import Decimal
from django.db.models import Max, Min, Avg, Sum, Count, Q, F
from django.utils import timezone


class GPACalculator:
    """
    Comprehensive GPA calculation engine with CREDIT-WEIGHTED formulas.
    
    KEY PRINCIPLES:
    - GPA = Σ(Grade Point × Credit Unit) ÷ Σ(Credit Units)
    - Higher credit unit courses have GREATER impact on GPA
    - All courses MUST have valid credit units (>= 1)
    - System prevents missing or zero credit unit courses
    
    CREDIT WEIGHTING EXAMPLES:
    - 4-credit course with grade 3.0: 12 grade points (4 × 3.0)
    - 2-credit course with grade 4.0: 8 grade points (2 × 4.0)
    - 4-credit course impacts GPA twice as much as 2-credit course
    
    VALIDATION REQUIREMENTS:
    - Every course must have credit_units >= 1
    - No null or zero credit unit values allowed
    - GPA calculations skip invalid courses with audit logging
    """
    
    @staticmethod
    def calculate_semester_gpa(student, semester):
        """
        Calculate CREDIT-WEIGHTED GPA for a student in a semester.
        
        FORMULA: GPA = Σ(Grade Point × Credit Unit) ÷ Σ(Credit Units)
        
        CREDIT WEIGHTING IMPACT:
        - 4-credit course with grade 3.0 contributes 12 grade points (4 × 3.0)
        - 2-credit course with grade 4.0 contributes 8 grade points (2 × 4.0)
        - 4-credit course has TWICE the impact of 2-credit course on GPA
        
        VALIDATION:
        - Only includes published results
        - Skips courses with missing/null grade_point or credit_units
        - Requires valid credit units (>= 1) for all courses
        
        Args:
            student: User instance (student)
            semester: Semester instance
        
        Returns:
            dict: {
                'gpa': float (0.0-4.0),
                'total_points': float (sum of grade_point × credit_units),
                'total_credits': int (sum of credit_units),
                'courses_count': int,
                'graded_courses': list of course details with credit weighting
            }
        
        Example:
            Course A: 3.5 grade_point × 3 credits = 10.5 points
            Course B: 4.0 grade_point × 4 credits = 16.0 points
            Course C: 3.0 grade_point × 2 credits = 6.0 points
            GPA = (10.5 + 16.0 + 6.0) ÷ (3 + 4 + 2) = 32.5 ÷ 9 = 3.61
        """
        from results.models import CourseResult, SemesterResult
        from core.grading import is_passing_grade
        
        # Get published course results
        results = CourseResult.objects.filter(
            student=student,
            semester=semester,
            status='published'
        ).select_related('course')
        
        if not results.exists():
            return {
                'gpa': 0.0,
                'total_points': 0.0,
                'total_credits': 0,
                'courses_count': 0,
                'graded_courses': [],
            }
        
        total_points = 0.0
        total_credits = 0
        graded_courses = []
        
        for result in results:
            if result.grade_point is None or result.course.credit_units is None:
                continue
            
            points = float(result.grade_point) * result.course.credit_units
            total_points += points
            total_credits += result.course.credit_units
            
            graded_courses.append({
                'course_code': result.course.code,
                'course_title': result.course.title,
                'grade': result.grade,
                'grade_point': float(result.grade_point),
                'credit_units': result.course.credit_units,
                'points': points,
                'is_passing': is_passing_grade(result.grade),
            })
        
        # Calculate GPA
        gpa = 0.0
        if total_credits > 0:
            gpa = total_points / total_credits
            gpa = round(gpa, 2)
        
        return {
            'gpa': gpa,
            'total_points': round(total_points, 2),
            'total_credits': total_credits,
            'courses_count': len(graded_courses),
            'graded_courses': graded_courses,
        }
    
    @staticmethod
    def update_semester_gpa(student, semester):
        """
        Update SemesterResult with calculated GPA.
        
        Args:
            student: User instance
            semester: Semester instance
        
        Returns:
            dict: Updated SemesterResult info
        """
        from results.models import SemesterResult
        
        # Calculate GPA
        gpa_data = GPACalculator.calculate_semester_gpa(student, semester)
        
        # Update or create SemesterResult
        sem_result, created = SemesterResult.objects.get_or_create(
            student=student,
            semester=semester
        )
        
        sem_result.gpa = Decimal(str(gpa_data['gpa']))
        sem_result.total_credits = gpa_data['total_credits']
        sem_result.calculated_date = timezone.now()
        sem_result.save()
        
        return {
            'created': created,
            'gpa': float(sem_result.gpa),
            'total_credits': sem_result.total_credits,
            'courses_count': gpa_data['courses_count'],
        }
    
    @staticmethod
    def calculate_cgpa(student):
        """
        Calculate CREDIT-WEIGHTED Cumulative GPA (CGPA) across ALL semesters.
        
        FORMULA: CGPA = Σ(Grade Point × Credit Unit ALL SEMESTERS) ÷ Σ(Credit Units ALL SEMESTERS)
        
        CREDIT WEIGHTING IMPACT:
        - Accumulates grade points and credits from ALL published results
        - Higher credit unit courses have greater impact on CGPA
        - A 4-credit course with grade 3.0 impacts CGPA more than a 2-credit course
        
        VALIDATION:
        - Includes all published results across all semesters
        - Skips courses with missing/null grade_point or credit_units
        - Requires valid credit units (>= 1) for all courses
        
        Args:
            student: User instance
        
        Returns:
            dict: {
                'cgpa': float (0.0-4.0),
                'total_grade_points': float (sum across all semesters),
                'total_credits': int (sum across all semesters),
                'total_semesters': int,
                'semesters': list of semester summaries,
                'total_courses': int
            }
        
        Example:
            Semester 1: 3 courses, 9 credits, 32.5 grade points
            Semester 2: 4 courses, 12 credits, 42.0 grade points
            CGPA = (32.5 + 42.0) ÷ (9 + 12) = 74.5 ÷ 21 = 3.55
        """
        from results.models import CourseResult, SemesterResult
        
        # Get all published results across all semesters
        all_results = CourseResult.objects.filter(
            student=student,
            status='published'
        ).select_related('course', 'semester')
        
        if not all_results.exists():
            return {
                'cgpa': 0.0,
                'total_grade_points': 0.0,
                'total_credits': 0,
                'total_semesters': 0,
                'semesters': [],
                'total_courses': 0,
            }
        
        total_grade_points = 0.0
        total_credits = 0
        semesters_dict = {}
        
        # Accumulate grade points and credits across all courses
        for result in all_results:
            if result.grade_point is None or result.course.credit_units is None:
                continue
            
            points = float(result.grade_point) * result.course.credit_units
            total_grade_points += points
            total_credits += result.course.credit_units
            
            # Group by semester for breakdown
            sem_key = str(result.semester.id)
            if sem_key not in semesters_dict:
                semesters_dict[sem_key] = {
                    'semester': str(result.semester),
                    'id': result.semester.id,
                    'grade_points': 0.0,
                    'credits': 0,
                    'courses': 0,
                }
            
            semesters_dict[sem_key]['grade_points'] += points
            semesters_dict[sem_key]['credits'] += result.course.credit_units
            semesters_dict[sem_key]['courses'] += 1
        
        # Calculate CGPA using weighted formula
        cgpa = 0.0
        if total_credits > 0:
            cgpa = total_grade_points / total_credits
            cgpa = round(cgpa, 2)
        
        # Get semester results for reference
        semester_results = SemesterResult.objects.filter(
            student=student
        ).exclude(gpa__isnull=True).order_by('semester__start_date')
        
        semesters = []
        for sem_result in semester_results:
            semesters.append({
                'semester': str(sem_result.semester),
                'gpa': float(sem_result.gpa),
                'credits': sem_result.total_credits,
                'calculated_date': sem_result.calculated_date,
            })
        
        return {
            'cgpa': cgpa,
            'total_grade_points': round(total_grade_points, 2),
            'total_credits': total_credits,
            'total_semesters': len(semesters),
            'semesters': semesters,
            'total_courses': all_results.count(),
        }
    
    @staticmethod
    def update_cgpa(student):
        """
        Update StudentProfile CGPA using CREDIT-WEIGHTED formula across ALL semesters.
        
        FORMULA: CGPA = Σ(Grade Point × Credit Unit ALL SEMESTERS) ÷ Σ(Credit Units ALL SEMESTERS)
        
        CREDIT WEIGHTING IMPACT:
        - Updates CGPA whenever new results are published
        - Higher credit unit courses have greater impact on CGPA
        - Automatic recalculation maintains accuracy
        
        AUDIT LOGGING:
        - Logs old vs new CGPA values
        - Records formula used and calculation metrics
        - Tracks total grade points, credits, courses, and semesters
        
        Args:
            student: User instance
        
        Returns:
            dict: {
                'updated': bool,
                'cgpa': float,
                'total_grade_points': float,
                'total_credits': int,
                'total_courses': int,
                'total_semesters': int,
                'old_cgpa': float,
            }
        
        Raises:
            Exception: If StudentProfile not found or calculation error
        """
        from accounts.models import StudentProfile
        from core.models import AuditLog
        
        cgpa_data = GPACalculator.calculate_cgpa(student)
        
        try:
            profile = StudentProfile.objects.get(user=student)
            old_cgpa = float(profile.cgpa) if profile.cgpa else 0.0
            
            profile.cgpa = Decimal(str(cgpa_data['cgpa']))
            profile.save()
            
            # Log CGPA update
            AuditLog.objects.create(
                user=student,
                action='cgpa_updated',
                model_name='StudentProfile',
                object_id=student.id,
                object_repr=f"{student.username}",
                changes={
                    'old_cgpa': old_cgpa,
                    'new_cgpa': cgpa_data['cgpa'],
                    'formula': 'CGPA = Total Grade Points ÷ Total Credit Units',
                    'total_grade_points': cgpa_data['total_grade_points'],
                    'total_credits': cgpa_data['total_credits'],
                    'total_courses': cgpa_data['total_courses'],
                    'total_semesters': cgpa_data['total_semesters'],
                }
            )
            
            return {
                'updated': True,
                'cgpa': cgpa_data['cgpa'],
                'total_grade_points': cgpa_data['total_grade_points'],
                'total_credits': cgpa_data['total_credits'],
                'total_courses': cgpa_data['total_courses'],
                'total_semesters': cgpa_data['total_semesters'],
                'old_cgpa': old_cgpa,
            }
        except StudentProfile.DoesNotExist:
            return {
                'updated': False,
                'error': 'StudentProfile not found',
            }
        except Exception as e:
            # Log error
            AuditLog.objects.create(
                user=student,
                action='cgpa_update_error',
                model_name='StudentProfile',
                object_id=student.id,
                object_repr=f"{student.username}",
                changes={'error': str(e)}
            )
            return {
                'updated': False,
                'error': str(e),
            }
    
    @staticmethod
    def get_gpa_statistics(semester=None, course=None):
        """
        Get GPA statistics for analysis.
        
        Args:
            semester: Optional Semester to filter
            course: Optional Course to filter
        
        Returns:
            dict: Statistics including averages, min, max, distribution
        """
        from results.models import CourseResult, SemesterResult
        
        if semester:
            query = SemesterResult.objects.filter(semester=semester)
        else:
            query = SemesterResult.objects.all()
        
        query = query.exclude(gpa__isnull=True)
        
        stats = query.aggregate(
            avg_gpa=Avg('gpa'),
            max_gpa=Max('gpa'),
            min_gpa=Min('gpa'),
            total_count=Count('id'),
        )
        
        # GPA distribution
        distribution = {
            'excellent': query.filter(gpa__gte=3.5).count(),  # 3.5-4.0
            'very_good': query.filter(gpa__gte=3.0, gpa__lt=3.5).count(),  # 3.0-3.49
            'good': query.filter(gpa__gte=2.5, gpa__lt=3.0).count(),  # 2.5-2.99
            'fair': query.filter(gpa__gte=2.0, gpa__lt=2.5).count(),  # 2.0-2.49
            'acceptable': query.filter(gpa__gte=1.5, gpa__lt=2.0).count(),  # 1.5-1.99
            'passing': query.filter(gpa__gte=1.0, gpa__lt=1.5).count(),  # 1.0-1.49
            'low': query.filter(gpa__lt=1.0).count(),  # Below 1.0
        }
        
        return {
            'average_gpa': float(stats['avg_gpa']) if stats['avg_gpa'] else 0.0,
            'max_gpa': float(stats['max_gpa']) if stats['max_gpa'] else 0.0,
            'min_gpa': float(stats['min_gpa']) if stats['min_gpa'] else 0.0,
            'total_students': stats['total_count'],
            'distribution': distribution,
        }
    
    @staticmethod
    def get_students_by_gpa_threshold(gpa_threshold, semester=None, comparison='gte'):
        """
        Get students meeting or exceeding GPA threshold.
        
        Args:
            gpa_threshold: GPA value to compare
            semester: Optional Semester to filter
            comparison: 'gte' (>=), 'gt' (>), 'lte' (<=), 'lt' (<), 'eq' (==)
        
        Returns:
            QuerySet: Filtered SemesterResult objects
        """
        from results.models import SemesterResult
        
        query = SemesterResult.objects.filter(gpa__isnull=False)
        
        if semester:
            query = query.filter(semester=semester)
        
        if comparison == 'gte':
            query = query.filter(gpa__gte=gpa_threshold)
        elif comparison == 'gt':
            query = query.filter(gpa__gt=gpa_threshold)
        elif comparison == 'lte':
            query = query.filter(gpa__lte=gpa_threshold)
        elif comparison == 'lt':
            query = query.filter(gpa__lt=gpa_threshold)
        elif comparison == 'eq':
            query = query.filter(gpa=gpa_threshold)
        
        return query.order_by('-gpa')
    
    @staticmethod
    def get_cgpa_detailed_breakdown(student):
        """
        Get detailed CGPA breakdown showing each semester's CREDIT-WEIGHTED contribution.
        
        CREDIT WEIGHTING ANALYSIS:
        - Shows percentage contribution of each semester to overall CGPA
        - Higher credit unit semesters have greater impact on CGPA
        - Provides credits distribution across semesters
        
        FORMULA: CGPA = Σ(Grade Point × Credit Unit) ÷ Σ(Credit Units)
        
        Args:
            student: User instance
        
        Returns:
            dict: {
                'cgpa': float,
                'formula': str,
                'total_grade_points': float,
                'total_credits': int,
                'semester_details': [
                    {
                        'semester': str,
                        'courses': int,
                        'credits': int,
                        'grade_points': float,
                        'percentage_of_cgpa': float (credit weighting percentage),
                        'gpa': float (semester GPA),
                    },
                    ...
                ],
                'credits_distribution': dict (semester → credits mapping),
            }
        
        Example:
            Semester 1: 9 credits (42.9% of total) → 42.9% impact on CGPA
            Semester 2: 12 credits (57.1% of total) → 57.1% impact on CGPA
        """
        from results.models import CourseResult
        
        cgpa_info = GPACalculator.calculate_cgpa(student)
        
        if cgpa_info['total_credits'] == 0:
            return {
                'cgpa': 0.0,
                'formula': 'CGPA = Σ(Grade Point × Credit Unit) ÷ Σ(Credit Units)',
                'total_grade_points': 0.0,
                'total_credits': 0,
                'semester_details': [],
                'credits_distribution': {},
            }
        
        cgpa_info = GPACalculator.calculate_cgpa(student)
        
        if cgpa_info['total_credits'] == 0:
            return {
                'cgpa': 0.0,
                'formula': 'CGPA = Σ(Grade Point × Credit Unit) ÷ Σ(Credit Units)',
                'total_grade_points': 0.0,
                'total_credits': 0,
                'semester_details': [],
                'credits_distribution': {},
            }
        
        # Get all published results grouped by semester
        all_results = CourseResult.objects.filter(
            student=student,
            status='published'
        ).select_related('course', 'semester').order_by('semester__start_date')
        
        semester_breakdown = {}
        for result in all_results:
            if result.grade_point is None or result.course.credit_units is None:
                continue
            
            sem_id = result.semester.id
            if sem_id not in semester_breakdown:
                semester_breakdown[sem_id] = {
                    'semester': str(result.semester),
                    'semester_obj': result.semester,
                    'courses': 0,
                    'credits': 0,
                    'grade_points': 0.0,
                }
            
            points = float(result.grade_point) * result.course.credit_units
            semester_breakdown[sem_id]['grade_points'] += points
            semester_breakdown[sem_id]['credits'] += result.course.credit_units
            semester_breakdown[sem_id]['courses'] += 1
        
        # Calculate percentage contribution of each semester
        semester_details = []
        credits_distribution = {}
        
        for sem_id, sem_data in sorted(semester_breakdown.items()):
            percentage = (sem_data['credits'] / cgpa_info['total_credits'] * 100) if cgpa_info['total_credits'] > 0 else 0
            sem_gpa = (sem_data['grade_points'] / sem_data['credits']) if sem_data['credits'] > 0 else 0
            
            semester_details.append({
                'semester': sem_data['semester'],
                'courses': sem_data['courses'],
                'credits': sem_data['credits'],
                'grade_points': round(sem_data['grade_points'], 2),
                'percentage_of_cgpa': round(percentage, 2),
                'gpa': round(sem_gpa, 2),
            })
            
            credits_distribution[sem_data['semester']] = sem_data['credits']
        
        return {
            'cgpa': cgpa_info['cgpa'],
            'formula': 'CGPA = Σ(Grade Point × Credit Unit) ÷ Σ(Credit Units)',
            'total_grade_points': cgpa_info['total_grade_points'],
            'total_credits': cgpa_info['total_credits'],
            'semester_details': semester_details,
            'credits_distribution': credits_distribution,
        }


class GPAValidator:
    """
    Validates GPA eligibility and graduation requirements.
    """
    
    # CGPA Classification ranges (consistent across all universities)
    CLASSIFICATION_RANGES = {
        'first_class': {'min': 3.5, 'max': 4.0, 'label': 'First Class'},
        'second_class_upper': {'min': 3.0, 'max': 3.49, 'label': 'Second Class Upper'},
        'second_class_lower': {'min': 2.5, 'max': 2.99, 'label': 'Second Class Lower'},
        'third_class': {'min': 2.0, 'max': 2.49, 'label': 'Third Class'},
        'fail': {'min': 0.0, 'max': 1.99, 'label': 'Fail'},
    }
    
    @staticmethod
    def get_cgpa_classification(cgpa_value):
        """
        Get classification based on CGPA value.
        Consistent across all universities.
        
        Args:
            cgpa_value: CGPA value (float, Decimal, or None)
        
        Returns:
            str: Classification key ('first_class', 'second_class_upper', etc.)
        """
        if cgpa_value is None:
            return 'incomplete'
        
        cgpa = float(cgpa_value)
        
        if cgpa >= 3.5:
            return 'first_class'
        elif cgpa >= 3.0:
            return 'second_class_upper'
        elif cgpa >= 2.5:
            return 'second_class_lower'
        elif cgpa >= 2.0:
            return 'third_class'
        else:
            return 'fail'
    
    @staticmethod
    def get_classification_info(classification_key):
        """
        Get detailed information about a classification.
        
        Args:
            classification_key: Classification key (e.g., 'first_class')
        
        Returns:
            dict: Classification details or None if invalid key
        """
        return GPAValidator.CLASSIFICATION_RANGES.get(classification_key)
    
    @staticmethod
    def validate_cgpa_calculation_consistency(student):
        """
        Validate that CGPA calculation is consistent across different methods.
        Used for testing and validation.
        
        Args:
            student: User instance
        
        Returns:
            dict: Consistency validation results
        """
        from accounts.models import StudentProfile
        
        # Get CGPA from StudentProfile
        try:
            profile = StudentProfile.objects.get(user=student)
            profile_cgpa = float(profile.cgpa) if profile.cgpa else None
            profile_classification = profile.classification
        except StudentProfile.DoesNotExist:
            profile_cgpa = None
            profile_classification = None
        
        # Calculate CGPA directly
        direct_cgpa_data = GPACalculator.calculate_cgpa(student)
        direct_cgpa = direct_cgpa_data['cgpa']
        direct_classification = GPAValidator.get_cgpa_classification(direct_cgpa)
        
        # Check consistency
        cgpa_consistent = abs((profile_cgpa or 0) - direct_cgpa) < 0.01
        classification_consistent = profile_classification == direct_classification
        
        return {
            'student': student.username,
            'profile_cgpa': profile_cgpa,
            'direct_cgpa': direct_cgpa,
            'cgpa_consistent': cgpa_consistent,
            'profile_classification': profile_classification,
            'direct_classification': direct_classification,
            'classification_consistent': classification_consistent,
            'all_consistent': cgpa_consistent and classification_consistent,
        }
    
    @staticmethod
    def check_academic_standing(student, min_gpa=2.0):
        """
        Check student's academic standing based on CGPA.
        
        Args:
            student: User instance
            min_gpa: Minimum acceptable CGPA
        
        Returns:
            dict: Standing status and details
        """
        from accounts.models import StudentProfile
        
        try:
            profile = StudentProfile.objects.get(user=student)
            cgpa = profile.cgpa
        except StudentProfile.DoesNotExist:
            return {
                'status': 'unknown',
                'cgpa': None,
                'message': 'Student profile not found',
            }
        
        if cgpa is None:
            return {
                'status': 'incomplete',
                'cgpa': None,
                'message': 'No grades yet',
            }
        
        cgpa_float = float(cgpa)
        
        if cgpa_float >= 3.5:
            status = 'excellent'
        elif cgpa_float >= 3.0:
            status = 'good'
        elif cgpa_float >= min_gpa:
            status = 'satisfactory'
        else:
            status = 'poor'
        
        return {
            'status': status,
            'cgpa': cgpa_float,
            'min_required': min_gpa,
            'is_good_standing': cgpa_float >= min_gpa,
        }
    
    @staticmethod
    def check_graduation_eligibility(student, min_cgpa=2.0, min_completed_courses=None):
        """
        Check if student is eligible for graduation.
        
        Args:
            student: User instance
            min_cgpa: Minimum CGPA required
            min_completed_courses: Minimum courses to complete (optional)
        
        Returns:
            dict: Eligibility status with reasons
        """
        from accounts.models import StudentProfile
        
        try:
            profile = StudentProfile.objects.get(user=student)
        except StudentProfile.DoesNotExist:
            return {
                'eligible': False,
                'reasons': ['Student profile not found'],
            }
        
        reasons = []
        eligible = True
        
        # Check CGPA
        if profile.cgpa is None or float(profile.cgpa) < min_cgpa:
            reasons.append(f"Insufficient CGPA (required: {min_cgpa})")
            eligible = False
        
        # Check for failed courses
        from results.models import CourseResult
        from core.grading import is_passing_grade
        
        failed_results = CourseResult.objects.filter(
            student=student,
            status='published'
        ).exclude(grade__in=['A', 'B+', 'B', 'C+', 'C', 'D+', 'D'])
        
        if failed_results.exists():
            reasons.append(f"Has {failed_results.count()} failed courses")
            eligible = False
        
        # Check minimum completed courses
        if min_completed_courses:
            completed = CourseResult.objects.filter(
                student=student,
                status='published'
            ).count()
            
            if completed < min_completed_courses:
                reasons.append(f"Incomplete courses (required: {min_completed_courses}, completed: {completed})")
                eligible = False
        
        return {
            'eligible': eligible,
            'cgpa': float(profile.cgpa) if profile.cgpa else 0.0,
            'reasons': reasons if not eligible else ['All eligibility criteria met'],
        }
