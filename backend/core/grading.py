"""
Standardized Grading System for SLUGHUB

This module provides reusable grading logic across all courses and universities.
Grade scale:
- 70–100 = A (4.0)
- 65–69 = B+ (3.5)
- 60–64 = B (3.0)
- 55–59 = C+ (2.5)
- 50–54 = C (2.0)
- 45–49 = D+ (1.5)
- 40–44 = D (1.0)
- 0–39 = F (0.0)
"""

GRADE_SCALE = {
    'A': {'min_score': 70, 'max_score': 100, 'point': 4.0},
    'B+': {'min_score': 65, 'max_score': 69, 'point': 3.5},
    'B': {'min_score': 60, 'max_score': 64, 'point': 3.0},
    'C+': {'min_score': 55, 'max_score': 59, 'point': 2.5},
    'C': {'min_score': 50, 'max_score': 54, 'point': 2.0},
    'D+': {'min_score': 45, 'max_score': 49, 'point': 1.5},
    'D': {'min_score': 40, 'max_score': 44, 'point': 1.0},
    'F': {'min_score': 0, 'max_score': 39, 'point': 0.0},
}

GRADE_CHOICES = [
    ('A', 'A'),
    ('B+', 'B+'),
    ('B', 'B'),
    ('C+', 'C+'),
    ('C', 'C'),
    ('D+', 'D+'),
    ('D', 'D'),
    ('F', 'F'),
]

GRADE_POINTS = {grade: info['point'] for grade, info in GRADE_SCALE.items()}

# Score Weighting Configuration
SCORE_WEIGHTS = {
    'ca': 0.30,           # Continuous Assessment: 30%
    'exam': 0.70,         # Exam Score: 70%
}
CA_MAX_SCORE = 40
EXAM_MAX_SCORE = 60
TOTAL_MAX_SCORE = 100


def normalize_score(score, max_score):
    """
    Normalize a score to 0-100 scale.
    
    Args:
        score (float): Raw score
        max_score (float): Maximum possible score
    
    Returns:
        float: Normalized score (0-100)
    """
    if score is None or max_score == 0:
        return None
    return (score / max_score) * 100


def get_university_grading_config(university):
    """
    Get grading configuration for a university.
    Falls back to global defaults if no university config exists.
    
    Args:
        university: University instance or None
    
    Returns:
        dict: Grading configuration
    """
    if university:
        try:
            config = university.grading_config
            if config.is_active:
                return {
                    'grade_scale': config.get_grade_scale(),
                    'weights': {
                        'ca': float(config.ca_weight),
                        'exam': float(config.exam_weight),
                    },
                    'max_scores': {
                        'ca': config.ca_max_score,
                        'exam': config.exam_max_score,
                    },
                    'cgpa_ranges': config.get_cgpa_classification_ranges(),
                }
        except:
            pass
    
    # Return global defaults
    return {
        'grade_scale': GRADE_SCALE,
        'weights': SCORE_WEIGHTS,
        'max_scores': {
            'ca': CA_MAX_SCORE,
            'exam': EXAM_MAX_SCORE,
        },
        'cgpa_ranges': None,  # Will use global default
    }


def calculate_weighted_score(ca_score, exam_score, university=None):
    """
    Calculate final weighted score from CA and exam scores.
    Supports university-specific weighting.
    
    Args:
        ca_score (float): Continuous Assessment score
        exam_score (float): Exam score
        university: University instance (optional)
    
    Returns:
        float: Weighted final score (0-100) or None if inputs invalid
    """
    if ca_score is None or exam_score is None:
        return None
    
    config = get_university_grading_config(university)
    weights = config['weights']
    max_scores = config['max_scores']
    
    # Normalize scores to 0-100
    ca_normalized = normalize_score(ca_score, max_scores['ca'])
    exam_normalized = normalize_score(exam_score, max_scores['exam'])
    
    if ca_normalized is None or exam_normalized is None:
        return None
    
    # Calculate weighted score
    weighted_score = (ca_normalized * weights['ca']) + (exam_normalized * weights['exam'])
    return round(weighted_score, 2)


def calculate_grade(score, university=None):
    """
    Calculate grade and grade point based on numeric score.
    Supports university-specific grade scales.
    
    Args:
        score (float): Numeric score (0-100)
        university: University instance (optional)
    
    Returns:
        tuple: (grade, grade_point) or (None, None) if score is invalid
    """
    if score is None or score < 0 or score > 100:
        return None, None
    
    config = get_university_grading_config(university)
    grade_scale = config['grade_scale']
    
    for grade, info in grade_scale.items():
        if info['min_score'] <= score <= info['max_score']:
            return grade, info['point']
    
    return None, None


def get_cgpa_classification(cgpa_value, university=None):
    """
    Get CGPA classification with university-specific ranges support.
    
    Args:
        cgpa_value: CGPA value (float or None)
        university: University instance (optional)
    
    Returns:
        str: Classification key
    """
    from core.gpa_calculator import GPAValidator
    
    config = get_university_grading_config(university)
    if config['cgpa_ranges']:
        # Use university-specific ranges
        if cgpa_value is None:
            return 'incomplete'
        
        cgpa = float(cgpa_value)
        for key, info in config['cgpa_ranges'].items():
            if info['min'] <= cgpa <= info['max']:
                return key
        return 'fail'  # Default if no range matches
    else:
        # Use global default
        return GPAValidator.get_cgpa_classification(cgpa_value)


