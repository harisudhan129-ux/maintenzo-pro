from django.urls import path
from . import views


urlpatterns = [
    # Chat
    path("chat/", views.chat_room, name="chat_room"),
    path("send/", views.send_message, name="send_message"),
    path("", views.home, name="home"),

    # Tenant Management
    path("tenants/", views.tenant_list, name="tenant_list"),
    path("tenants/add/", views.add_tenant, name="add_tenant"),
    path("tenants/edit/<str:flat_id>/", views.edit_tenant, name="edit_tenant"),
    path("tenants/delete/<str:flat_id>/", views.delete_tenant, name="delete_tenant"),

    # Bill Management
    path("bills/", views.bill_list, name="bill_list"),
    path("bills/generate/<str:flat_id>/", views.generate_bill, name="generate_bill"),
    path("bills/verify/<int:bill_id>/", views.verify_payment, name="verify_payment"),

    # Complaints
    # Complaints
    path("complaints/", views.complaint_list, name="complaint_list"),  # Admin
    path("tenant/complaints/", views.tenant_complaint_list, name="tenant_complaint_list"),  # Tenant
    path("tenant/complaints/raise/", views.raise_complaint, name="raise_complaint"),
    path("complaints/resolve/<int:complaint_id>/", views.resolve_complaint, name="resolve_complaint"),
    # Notices
    path("notices/", views.notice_list, name="notice_list"),
    path("notices/add/", views.add_notice, name="add_notice"),

    # Tenant Dashboard
    path("tenant/login/", views.tenant_login, name="tenant_login"),
    path("tenant/dashboard/", views.tenant_dashboard, name="tenant_dashboard"),
    path("tenant/logout/", views.tenant_logout, name="tenant_logout"),  
    #admin
    path("admin-login/", views.admin_login, name="admin_login"),
    path("admin-dashboard/", views.admin_dashboard, name="admin_dashboard"),
    path("admin-logout/", views.admin_logout, name="admin_logout"),
    
    # billing/urls.py (add under bill-related routes)
    path("bills/<int:bill_id>/record-cash/", views.record_cash_payment, name="record_cash_payment"),
    path("payments/<str:payment_id>/receipt/", views.view_payment_receipt, name="view_payment_receipt"),
    path("bills/<int:bill_id>/payments/", views.payment_history_admin, name="payment_history_admin"),
    path("bills/cash/<int:bill_id>/", views.record_cash_payment, name="record_cash_payment"),
    path("tenant/payments/", views.tenant_payments, name="tenant_payments"),

    
]

