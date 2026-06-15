from django.db import models
from django.contrib.auth.models import User

class Reagent(models.Model):
    GRADE_CHOICES = [
        ('AR', 'Analytical Reagent (AR)'),
        ('LR', 'Laboratory Reagent (LR)'),
        ('CP', 'Chemically Pure (CP)'),
        ('TECH', 'Technical Grade'),
    ]

    UNIT_CHOICES = [
        ('g', 'grams (g)'),
        ('kg', 'kilograms (kg)'),
        ('mL', 'milliliters (mL)'),
        ('L', 'liters (L)'),
    ]

    HAZARD_CHOICES = [
        ('none', 'Non-Hazardous'),
        ('corrosive', 'Corrosive 🧪'),
        ('flammable', 'Flammable 🔥'),
        ('toxic', 'Toxic 💀'),
        ('reactive', 'Reactive 💥'),
    ]

    name = models.CharField(max_length=100, help_text="e.g. Hydrochloric Acid, Sodium Hydroxide")
    cas_number = models.CharField(max_length=20, blank=True, verbose_name="CAS Number", help_text="e.g. 7647-01-0")
    grade = models.CharField(max_length=10, choices=GRADE_CHOICES, default='AR')
    quantity = models.DecimalField(max_digits=10, decimal_places=2, help_text="Current stock quantity")
    unit = models.CharField(max_length=5, choices=UNIT_CHOICES, default='g')
    expiry_date = models.DateField(help_text="Reagent shelf-life expiration date")
    safety_hazard = models.CharField(max_length=15, choices=HAZARD_CHOICES, default='none')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.name} ({self.grade}) - {self.quantity} {self.unit}"

    @property
    def is_expired(self):
        from datetime import date
        return self.expiry_date < date.today()


class TestLog(models.Model):
    TEST_TYPE_CHOICES = [
        ('titration', 'Acid-Base Titration'),
        ('spectroscopy', 'UV-Vis Spectroscopy'),
        ('ph', 'pH & Conductivity'),
        ('chromatography', 'HPLC Purity Check'),
        ('density', 'Density / Specific Gravity'),
    ]

    STATUS_CHOICES = [
        ('pending', 'Pending Review'),
        ('approved', 'Approved (CoA Ready)'),
        ('flagged', 'Flagged (Out of Specs)'),
    ]

    sample_name = models.CharField(max_length=100, help_text="e.g. Ethanol Production Batch A, Waste Water Site B")
    sample_id = models.CharField(max_length=50, unique=True, verbose_name="Sample ID", help_text="e.g. SMP-2026-0001")
    test_type = models.CharField(max_length=20, choices=TEST_TYPE_CHOICES, default='ph')
    analyst = models.ForeignKey(User, on_delete=models.CASCADE, related_name="tests", help_text="Technician who performed the analysis")
    
    # Store dynamic parameters, like titrant volume, absorbance levels, etc.
    parameters = models.JSONField(default=dict, blank=True, help_text="Raw parameters entered during the test")
    
    result_value = models.DecimalField(max_digits=10, decimal_places=3, help_text="Numerical output of the analysis")
    result_unit = models.CharField(max_length=20, default='%', help_text="e.g. %, pH, g/mL")
    
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='pending')
    
    # Specification Limits for QA/QC
    ref_min = models.DecimalField(max_digits=10, decimal_places=3, null=True, blank=True, verbose_name="Minimum Spec Limit")
    ref_max = models.DecimalField(max_digits=10, decimal_places=3, null=True, blank=True, verbose_name="Maximum Spec Limit")
    
    notes = models.TextField(blank=True, help_text="Additional observations or chemical hazards noted")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.sample_id} - {self.sample_name} ({self.get_test_type_display()})"

    @property
    def is_within_spec(self):
        if self.ref_min is not None and self.result_value < self.ref_min:
            return False
        if self.ref_max is not None and self.result_value > self.ref_max:
            return False
        return True
