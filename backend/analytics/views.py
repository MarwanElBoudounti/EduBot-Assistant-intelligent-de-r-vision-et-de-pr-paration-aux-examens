from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from analytics.stats import admin_dashboard, student_dashboard, teacher_dashboard
from core.access import is_admin, is_teacher


@login_required
def dashboard(request):
    if is_admin(request.user):
        return render(request, "analytics/dashboard_admin.html", {"stats": admin_dashboard()})
    if is_teacher(request.user):
        return render(request, "analytics/dashboard_teacher.html", {"stats": teacher_dashboard(request.user)})
    return render(request, "analytics/dashboard_student.html", {"stats": student_dashboard(request.user)})
