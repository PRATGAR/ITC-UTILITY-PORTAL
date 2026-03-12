import io
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import HttpResponse
from django.db.models import Count, Q
from django.utils import timezone
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment

from .models import (
    Asset, AssetCategory, ChecklistTemplate,
    ChecklistItem, ChecklistSubmission, ChecklistResponse, UserProfile
)
from .forms import (
    LoginForm, AssetForm, ChecklistTemplateForm, ChecklistItemForm,
    SubmissionStartForm,
)


# --- Auth ---

def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    form = LoginForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = authenticate(
            request,
            username=form.cleaned_data['username'],
            password=form.cleaned_data['password'],
        )
        if user:
            login(request, user)
            return redirect(request.GET.get('next', 'dashboard'))
        else:
            messages.error(request, 'Invalid username or password.')
    return render(request, 'maintenance/login.html', {'form': form})


def logout_view(request):
    logout(request)
    return redirect('login')


# --- Dashboard ---

@login_required
def dashboard(request):
    total_assets = Asset.objects.filter(is_active=True).count()
    total_submissions = ChecklistSubmission.objects.count()
    pending_submissions = ChecklistSubmission.objects.filter(status='submitted').count()
    my_submissions = ChecklistSubmission.objects.filter(submitted_by=request.user).count()

    # submissions per category for the chart
    category_stats = []
    for code, label in AssetCategory.choices:
        count = ChecklistSubmission.objects.filter(asset__category=code).count()
        category_stats.append({'label': label, 'count': count, 'code': code})

    recent = ChecklistSubmission.objects.select_related(
        'asset', 'template', 'submitted_by'
    ).order_by('-created_at')[:10]

    context = {
        'total_assets': total_assets,
        'total_submissions': total_submissions,
        'pending_submissions': pending_submissions,
        'my_submissions': my_submissions,
        'category_stats': category_stats,
        'recent_submissions': recent,
    }
    return render(request, 'maintenance/dashboard.html', context)


# --- Assets ---

@login_required
def asset_list(request):
    category_filter = request.GET.get('category', '')
    assets = Asset.objects.filter(is_active=True)
    if category_filter:
        assets = assets.filter(category=category_filter)
    return render(request, 'maintenance/asset_list.html', {
        'assets': assets,
        'categories': AssetCategory.choices,
        'selected_category': category_filter,
    })


@login_required
def asset_create(request):
    if not _is_admin(request.user):
        messages.error(request, 'Only admins can create assets.')
        return redirect('asset_list')
    form = AssetForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Asset created successfully.')
        return redirect('asset_list')
    return render(request, 'maintenance/asset_form.html', {'form': form, 'title': 'Add Asset'})


@login_required
def asset_edit(request, pk):
    asset = get_object_or_404(Asset, pk=pk)
    if not _is_admin(request.user):
        messages.error(request, 'Only admins can edit assets.')
        return redirect('asset_list')
    form = AssetForm(request.POST or None, instance=asset)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Asset updated.')
        return redirect('asset_list')
    return render(request, 'maintenance/asset_form.html', {'form': form, 'title': 'Edit Asset', 'asset': asset})


@login_required
def asset_detail(request, pk):
    asset = get_object_or_404(Asset, pk=pk)
    submissions = ChecklistSubmission.objects.filter(asset=asset).select_related(
        'template', 'submitted_by'
    ).order_by('-created_at')
    return render(request, 'maintenance/asset_detail.html', {
        'asset': asset,
        'submissions': submissions,
    })


# --- Checklist Templates ---

@login_required
def template_list(request):
    templates = ChecklistTemplate.objects.filter(is_active=True).annotate(
        item_count=Count('items')
    )
    return render(request, 'maintenance/template_list.html', {'templates': templates})


