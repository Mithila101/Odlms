from django.urls import path
from . import views

urlpatterns = [

    path("", views.home, name="home"),
    path("appointment/request/", views.appointment_request_submit, name="appointment_request"),




    path("admin-login/", views.admin_login, name="admin_login"),

    path("employee-signup/", views.employee_signup, name="employee_signup"),
    path("employee-login/", views.employee_login, name="employee_login"),

    # Role-based dashboards
    path("dashboard/receptionist/", views.receptionist_dashboard, name="receptionist_dashboard"),
    path("dashboard/labtech/", views.labtech_dashboard, name="labtech_dashboard"),
    path("dashboard/accountant/", views.accountant_dashboard, name="accountant_dashboard"),
    




    path("patient-signup/", views.patient_signup, name="patient_signup"),
    path("patient-login/", views.patient_login, name="patient_login"),

    path("dashboard/admin/", views.admin_dashboard, name="admin_dashboard"),
    path("dashboard/employee/", views.employee_dashboard, name="employee_dashboard"),
    path("dashboard/patient/", views.patient_dashboard, name="patient_dashboard"),
    path("logout/", views.logout_view, name="logout"),


    path("doctor/signup/", views.doctor_signup, name="doctor_signup"),
    path("doctor/login/", views.doctor_login, name="doctor_login"),
    path("doctor/dashboard", views.doctor_dashboard, name="doctor_dashboard"),



    path("patients/add/", views.admin_add_patient, name="admin_add_patient"),
    path("patients/list/", views.admin_patient_list, name="admin_patient_list"),
    path("admin/patient/edit/<int:patient_id>/", views.admin_edit_patient, name="admin_edit_patient"),
    path("admin/patient/delete/<int:patient_id>/", views.admin_delete_patient, name="admin_delete_patient"),



    path("labtests/add/", views.add_lab_test, name="add_lab_test"),
    path("labtests/list/", views.lab_test_list, name="lab_test_list"),

    path("labtests/edit/<int:lt_id>/", views.edit_labtest, name="edit_labtest"),

    path("labtests/delete/<int:lt_id>/", views.delete_labtest, name="delete_labtest"),



    path("add-test-category/", views.add_test_category, name="add_test_category"),
    path("test-categories/", views.test_category_list, name="test_category_list"),
    path("test-categories/edit/<int:tcat_id>/", views.edit_test_category, name="edit_test_category"),
    path("test-categories/delete/<int:tcat_id>/", views.delete_test_category, name="delete_test_category"),



    path("labinstruments/add/", views.add_lab_instrument, name="add_lab_instrument"),
    path("labinstruments/list/", views.lab_instrument_list, name="lab_instrument_list"),
    path("labinstruments/edit/<int:pk>/", views.edit_lab_instrument, name="edit_lab_instrument"),
    path("labinstruments/delete/<int:pk>/", views.delete_lab_instrument, name="delete_lab_instrument"),


    path("doctors/add/", views.admin_add_doctor, name="admin_add_doctor"),
    path("doctors/list/", views.admin_doctor_list, name="admin_doctor_list"),
   path("admin/doctor/edit/<int:dr_id>/", views.admin_edit_doctor, name="admin_edit_doctor"),
   path("admin/doctor/delete/<int:dr_id>/", views.admin_delete_doctor, name="admin_delete_doctor"),


    path("billing/invoice/create/", views.admin_add_invoice, name="admin_add_invoice"),
    path("billing/invoice/create/<int:booking_id>/", views.admin_add_invoice, name="admin_add_invoice_with_booking"),

    path("billing/invoice/<int:invoice_id>/", views.admin_view_invoice, name="admin_view_invoice"),
    path("billing/invoices/", views.admin_invoice_list, name="admin_invoice_list"),


    path("labreports/", views.admin_lab_report_list, name="admin_lab_report_list"),
    path("labreports/add/", views.admin_lab_report_create, name="admin_lab_report_create"),
    path("labreports/<int:report_id>/edit/", views.admin_lab_report_edit, name="admin_lab_report_edit"),  
    path("labreports/<int:report_id>/delete/", views.admin_lab_report_delete, name="admin_lab_report_delete"),
    path("labreports/<int:report_id>/view/", views.admin_lab_report_view, name="admin_lab_report_view"),
    path("labreports/<int:report_id>/delete/", views.admin_lab_report_delete, name="admin_lab_report_delete"),   
         
    path("employees/", views.admin_employee_list, name="admin_employee_list"),
    path("employees/add/", views.admin_add_employee, name="admin_add_employee"),
    path("employees/<int:emp_id>/edit/", views.admin_edit_employee, name="admin_edit_employee"),
    path("employees/<int:emp_id>/toggle/", views.admin_toggle_employee_active, name="admin_toggle_employee_active"),
    path("employees/<int:emp_id>/delete/", views.admin_delete_employee, name="admin_delete_employee"),
    path("admin/settings/", views.admin_settings, name="admin_settings"),

    # Department
    path("departments/manage/", views.admin_department_manage, name="admin_department_manage"),
    path("departments/<int:dept_id>/delete/", views.admin_department_delete, name="admin_department_delete"),

    # Designation
    path("designations/manage/", views.admin_designation_manage, name="admin_designation_manage"),
    path("designations/<int:desig_id>/delete/", views.admin_designation_delete, name="admin_designation_delete"),
    path("accounting/income/", views.income_report, name="income_report"),



    path("admin/profile/", views.admin_profile_overview, name="admin_profile_overview"),
    path("admin/profile/edit/", views.admin_profile_edit, name="admin_profile_edit"),
    path("admin/profile/password/", views.admin_profile_password, name="admin_profile_password"),


#patient area
    path("patient/tests/", views.patient_lab_test_list, name="patient_lab_test_list"),
    path("patient/new-booking/", views.new_test_booking, name="new_test_booking"),
    path("patient/my-bookings/", views.patient_booking_list, name="patient_booking_list"),
    path("patient/invoice/<int:booking_id>/", views.view_invoice, name="view_invoice"),
    path("patient/payment/<int:booking_id>/", views.make_payment, name="make_payment"),

    path("admin/bookings/", views.admin_booking_list, name="admin_booking_list"),
    path("admin/booking/<int:booking_id>/approve/", views.approve_booking, name="approve_booking"),

    path("patient/invoices/", views.patient_invoice_list, name="patient_invoice_list"),
    path("patient/invoice/<int:invoice_id>/pdf/", views.download_invoice_pdf, name="download_invoice_pdf"),



    path("reports/", views.patient_report_list, name="patient_report_list"),
    path("reports/<int:report_id>/view/", views.view_report, name="view_report"),
    path("reports/<int:report_id>/download/", views.download_report, name="download_report"),


    path("patient/profile/",views.patient_profile_overview, name="patient_profile_overview"),
    path("patient/profile/edit/",views.patient_profile_edit, name="patient_profile_edit"),
    path("patient/profile/password/",views.patient_profile_password, name="patient_profile_password"),
  



#techenecian roaut
    path("tech/reports/", views.tech_report_list, name="tech_report_list"),
    path("tech/reports/new/", views.tech_report_create, name="tech_report_create"),
    path("tech/reports/<int:report_id>/edit/", views.tech_report_edit, name="tech_report_edit"),
    path("tech/reports/<int:report_id>/delete/", views.tech_report_delete, name="tech_report_delete"),




   # Sample queue (approve/reject)
    path("tech/sample-queue/", views.sample_queue_list, name="sample_queue_list"),
    path("tech/sample-queue/<int:booking_id>/approve/", views.sample_approve, name="sample_approve"),
    path("tech/sample-queue/<int:booking_id>/reject/", views.sample_reject, name="sample_reject"),

    # Approved → Pending Tests (collection)
    path("tech/pending-tests/", views.pending_tests_list, name="pending_tests_list"),
    path("tech/pending-tests/<int:booking_id>/collected/", views.mark_sample_collected, name="mark_sample_collected"),
    path("tech/completed-tests/", views.completed_tests_list, name="completed_tests_list"),
    path("tech/dashboard/", views.labtech_dashboard, name="labtech_dashboard"), 



    path("lab-tech/profile/", views.labtech_profile, name="labtech_profile"),
    path("lab-tech/change-password/", views.labtech_change_password, name="labtech_change_password"),



    #Recieptionist area
    path("reception/register-patient/", views.register_patient, name="register_patient"),

    path("receptionist/book-appointment/", views.receptionist_book_appointment, name="receptionist_book_appointment"),
    path("receptionist/appointments/", views.receptionist_booking_list, name="receptionist_booking_list"),
    path("receptionist/appointments/<int:booking_id>/delete/", views.receptionist_booking_delete, name="receptionist_booking_delete"),
    path("receptionist/payment/lookup/", views.receptionist_payment_lookup, name="rcpt_payment_lookup"),
    path("receptionist/payment/<int:invoice_id>/collect/", views.receptionist_collect_payment, name="rcpt_collect_payment"),
    path("receptionist/payments/", views.receptionist_payment_list, name="rcpt_payment_list"),


    path("receptionist/appointment-inbox/", views.appointment_inbox, name="receptionist_appointment_inbox"),
    path("receptionist/appointment-action/<int:pk>/<str:action>/", views.appointment_request_action, name="appointment_request_action"),
    path("receptionist/appointment-convert/<int:appt_id>/", views.appointment_convert_to_booking,name="appointment_convert_to_booking"),
    
    path("receptionist/profile/", views.receptionist_profile, name="receptionist_profile"),
    path("receptionist/change-password/", views.receptionist_change_password, name="receptionist_change_password"),



    



    # Public
    path("contact/", views.contact_form, name="contact_form"),

    # Admin/Staff inbox
    path("inbox/contacts/", views.contact_inbox, name="contact_inbox"),
    path("inbox/contacts/<int:pk>/", views.contact_view_reply, name="contact_view_reply"),
    path("inbox/contacts/<int:pk>/delete/", views.contact_delete, name="contact_delete"),



    
    # Doctor area
    
    path("doctor/assigned-tests/",          views.doctor_assigned_tests,       name="doctor_assigned_tests"),
    path("doctor/pending-tests/",           views.doctor_pending_tests,        name="doctor_pending_tests"),
    path("doctor/completed-tests/",         views.doctor_completed_tests,      name="doctor_completed_tests"),
    path("doctor/reports/",                 views.doctor_reports_to_sign,      name="doctor_reports_to_sign"),
    path("doctor/report/<int:report_id>/",  views.doctor_report_detail,        name="doctor_report_detail"),
    path("doctor/report/<int:report_id>/approve/",views.doctor_report_approve, name="doctor_report_approve"),
     path("doctor/billing/invoices/", views.doctor_invoice_list, name="doctor_invoice_list"),
    path("doctor/billing/invoice/<int:invoice_id>/", views.doctor_invoice_detail, name="doctor_invoice_detail"),

    path("doctor/profile/", views.doctor_profile, name="doctor_profile"),
    path("doctor/change-password/", views.doctor_change_password, name="doctor_change_password"),


]

from django.conf import settings
from django.conf.urls.static import static
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
