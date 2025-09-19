from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.contrib import messages
from django.db.models import F, Sum
from django.conf import settings
from .models import ChatMessage, Tenant, Bill, Complaint, Notice, AdminUser, Payment, PaymentAudit
from .decorators import admin_required, tenant_required
from django.core.mail import send_mail
import uuid

# ==========================
# 🔧 HELPERS
# ==========================
def update_bill_status(bill):
    """Recalculate bill status from all successful payments"""
    paid_sum = bill.payments.filter(status="Success").aggregate(total=Sum("amount"))["total"] or 0

    if paid_sum >= bill.amount:
        bill.status = "Paid"
    elif paid_sum > 0:
        bill.status = "Partially Paid"
    else:
        bill.status = "Unpaid"
    bill.save()


# ==========================
# 💬 CHAT VIEWS
# ==========================
def chat_room(request):
    messages_list = ChatMessage.objects.all().order_by("timestamp")
    return render(request, "billing/chat.html", {"messages": messages_list})


def send_message(request):
    if request.method == "POST":
        tenant_id = request.POST.get("tenant_id")
        message = request.POST.get("message")
        tenant = Tenant.objects.get(flat_id=tenant_id)
        ChatMessage.objects.create(tenant=tenant, message=message, timestamp=timezone.now())
        return redirect("chat_room")


# ==========================
# 🏠 TENANT CRUD VIEWS
# ==========================
@admin_required
def tenant_list(request):
    tenants = Tenant.objects.all()
    return render(request, "billing/tenant_list.html", {"tenants": tenants})


@admin_required
def add_tenant(request):
    if request.method == "POST":
        flat_id = request.POST.get("flat_id")
        name = request.POST.get("name")
        phone = request.POST.get("phone")
        email = request.POST.get("email")   # ✅ New
        sqft = request.POST.get("sqft")

        Tenant.objects.create(flat_id=flat_id, name=name, phone=phone, email=email, sqft=sqft)
        messages.success(request, f"✅ Tenant {name} added successfully!")
        return redirect("tenant_list")

    return render(request, "billing/add_tenant.html")


@admin_required
def edit_tenant(request, flat_id):
    tenant = get_object_or_404(Tenant, flat_id=flat_id)
    if request.method == "POST":
        tenant.name = request.POST.get("name")
        tenant.phone = request.POST.get("phone")
        tenant.email = request.POST.get("email")   # ✅ New
        tenant.sqft = request.POST.get("sqft")
        tenant.save()
        messages.success(request, f"✅ Tenant {tenant.name} updated successfully!")
        return redirect("tenant_list")

    return render(request, "billing/edit_tenant.html", {"tenant": tenant})


@admin_required
def delete_tenant(request, flat_id):
    tenant = get_object_or_404(Tenant, flat_id=flat_id)

    # ❌ Prevent deletion if tenant has unpaid or pending bills
    unpaid_bills = Bill.objects.filter(tenant=tenant, status__in=["Unpaid", "Pending"])
    if unpaid_bills.exists():
        messages.error(request, f"⚠️ Cannot delete {tenant.name} — tenant has unpaid or pending bills!")
        return redirect("tenant_list")

    tenant.delete()
    messages.success(request, f"✅ Tenant {tenant.name} deleted successfully!")
    return redirect("tenant_list")


# ==========================
# 📄 BILL MANAGEMENT
# ==========================

@admin_required
def bill_list(request):
    bills = Bill.objects.all()
    return render(request, "billing/bill_list.html", {"bills": bills})



