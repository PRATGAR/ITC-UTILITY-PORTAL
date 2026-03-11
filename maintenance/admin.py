from django.contrib import admin
from .models import (
    Asset, ChecklistTemplate, ChecklistItem,
    ChecklistSubmission, ChecklistResponse, UserProfile
)


@admin.register(Asset)
class AssetAdmin(admin.ModelAdmin):
    list_display = ['asset_tag', 'name', 'category', 'location', 'is_active']
    list_filter = ['category', 'is_active']
    search_fields = ['name', 'asset_tag', 'location']


class ChecklistItemInline(admin.TabularInline):
    model = ChecklistItem
    extra = 1
    fields = ['order', 'description', 'expected_value', 'unit', 'is_critical']


@admin.register(ChecklistTemplate)
class ChecklistTemplateAdmin(admin.ModelAdmin):
    list_display = ['title', 'category', 'frequency', 'is_active', 'created_by']
    list_filter = ['category', 'frequency', 'is_active']
    inlines = [ChecklistItemInline]


class ChecklistResponseInline(admin.TabularInline):
    model = ChecklistResponse
    extra = 0
    readonly_fields = ['item', 'is_ok', 'actual_value', 'note']
    can_delete = False


@admin.register(ChecklistSubmission)
class ChecklistSubmissionAdmin(admin.ModelAdmin):
    list_display = ['id', 'template', 'asset', 'submitted_by', 'status', 'created_at']
    list_filter = ['status', 'asset__category']
    readonly_fields = ['created_at', 'submitted_at', 'reviewed_at']
    inlines = [ChecklistResponseInline]


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'role', 'department', 'phone']
    list_filter = ['role']
