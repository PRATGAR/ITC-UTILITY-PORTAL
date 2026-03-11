from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone


class AssetCategory(models.TextChoices):
    ELECTRICAL = 'ELEC', 'Electrical Equipment'
    HVAC = 'HVAC', 'HVAC Systems'
    PLUMBING = 'PLMB', 'Plumbing & Water'
    FIRE_SAFETY = 'FIRE', 'Fire Safety Systems'


class Asset(models.Model):
    name = models.CharField(max_length=200)
    asset_tag = models.CharField(max_length=50, unique=True)
    category = models.CharField(
        max_length=4,
        choices=AssetCategory.choices,
        default=AssetCategory.ELECTRICAL,
    )
    location = models.CharField(max_length=200, help_text="Building/floor/room")
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['category', 'name']

    def __str__(self):
        return f"[{self.asset_tag}] {self.name} ({self.get_category_display()})"


class ChecklistTemplate(models.Model):
    title = models.CharField(max_length=200)
    category = models.CharField(
        max_length=4,
        choices=AssetCategory.choices,
    )
    description = models.TextField(blank=True)
    frequency = models.CharField(
        max_length=20,
        choices=[
            ('daily', 'Daily'),
            ('weekly', 'Weekly'),
            ('monthly', 'Monthly'),
            ('quarterly', 'Quarterly'),
        ],
        default='monthly',
    )
    created_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, related_name='templates_created'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['category', 'title']

    def __str__(self):
        return f"{self.title} ({self.get_category_display()})"


class ChecklistItem(models.Model):
    template = models.ForeignKey(ChecklistTemplate, on_delete=models.CASCADE, related_name='items')
    order = models.PositiveIntegerField(default=0)
    description = models.CharField(max_length=500, help_text="What the technician must check")
    expected_value = models.CharField(
        max_length=200,
        blank=True,
        help_text="Expected reading or condition (e.g. '220-240 V', 'No leaks visible')"
    )
    unit = models.CharField(max_length=50, blank=True, help_text="Unit of measurement if applicable")
    is_critical = models.BooleanField(default=False, help_text="Flag safety-critical checks")

    class Meta:
        ordering = ['order']

    def __str__(self):
        return f"{self.template.title} - Item {self.order}: {self.description[:60]}"


class ChecklistSubmission(models.Model):
    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('submitted', 'Submitted'),
        ('reviewed', 'Reviewed'),
    ]

    template = models.ForeignKey(
        ChecklistTemplate, on_delete=models.PROTECT, related_name='submissions'
    )
    asset = models.ForeignKey(Asset, on_delete=models.PROTECT, related_name='submissions')
    submitted_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, related_name='submissions'
    )
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='draft')
    notes = models.TextField(blank=True, help_text="General notes for this inspection")
    created_at = models.DateTimeField(auto_now_add=True)
    submitted_at = models.DateTimeField(null=True, blank=True)
    reviewed_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='reviewed_submissions'
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return (
            f"{self.template.title} | {self.asset.name} | "
            f"{self.submitted_by} | {self.created_at.strftime('%Y-%m-%d')}"
        )

    def submit(self, user):
        self.status = 'submitted'
        self.submitted_at = timezone.now()
        self.submitted_by = user
        self.save()


class ChecklistResponse(models.Model):
    submission = models.ForeignKey(
        ChecklistSubmission, on_delete=models.CASCADE, related_name='responses'
    )
    item = models.ForeignKey(ChecklistItem, on_delete=models.PROTECT, related_name='responses')
    actual_value = models.CharField(max_length=200, blank=True, help_text="Measured/observed value")
    is_ok = models.BooleanField(
        null=True, blank=True,
        help_text="True=OK/Pass, False=Fail/Action required, Null=Not checked"
    )
    note = models.TextField(blank=True, help_text="Observation or corrective action required")

    class Meta:
        unique_together = ('submission', 'item')

    def __str__(self):
        status = "OK" if self.is_ok else ("FAIL" if self.is_ok is False else "N/A")
        return f"[{status}] {self.item.description[:50]}"


class UserProfile(models.Model):
    """Extends User with role (Admin/Technician)."""
    ROLE_CHOICES = [
        ('admin', 'Admin'),
        ('technician', 'Technician'),
    ]
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    role = models.CharField(max_length=15, choices=ROLE_CHOICES, default='technician')
    department = models.CharField(max_length=100, blank=True)
    phone = models.CharField(max_length=20, blank=True)

    def __str__(self):
        return f"{self.user.username} ({self.get_role_display()})"

    def is_admin(self):
        return self.role == 'admin'