@admin_required
def generate_bill(request, flat_id):
    tenant = get_object_or_404(Tenant, flat_id=flat_id)

    # ✅ Generate month list dynamically
    import calendar
    current_year = timezone.now().year
    months = [f"{calendar.month_abbr[m]}-{current_year}" for m in range(1, 13)]

    if request.method == "POST":
        month = request.POST.get("month")
        amount = request.POST.get("amount")

        # ✅ If no amount entered, calculate automatically
        if not amount:
            rate = 3.5  # Rs per sqft
            amount = tenant.sqft * rate

        # ✅ Prevent duplicate bills
        existing = Bill.objects.filter(tenant=tenant, month=month).first()
        if existing:
            messages.error(request, f"⚠️ Bill for {month} already exists for {tenant.name}!")
            return redirect("bill_list")

        # ✅ Create new bill
        bill = Bill.objects.create(
            tenant=tenant,
            month=month,
            amount=amount,
            status="Unpaid"
        )

        # ✅ Send Email Notification (if tenant has email)
        if tenant.email:
            subject = f"Your Maintenance Bill for {month}"
            message = (
                f"Dear {tenant.name},\n\n"
                f"A new maintenance bill has been generated for your flat {tenant.flat_id}.\n"
                f"Month: {month}\n"
                f"Amount: ₹{amount}\n"
                f"Status: {bill.status}\n\n"
                f"Please login to the society portal to view and pay your bill.\n\n"
                f"Regards,\nMaintezo PRO Admin"
            )
            send_mail(
                subject,
                message,
                settings.EMAIL_HOST_USER,  # from email
                [tenant.email],            # to email
                fail_silently=False,
            )

        messages.success(request, f"✅ Bill for {tenant.name} ({month}) generated successfully!")
        return redirect("bill_list")

    return render(request, "billing/bill_generate.html", {
        "tenant": tenant,
        "months": months
    })

@admin_required
def verify_payment(request, bill_id):
    bill = get_object_or_404(Bill, bill_id=bill_id)
    update_bill_status(bill)
    messages.success(request, f"✅ Payment for {bill.tenant.name} verified successfully!")
    return redirect("bill_list")


@admin_required
def mark_bill_paid(request, bill_id):
    bill = get_object_or_404(Bill, bill_id=bill_id)
    bill.status = "Paid"
    bill.save()
    messages.success(request, f"✅ Bill {bill.month} marked as Paid!")
    return redirect("bill_list")


# ---- Record cash payment (admin)
@admin_required
def record_cash_payment(request, bill_id):
    bill = get_object_or_404(Bill, bill_id=bill_id)
    if request.method == "POST":
        try:
            amount = float(request.POST.get("amount"))
        except (ValueError, TypeError):
            messages.error(request, "Enter a valid amount.")
            return redirect("bill_list")

        receipt_number = request.POST.get("receipt_number", "").strip()
        receipt_file = request.FILES.get("receipt_file")

        payment_id = f"CASH-{timezone.now().strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:6]}"

        payment = Payment.objects.create(
            payment_id=payment_id,
            bill=bill,
            amount=amount,
            mode="Cash",
            status="Success",
            receipt_number=receipt_number or payment_id,
            recorded_by=AdminUser.objects.get(id=request.session.get("admin_id")) if request.session.get("admin_id") else None
        )

        if receipt_file:
            payment.receipt_file = receipt_file
            payment.save()

        update_bill_status(bill)

        PaymentAudit.objects.create(payment=payment, admin=payment.recorded_by, action="created", note=f"Cash recorded: ₹{amount}")

        messages.success(request, f"Cash payment recorded for {bill.tenant.name}: ₹{amount}")
        return redirect("view_payment_receipt", payment_id=payment.payment_id)

    return render(request, "billing/record_cash_payment.html", {"bill": bill})


# ---- View/print receipt
@admin_required
def view_payment_receipt(request, payment_id):
    payment = get_object_or_404(Payment, payment_id=payment_id)
    return render(request, "billing/payment_receipt.html", {"payment": payment})


# ---- Payment history for a bill
@admin_required
def payment_history_admin(request, bill_id):
    bill = get_object_or_404(Bill, bill_id=bill_id)
    payments = bill.payments.order_by("-date")
    return render(request, "billing/payment_history_admin.html", {"bill": bill, "payments": payments})


# Tenant side payment history
@tenant_required
def tenant_payments(request):
    tenant_id = request.session.get("tenant_id")
    tenant = get_object_or_404(Tenant, flat_id=tenant_id)
    payments = Payment.objects.filter(bill__tenant=tenant).order_by("-date")
    return render(request, "billing/tenant_payments.html", {"payments": payments})


# ==========================
# 🛠 COMPLAINTS
# ==========================

@admin_required
def complaint_list(request):
    complaints = Complaint.objects.all().order_by("-date_raised")
    return render(request, "billing/complaint_list.html", {"complaints": complaints})


@tenant_required
def tenant_complaint_list(request):
    tenant_id = request.session.get("tenant_id")
    if not tenant_id:
        return redirect("tenant_login")

    tenant = get_object_or_404(Tenant, flat_id=tenant_id)
    complaints = Complaint.objects.filter(tenant=tenant).order_by("-date_raised")

    return render(request, "billing/tenant_complaint_list.html", {"complaints": complaints})


