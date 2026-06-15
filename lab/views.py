from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.auth.forms import AuthenticationForm
from django.http import HttpResponse, Http404, JsonResponse
from datetime import date
import json

from .models import Reagent, TestLog
from .forms import UserRegistrationForm, ReagentForm, TestLogForm

# ── Authentication Views ──

def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(username=username, password=password)
            if user is not None:
                login(request, user)
                messages.success(request, f"Welcome back, {user.first_name or user.username}!")
                return redirect('dashboard')
        else:
            messages.error(request, "Invalid username or password.")
    else:
        form = AuthenticationForm()
    return render(request, 'login.html', {'form': form})

def register_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            messages.success(request, "Account created successfully! You can now log in.")
            return redirect('login')
        else:
            messages.error(request, "Registration failed. Please check form errors.")
    else:
        form = UserRegistrationForm()
    return render(request, 'register.html', {'form': form})

def logout_view(request):
    logout(request)
    messages.info(request, "You have been logged out.")
    return redirect('login')


# ── Dashboard View ──

@login_required
def dashboard(request):
    # KPIs
    total_tests = TestLog.objects.count()
    pending_tests = TestLog.objects.filter(status='pending').count()
    flagged_tests = TestLog.objects.filter(status='flagged').count()
    approved_tests = TestLog.objects.filter(status='approved').count()

    total_reagents = Reagent.objects.count()
    # Expired reagents logic
    expired_reagents = [r for r in Reagent.objects.all() if r.is_expired]
    expired_count = len(expired_reagents)

    # Low stock logic: quantity <= 20 for mL/g, quantity <= 5 for L/kg
    low_stock_reagents = []
    for r in Reagent.objects.all():
        if r.unit in ['g', 'mL'] and r.quantity <= 20:
            low_stock_reagents.append(r)
        elif r.unit in ['kg', 'L'] and r.quantity <= 5:
            low_stock_reagents.append(r)
    low_stock_count = len(low_stock_reagents)

    recent_tests = TestLog.objects.all().order_by('-created_at')[:5]

    # Chart Data Preparation: last 8 approved tests (show values and ref ranges)
    chart_logs = TestLog.objects.filter(status='approved').order_by('-created_at')[:8]
    chart_data = []
    # Reverse to show chronological progress in line chart
    for log in reversed(chart_logs):
        chart_data.append({
            'sample_id': log.sample_id,
            'sample_name': log.sample_name,
            'test_type': log.get_test_type_display(),
            'value': float(log.result_value),
            'min': float(log.ref_min) if log.ref_min is not None else None,
            'max': float(log.ref_max) if log.ref_max is not None else None,
            'unit': log.result_unit
        })

    context = {
        'total_tests': total_tests,
        'pending_tests': pending_tests,
        'flagged_tests': flagged_tests,
        'approved_tests': approved_tests,
        'total_reagents': total_reagents,
        'expired_count': expired_count,
        'low_stock_count': low_stock_count,
        'recent_tests': recent_tests,
        'chart_data_json': json.dumps(chart_data),
        'expired_reagents': expired_reagents,
        'low_stock_reagents': low_stock_reagents,
    }
    return render(request, 'dashboard.html', context)


# ── Reagents CRUD Views ──

@login_required
def reagent_list(request):
    query = request.GET.get('q', '')
    reagents = Reagent.objects.all().order_by('name')
    if query:
        reagents = reagents.filter(name__icontains=query) | reagents.filter(cas_number__icontains=query)
    
    return render(request, 'reagent_list.html', {'reagents': reagents, 'query': query})

@login_required
def reagent_create(request):
    # Restrict creation to Managers (staff members)
    if not request.user.is_staff:
        messages.error(request, "Permission denied. Only Lab Managers can manage reagents inventory.")
        return redirect('reagent_list')

    if request.method == 'POST':
        form = ReagentForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Reagent added to inventory successfully.")
            return redirect('reagent_list')
    else:
        form = ReagentForm()
    return render(request, 'reagent_form.html', {'form': form, 'title': 'Add Reagent'})

@login_required
def reagent_edit(request, pk):
    if not request.user.is_staff:
        messages.error(request, "Permission denied. Only Lab Managers can edit reagents.")
        return redirect('reagent_list')

    reagent = get_object_or_404(Reagent, pk=pk)
    if request.method == 'POST':
        form = ReagentForm(request.POST, instance=reagent)
        if form.is_valid():
            form.save()
            messages.success(request, f"Reagent '{reagent.name}' updated successfully.")
            return redirect('reagent_list')
    else:
        form = ReagentForm(instance=reagent)
    return render(request, 'reagent_form.html', {'form': form, 'title': f'Edit Reagent: {reagent.name}', 'reagent': reagent})

@login_required
def reagent_delete(request, pk):
    if not request.user.is_staff:
        messages.error(request, "Permission denied. Only Lab Managers can delete reagents.")
        return redirect('reagent_list')
    
    reagent = get_object_or_404(Reagent, pk=pk)
    if request.method == 'POST':
        name = reagent.name
        reagent.delete()
        messages.success(request, f"Reagent '{name}' removed from inventory.")
    return redirect('reagent_list')


