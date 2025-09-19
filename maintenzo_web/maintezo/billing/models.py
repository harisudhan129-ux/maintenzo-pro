from django.db import models
from django.utils import timezone
from django.contrib.auth.hashers import make_password, check_password

# 🏠 Tenant Table
class Tenant(models.Model):
    flat_id = models.CharField(max_length=10, primary_key=True)
    name = models.CharField(max_length=100)
    phone = models.CharField(max_length=15)
    email = models.EmailField(null=True, blank=True)   # ✅ Add this
    sqft = models.IntegerField()
    
    def __str__(self):
        return f"{self.flat_id} - {self.name}"

# 📄 Bill Table
class Bill(models.Model):
    bill_id = models.AutoField(primary_key=True)
    tenant = models.ForeignKey("Tenant", on_delete=models.CASCADE)
    month = models.CharField(max_length=20)
    amount = models.FloatField()
    status = models.CharField(
        max_length=20,
        choices=[("Unpaid", "Unpaid"), ("Pending", "Pending Verification"), ("Paid", "Paid")],
        default="Unpaid"
    )
    payment_proof = models.ImageField(upload_to="payment_proofs/", blank=True, null=True)

    def __str__(self):
        return f"{self.tenant.name} - {self.month}"


# 💳 Payment Table
class Payment(models.Model):
    # primary key for both online (razorpay) and offline (cash)
    payment_id = models.CharField(max_length=80, primary_key=True)
    bill = models.ForeignKey(Bill, on_delete=models.CASCADE, related_name="payments")
    amount = models.FloatField()
    date = models.DateTimeField(auto_now_add=True)
    mode = models.CharField(max_length=20, default="Online")   # "Online" or "Cash"
    status = models.CharField(max_length=20, default="Success") # Success/Failed/Pending
    receipt_number = models.CharField(max_length=80, blank=True, null=True)
    receipt_file = models.FileField(upload_to="cash_receipts/", blank=True, null=True)
    recorded_by = models.ForeignKey("AdminUser", on_delete=models.SET_NULL, null=True, blank=True)

    def _str_(self):
        return f"{self.payment_id} - {self.amount} - {self.mode}"
    
class PaymentAudit(models.Model):
    payment = models.ForeignKey(Payment, on_delete=models.CASCADE)
    admin = models.ForeignKey("AdminUser", on_delete=models.SET_NULL, null=True, blank=True)
    action = models.CharField(max_length=50)  # e.g., "created", "deleted", "updated", "verified"
    note = models.TextField(blank=True, null=True)
    timestamp = models.DateTimeField(auto_now_add=True)


# 📩 Complaint Table
class Complaint(models.Model):
    complaint_id = models.AutoField(primary_key=True)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE)
    message = models.TextField()
    status = models.CharField(max_length=10, default="Open")
    date_raised = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Complaint {self.complaint_id} - {self.tenant.flat_id}"


# 📢 Notice Table
class Notice(models.Model):
    notice_id = models.AutoField(primary_key=True)
    title = models.CharField(max_length=100)
    message = models.TextField()
    date = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title


# 💬 Chat Table
class ChatMessage(models.Model):
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE)
    message = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.tenant.flat_id}: {self.message[:30]}"

#admin


# billing/models.py

class AdminUser(models.Model):
    username = models.CharField(max_length=50, unique=True)
    password = models.CharField(max_length=255)  # store hashed password

    def set_password(self, raw_password):
        """Hashes and sets the password"""
        self.password = make_password(raw_password)

    def check_password(self, raw_password):
        """Checks if entered password matches"""
        return check_password(raw_password, self.password)

    def __str__(self):
        return self.username

class Notification(models.Model):
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="notifications")
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    date = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Notification for {self.tenant.flat_id} - {self.message[:30]}"

  
