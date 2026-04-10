"""
Credit Unit Validation System for SLUGHUB

This module ensures all courses have valid credit unit values for accurate GPA calculations.

Credit units are critical because:
- GPA = Σ(Grade Point × Credit Unit) ÷ Σ(Credit Units)
- Courses with higher credit units have higher impact on GPA
- Missing or zero credit units break GPA calculations
"""

from django.core.exceptions import ValidationError
from django.db.models import Q, Sum, Count, Avg


class CreditUnitValidator:
    """
    Validates and enforces credit unit requirements across courses.
    
    Ensures:
    - Every course has credit units >= 1
    - No missing or null credit unit values
    - Credit units are positive integers
    """
    
    @staticmethod
    def validate_course_credit_units(course):
        """
        Validate a single course has valid credit units.
        
        Args:
            course: Course instance
        
        Returns:
            dict: {
                'is_valid': bool,
                'errors': list,
                'credit_units': int,
            }
        
        Raises:
            ValidationError: If credit units are invalid
        """
        errors = []
        
        if course.credit_units is None:
            errors.append("Course credit units cannot be None/empty")
        elif course.credit_units < 1:
            errors.append(f"Course credit units must be >= 1, got: {course.credit_units}")
        elif not isinstance(course.credit_units, int):
            errors.append(f"Credit units must be integer, got: {type(course.credit_units)}")
        elif course.credit_units != abs(course.credit_units):
            errors.append(f"Credit units must be positive, got: {course.credit_units}")
        
        if errors:
            raise ValidationError({
                'credit_units': ' | '.join(errors)
            })
        
        return {
            'is_valid': True,
            'errors': [],
            'credit_units': course.credit_units,
        }
    
    @staticmethod
    def find_invalid_courses():
        """
        Find all courses with missing or zero credit units.
        
        Returns:
            dict: {
                'total_courses': int,
                'invalid_count': int,
                'invalid_courses': list,
                'repair_summary': str,
            }
        """
        from academics.models import Course
        
        # Find invalid courses
        invalid_courses = Course.objects.filter(
            Q(credit_units__isnull=True) | Q(credit_units__lt=1)
        ).values('id', 'code', 'title', 'credit_units', 'department__name')
        
        invalid_list = list(invalid_courses)
        total = Course.objects.count()
        
        return {
            'total_courses': total,
            'invalid_count': len(invalid_list),
            'invalid_courses': invalid_list,
            'needs_repair': len(invalid_list) > 0,
            'repair_summary': (
                f"Found {len(invalid_list)} out of {total} courses with invalid credit units. "
                f"All invalid courses must be updated before GPA calculations."
            ) if invalid_list else (
                f"✓ All {total} courses have valid credit units (>= 1)"
            ),
        }
    
    @staticmethod
    def check_course_result_credit_units(course_result):
        """
        Verify a CourseResult's course has valid credit units.
        Used before GPA calculations.
        
        Args:
            course_result: CourseResult instance
        
        Returns:
            dict: {
                'is_valid': bool,
                'credit_units': int,
                'course_code': str,
                'message': str,
            }
        """
        course = course_result.course
        
        if course.credit_units is None or course.credit_units < 1:
            return {
                'is_valid': False,
                'credit_units': course.credit_units,
                'course_code': course.code,
                'message': f"Course {course.code} has invalid credit units: {course.credit_units}. Cannot calculate GPA."
            }
        
        return {
            'is_valid': True,
            'credit_units': course.credit_units,
            'course_code': course.code,
            'message': f"Course {course.code} valid with {course.credit_units} credit units"
        }
    
    @staticmethod
    def get_credit_statistics():
        """
        Get comprehensive credit unit statistics across all courses.
        
        Returns:
            dict: Detailed credit unit distribution and metrics
        """
        from academics.models import Course
        
        courses = Course.objects.all()
        valid_courses = courses.filter(credit_units__gte=1)
        invalid_courses = courses.exclude(credit_units__gte=1)
        
        # Get statistics
        stats = courses.aggregate(
            total=Count('id'),
            avg_credits=Avg('credit_units'),
            total_credits=Sum('credit_units'),
        )
        
        # Course count by credit units
        credit_distribution = {}
        for course in valid_courses:
            units = course.credit_units
            if units not in credit_distribution:
                credit_distribution[units] = 0
            credit_distribution[units] += 1
        
        return {
            'total_courses': stats['total'],
            'valid_courses': valid_courses.count(),
            'invalid_courses': invalid_courses.count(),
            'average_credit_units': round(float(stats['avg_credits']) if stats['avg_credits'] else 0, 2),
            'total_credits_institution': stats['total_credits'] or 0,
            'credit_distribution': dict(sorted(credit_distribution.items())),
            'invalid_courses_list': [
                {
                    'code': c.code,
                    'title': c.title,
                    'credit_units': c.credit_units,
                    'department': c.department.name
                }
                for c in invalid_courses
            ]
        }
    
    @staticmethod
    def validate_gpa_calculation_prerequisites(student, semester=None):
        """
        Validate that all courses in results are ready for GPA calculation.
        Checks that courses have valid credit units.
        
        Args:
            student: User instance (student)
            semester: Optional Semester instance (if None, checks all semesters)
        
        Returns:
            dict: {
                'can_calculate_gpa': bool,
                'issues': list,
                'affected_courses': list,
                'message': str,
            }
        """
        from results.models import CourseResult
        
        query = CourseResult.objects.filter(
            student=student,
            status='published'
        ).select_related('course')
        
        if semester:
            query = query.filter(semester=semester)
        
        issues = []
        affected_courses = []
        
        for result in query:
            if result.course.credit_units is None or result.course.credit_units < 1:
                issues.append(
                    f"Course {result.course.code} has invalid credit units: {result.course.credit_units}"
                )
                affected_courses.append({
                    'code': result.course.code,
                    'title': result.course.title,
                    'credit_units': result.course.credit_units,
                })
        
        return {
            'can_calculate_gpa': len(issues) == 0,
            'issues': issues,
            'affected_courses': affected_courses,
            'message': (
                f"✓ All courses ready for GPA calculation" if len(issues) == 0
                else f"✗ Cannot calculate GPA: {len(issues)} course(s) with invalid credit units"
            ),
        }
    
    @staticmethod
    def repair_course_credit_units(course, new_credit_units):
        """
        Repair a course by setting valid credit units.
        
        Args:
            course: Course instance
            new_credit_units: New credit unit value (>= 1)
        
        Returns:
            dict: Repair result
        
        Raises:
            ValidationError: If new value is invalid
        """
        if new_credit_units is None or new_credit_units < 1:
            raise ValidationError(
                f"Invalid credit units: {new_credit_units}. Must be >= 1."
            )
        
        old_value = course.credit_units
        course.credit_units = new_credit_units
        course.full_clean()  # This calls clean() method
        course.save()
        
        from core.models import AuditLog
        
        # Log the repair
        AuditLog.objects.create(
            user=None,  # System action
            action='course_credit_repair',
            model_name='Course',
            object_id=course.id,
            object_repr=f"{course.code}",
            changes={
                'old_credit_units': old_value,
                'new_credit_units': new_credit_units,
                'reason': 'Credit unit validation repair'
            }
        )
        
        return {
            'repaired': True,
            'course_code': course.code,
            'old_value': old_value,
            'new_value': new_credit_units,
            'message': f"Repaired {course.code}: {old_value} → {new_credit_units} credit units"
        }