# ── Test Logs CRUD Views ──

@login_required
def test_list(request):
    query = request.GET.get('q', '')
    status_filter = request.GET.get('status', '')
    type_filter = request.GET.get('type', '')

    tests = TestLog.objects.all().order_by('-created_at')
    if query:
        tests = tests.filter(sample_name__icontains=query) | tests.filter(sample_id__icontains=query)
    if status_filter:
        tests = tests.filter(status=status_filter)
    if type_filter:
        tests = tests.filter(test_type=type_filter)

    context = {
        'tests': tests,
        'query': query,
        'status_filter': status_filter,
        'type_filter': type_filter,
        'test_types': TestLog.TEST_TYPE_CHOICES,
        'statuses': TestLog.STATUS_CHOICES,
    }
    return render(request, 'test_list.html', context)

@login_required
def test_detail(request, pk):
    test = get_object_or_404(TestLog, pk=pk)
    
    # Format parameters for display
    formatted_params = {}
    if test.parameters:
        for k, v in test.parameters.items():
            formatted_params[k.replace('_', ' ').title()] = v

    return render(request, 'test_detail.html', {'test': test, 'formatted_params': formatted_params})

@login_required
def test_create(request):
    if request.method == 'POST':
        form = TestLogForm(request.POST)
        if form.is_valid():
            test_log = form.save(commit=False)
            test_log.analyst = request.user
            test_log.save()
            messages.success(request, f"Test Log '{test_log.sample_id}' saved successfully. Status: {test_log.get_status_display()}.")
            return redirect('test_detail', pk=test_log.pk)
    else:
        form = TestLogForm()
    return render(request, 'test_form.html', {'form': form, 'title': 'Log Analysis Test'})

@login_required
def test_edit(request, pk):
    test = get_object_or_404(TestLog, pk=pk)
    
    # Check permission: Only the logging analyst or a manager can edit
    if not (request.user.is_staff or test.analyst == request.user):
        messages.error(request, "Permission denied. You can only edit tests you logged.")
        return redirect('test_detail', pk=pk)

    # Do not allow editing once approved
    if test.status == 'approved' and not request.user.is_staff:
        messages.error(request, "Cannot edit approved tests. Contact a Lab Manager.")
        return redirect('test_detail', pk=pk)

    if request.method == 'POST':
        form = TestLogForm(request.POST, instance=test)
        if form.is_valid():
            form.save()
            messages.success(request, f"Test Log '{test.sample_id}' updated.")
            return redirect('test_detail', pk=pk)
    else:
        form = TestLogForm(instance=test)
    return render(request, 'test_form.html', {'form': form, 'title': f'Edit Test Log: {test.sample_id}', 'test': test})

@login_required
def test_review(request, pk):
    # Only Managers can change review status
    if not request.user.is_staff:
        return JsonResponse({'error': 'Unauthorized'}, status=403)

    test = get_object_or_404(TestLog, pk=pk)
    if request.method == 'POST':
        new_status = request.POST.get('status')
        if new_status in ['approved', 'flagged', 'pending']:
            test.status = new_status
            test.save()
            messages.success(request, f"Test {test.sample_id} review status set to '{test.get_status_display()}'.")
            return redirect('test_detail', pk=pk)
    return redirect('test_detail', pk=pk)


# ── ReportLab Certificate of Analysis PDF Generator ──