@login_required
def template_create(request):
    if not _is_admin(request.user):
        messages.error(request, 'Only admins can create templates.')
        return redirect('template_list')
    form = ChecklistTemplateForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        template = form.save(commit=False)
        template.created_by = request.user
        template.save()
        messages.success(request, f'Template "{template.title}" created. Now add checklist items.')
        return redirect('template_detail', pk=template.pk)
    return render(request, 'maintenance/template_form.html', {'form': form, 'title': 'New Template'})


@login_required
def template_detail(request, pk):
    template = get_object_or_404(ChecklistTemplate, pk=pk)
    items = template.items.all()
    item_form = ChecklistItemForm(request.POST or None)
    if request.method == 'POST' and _is_admin(request.user) and item_form.is_valid():
        item = item_form.save(commit=False)
        item.template = template
        item.order = items.count() + 1
        item.save()
        messages.success(request, 'Item added.')
        return redirect('template_detail', pk=pk)
    return render(request, 'maintenance/template_detail.html', {
        'template': template,
        'items': items,
        'item_form': item_form,
        'is_admin': _is_admin(request.user),
    })


@login_required
def item_delete(request, pk):
    item = get_object_or_404(ChecklistItem, pk=pk)
    template_pk = item.template.pk
    if _is_admin(request.user):
        item.delete()
        messages.success(request, 'Item deleted.')
    return redirect('template_detail', pk=template_pk)


# --- Submissions ---

@login_required
def submission_list(request):
    if _is_admin(request.user):
        submissions = ChecklistSubmission.objects.select_related(
            'asset', 'template', 'submitted_by'
        ).order_by('-created_at')
    else:
        submissions = ChecklistSubmission.objects.filter(
            submitted_by=request.user
        ).select_related('asset', 'template').order_by('-created_at')

    status_filter = request.GET.get('status', '')
    if status_filter:
        submissions = submissions.filter(status=status_filter)

    return render(request, 'maintenance/submission_list.html', {
        'submissions': submissions,
        'status_filter': status_filter,
    })


@login_required
def submission_start(request):
    """Step 1: pick asset + template."""
    form = SubmissionStartForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        submission = ChecklistSubmission.objects.create(
            template=form.cleaned_data['template'],
            asset=form.cleaned_data['asset'],
            submitted_by=request.user,
            status='draft',
        )
        # pre-create empty responses for every checklist item
        for item in submission.template.items.all():
            ChecklistResponse.objects.create(submission=submission, item=item)
        return redirect('submission_fill', pk=submission.pk)
    return render(request, 'maintenance/submission_start.html', {'form': form})


@login_required
def submission_fill(request, pk):
    """Step 2: fill in the checklist responses."""
    submission = get_object_or_404(ChecklistSubmission, pk=pk)

    if submission.status != 'draft' and not _is_admin(request.user):
        messages.error(request, 'This submission has already been submitted.')
        return redirect('submission_list')

    if submission.submitted_by != request.user and not _is_admin(request.user):
        messages.error(request, 'You do not have permission to edit this submission.')
        return redirect('submission_list')

    responses = submission.responses.select_related('item').order_by('item__order')

    if request.method == 'POST':
        for response in responses:
            field_ok = f'is_ok_{response.pk}'
            field_val = f'actual_value_{response.pk}'
            field_note = f'note_{response.pk}'

            val = request.POST.get(field_ok)
            response.is_ok = True if val == 'ok' else (False if val == 'fail' else None)
            response.actual_value = request.POST.get(field_val, '')
            response.note = request.POST.get(field_note, '')
            response.save()

        submission.notes = request.POST.get('notes', '')

        if 'submit' in request.POST:
            submission.submit(request.user)
            messages.success(request, 'Checklist submitted successfully!')
            return redirect('submission_detail', pk=submission.pk)
        else:
            submission.save()
            messages.info(request, 'Draft saved.')
            return redirect('submission_fill', pk=pk)

    return render(request, 'maintenance/submission_fill.html', {
        'submission': submission,
        'responses': responses,
    })