class CreditWeightingAnalyzer:
    """
    Analyzes how credit units impact GPA calculations.
    Provides insights into credit weighting effects.
    """
    
    @staticmethod
    def analyze_course_impact_on_gpa(student, course, grade_point):
        """
        Show how a course impacts a student's GPA based on its credit units.
        
        Args:
            student: User instance
            course: Course instance
            grade_point: Grade point value (0.0-4.0)
        
        Returns:
            dict: Impact analysis
        """
        from academics.models import Course
        
        all_courses = Course.objects.filter(results__student=student, results__status='published')
        total_credits = sum(c.credit_units for c in all_courses if c.credit_units)
        
        if total_credits == 0:
            impact_percentage = 0
        else:
            impact_percentage = (course.credit_units / total_credits) * 100
        
        return {
            'course_code': course.code,
            'credit_units': course.credit_units,
            'grade_point': grade_point,
            'total_student_credits': total_credits,
            'impact_percentage': round(impact_percentage, 2),
            'gpa_contribution': round(grade_point * course.credit_units, 2),
            'message': (
                f"Course {course.code} ({course.credit_units} units) contributes "
                f"{impact_percentage:.1f}% to student GPA weighting"
            ),
        }
    
    @staticmethod
    def compare_credit_unit_scenarios(results_data):
        """
        Compare how different credit unit values affect final GPA.
        Useful for understanding GPA sensitivity to credit units.
        
        Args:
            results_data: list of {'grade_point': float, 'credits': int}
        
        Returns:
            dict: Scenario comparison
        """
        total_points = sum(r['grade_point'] * r['credits'] for r in results_data)
        total_credits = sum(r['credits'] for r in results_data)
        
        gpa = total_points / total_credits if total_credits > 0 else 0
        
        return {
            'original_gpa': round(gpa, 2),
            'total_grade_points': round(total_points, 2),
            'total_credits': total_credits,
            'average_course_size': round(total_credits / len(results_data), 2) if results_data else 0,
            'formula': 'GPA = Σ(Grade Point × Credit Unit) ÷ Σ(Credit Units)',
            'message': f"GPA = {total_points:.2f} ÷ {total_credits} = {gpa:.2f}",
        }