@login_required
def export_coa_pdf(request, pk):
    test_log = get_object_or_404(TestLog, pk=pk)
    
    # PDF download response
    response = HttpResponse(content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="CoA_{test_log.sample_id}.pdf"'
    
    # ReportLab Document Setup
    from reportlab.lib.pagesizes import letter
    from reportlab.lib import colors
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    
    doc = SimpleDocTemplate(response, pagesize=letter, rightMargin=54, leftMargin=54, topMargin=54, bottomMargin=54)
    story = []
    
    # Styles config
    styles = getSampleStyleSheet()
    
    title_style = ParagraphStyle(
        'CoATitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=20,
        leading=24,
        textColor=colors.HexColor('#0f172a'),
        alignment=1,
        spaceAfter=15
    )
    
    subtitle_style = ParagraphStyle(
        'CoASubtitle',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10,
        leading=14,
        textColor=colors.HexColor('#64748b'),
        alignment=1,
        spaceAfter=20
    )
    
    h2_style = ParagraphStyle(
        'CoAH2',
        parent=styles['Heading2'],
        fontName='Helvetica-Bold',
        fontSize=12,
        leading=16,
        textColor=colors.HexColor('#1e293b'),
        spaceBefore=15,
        spaceAfter=8
    )
    
    body_style = ParagraphStyle(
        'CoABody',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9,
        leading=13,
        textColor=colors.HexColor('#334155')
    )
    
    body_bold_style = ParagraphStyle(
        'CoABodyBold',
        parent=body_style,
        fontName='Helvetica-Bold'
    )
    
    # Headers
    story.append(Paragraph("FIXFLOW QUALITY CONTROL & CHEMICAL LABS", subtitle_style))
    story.append(Paragraph("CERTIFICATE OF ANALYSIS (CoA)", title_style))
    story.append(Spacer(1, 10))
    
    # Document Metadata Table
    meta_data = [
        [Paragraph("Sample ID", body_bold_style), Paragraph(test_log.sample_id, body_style),
         Paragraph("Date Logged", body_bold_style), Paragraph(test_log.created_at.strftime('%Y-%m-%d %H:%M'), body_style)],
        [Paragraph("Sample Name", body_bold_style), Paragraph(test_log.sample_name, body_style),
         Paragraph("Analyst Name", body_bold_style), Paragraph(test_log.analyst.get_full_name() or test_log.analyst.username, body_style)],
        [Paragraph("Test Category", body_bold_style), Paragraph(test_log.get_test_type_display(), body_style),
         Paragraph("CoA Status", body_bold_style), Paragraph(test_log.get_status_display().upper(), body_style)]
    ]
    
    meta_table = Table(meta_data, colWidths=[120, 130, 120, 130])
    meta_table.setStyle(TableStyle([
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#cbd5e1')),
        ('BACKGROUND', (0,0), (0,-1), colors.HexColor('#f8fafc')),
        ('BACKGROUND', (2,0), (2,-1), colors.HexColor('#f8fafc')),
        ('PADDING', (0,0), (-1,-1), 6),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
    ]))
    story.append(meta_table)
    story.append(Spacer(1, 15))
    
    # Results Section
    story.append(Paragraph("Analytical Test Results", h2_style))
    
    min_val = f"{test_log.ref_min:.3f}" if test_log.ref_min is not None else "N/A"
    max_val = f"{test_log.ref_max:.3f}" if test_log.ref_max is not None else "N/A"
    
    spec_range = f"{min_val} - {max_val}"
    compliance_text = "PASS" if test_log.is_within_spec else "OUT OF SPEC"
    
    results_headers = ["Parameter Analyzed", "Result Obtained", "Specification Limit", "Compliance Status"]
    results_rows = [
        results_headers,
        [test_log.get_test_type_display(), f"{test_log.result_value:.3f} {test_log.result_unit}", spec_range, compliance_text]
    ]
    
    results_table = Table(results_rows, colWidths=[160, 120, 110, 110])
    results_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1e293b')),
        ('TEXTCOLOR', (0,0), (-1,0), colors.white),
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#94a3b8')),
        ('PADDING', (0,0), (-1,-1), 8),
        ('BACKGROUND', (0,1), (-1,1), colors.HexColor('#f0fdf4') if test_log.is_within_spec else colors.HexColor('#fef2f2')),
        ('TEXTCOLOR', (3,1), (3,1), colors.HexColor('#16a34a') if test_log.is_within_spec else colors.HexColor('#dc2626')),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('FONTSIZE', (0,0), (-1,0), 9),
    ]))
    story.append(results_table)
    story.append(Spacer(1, 15))
    
    # Raw Parameters
    if test_log.parameters:
        story.append(Paragraph("Instrument Parameters & Raw Data Readings", h2_style))
        raw_rows = []
        for k, v in test_log.parameters.items():
            param_label = k.replace('_', ' ').title()
            raw_rows.append([Paragraph(f"<b>{param_label}</b>", body_style), Paragraph(str(v), body_style)])
            
        if raw_rows:
            raw_table = Table(raw_rows, colWidths=[250, 250])
            raw_table.setStyle(TableStyle([
                ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#e2e8f0')),
                ('PADDING', (0,0), (-1,-1), 5),
                ('BACKGROUND', (0,0), (0,-1), colors.HexColor('#f8fafc')),
            ]))
            story.append(raw_table)
            story.append(Spacer(1, 15))
            
    # Analyst Comments
    if test_log.notes:
        story.append(Paragraph("Analyst Remarks / Safety Protocol Notes", h2_style))
        story.append(Paragraph(test_log.notes, body_style))
        story.append(Spacer(1, 25))
        
    # Signatures
    story.append(Spacer(1, 15))
    sig_rows = [
        ["", ""],
        ["_________________________", "_________________________"],
        ["Analyst Signature", "Lab Supervisor / QC Manager"],
        [test_log.analyst.get_full_name() or test_log.analyst.username, "Taiwo Adejumo (QC Manager)"]
    ]
    sig_table = Table(sig_rows, colWidths=[250, 250])
    sig_table.setStyle(TableStyle([
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('PADDING', (0,0), (-1,-1), 2),
        ('FONTNAME', (0,2), (-1,2), 'Helvetica-Bold'),
        ('FONTSIZE', (0,2), (-1,3), 8),
        ('TEXTCOLOR', (0,2), (-1,3), colors.HexColor('#64748b')),
    ]))
    story.append(sig_table)
    
    doc.build(story)
    return response