@login_required
def submission_detail(request, pk):
    submission = get_object_or_404(ChecklistSubmission, pk=pk)
    responses = submission.responses.select_related('item').order_by('item__order')
    total = responses.count()
    passed = responses.filter(is_ok=True).count()
    failed = responses.filter(is_ok=False).count()

    # admin can mark as reviewed
    if request.method == 'POST' and _is_admin(request.user):
        submission.status = 'reviewed'
        submission.reviewed_by = request.user
        submission.reviewed_at = timezone.now()
        submission.save()
        messages.success(request, 'Submission marked as reviewed.')
        return redirect('submission_detail', pk=pk)

    return render(request, 'maintenance/submission_detail.html', {
        'submission': submission,
        'responses': responses,
        'total': total,
        'passed': passed,
        'failed': failed,
        'is_admin': _is_admin(request.user),
    })


# --- Analytics & Export ---

@login_required
def analytics(request):
    stats = []
    for code, label in AssetCategory.choices:
        total = ChecklistResponse.objects.filter(
            submission__asset__category=code
        ).count()
        passed = ChecklistResponse.objects.filter(
            submission__asset__category=code, is_ok=True
        ).count()
        failed = ChecklistResponse.objects.filter(
            submission__asset__category=code, is_ok=False
        ).count()
        stats.append({
            'category': label,
            'code': code,
            'total': total,
            'passed': passed,
            'failed': failed,
            'pass_rate': round((passed / total * 100), 1) if total else 0,
        })

    recent_failures = ChecklistResponse.objects.filter(
        is_ok=False
    ).select_related(
        'submission__asset', 'item', 'submission__submitted_by'
    ).order_by('-submission__created_at')[:20]

    return render(request, 'maintenance/analytics.html', {
        'stats': stats,
        'recent_failures': recent_failures,
    })


@login_required
def export_submissions_excel(request):
    """Download all submissions as a formatted .xlsx file."""
    if _is_admin(request.user):
        submissions = ChecklistSubmission.objects.select_related(
            'asset', 'template', 'submitted_by'
        ).prefetch_related('responses__item').order_by('-created_at')
    else:
        submissions = ChecklistSubmission.objects.filter(
            submitted_by=request.user
        ).select_related('asset', 'template').prefetch_related(
            'responses__item'
        ).order_by('-created_at')

    wb = Workbook()
    ws = wb.active
    ws.title = "Maintenance Submissions"

    headers = [
        'Submission ID', 'Date', 'Status', 'Asset', 'Asset Tag',
        'Category', 'Template', 'Technician', 'Item #', 'Check Item',
        'Expected Value', 'Actual Value', 'Result', 'Note',
    ]
    header_fill = PatternFill(start_color='1F6B3A', end_color='1F6B3A', fill_type='solid')
    header_font = Font(color='FFFFFF', bold=True)

    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal='center')

    for sub in submissions:
        for resp in sub.responses.order_by('item__order'):
            result = 'OK' if resp.is_ok else ('FAIL' if resp.is_ok is False else 'N/A')
            ws.append([
                sub.pk,
                sub.created_at.strftime('%Y-%m-%d %H:%M'),
                sub.get_status_display(),
                sub.asset.name,
                sub.asset.asset_tag,
                sub.asset.get_category_display(),
                sub.template.title,
                sub.submitted_by.get_full_name() if sub.submitted_by else '',
                resp.item.order,
                resp.item.description,
                resp.item.expected_value,
                resp.actual_value,
                result,
                resp.note,
            ])

    # auto-fit columns
    for col in ws.columns:
        max_len = max((len(str(c.value)) if c.value else 0) for c in col)
        ws.column_dimensions[col[0].column_letter].width = min(max_len + 4, 50)

    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    filename = f"maintenance_report_{timezone.now().strftime('%Y%m%d_%H%M')}.xlsx"
    response = HttpResponse(
        buffer,
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response


# --- Helpers ---

def _is_admin(user):
    if user.is_superuser or user.is_staff:
        return True
    try:
        return user.profile.is_admin()
    except UserProfile.DoesNotExist:
        return False
