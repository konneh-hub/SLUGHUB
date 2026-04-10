"""
Migration: Add credit unit validation to Course model

This migration updates the Course model to:
1. Add MinValueValidator to credit_units field
2. Update help text to explain credit weighting in GPA calculation
3. Ensure no course can be created without valid credit units (>= 1)
"""

from django.db import migrations, models
import django.core.validators


class Migration(migrations.Migration):

    dependencies = [
        ('academics', '0001_initial'),
    ]

    operations = [
        migrations.AlterField(
            model_name='course',
            name='credit_units',
            field=models.IntegerField(
                validators=[
                    django.core.validators.MinValueValidator(
                        1,
                        message="Credit units must be at least 1"
                    )
                ],
                help_text="Credit units (minimum 1) - Used for GPA weighting: GPA = Σ(Grade Point × Credit Unit) ÷ Σ(Credit Units)"
            ),
        ),
    ]