@tenant_required
def raise_complaint(request):
    if request.session.get("admin_id"):
        return redirect("complaint_list")

    tenant_id = request.session.get("tenant_id")
    if not tenant_id:
        return redirect("tenant_login")

    tenant = get_object_or_404(Tenant, flat_id=tenant_id)

    if request.method == "POST":
        message = request.POST.get("message")
        if message:
            Complaint.objects.create(tenant=tenant, message=message)
            messages.success(request, "Complaint raised successfully!")
            return redirect("tenant_complaint_list")

    return render(request, "billing/raise_complaint.html")


@admin_required
def resolve_complaint(request, complaint_id):
    complaint = get_object_or_404(Complaint, complaint_id=complaint_id)
    complaint.status = "Resolved"
    complaint.save()
    messages.success(request, "Complaint marked as resolved.")
    return redirect("complaint_list")


# ==========================
# 📢 NOTICES
# ==========================
@admin_required
def notice_list(request):
    notices = Notice.objects.all().order_by("-date")
    return render(request, "billing/notice_list.html", {"notices": notices})


@admin_required
def add_notice(request):
    if request.method == "POST":
        title = request.POST.get("title")
        message = request.POST.get("message")
        Notice.objects.create(title=title, message=message)
        messages.success(request, "✅ Notice added successfully!")
        return redirect("notice_list")

    return render(request, "billing/add_notice.html")


# ==========================
# 🔑 TENANT LOGIN
# ==========================
def tenant_login(request):
    if request.method == "POST":
        flat_id = request.POST.get("flat_id")
        try:
            tenant = Tenant.objects.get(flat_id=flat_id)
            request.session["tenant_id"] = tenant.flat_id
            return redirect("tenant_dashboard")
        except Tenant.DoesNotExist:
            return render(request, "billing/tenant_login.html", {"error": "Invalid Flat ID"})
    return render(request, "billing/tenant_login.html")


# ==========================
# 📊 TENANT DASHBOARD
# ==========================

@tenant_required
def tenant_dashboard(request):
    tenant_id = request.session.get("tenant_id")
    tenant = get_object_or_404(Tenant, flat_id=tenant_id)

    bills = Bill.objects.filter(tenant=tenant).order_by("month")
    complaints = Complaint.objects.filter(tenant=tenant).order_by("-date_raised")
    notices = Notice.objects.all().order_by("-date")[:5]
    messages_list = ChatMessage.objects.all().order_by("-timestamp")[:10]
   

    balance_due = bills.filter(status__in=["Unpaid", "Pending"]).aggregate(total=Sum("amount"))["total"] or 0

    return render(request, "billing/tenant_dashboard.html", {
        "tenant": tenant,
        "bills": bills,
        "complaints": complaints,
        "notices": notices,
        "messages": messages_list,
        "balance_due": balance_due,
        
    })


# ==========================
# 🔑 ADMIN LOGIN / DASHBOARD
# ==========================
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
                messages.error(request, "Invalid password.")
        except AdminUser.DoesNotExist:
            messages.error(request, "User not found.")

    return render(request, "billing/admin_login.html")


@admin_required
def admin_dashboard(request):
    bills = Bill.objects.all()
    complaints = Complaint.objects.all().order_by("-date_raised")
    notices = Notice.objects.all().order_by("-date")[:5]

    total_due = bills.filter(status__in=["Unpaid", "Pending"]).aggregate(total=Sum("amount"))["total"] or 0
    total_collected = bills.filter(status="Paid").aggregate(total=Sum("amount"))["total"] or 0
    pending_count = bills.filter(status="Pending").count()
    unpaid_count = bills.filter(status="Unpaid").count()
    paid_count = bills.filter(status="Paid").count()

    return render(request, "billing/admin_dashboard.html", {
        "bills": bills,
        "complaints": complaints,
        "notices": notices,
        "total_due": total_due,
        "total_collected": total_collected,
        "pending_count": pending_count,
        "unpaid_count": unpaid_count,
        "paid_count": paid_count,
    })


def admin_logout(request):
    request.session.flush()
    return redirect("admin_login")


# ==========================
# 🏠 HOME PAGE
# ==========================
def home(request):
    return render(request, "billing/home.html")


def tenant_logout(request):
    request.session.flush()
    messages.success(request, "You have been logged out successfully.")
    return redirect("tenant_login")