def get_score_breakdown(weighted_score, ca_score, exam_score):
    """
    Get detailed score breakdown for display.
    
    Args:
        weighted_score (float): Final weighted score
        ca_score (float): CA raw score
        exam_score (float): Exam raw score
    
    Returns:
        dict: Score breakdown with weights applied
    """
    return {
        'ca_raw': float(ca_score) if ca_score else 0,
        'ca_normalized': normalize_score(ca_score, CA_MAX_SCORE),
        'ca_weighted': normalize_score(ca_score, CA_MAX_SCORE) * SCORE_WEIGHTS['ca'] if ca_score else 0,
        'exam_raw': float(exam_score) if exam_score else 0,
        'exam_normalized': normalize_score(exam_score, EXAM_MAX_SCORE),
        'exam_weighted': normalize_score(exam_score, EXAM_MAX_SCORE) * SCORE_WEIGHTS['exam'] if exam_score else 0,
        'final_weighted_score': weighted_score,
    }


def get_grade_info(grade):
    """
    Get information for a specific grade.
    
    Args:
        grade (str): Letter grade (e.g., 'A', 'B+', 'F')
    
    Returns:
        dict: Grade information including range and point value
    """
    return GRADE_SCALE.get(grade, None)


def is_passing_grade(grade):
    """
    Check if a grade is passing (not F).
    
    Args:
        grade (str): Letter grade
    
    Returns:
        bool: True if passing, False otherwise
    """
    return grade != 'F'


def calculate_gpa(grades_with_credits):
    """
    Calculate GPA from a list of grades and their credit units.
    
    Args:
        grades_with_credits (list): List of tuples (grade, credit_units)
                                   e.g., [('A', 3), ('B+', 4), ('C', 3)]
    
    Returns:
        float: Calculated GPA (0.0 - 4.0)
    """
    if not grades_with_credits:
        return 0.0
    
    total_points = 0
    total_credits = 0
    
    for grade, credits in grades_with_credits:
        if grade in GRADE_POINTS:
            total_points += GRADE_POINTS[grade] * credits
            total_credits += credits
    
    if total_credits == 0:
        return 0.0
    
    return round(total_points / total_credits, 2)


def get_grade_description(grade):
    """
    Get a descriptive label for a grade.
    
    Args:
        grade (str): Letter grade
    
    Returns:
        str: Grade description
    """
    descriptions = {
        'A': 'Excellent',
        'B+': 'Very Good',
        'B': 'Good',
        'C+': 'Fair Plus',
        'C': 'Fair',
        'D+': 'Satisfactory Plus',
        'D': 'Satisfactory',
        'F': 'Fail',
    }
    return descriptions.get(grade, 'Unknown')


"""
=== WEIGHTED SCORING SYSTEM DOCUMENTATION ===

OVERVIEW:
The system calculates a final score as a weighted combination of:
- Continuous Assessment (CA): 30% weight
- Exam Score (70% weight)

CALCULATION PROCESS:
1. Normalize scores to 0-100 scale
   - CA is entered out of 40: normalized = (CA / 40) × 100
   - Exam is entered out of 60: normalized = (Exam / 60) × 100

2. Apply weights and calculate final score
   - Weighted CA = Normalized CA × 0.30
   - Weighted Exam = Normalized Exam × 0.70
   - Final Score = Weighted CA + Weighted Exam (0-100 scale)

3. Assign grade based on final score
   - Final score determines the letter grade (A through F)
   - Grade point is used for GPA calculations

EXAMPLE CALCULATION:
------
Given:
- CA Score = 35 out of 40
- Exam Score = 52 out of 60

Step 1: Normalize
- CA normalized = (35 / 40) × 100 = 87.5
- Exam normalized = (52 / 60) × 100 = 86.67

Step 2: Apply weights
- Weighted CA = 87.5 × 0.30 = 26.25
- Weighted Exam = 86.67 × 0.70 = 60.67

Step 3: Final Score
- Final = 26.25 + 60.67 = 86.92

Step 4: Grade Assignment
- Score 86.92 → Grade A (4.0 points)
------

USAGE IN CODE:
# In CourseResult model
final_score = calculate_weighted_score(ca_score=35, exam_score=52)
# Returns: 86.92

grade, grade_point = calculate_grade(final_score)
# Returns: ('A', 4.0)

score_details = get_score_breakdown(final_score, ca_score=35, exam_score=52)
# Returns: {
#     'ca_raw': 35,
#     'ca_normalized': 87.5,
#     'ca_weighted': 26.25,
#     'exam_raw': 52,
#     'exam_normalized': 86.67,
#     'exam_weighted': 60.67,
#     'final_weighted_score': 86.92
# }
"""
