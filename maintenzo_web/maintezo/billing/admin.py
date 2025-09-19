from django.contrib import admin
from .models import Tenant, Bill, Payment, Complaint, Notice, ChatMessage


admin.site.register(Tenant)
admin.site.register(Bill)
admin.site.register(Payment)
admin.site.register(Complaint)
admin.site.register(Notice)
admin.site.register(ChatMessage)