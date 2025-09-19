from django.shortcuts import render, redirect
from .models import AdminUser
from functools import wraps
from .models import Bill, Tenant, Complaint, Notice
from .decorators import admin_required  
# ----------------------------
# Admin Login
# ----------------------------
def admin_login(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")

        try:
            admin = AdminUser.objects.get(username=username)
            if admin.check_password(password):
                request.session["admin_id"] = admin.id
                return redirect("admin_dashboard")
            else:
                return render(request, "billing/admin_login.html", {"error": "Invalid Password"})
        except AdminUser.DoesNotExist:
            return render(request, "billing/admin_login.html", {"error": "Invalid Username"})

    return render(request, "billing/admin_login.html")

# ----------------------------
# Admin Dashboard
# ----------------------------
def admin_dashboard(request):
    if not request.session.get("admin_id"):
        return redirect("admin_login")
    return render(request, "billing/admin_dashboard.html")

# ----------------------------
# Admin Logout
# ----------------------------
def admin_logout(request):
    request.session.flush()  # clear all session data
    return redirect("admin_login")

from django.shortcuts import redirect
from functools import wraps

def admin_required(view_func):
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.session.get("admin_id"):
            return redirect("admin_login")  # if not logged in → go to admin login
        return view_func(request, *args, **kwargs)
    return _wrapped_view


@admin_required
def admin_dashboard(request):
    total_tenants = Tenant.objects.count()
    total_bills = Bill.objects.count()
    pending_bills = Bill.objects.filter(status="Unpaid").count()
    complaints = Complaint.objects.filter(status="Open").count()

    return render(request, "billing/admin_dashboard.html", {
        "total_tenants": total_tenants,
        "total_bills": total_bills,
        "pending_bills": pending_bills,
        "complaints": complaints
    })

@admin_required
def bill_list(request):
    bills = Bill.objects.all()
    return render(request, "billing/bill_list.html", {"bills": bills})

@admin_required
def tenant_list(request):
    tenants = Tenant.objects.all()
    return render(request, "billing/tenant_list.html", {"tenants": tenants})
