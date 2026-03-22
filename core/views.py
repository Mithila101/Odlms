from django.shortcuts import render, redirect
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from .models import Employee, Patient
from django.http import HttpResponse
from django.contrib.auth.hashers import check_password

from .utils import hash_password, check_password
from datetime import datetime
from .forms import DoctorSignupForm
from django.contrib.auth import login, authenticate, logout
from .models import Doctor
from .models import LabTest, TestCategory
from .forms import LabTestForm
from django.urls import reverse
from .forms import DoctorForm

from django.core.paginator import Paginator
from django.db.models import Q
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.platypus import Table, TableStyle, Paragraph, SimpleDocTemplate, Spacer
from reportlab.lib.styles import getSampleStyleSheet

from .models import LabReport
from .forms import ReportFilterForm
from django.http import FileResponse, Http404
from django.db.models import Q
import mimetypes, os




def home(request):
    # হোমপেজে ড্রপডাউন ভরার জন্য ডেটা পাঠাই
    ctx = {
        "doctors": Doctor.objects.all(),
        # Department মডেল থাকলে:
        "departments": Department.objects.all() if 'Department' in globals() else [],
    }
    return render(request, "core/home.html", ctx)


from .models import AppointmentRequest
from .forms import AppointmentRequestForm
def appointment_request_submit(request):
    if request.method != "POST":
        return redirect("home")

    form = AppointmentRequestForm(request.POST)
    if form.is_valid():
        ap = form.save(commit=False)

        # যদি patient লগইন করা থাকে, লিঙ্ক করে দিই
        if request.session.get("user_type") == "patient":
            ap.patient_id = request.session.get("pt_id")

        ap.source = "home"
        ap.save()

        messages.success(
            request,
            "Your appointment request has been submitted. Our team will contact you shortly."
        )
        # হোমে ফিরে গিয়ে সেকশনে স্ক্রল করতে চাইলে:
        return redirect("/#appointment")
    else:
        messages.error(request, "Please correct the errors in the form.")
        return redirect("home")



def appointment_inbox(request):
    if not _require_receptionist(request):
        messages.warning(request, "Unauthorized access!")
        return redirect("employee_login")

    q = (request.GET.get("q") or "").strip()
    status = (request.GET.get("status") or "").strip()

    qs = AppointmentRequest.objects.select_related("doctor").order_by("-created_at")

    if q:
        qs = qs.filter(
            Q(name__icontains=q)
            | Q(phone__icontains=q)
            | Q(email__icontains=q)
        )

    if status:
        qs = qs.filter(status=status)

    paginator = Paginator(qs, 10)
    page_obj = paginator.get_page(request.GET.get("page"))

    context = {
        "page_obj": page_obj,
        "q": q,
        "status": status,
        "statuses": ["NEW", "IN_REVIEW", "CONFIRMED", "REJECTED"],
    }
    return render(request, "core/receptionist_appointment_inbox.html", context)


def appointment_request_action(request, pk, action):
    """status → IN_REVIEW / CONFIRMED / REJECTED"""
    if not _require_receptionist(request):
        messages.warning(request, "Unauthorized.")
        return redirect("employee_login")

    ap = get_object_or_404(AppointmentRequest, pk=pk)
    if action not in {"IN_REVIEW","CONFIRMED","REJECTED"}:
        messages.error(request, "Invalid action.")
        return redirect("appointment_inbox")

    ap.status = action
    ap.save(update_fields=["status"])
    messages.success(request, f"Appointment marked as {action.replace('_',' ').title()}.")
    return redirect("appointment_inbox")

# (ঐচ্ছিক) হালকা কনভার্ট → SimpleBooking
from datetime import time
from django.db import transaction
def appointment_convert_to_booking(request, appt_id):
    """
    ✅ Public AppointmentRequest -> Register Patient form
    এখানে আর কোনো Booking অটো-ক্রিয়েট করছি না।
    প্রথমে Patient register, পরে আলাদা স্ক্রিন থেকে বুকিং করবে।
    """
    if not _require_receptionist(request):
        messages.warning(request, "Unauthorized access!")
        return redirect("employee_login")

    appt = get_object_or_404(AppointmentRequest, id=appt_id)

    if request.method == "POST":
        # ফর্ম থেকে ডাটা নিলাম (না দিলে appointment থেকে fallback)
        ptName  = request.POST.get("ptName")  or appt.name
        ptMobile = request.POST.get("ptMobile") or appt.phone
        ptEmail = request.POST.get("ptEmail") or appt.email
        ptAge   = request.POST.get("ptAge") or "0"
        ptGender = request.POST.get("ptGender") or ""
        ptMaritalStatus = request.POST.get("ptMaritalStatus") or ""
        ptBloodGroup = request.POST.get("ptBloodGroup") or ""

        # আগে থেকে patient আছে কিনা দেখি (mobile দিয়ে)
        patient = Patient.objects.filter(ptMobile=ptMobile).first()
        if patient:
            # থেকে থাকলে আপডেটও করতে পারো চাইলে
            patient.ptName = ptName
            patient.ptEmail = ptEmail
            try:
                patient.ptAge = int(ptAge)
            except ValueError:
                patient.ptAge = 0
            patient.ptGender = ptGender or None
            patient.ptMaritalStatus = ptMaritalStatus or None
            patient.ptBloodGroup = ptBloodGroup or None
            patient.save()
        else:
            # নতুন Patient তৈরি
            try:
                age_val = int(ptAge)
            except ValueError:
                age_val = 0

            patient = Patient.objects.create(
                ptName=ptName,
                ptMobile=ptMobile,
                ptEmail=ptEmail,
                ptAge=age_val,
                ptGender=ptGender or None,
                ptMaritalStatus=ptMaritalStatus or None,
                ptBloodGroup=ptBloodGroup or None,
                # ডিফল্ট পাসওয়ার্ড (পরে রোগীকে জানাবে)
                ptPassword=hash_password("123456"),
            )

        # Appointment status আপডেট করলাম
        appt.status = "CONFIRMED"
        appt.save(update_fields=["status"])

        messages.success(
            request,
            f"Patient registered/updated for appointment #{appt.id}. Default password: 123456"
        )
        # চাইলে সরাসরি বুকিং পেজেও পাঠাতে পারো
        return redirect("receptionist_appointment_inbox")

    # GET request → ফর্ম প্রি-ফিলড
    context = {
        "appt": appt,
    }
    return render(request, "core/receptionist_appointment_convert.html", context)
















# --- Admin Login ---




def admin_login(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")

        try:
            emp = Employee.objects.get(empUID=username, empRole="admin")
            if check_password(password, emp.empPassword):
                request.session["user_type"] = "admin"
                request.session["emp_uid"] = emp.empUID
                request.session["user_name"] = emp.empName
                return redirect("admin_dashboard")
            else:
                messages.error(request, "Wrong password")
        except Employee.DoesNotExist:
            messages.error(request, "Admin not found")
    return render(request, "core/admin_login.html")





# --- Employee Signup 
def employee_signup(request):
    if request.method == "POST":
        empUID = request.POST.get("empUID")
        empName = request.POST.get("empName")
        empEmail = request.POST.get("empEmail")
        empMobile = request.POST.get("empMobile")
        password = request.POST.get("password")
        empRole = request.POST.get("empRole")  
        designation = request.POST.get("designation")
        gender = request.POST.get("gender")
        department = request.POST.get("department")
        joining_date_str = request.POST.get("joining_date")

        # Safe date parse
        joining_date = None
        if joining_date_str:
            try:
                joining_date = datetime.strptime(joining_date_str, "%Y-%m-%d").date()
            except ValueError:
                messages.error(request, "Invalid Joining Date format (use YYYY-MM-DD).")
                return render(request, "core/employee_signup.html")

        # Duplicate check
        if Employee.objects.filter(empUID=empUID).exists():
            messages.error(request, "UID already taken")
        elif Employee.objects.filter(empEmail=empEmail).exists():
            messages.error(request, "Email already taken")
        elif Employee.objects.filter(empMobile=empMobile).exists():
            messages.error(request, "Mobile already taken")
        else:
            emp = Employee.objects.create(
                empUID=empUID,
                empName=empName,
                empEmail=empEmail,
                empMobile=empMobile,
                empPassword=hash_password(password),
                empRole=empRole, 
                designation=designation,
                gender=gender,
                department=department,
                joining_date=joining_date,
            )

            # Save session
            request.session["user_type"] = "employee"
            request.session["emp_uid"] = emp.empUID
            request.session["user_name"] = emp.empName
            request.session["emp_role"] = emp.empRole

            # Redirect based on role
            if emp.empRole == "receptionist":
                return redirect("receptionist_dashboard")
            elif emp.empRole == "labtechnician":
                return redirect("labtech_dashboard")
            elif emp.empRole == "accountant":
                return redirect("accountant_dashboard")
            elif emp.empRole == "superadmin":
                return redirect("super_admin_dashboard")
            else:
                return redirect("employee_dashboard")

    return render(request, "core/employee_signup.html")


# --- Patient Signup ---
def patient_signup(request):
    if request.method == "POST":
        ptName = request.POST.get("ptName")
        ptMobile = request.POST.get("ptMobile")
        ptEmail = request.POST.get("ptEmail")
        ptAge = request.POST.get("ptAge")
        password = request.POST.get("password")

        if Patient.objects.filter(ptMobile=ptMobile).exists():
            messages.error(request, "Mobile already registered")
        else:
            pt = Patient.objects.create(
                ptName=ptName,
                ptMobile=ptMobile,
                ptEmail=ptEmail,
                ptAge=ptAge,
                ptPassword=hash_password(password),
            )
            request.session["user_type"] = "patient"
            request.session["pt_id"] = pt.id
            request.session["user_name"] = pt.ptName
            return redirect("patient_dashboard")
    return render(request, "core/patient_signup.html")


# --- Employee Login ---
def employee_login(request):
    if request.method == "POST":
        empUID = request.POST.get("empUID")
        password = request.POST.get("password")

        try:
            emp = Employee.objects.get(empUID=empUID)

            if check_password(password, emp.empPassword):
                # --- Set session data ---
                request.session["user_type"] = "employee"
                request.session["emp_uid"] = emp.empUID
                request.session["user_name"] = emp.empName
                request.session["emp_role"] = emp.empRole

                # --- Redirect based on role ---
                if emp.empRole == "receptionist":
                    return redirect("receptionist_dashboard")
                elif emp.empRole == "labtechnician":
                    return redirect("labtech_dashboard")
                elif emp.empRole == "accountant":
                    return redirect("accountant_dashboard")
                elif emp.empRole == "superadmin":
                    return redirect("super_admin_dashboard")
                else:
                    messages.error(request, "Invalid role assigned.")
            else:
                messages.error(request, "Wrong password.")
        except Employee.DoesNotExist:
            messages.error(request, "Employee not found.")

    return render(request, "core/employee_login.html")











# --- Patient Login ---
def patient_login(request):
    if request.method == "POST":
        ptMobile = request.POST.get("ptMobile")
        password = request.POST.get("password")

        try:
            pt = Patient.objects.get(ptMobile=ptMobile)
            if check_password(password, pt.ptPassword):
                request.session["user_type"] = "patient"
                request.session["pt_id"] = pt.id
                request.session["user_name"] = pt.ptName
                return redirect("patient_dashboard")
            else:
                messages.error(request, "Wrong password")
        except Patient.DoesNotExist:
            messages.error(request, "Patient not found")

    return render(request, "core/patient_login.html")



def admin_dashboard(request):
    # শুধু admin–কে ঢুকতে দিই
    if request.session.get("user_type") != "admin":
        return redirect("admin_login")

    today = timezone.localdate()

    # ---- Top cards ----
    total_employees = Employee.objects.exclude(empRole="admin").count()
    total_doctors   = Doctor.objects.count()
    total_patients  = Patient.objects.count()
    total_reports   = LabReport.objects.count()
    pending_reports = LabReport.objects.filter(status="PENDING").count()

    # Invoices & money
    inv_agg = Invoice.objects.aggregate(
        total_paid=Sum("paid_amount"),
        total_due=Sum("due_amount"),
    )
    total_paid = inv_agg["total_paid"] or Decimal("0")
    total_due  = inv_agg["total_due"]  or Decimal("0")
    total_invoices = Invoice.objects.count()

    # Optional: আজকের ইনকাম (Payment টেবিল থেকে)
    from .models import Payment
    today_income = Payment.objects.filter(received_at__date=today)\
                      .aggregate(s=Sum("amount"))["s"] or Decimal("0")

    # ---- Recent activity widgets ----
    recent_bookings = (SimpleBooking.objects
                       .select_related("patient","doctor")
                       .order_by("-created_at")[:5])

    recent_payments = (Payment.objects
                       .select_related("invoice","received_by")
                       .order_by("-received_at")[:5])

    recent_reports = (LabReport.objects
                      .select_related("booking","uploaded_by")
                      .order_by("-created_at")[:5])

    ctx = {
        # cards
        "total_employees": total_employees,
        "total_doctors": total_doctors,
        "total_patients": total_patients,
        "total_reports": total_reports,
        "pending_reports": pending_reports,
        "total_paid": total_paid,
        "total_due": total_due,
        "total_invoices": total_invoices,
        "today_income": today_income,

        # lists
        "recent_bookings": recent_bookings,
        "recent_payments": recent_payments,
        "recent_reports": recent_reports,
    }
    return render(request, "core/admin_dashboard.html", ctx)






def employee_dashboard(request):
    if request.session.get("user_type") != "employee":
        return redirect("employee_signup")
    return render(request, "core/employee_dashboard.html", {"name": request.session.get("user_name")})

# --- Receptionist Dashboard ---
def receptionist_dashboard(request):
    # 🔐 শুধু receptionist লগইন থাকলে ঢুকতে পারবে
    if request.session.get("user_type") != "employee" or request.session.get("emp_role") != "receptionist":
        messages.warning(request, "Unauthorized access!")
        return redirect("employee_login")

    today = timezone.localdate()

    # 1) আজকের appointment
    todays_appointments = SimpleBooking.objects.filter(
        appointment_date=today
    ).exclude(status="CANCELLED").count()

    # 2) আজ নতুন patient
    new_patients = Patient.objects.filter(
        created_at__date=today
    ).count()

    # 3) Pending payment (ইনভয়েস due)
    pending_payments = Invoice.objects.filter(
        Q(payment_status="DUE") | Q(due_amount__gt=0)
    ).count()

    context = {
        "todays_appointments": todays_appointments,
        "new_patients": new_patients,
        "pending_payments": pending_payments,
    }
    return render(request, "core/receptionist_dashboard.html", context)







# --- Lab Technician Dashboard ---
def labtech_dashboard(request):
    if request.session.get("emp_role") != "labtechnician":
        messages.warning(request, "Unauthorized access!")
        return redirect("employee_login")
    return render(request, "core/labtech_dashboard.html", {"name": request.session.get("user_name")})


# --- Accountant Dashboard ---
def accountant_dashboard(request):
    if request.session.get("emp_role") != "accountant":
        messages.warning(request, "Unauthorized access!")
        return redirect("employee_login")
    return render(request, "core/accountant_dashboard.html", {"name": request.session.get("user_name")})















def patient_dashboard(request):
    if request.session.get("user_type") != "patient":
        return redirect("patient_login")

    pt_id = request.session.get("pt_id")

    # Invoices
    inv_qs = Invoice.objects.select_related("booking").filter(
        booking__patient_id=pt_id
    )
    sums = inv_qs.aggregate(
        paid_sum=Sum("paid_amount"),
        due_sum=Sum("due_amount"),
    )
    total_paid = sums["paid_sum"] or Decimal("0")
    total_due  = sums["due_sum"]  or Decimal("0")
    total_invoice = inv_qs.count()

    # Reports
    rep_qs = LabReport.objects.select_related("booking").filter(
        booking__patient_id=pt_id
    )
    total_report = rep_qs.count()

    # Recent lists (top 5)
    recent_invoices = inv_qs.order_by("-created_at")[:5]
    recent_reports  = rep_qs.order_by("-created_at")[:5]
    recent_bookings = (SimpleBooking.objects
                       .filter(patient_id=pt_id)
                       .prefetch_related("tests")
                       .order_by("-created_at")[:5])

    ctx = {
        "total_paid": total_paid,
        "total_due": total_due,
        "total_invoice": total_invoice,
        "total_report": total_report,
        "recent_invoices": recent_invoices,
        "recent_reports": recent_reports,
        "recent_bookings": recent_bookings,
    }
    return render(request, "core/patient_dashboard.html", ctx)

# 🔹 Doctor Signup
def doctor_signup(request):
    if request.method == "POST":
        drName = request.POST.get("drName")
        drEmail = request.POST.get("drEmail")
        drMobile = request.POST.get("drMobile")
        drPassword = request.POST.get("drPassword")
        empID = request.POST.get("empID") 

        # Employee instance fetch
        try:
            emp = Employee.objects.get(id=empID)
        except Employee.DoesNotExist:
            messages.error(request, "Invalid Employee selected")
            return redirect("doctor_signup")

        # Duplicate email check
        if Doctor.objects.filter(drEmail=drEmail).exists():
            messages.error(request, "Email already registered")
            return redirect("doctor_signup")

        # Password hash
        hashed_pass = hash_password(drPassword)

        # Create doctor
        Doctor.objects.create(
            drName=drName,
            drEmail=drEmail,
            drMobile=drMobile,
            drPassword=hashed_pass,  # ✅ hash save
            emp=emp
        )

        messages.success(request, "Doctor account created successfully! Please login.")
        return redirect("doctor_login")

    employees = Employee.objects.all()
    return render(request, "core/doctor_signup.html", {"employees": employees})


# 🔹 Doctor Login
def doctor_login(request):
    if request.method == "POST":
        drEmail = request.POST.get("drEmail")
        drPassword = request.POST.get("drPassword")

        try:
            doctor = Doctor.objects.get(drEmail=drEmail)
        except Doctor.DoesNotExist:
            messages.error(request, "Doctor not found")
            return redirect("doctor_login")

        # Password check
        if check_password(drPassword, doctor.drPassword):
            # Save session
            request.session["user_type"] = "doctor"
            request.session["doctor_id"] = doctor.id
            return redirect("doctor_dashboard")
        else:
            messages.error(request, "Invalid password")
            return redirect("doctor_login")

    return render(request, "core/doctor_login.html")











# --- Logout ---
def logout_view(request):
    request.session.flush()
    return redirect("home")






from django.contrib.auth.decorators import login_required
from .models import Patient
from django.contrib import messages


# --- Admin Add Patient ---
from .forms import AdminPatientCreateForm

def admin_add_patient(request):
    if request.method == "POST":
        form = AdminPatientCreateForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, "Patient added successfully!")
            return redirect("admin_patient_list")
        else:
            # 🔴 DEBUG START
            print("PATIENT FORM ERRORS:", form.errors)  # terminal / cmd তে দেখাবে
            messages.error(request, form.errors.as_text())
            # 🔴 DEBUG END
    else:
        form = AdminPatientCreateForm()

    return render(request, "core/admin_add_patient.html", {"form": form})



# --- Admin Patient List ---
def admin_patient_list(request):
    if request.session.get("user_type") != "admin":
        return redirect("admin_login")

    patients = Patient.objects.all()
    return render(request, "core/admin_patient_list.html", {"patients": patients})

# --- Admin Edit Patient ---
def admin_edit_patient(request, patient_id):
    if request.session.get("user_type") != "admin":
        return redirect("admin_login")

    patient = get_object_or_404(Patient, id=patient_id)

    if request.method == "POST":
        patient.ptName = request.POST.get("ptName")
        patient.ptMobile = request.POST.get("ptMobile")
        patient.ptEmail = request.POST.get("ptEmail")
        patient.ptAge = request.POST.get("ptAge")
        patient.ptGender = request.POST.get("ptGender")
        patient.ptMaritalStatus = request.POST.get("ptMaritalStatus")
        patient.ptBloodGroup = request.POST.get("ptBloodGroup")

        password = request.POST.get("password")
        if password:  # only update password if new one entered
            patient.ptPassword = hash_password(password)

        patient.save()
        messages.success(request, "Patient updated successfully!")
        return redirect("admin_patient_list")

    return render(request, "core/admin_edit_patient.html", {"patient": patient})


# --- Admin Delete Patient ---
def admin_delete_patient(request, patient_id):
    if request.session.get("user_type") != "admin":
        return redirect("admin_login")

    patient = get_object_or_404(Patient, id=patient_id)
    patient.delete()
    messages.success(request, "Patient deleted successfully!")
    return redirect("admin_patient_list")
    




# --- Add Lab Test ---
def add_lab_test(request):
    if request.session.get("user_type") != "admin":
        return redirect("admin_login")

    if request.method == "POST":
        form = LabTestForm(request.POST)
        if form.is_valid():
            labtest = form.save(commit=False)
            emp_uid = request.session.get("emp_uid")
            if emp_uid and Employee.objects.filter(empUID=emp_uid).exists():
                labtest.empUID_id = emp_uid   # ✅ empUID assign
            labtest.save()
            messages.success(request, "Lab Test added successfully!")
            return redirect("lab_test_list")
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = LabTestForm()

    return render(request, "core/add_lab_test.html", {"form": form})


# --- Lab Test List ---
def lab_test_list(request):
    if request.session.get("user_type") != "admin":
        return redirect("admin_login")

    tests = LabTest.objects.select_related("ltCategory").all().order_by("-created_at")
    return render(request, "core/lab_test_list.html", {"tests": tests})





# --- Edit Lab Test ---
def edit_labtest(request, lt_id):
    if request.session.get("user_type") != "admin":
        return redirect("admin_login")

    test = get_object_or_404(LabTest, pk=lt_id)

    if request.method == "POST":
        form = LabTestForm(request.POST, instance=test)
        if form.is_valid():
            form.save()
            messages.success(request, "Lab Test updated successfully!")
            return redirect("lab_test_list")
    else:
        form = LabTestForm(instance=test)

    return render(request, "core/edit_lab_test.html", {"form": form, "test": test})

# Delete Lab Test
def delete_labtest(request, lt_id):
    if request.session.get("user_type") != "admin":
        return redirect("admin_login")

    test = get_object_or_404(LabTest, pk=lt_id)
    if request.method == "POST":
        test.delete()
        messages.success(request, "Lab test deleted successfully!")
        return redirect("lab_test_list")

    return render(request, "core/confirm_delete_labtest.html", {"test": test})





from .forms import TestCategoryForm
from .models import TestCategory

# --- Add Test Category ---
def add_test_category(request):
    if request.session.get("user_type") != "admin":
        return redirect("admin_login")

    if request.method == "POST":
        form = TestCategoryForm(request.POST)
        if form.is_valid():
            category = form.save(commit=False)
            emp_uid = request.session.get("emp_uid")
            if emp_uid and Employee.objects.filter(empUID=emp_uid).exists():
                category.empUID_id = emp_uid   # ✅ empUID assign
            category.save()
            messages.success(request, "Test Category added successfully!")
            return redirect("test_category_list")
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = TestCategoryForm()

    return render(request, "core/add_test_category.html", {"form": form})


# --- Test Category List ---
def test_category_list(request):
    if request.session.get("user_type") != "admin":
        return redirect("admin_login")

    categories = TestCategory.objects.all().order_by("-created_at")
    return render(request, "core/test_category_list.html", {"categories": categories})






# --- Edit Test Category ---
def edit_test_category(request, tcat_id):
    if request.session.get("user_type") != "admin":
        return redirect("admin_login")

    category = get_object_or_404(TestCategory, pk=tcat_id)

    if request.method == "POST":
        form = TestCategoryForm(request.POST, instance=category)
        if form.is_valid():
            form.save()
            messages.success(request, "Test Category updated successfully!")
            return redirect("test_category_list")
    else:
        form = TestCategoryForm(instance=category)

    return render(request, "core/edit_test_category.html", {"form": form, "category": category})


# Delete Test Category
def delete_test_category(request, tcat_id):
    if request.session.get("user_type") != "admin":
        return redirect("admin_login")

    category = get_object_or_404(TestCategory, pk=tcat_id)
    if request.method == "POST":
        category.delete()
        messages.success(request, "Test Category deleted successfully!")
        return redirect("test_category_list")

    return render(request, "core/confirm_delete_category.html", {"category": category})






from .models import LabInstrument
from .forms import LabInstrumentForm

# Add Instrument
def add_lab_instrument(request):
    if request.method == "POST":
        form = LabInstrumentForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect("lab_instrument_list")
    else:
        form = LabInstrumentForm()
    return render(request, "core/add_lab_instrument.html", {"form": form})

# List Instruments
def lab_instrument_list(request):
    instruments = LabInstrument.objects.all().order_by("-created_at")
    return render(request, "core/lab_instrument_list.html", {"instruments": instruments})

# Edit Instrument
def edit_lab_instrument(request, pk):
    instrument = get_object_or_404(LabInstrument, pk=pk)
    if request.method == "POST":
        form = LabInstrumentForm(request.POST, instance=instrument)
        if form.is_valid():
            form.save()
            return redirect("lab_instrument_list")
    else:
        form = LabInstrumentForm(instance=instrument)
    return render(request, "core/edit_lab_instrument.html", {"form": form})

# Delete Instrument
def delete_lab_instrument(request, pk):
    instrument = get_object_or_404(LabInstrument, pk=pk)
    if request.method == "POST":
        instrument.delete()
        return redirect("lab_instrument_list")
    return render(request, "core/delete_lab_instrument.html", {"instrument": instrument})







def admin_add_doctor(request):
    if request.session.get("user_type") != "admin":
        return redirect("admin_login")

    if request.method == "POST":
        form = DoctorForm(request.POST)
        if form.is_valid():
            doctor = form.save(commit=False)
            # password hash করে save করো
            doctor.drPassword = hash_password(doctor.drPassword)
            doctor.save()
            messages.success(request, "Doctor added successfully!")
            return redirect("admin_doctor_list")
    else:
        form = DoctorForm()

    return render(request, "core/admin_add_doctor.html", {"form": form})



# --- Doctor List ---
def admin_doctor_list(request):
    if request.session.get("user_type") != "admin":
        return redirect("admin_login")

    doctors = Doctor.objects.all()
    return render(request, "core/admin_doctor_list.html", {"doctors": doctors})


# --- Doctor Edit ---
def admin_edit_doctor(request, dr_id):
    if request.session.get("user_type") != "admin":
        return redirect("admin_login")

    doctor = get_object_or_404(Doctor, id=dr_id)

    if request.method == "POST":
        form = DoctorForm(request.POST, instance=doctor)
        if form.is_valid():
            updated_doctor = form.save(commit=False)
        
            if form.cleaned_data["drPassword"]:
                updated_doctor.drPassword = hash_password(form.cleaned_data["drPassword"])
            else:
                updated_doctor.drPassword = doctor.drPassword 
            updated_doctor.save()
            messages.success(request, "Doctor updated successfully!")
            return redirect("admin_doctor_list")
    else:
        form = DoctorForm(instance=doctor)

    return render(request, "core/admin_edit_doctor.html", {"form": form, "doctor": doctor})


# --- Doctor Delete ---
def admin_delete_doctor(request, dr_id):
    if request.session.get("user_type") != "admin":
        return redirect("admin_login")

    doctor = get_object_or_404(Doctor, id=dr_id)

    if request.method == "POST":
        doctor.delete()
        messages.success(request, "Doctor deleted successfully!")
        return redirect("admin_doctor_list")

    return render(request, "core/admin_confirm_delete_doctor.html", {"doctor": doctor})



from .forms import AdminInvoiceCreateForm
from .models import Payment
def _require_billing_staff(request):
    """
    Allow:
      - logged-in admin  (user_type == 'admin')
      - logged-in employee with role: accountant / superadmin / admin
    """
    ut   = request.session.get("user_type")
    role = request.session.get("emp_role")

    # 🔎 দ্রুত ডিবাগ করতে চাইলে (চাইলে পরের দুই লাইন কমেন্ট করতে পারেন)
    # print("DEBUG BILLING GUARD:", {"user_type": ut, "emp_role": role})

    if ut == "admin":
        return True
    if ut == "employee" and role in ("accountant", "superadmin", "admin"):
        return True
    return False


def _billing_guard_redirect(request):
    # গার্ড ফেল করলে কোন লগইনে যাবে?
    # session-এ যা আছে দেখা হলেই স্থির করলাম
    return "admin_login" if request.session.get("user_type") == "admin" else "employee_login"


def _gen_invoice_no():
    today = date.today().strftime("%Y%m%d")
    rand = random.randint(1000, 9999)
    return f"INV-{today}-{rand}"

# core/views.py – ADD INVOICE (copy–paste)
def admin_add_invoice(request, booking_id=None):
    # ---- guard ----
    if not _require_billing_staff(request):
        messages.warning(request, "Unauthorized access to Billing.")
        return redirect(_billing_guard_redirect(request))

    # ---- ?booking=... -> proper named route with id ----
    booking_param = request.GET.get("booking")
    if booking_param:
      return redirect("admin_add_invoice_with_booking", booking_id=int(booking_param))

    # ---- prefetch booking (optional) ----
    booking = None
    if booking_id:
        booking = get_object_or_404(
            SimpleBooking.objects.prefetch_related("tests", "patient", "doctor"),
            id=booking_id
        )

    if request.method == "POST":
        form = AdminInvoiceCreateForm(request.POST)
        if form.is_valid():
            bid       = form.cleaned_data["booking_id"]
            paid_now  = form.cleaned_data.get("paid_now") or Decimal("0")
            method    = form.cleaned_data["payment_method"]
            reference = form.cleaned_data.get("reference") or ""
            note      = form.cleaned_data.get("note") or ""

            booking = get_object_or_404(
                SimpleBooking.objects.prefetch_related("tests", "patient", "doctor"),
                id=bid
            )

            # ---------- CASE 1: Invoice already exists → apply Pay Now ----------
            if hasattr(booking, "invoice"):
                inv = booking.invoice

                if paid_now > 0:
                    Payment.objects.create(
                        invoice=inv,
                        amount=paid_now,
                        method=method,
                        reference=reference,
                        note=note,
                        received_by=Employee.objects.filter(empUID=request.session.get("emp_uid")).first()
                    )
                    inv.paid_amount = (inv.paid_amount or Decimal("0")) + paid_now
                    inv.update_due()  # updates due_amount + payment_status + saves
                    messages.success(request, f"Payment {paid_now} added to {inv.invoice_number}.")
                else:
                    messages.info(request, f"Invoice already exists: {inv.invoice_number}")

                return redirect("admin_view_invoice", invoice_id=inv.id)

            # ---------- CASE 2: No invoice → create new ----------
            total_int = sum(t.ltPtCost for t in booking.tests.all())
            total_dec = Decimal(total_int)

            # cap paid_now 0..total
            if paid_now < 0:
                paid_now = Decimal("0")
            if paid_now > total_dec:
                paid_now = total_dec

            inv = Invoice.objects.create(
                booking=booking,
                invoice_number=_gen_invoice_no(),
                patient_name=booking.patient.ptName,
                patient_mobile=booking.patient.ptMobile,
                patient_email=booking.patient.ptEmail,
                total_amount=total_dec,
                paid_amount=paid_now,
                due_amount=total_dec - paid_now,
                payment_status="PAID" if paid_now >= total_dec else "DUE",
                approved_by=Employee.objects.filter(empUID=request.session.get("emp_uid")).first()
            )

            if paid_now > 0:
                Payment.objects.create(
                    invoice=inv,
                    amount=paid_now,
                    method=method,
                    reference=reference,
                    note=note,
                    received_by=Employee.objects.filter(empUID=request.session.get("emp_uid")).first()
                )
                # inv.update_due() প্রয়োজন নেই; উপরে আমরা fields set করেছি

            messages.success(request, f"Invoice created: {inv.invoice_number}")
            return redirect("admin_view_invoice", invoice_id=inv.id)

        else:
            messages.error(request, "Please correct the errors below.")
    else:
        initial = {"booking_id": booking.id} if booking else {}
        form = AdminInvoiceCreateForm(initial=initial)

    tests = booking.tests.all() if booking else []
    total = sum(t.ltPtCost for t in tests) if booking else 0

    # ⚠️ টেমপ্লেট পাথ এক রাখুন; যেটা আছে সেটাই দিন:
    # return render(request, "core/billing/add_invoice.html", {...})
    # অথবা যদি আপনার ফাইল "core/add_invoice.html" হয়, সেটাই দিন:
    return render(request, "core/add_invoice.html", {
        "form": form,
        "booking": booking,
        "tests": tests,
        "total": total,
    })




# admin see views invoicce
def admin_view_invoice(request, invoice_id):
    if not _require_billing_staff(request) and request.session.get("user_type") != "admin":
        return redirect("employee_login")

    inv = get_object_or_404(Invoice.objects.select_related("booking"), id=invoice_id)
    return render(request, "core/invoice_detail_admin.html", {"invoice": inv})



from .forms import InvoiceFilterForm
from django.utils.http import urlencode
from django.db.models import Q, Sum
def admin_invoice_list(request):
    # billing guard
    if not _require_billing_staff(request) and request.session.get("user_type") != "admin":
        messages.warning(request, "Unauthorized.")
        return redirect("employee_login")

    qs = (Invoice.objects
          .select_related("booking", "booking__patient", "booking__doctor", "approved_by")
          .order_by("-created_at"))

    form = InvoiceFilterForm(request.GET or None)
    page_size = 10  # default
    if form.is_valid():
        q = (form.cleaned_data.get("q") or "").strip()
        status = form.cleaned_data.get("status") or ""
        date_from = form.cleaned_data.get("date_from")
        date_to = form.cleaned_data.get("date_to")
        ps = form.cleaned_data.get("page_size")

        if q:
            qs = qs.filter(
                Q(invoice_number__icontains=q) |
                Q(booking__id__icontains=q) |
                Q(patient_name__icontains=q) |
                Q(patient_mobile__icontains=q)
            )
        if status:
            qs = qs.filter(payment_status=status)
        if date_from:
            qs = qs.filter(created_at__date__gte=date_from)
        if date_to:
            qs = qs.filter(created_at__date__lte=date_to)

        try:
            if ps: page_size = int(ps)
        except (ValueError, TypeError):
            page_size = 10

    # summary (totals)
    sums = qs.aggregate(
        total_sum=Sum("total_amount"),
        paid_sum=Sum("paid_amount"),
        due_sum=Sum("due_amount"),
    )

    # export CSV (optional)
    if request.GET.get("export") == "csv":
        import csv
        resp = HttpResponse(content_type="text/csv")
        resp["Content-Disposition"] = 'attachment; filename="invoices.csv"'
        writer = csv.writer(resp)
        writer.writerow(["Invoice#", "Booking", "Patient", "Mobile", "Total", "Paid", "Due", "Status", "Created"])
        for inv in qs:
            writer.writerow([
                inv.invoice_number,
                inv.booking_id,
                inv.patient_name,
                inv.patient_mobile,
                inv.total_amount,
                inv.paid_amount,
                inv.due_amount,
                inv.payment_status,
                inv.created_at.strftime("%Y-%m-%d %H:%M"),
            ])
        return resp

    # pagination
    paginator = Paginator(qs, page_size)
    page_obj = paginator.get_page(request.GET.get("page"))

    # preserve querystring in template
    query_dict = request.GET.copy()
    if "page" in query_dict: query_dict.pop("page")
    preserved_qs = query_dict.urlencode()

    ctx = {
        "form": form,
        "page_obj": page_obj,
        "invoices": page_obj.object_list,
        "total_count": paginator.count,
        "sums": sums,
        "preserved_qs": preserved_qs,
    }
    return render(request, "core/invoice_list_admin.html", ctx)


from .forms import LabReportForm

    # 🔹 Lab Report List (Admin/Technician)
    
def admin_lab_report_list(request):
    """
    Admin dashboard → Lab Reports list with search + status filter + pagination.
    """
    # ✅ Access guard (প্রয়োজনে তোমার গার্ড বদলাতে পারো)
    if request.session.get("user_type") != "admin":
        messages.warning(request, "Unauthorized access!")
        return redirect("admin_login")

    # ----------- Filters -----------
    q = (request.GET.get("q") or "").strip()
    status = (request.GET.get("status") or "").strip()

    # প্রতি পাতায় কতগুলো দেখাবে
    PAGE_SIZE_CHOICES = [10, 15, 20, 30, 50]
    raw_page_size = request.GET.get("page_size")

    try:
        page_size = int(raw_page_size) if raw_page_size else PAGE_SIZE_CHOICES[0]
    except (TypeError, ValueError):
        page_size = PAGE_SIZE_CHOICES[0]
    if page_size not in PAGE_SIZE_CHOICES:
        page_size = PAGE_SIZE_CHOICES[0]

    # ----------- Queryset -----------
    qs = (
        LabReport.objects
        .select_related("booking", "booking__patient", "booking__doctor", "uploaded_by")
        .order_by("-created_at")
    )

    if q:
        qs = qs.filter(
            Q(booking__id__icontains=q) |
            Q(booking__patient__ptName__icontains=q) |
            Q(booking__tests__ltName__icontains=q) |
            Q(uploaded_by__empName__icontains=q)
        ).distinct()

    if status:
        qs = qs.filter(status=status)

    # ----------- Pagination -----------
    paginator = Paginator(qs, page_size)
    page_obj = paginator.get_page(request.GET.get("page"))

    # ----------- Context -----------
    context = {
        "page_obj": page_obj,
        "reports": page_obj.object_list,
        "q": q,
        "status": status,
        "page_size": page_size,
        "page_sizes": PAGE_SIZE_CHOICES,  # ✅ টেমপ্লেটে ড্রপডাউনের জন্য
        "total": paginator.count,
    }
    return render(request, "core/lab_report_list.html", context)


# 🔹 Add Report
def admin_lab_report_create(request):
    if request.session.get("user_type") not in ["admin", "employee"]:
        return redirect("employee_login")

    if request.method == "POST":
        form = LabReportForm(request.POST, request.FILES)
        if form.is_valid():
            report = form.save(commit=False)
            emp_uid = request.session.get("emp_uid")
            if emp_uid:
                report.uploaded_by_id = emp_uid
            report.save()
            messages.success(request, "Lab report uploaded successfully!")
            return redirect("admin_lab_report_list")
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = LabReportForm()

    return render(request, "core/lab_report_form.html", {"form": form, "mode": "create"})


# 🔹 Edit Report
def admin_lab_report_edit(request, report_id):
    """
    Admin / Employee can edit or re-upload a lab report.
    """
    if request.session.get("user_type") not in ["admin", "employee"]:
        messages.warning(request, "Unauthorized access!")
        return redirect("employee_login")

    report = get_object_or_404(LabReport, id=report_id)

    if request.method == "POST":
        form = LabReportForm(request.POST, request.FILES, instance=report)
        if form.is_valid():
            updated = form.save(commit=False)
            # আপডেট কে করেছে সেটা save করি
            emp_uid = request.session.get("emp_uid")
            if emp_uid:
                updated.uploaded_by_id = emp_uid
            updated.save()
            messages.success(request, "Report updated successfully!")
            return redirect("admin_lab_report_list")
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = LabReportForm(instance=report)

    return render(request, "core/lab_report_edit.html", {"form": form, "report": report})



# 🔹 View / Download Report
def admin_lab_report_view(request, report_id):
    """
    Report file preview or download view for Admin/Employee.
    """
    from .models import LabReport
    from django.contrib import messages

    if request.session.get("user_type") not in ["admin", "employee"]:
        messages.warning(request, "Unauthorized access!")
        return redirect("employee_login")

    report = get_object_or_404(LabReport, id=report_id)

    # ফাইল attach আছে কি না চেক করো
    if not report.report_file:
        messages.error(request, "No file found for this report.")
        return redirect("admin_lab_report_list")

    # MIME type detect
    file_path = report.report_file.path
    mime, _ = mimetypes.guess_type(file_path)

    # যদি ফাইল না থাকে
    if not os.path.exists(file_path):
        raise Http404("Report file not found on server.")

    # যদি PDF হয় → সরাসরি ব্রাউজারে খোলে
    if mime == "application/pdf":
        return FileResponse(open(file_path, "rb"), content_type="application/pdf")

    # অন্য যে কোনো টাইপ → download করে
    response = FileResponse(open(file_path, "rb"), content_type=mime or "application/octet-stream")
    response["Content-Disposition"] = f'inline; filename="{os.path.basename(file_path)}"'
    return response


# 🔹 Delete Report
def admin_lab_report_delete(request, report_id):
    if request.session.get("user_type") not in ["admin", "employee"]:
        messages.warning(request, "Unauthorized access!")
        return redirect("employee_login")

    report = get_object_or_404(LabReport, id=report_id)

    if request.method == "POST":
        report.delete()
        messages.success(request, "Report deleted successfully.")
        return redirect("admin_lab_report_list")

    return render(request, "core/lab_report_confirm_delete.html", {"report": report})



from .forms import AdminEmployeeCreateForm
from .forms import AdminEmployeeUpdateForm

def _require_admin_or_superadmin(request):
    # Admin dashboard ইউজ করছে বলে "admin" user_type অথবা employee(superadmin) – দুটোই allow করলাম
    if request.session.get("user_type") == "admin":
        return True
    if request.session.get("user_type") == "employee" and request.session.get("emp_role") == "superadmin":
        return True
    return False

def admin_employee_list(request):
    if not _require_admin_or_superadmin(request):
        messages.warning(request, "Unauthorized.")
        return redirect("employee_login")

    q = (request.GET.get("q") or "").strip()
    qs = Employee.objects.all().order_by("-joining_date", "empName")
    if q:
        qs = qs.filter(
            Q(empName__icontains=q) |
            Q(empUID__icontains=q)  |
            Q(empEmail__icontains=q)|
            Q(empMobile__icontains=q)|
            Q(empRole__icontains=q)
        )
    return render(request, "core/employee_list.html", {"employees": qs, "q": q})

def admin_edit_employee(request, emp_id):
    if not _require_admin_or_superadmin(request):
        messages.warning(request, "Unauthorized.")
        return redirect("employee_login")

    emp = get_object_or_404(Employee, pk=emp_id)
    if request.method == "POST":
        form = AdminEmployeeUpdateForm(request.POST, instance=emp)
        if form.is_valid():
            obj = form.save(commit=False)

            # Change password if provided
            new_pwd = form.cleaned_data.get("new_password")
            if new_pwd:
                obj.empPassword = hash_password(new_pwd)

            obj.save()
            messages.success(request, "Employee updated successfully.")
            return redirect("admin_employee_list")
        else:
            messages.error(request, "Please correct the errors.")
    else:
        form = AdminEmployeeUpdateForm(instance=emp)

    return render(request, "core/employee_edit.html", {"form": form, "emp": emp})

def admin_toggle_employee_active(request, emp_id):
    """Activate/Deactivate (soft). Model-এ is_active থাকলে ব্যবহার করুন।"""
    if not _require_admin_or_superadmin(request):
        messages.warning(request, "Unauthorized.")
        return redirect("employee_login")

    emp = get_object_or_404(Employee, pk=emp_id)
    if request.method == "POST":
        if getattr(emp, "is_active", None) is None:
            messages.error(request, "Model doesn't have 'is_active' field. Add it or skip deactivation feature.")
            return redirect("admin_employee_list")

        if emp.is_active:
            emp.deactivate()
            messages.info(request, f"{emp.empName} deactivated.")
        else:
            emp.activate()
            messages.success(request, f"{emp.empName} re-activated.")
    return redirect("admin_employee_list")

def admin_delete_employee(request, emp_id):
    if not _require_admin_or_superadmin(request):
        messages.warning(request, "Unauthorized.")
        return redirect("employee_login")

    emp = get_object_or_404(Employee, pk=emp_id)
    if request.method == "POST":
        emp.delete()
        messages.success(request, "Employee deleted permanently.")
        return redirect("admin_employee_list")

    # simple confirm page
    return render(request, "core/employee_confirm_delete.html", {"emp": emp})
def admin_add_employee(request):
    if not _require_admin_or_superadmin(request):
        messages.warning(request, "Unauthorized.")
        return redirect("employee_login")

    if request.method == "POST":
        form = AdminEmployeeCreateForm(request.POST)
        if form.is_valid():
            emp = form.save(commit=False)
            emp.empPassword = hash_password(form.cleaned_data["password"])
            emp.save()
            messages.success(request, f"Employee created: {emp.empName}")
            return redirect("admin_employee_list")
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = AdminEmployeeCreateForm()

    return render(request, "core/employee_add.html", {"form": form})


from .models import Department, Designation
from .forms import DepartmentForm, DesignationForm

# ========= Department: One-page Manage =========
def admin_department_manage(request):
    if not _require_admin_or_superadmin(request):
        messages.warning(request, "Unauthorized access!")
        return redirect("employee_login")

    # Add form handle
    if request.method == "POST":
        form = DepartmentForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Department added.")
            return redirect("admin_department_manage")
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = DepartmentForm()

    qs = Department.objects.all().order_by("deptName")
    page_obj = Paginator(qs, 10).get_page(request.GET.get("page"))

    return render(
        request,
        "core/department_manage.html",
        {"form": form, "page_obj": page_obj, "departments": page_obj.object_list, "total": qs.count()},
    )

def admin_department_delete(request, dept_id):
    if not _require_admin_or_superadmin(request):
        return redirect("employee_login")
    dept = get_object_or_404(Department, id=dept_id)
    if request.method == "POST":
        dept.delete()
        messages.success(request, "Department deleted.")
        return redirect("admin_department_manage")
    messages.error(request, "Invalid request.")
    return redirect("admin_department_manage")

# ========= Designation: One-page Manage =========
def admin_designation_manage(request):
    if not _require_admin_or_superadmin(request):
        messages.warning(request, "Unauthorized access!")
        return redirect("employee_login")

    if request.method == "POST":
        form = DesignationForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Designation added.")
            return redirect("admin_designation_manage")
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = DesignationForm()

    qs = Designation.objects.all().order_by("title")
    page_obj = Paginator(qs, 10).get_page(request.GET.get("page"))

    return render(
        request,
        "core/designation_manage.html",
        {"form": form, "page_obj": page_obj, "designations": page_obj.object_list, "total": qs.count()},
    )

def admin_designation_delete(request, desig_id):
    if not _require_admin_or_superadmin(request):
        return redirect("employee_login")
    obj = get_object_or_404(Designation, id=desig_id)
    if request.method == "POST":
        obj.delete()
        messages.success(request, "Designation deleted.")
        return redirect("admin_designation_manage")
    messages.error(request, "Invalid request.")
    return redirect("admin_designation_manage")


from django.utils import timezone

def income_report(request):
    # admin বা accountant/superadmin
    if not (_require_billing_staff(request) or request.session.get("user_type") == "admin"):
        messages.warning(request, "Unauthorized.")
        return redirect("employee_login")

    period = (request.GET.get("period") or "day").lower()

    today = timezone.localdate()
    if period == "day":
        start_date = today
        end_date   = today
    elif period == "month":
        start_date = today.replace(day=1)
        # মাসের শেষ দিন বের করা
        if start_date.month == 12:
            end_date = start_date.replace(year=start_date.year+1, month=1, day=1) - timezone.timedelta(days=1)
        else:
            end_date = start_date.replace(month=start_date.month+1, day=1) - timezone.timedelta(days=1)
    elif period == "year":
        start_date = date(today.year, 1, 1)
        end_date   = date(today.year, 12, 31)
    else:
        # custom
        def _parse(d):
            try:
                return datetime.strptime(d, "%Y-%m-%d").date()
            except Exception:
                return None
        start_date = _parse(request.GET.get("start")) or today
        end_date   = _parse(request.GET.get("end"))   or today

    # ---- Invoice summary (created_at দিয়ে ফিল্টার) ----
    inv_qs = Invoice.objects.filter(
        created_at__date__gte=start_date,
        created_at__date__lte=end_date
    )
    billed = inv_qs.aggregate(s=Sum("total_amount"))["s"] or Decimal("0")
    paid_by_invoice = inv_qs.aggregate(s=Sum("paid_amount"))["s"] or Decimal("0")
    due   = inv_qs.aggregate(s=Sum("due_amount"))["s"] or Decimal("0")

    # ---- Payments summary (received_at দিয়ে ফিল্টার) ----
    pay_qs = Payment.objects.filter(
        received_at__date__gte=start_date,
        received_at__date__lte=end_date
    )
    paid_received = pay_qs.aggregate(s=Sum("amount"))["s"] or Decimal("0")

    ctx = {
        "period": period,
        "start": start_date,
        "end": end_date,
        "billed": billed,
        "paid_received": paid_received,     # Payment টেবিল থেকে রিয়েল রিসিপ্ট
        "paid_by_invoice": paid_by_invoice, # Invoice টেবিলের paid_amount যোগফল
        "due": due,
        "invoice_count": inv_qs.count(),
        "payment_count": pay_qs.count(),
    }
    return render(request, "core/income_report.html", ctx)



from .forms import AdminProfileForm, AdminPasswordForm
def _require_admin(request):
    return request.session.get("user_type") == "admin"

def _get_admin_emp(request):
    uid = request.session.get("emp_uid")
    return get_object_or_404(Employee, empUID=uid, empRole="admin")

# ---- Admin Profile: Overview ----
def admin_profile_overview(request):
    if not _require_admin(request):
        messages.warning(request, "Unauthorized.")
        return redirect("admin_login")
    emp = _get_admin_emp(request)
    return render(request, "core/profile_overview.html", {"emp": emp})

# ---- Admin Profile: Edit ----
def admin_profile_edit(request):
    if not _require_admin(request):
        messages.warning(request, "Unauthorized.")
        return redirect("admin_login")
    emp = _get_admin_emp(request)
    if request.method == "POST":
        form = AdminProfileForm(request.POST, instance=emp)
        if form.is_valid():
            form.save()
            messages.success(request, "Profile updated successfully.")
            return redirect("admin_profile_overview")
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = AdminProfileForm(instance=emp)

    return render(request, "core/profile_edit.html", {"form": form, "emp": emp})

# ---- Admin Profile: Change Password ----
def admin_profile_password(request):
    if not _require_admin(request):
        messages.warning(request, "Unauthorized.")
        return redirect("admin_login")
    emp = _get_admin_emp(request)

    if request.method == "POST":
        form = AdminPasswordForm(request.POST, employee=emp)
        if form.is_valid():
            new_pw = form.cleaned_data["new_password1"]
            emp.empPassword = hash_password(new_pw)
            emp.save(update_fields=["empPassword"])
            messages.success(request, "Password changed successfully.")
            return redirect("admin_profile_overview")
        else:
            messages.error(request, "Please fix the errors below.")
    else:
        form = AdminPasswordForm(employee=emp)

    return render(request, "core/profile_password.html", {"form": form, "emp": emp})




from .models import SiteSettings
from .forms import SiteSettingsForm

def admin_settings(request):
    # ✅ only admin
    if request.session.get("user_type") != "admin":
        messages.warning(request, "Unauthorized.")
        return redirect("admin_login")

    settings_obj, _ = SiteSettings.objects.get_or_create(id=1)

    if request.method == "POST":
        form = SiteSettingsForm(request.POST, request.FILES, instance=settings_obj)
        if form.is_valid():
            form.save()
            messages.success(request, "Settings updated successfully!")
            return redirect("admin_settings")
        else:
            # debug helpful
            print("SETTINGS ERRORS:", form.errors)
            messages.error(request, "Please fix the errors below.")
    else:
        form = SiteSettingsForm(instance=settings_obj)

    return render(request, "core/admin_settings.html", {
        "form": form,
        "settings_obj": settings_obj,
    })










#Patient Area



def patient_lab_test_list(request):
    # allow only patients
    if request.session.get("user_type") != "patient":
        return redirect("patient_login")

    q = request.GET.get("q", "").strip()
    category_id = request.GET.get("category", "")
    price_min = request.GET.get("price_min", "")
    price_max = request.GET.get("price_max", "")

    tests = LabTest.objects.select_related("ltCategory").all().order_by("ltName")

    if q:
        tests = tests.filter(Q(ltName__icontains=q) | Q(ltCode__icontains=q))
    if category_id:
        tests = tests.filter(ltCategory_id=category_id)
    if price_min:
        tests = tests.filter(ltPtCost__gte=price_min)
    if price_max:
        tests = tests.filter(ltPtCost__lte=price_max)

    paginator = Paginator(tests, 10)  # 10 items per page
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    categories = TestCategory.objects.all().order_by("tcatName")

    return render(
        request,
        "core/patient_lab_test_list.html",
        {
            "page_obj": page_obj,
            "categories": categories,
            "q": q,
            "selected_category": category_id,
            "price_min": price_min,
            "price_max": price_max,
        },
    )





from .forms import SimpleBookingForm
from .models import SimpleBooking, Invoice
from datetime import date
import random

def generate_invoice_number():
    today = date.today().strftime("%Y%m%d")
    rand = random.randint(1000, 9999)
    return f"INV-{today}-{rand}"

def new_test_booking(request):
    # শুধু patient ই বুকিং করতে পারবে
    if request.session.get("user_type") != "patient":
        return redirect("patient_login")

    patient_id = request.session.get("pt_id")

    if request.method == "POST":
        form = SimpleBookingForm(request.POST)
        if form.is_valid():
            # 1) বুকিং সেভ
            booking = form.save(commit=False)
            booking.patient_id = patient_id
            booking.save()
            form.save_m2m()

            # 2) মোট খরচ (Decimal হিসেবে)
            selected_tests = booking.tests.all()
            total_int = sum(t.ltPtCost for t in selected_tests)  # IntegerField
            total_amount = Decimal(total_int)

            # 3) Pay Now (Decimal safe + cap 0..Total)
            raw_pay = (request.POST.get("pay_now") or "0").strip()
            try:
                pay_now = Decimal(raw_pay)
            except (InvalidOperation, TypeError):
                pay_now = Decimal("0")

            if pay_now < Decimal("0"):
                pay_now = Decimal("0")
            if pay_now > total_amount:
                pay_now = total_amount

            # 4) ইনভয়েস তৈরি
            Invoice.objects.create(
                booking=booking,
                invoice_number=generate_invoice_number(),
                patient_name=booking.patient.ptName,
                patient_mobile=booking.patient.ptMobile,
                patient_email=booking.patient.ptEmail,
                total_amount=total_amount,
                paid_amount=pay_now,
                due_amount=total_amount - pay_now,
                payment_status="PAID" if pay_now >= total_amount else "DUE",
            )

            messages.success(request, "Booking & Invoice created successfully!")
            return redirect("patient_booking_list")
        else:
            messages.error(request, "Please fix the errors in the form.")
    else:
        form = SimpleBookingForm()

    # ফ্রন্টএন্ড ক্যালকুলেশনের জন্য টেস্ট-প্রাইস ম্যাপ (ltID => price)
    tests = LabTest.objects.all().values("ltID", "ltName", "ltPtCost")
    test_prices = {str(t["ltID"]): t["ltPtCost"] for t in tests}

    return render(
        request,
        "core/new_test_booking.html",
        {
            "form": form,
            "test_prices": test_prices,  # template এ json_script দিয়ে পড়বে
        },
    )
# 🔹 Patient Booking List
def patient_booking_list(request):
    if request.session.get("user_type") != "patient":
        return redirect("patient_login")

    pt_id = request.session.get("pt_id")

    # --- filters ---
    q = (request.GET.get("q") or "").strip()
    page_size_choices = [10, 15, 20, 30, 50]
    raw_page_size = request.GET.get("page_size")
    try:
        page_size = int(raw_page_size) if raw_page_size else page_size_choices[0]
    except ValueError:
        page_size = page_size_choices[0]
    if page_size not in page_size_choices:
        page_size = page_size_choices[0]

    qs = (SimpleBooking.objects
          .filter(patient_id=pt_id)
          .select_related("doctor",)      # যদি OneToOne invoice থাকে: .select_related("invoice")
          .prefetch_related("tests", "reports")
          .order_by("-created_at"))

    if q:
        qs = (qs.filter(
                Q(doctor__drName__icontains=q) |
                Q(tests__ltName__icontains=q) |
                Q(status__icontains=q) |
                Q(sample_status__icontains=q) |
                Q(id__icontains=q) |
                Q(invoice__invoice_number__icontains=q)
             ).distinct())

    paginator = Paginator(qs, page_size)
    page_obj = paginator.get_page(request.GET.get("page"))  # safe

    ctx = {
        "page_obj": page_obj,
        "bookings": page_obj.object_list,
        "q": q,
        "page_size": page_size,
        "page_size_choices": page_size_choices,
        "total": paginator.count,
    }
    return render(request, "core/patient_booking_list.html", ctx)

# 🔹 View Invoice (Patient)
def view_invoice(request, booking_id):
    if request.session.get("user_type") != "patient":
        return redirect("patient_login")

    booking = get_object_or_404(SimpleBooking, id=booking_id, patient_id=request.session.get("pt_id"))
    invoice = booking.invoice
    return render(request, "core/invoice.html", {"invoice": invoice, "booking": booking})


# 🔹 Payment Update
from decimal import Decimal, InvalidOperation
def make_payment(request, booking_id):
    booking = get_object_or_404(SimpleBooking, id=booking_id)
    invoice = booking.invoice  # OneToOne

    if request.method == "POST":
        raw = (request.POST.get("amount") or "0").strip()
        try:
            amount = Decimal(raw)
        except (InvalidOperation, TypeError):
            messages.error(request, "Please enter a valid amount.")
            return redirect("make_payment", booking_id=booking.id)

        if amount <= Decimal("0"):
            messages.error(request, "Amount must be greater than 0.")
            return redirect("make_payment", booking_id=booking.id)

        if amount > invoice.due_amount:
            messages.error(request, "Amount cannot exceed current due.")
            return redirect("make_payment", booking_id=booking.id)

        # ✅ pure Decimal arithmetic
        invoice.paid_amount = (invoice.paid_amount or Decimal("0")) + amount
        invoice.update_due()  # updates due_amount & payment_status
        messages.success(request, "Payment recorded successfully!")
        return redirect("view_invoice", booking_id=booking.id)

    return render(request, "core/make_payment.html", {"invoice": invoice, "booking": booking})


# 🔹 Admin Approve Booking
def approve_booking(request, booking_id):
    if request.session.get("user_type") not in ["admin", "employee"]:
        return redirect("employee_login")

    booking = get_object_or_404(SimpleBooking, id=booking_id)
    booking.status = "APPROVED"
    booking.save()

    invoice = booking.invoice
    invoice.approved_by = Employee.objects.filter(empUID=request.session.get("emp_uid")).first()
    invoice.save()

    messages.success(request, f"Booking #{booking.id} approved successfully!")
    return redirect("admin_booking_list")


# 🔹 Admin All Booking List
def admin_booking_list(request):
    if request.session.get("user_type") != "admin":
        return redirect("admin_login")
    bookings = SimpleBooking.objects.all().order_by("-created_at")
    return render(request, "core/admin_booking_list.html", {"bookings": bookings})








# -------------------------
# Patient: Invoice List
# -------------------------
def patient_invoice_list(request):
    if request.session.get("user_type") != "patient":
        return redirect("patient_login")
    pt_id = request.session.get("pt_id")

    invoices = Invoice.objects.select_related("booking").filter(
        booking__patient_id=pt_id
    ).order_by("-created_at")

    return render(request, "core/patient_invoice_list.html", {"invoices": invoices})


# -------------------------
# Patient: Download Invoice PDF
# -------------------------
def download_invoice_pdf(request, invoice_id):
    """
    Patient নিজের ইনভয়েস PDF ডাউনলোড করবে।
    Adminও চাইলে এই ভিউটা ব্যবহার করতে পারবে।
    """
    inv = get_object_or_404(Invoice, id=invoice_id)

    # অ্যাক্সেস কন্ট্রোল: patient হলে নিজেরটা, admin হলে সব
    if request.session.get("user_type") == "patient":
        pt_id = request.session.get("pt_id")
        if inv.booking.patient_id != pt_id:
            messages.error(request, "Unauthorized invoice access.")
            return redirect("patient_invoice_list")

    # --- PDF Build ---
    response = HttpResponse(content_type="application/pdf")
    filename = f"invoice_{inv.invoice_number}.pdf"
    response["Content-Disposition"] = f'attachment; filename="{filename}"'

    doc = SimpleDocTemplate(response, pagesize=A4, leftMargin=18*mm, rightMargin=18*mm, topMargin=18*mm, bottomMargin=18*mm)
    styles = getSampleStyleSheet()
    story = []

    # Header / Title
    title = Paragraph("<b>Diagnostic Test Invoice</b>", styles["Title"])
    story.append(title)
    story.append(Spacer(1, 6))

    # Meta table (invoice + patient + time)
    meta_data = [
        ["Invoice No", f": {inv.invoice_number}", "Date", f": {inv.created_at.strftime('%Y-%m-%d %H:%M')}"],
        ["Patient", f": {inv.patient_name}",      "Mobile", f": {inv.patient_mobile}"],
        ["Email",   f": {inv.patient_email or '-'}", "Doctor", f": {inv.booking.doctor.drName if inv.booking.doctor_id else '-'}"],
        ["Appt.",   f": {inv.booking.appointment_date} {inv.booking.appointment_time}", "Status", f": {inv.payment_status}"],
    ]
    meta_table = Table(meta_data, colWidths=[28*mm, 70*mm, 25*mm, 60*mm])
    meta_table.setStyle(TableStyle([
        ("FONT", (0,0), (-1,-1), "Helvetica", 10),
        ("ALIGN", (0,0), (-1,-1), "LEFT"),
        ("BOTTOMPADDING", (0,0), (-1,-1), 4),
    ]))
    story.append(meta_table)
    story.append(Spacer(1, 8))

    # Tests table
    test_rows = [["Test Name", "Price (৳)"]]
    for t in inv.booking.tests.all():
        test_rows.append([f"{t.ltName}", f"{t.ltPtCost}"])

    test_table = Table(test_rows, colWidths=[115*mm, 50*mm])
    test_table.setStyle(TableStyle([
        ("FONT", (0,0), (-1,-1), "Helvetica", 10),
        ("BACKGROUND", (0,0), (-1,0), colors.lightgrey),
        ("ALIGN", (0,0), (-1,0), "CENTER"),
        ("GRID", (0,0), (-1,-1), 0.3, colors.grey),
        ("ALIGN", (1,1), (1,-1), "RIGHT"),
        ("BOTTOMPADDING", (0,0), (-1,-1), 4),
        ("TOPPADDING", (0,0), (-1,-1), 4),
    ]))
    story.append(test_table)
    story.append(Spacer(1, 10))

    # Totals box
    totals = [
        ["Total", f"{inv.total_amount} ৳"],
        ["Paid",  f"{inv.paid_amount} ৳"],
        ["Due",   f"{inv.due_amount} ৳"],
    ]
    totals_table = Table(totals, colWidths=[40*mm, 30*mm])
    totals_table.setStyle(TableStyle([
        ("FONT", (0,0), (-1,-1), "Helvetica-Bold", 11),
        ("ALIGN", (0,0), (-1,-1), "RIGHT"),
        ("ALIGN", (1,0), (1,-1), "RIGHT"),
        ("INNERGRID", (0,0), (-1,-1), 0.3, colors.grey),
        ("BOX", (0,0), (-1,-1), 0.3, colors.grey),
        ("BACKGROUND", (0,2), (-1,2), colors.whitesmoke),
        ("BOTTOMPADDING", (0,0), (-1,-1), 4),
        ("TOPPADDING", (0,0), (-1,-1), 4),
    ]))
    story.append(totals_table)

    story.append(Spacer(1, 12))
    footer = Paragraph("<i>Thank you for choosing our lab.</i>", styles["Normal"])
    story.append(footer)

    doc.build(story)
    return response









# Patient → Report List
def patient_report_list(request):
    if request.session.get("user_type") != "patient":
        return redirect("patient_login")
    pt_id = request.session.get("pt_id")

    qs = (
        LabReport.objects
        .select_related("booking", "booking__doctor", "uploaded_by")
        .filter(booking__patient_id=pt_id)
        .order_by("-created_at")
    )

    # Filters & Search
    form = ReportFilterForm(request.GET or None)
    if form.is_valid():
        q = form.cleaned_data.get("q") or ""
        doctor = form.cleaned_data.get("doctor")
        status = form.cleaned_data.get("status") or ""
        date_from = form.cleaned_data.get("date_from")
        date_to = form.cleaned_data.get("date_to")

        if q:
            qs = qs.filter(booking__tests__ltName__icontains=q)
        if doctor:
            qs = qs.filter(booking__doctor=doctor)
        if status:
            qs = qs.filter(status=status)
        if date_from:
            qs = qs.filter(created_at__date__gte=date_from)
        if date_to:
            qs = qs.filter(created_at__date__lte=date_to)

        qs = qs.distinct()

    # Pagination
    paginator = Paginator(qs, 10)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    return render(
        request,
        "core/patient_report_list.html",
        {"page_obj": page_obj, "reports": page_obj.object_list, "form": form},
    )

# Patient → View (inline)
def view_report(request, report_id):
    if request.session.get("user_type") != "patient":
        return redirect("patient_login")

    report = get_object_or_404(LabReport.objects.select_related("booking"), id=report_id)
    if report.booking.patient_id != request.session.get("pt_id"):
        messages.error(request, "Unauthorized report access.")
        return redirect("patient_report_list")

    mime, _ = mimetypes.guess_type(report.report_file.url if report.report_file else "")
    return render(
        request,
        "core/view_report.html",
        {"report": report, "is_pdf": (mime == "application/pdf")}
    )

# Patient → Download
def download_report(request, report_id):
    if request.session.get("user_type") != "patient":
        return redirect("patient_login")

    report = get_object_or_404(LabReport.objects.select_related("booking"), id=report_id)
    if report.booking.patient_id != request.session.get("pt_id"):
        messages.error(request, "Unauthorized report access.")
        return redirect("patient_report_list")

    if not report.report_file:
        messages.error(request, "No file attached to this report.")
        return redirect("patient_report_list")

    file_path = report.report_file.path
    if not os.path.exists(file_path):
        raise Http404("File not found")

    mime, _ = mimetypes.guess_type(file_path)
    response = FileResponse(open(file_path, "rb"), content_type=mime or "application/octet-stream")
    filename = os.path.basename(file_path)
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response


from .forms import PatientProfileForm, PatientPasswordForm
def _require_patient(request):
    return request.session.get("user_type") == "patient"

def _get_patient(request):
    pid = request.session.get("pt_id")
    return get_object_or_404(Patient, id=pid)

# ---- Profile Overview ----
def patient_profile_overview(request):
    if not _require_patient(request):
        messages.warning(request, "Unauthorized.")
        return redirect("patient_login")
    pt = _get_patient(request)
    return render(request, "core/patient_profile_overview.html", {"pt": pt})

# ---- Edit Profile ----
def patient_profile_edit(request):
    if not _require_patient(request):
        messages.warning(request, "Unauthorized.")
        return redirect("patient_login")
    pt = _get_patient(request)

    if request.method == "POST":
        form = PatientProfileForm(request.POST, request.FILES, instance=pt)
        if form.is_valid():
            form.save()
            messages.success(request, "Profile updated successfully.")
            return redirect("patient_profile_overview")
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = PatientProfileForm(instance=pt)

    return render(request, "core/patient_profile_edit.html", {"form": form, "pt": pt})

# ---- Change Password ----
def patient_profile_password(request):
    if not _require_patient(request):
        messages.warning(request, "Unauthorized.")
        return redirect("patient_login")
    pt = _get_patient(request)

    if request.method == "POST":
        form = PatientPasswordForm(request.POST, patient=pt)
        if form.is_valid():
            new_pw = form.cleaned_data["new_password1"]
            pt.ptPassword = hash_password(new_pw)
            pt.save(update_fields=["ptPassword"])
            messages.success(request, "Password changed successfully.")
            return redirect("patient_profile_overview")
        else:
            messages.error(request, "Please fix the errors below.")
    else:
        form = PatientPasswordForm(patient=pt)

    return render(request, "core/patient_profile_password.html", {"form": form, "pt": pt})














#technesian area

from .models import LabReport, SimpleBooking, Employee
from .forms import ReportUploadForm

def _require_technician(request):
    role = request.session.get("emp_role")
    if request.session.get("user_type") != "employee" or role not in ("labtechnician", "superadmin", "accountant", "receptionist"):
        # চাইলে accountant/receptionist বাদ দিতে পারো—শুধু labtechnician/superadmin রাখো
        messages.warning(request, "Unauthorized access!")
        return False
    return True

# List for technician
def tech_report_list(request):
    if not _require_technician(request):
        return redirect("employee_login")

    qs = LabReport.objects.select_related("booking", "booking__doctor", "uploaded_by").order_by("-created_at")

    # simple filter
    q = request.GET.get("q", "").strip()
    status = request.GET.get("status", "")
    if q:
        qs = qs.filter(Q(booking__tests__ltName__icontains=q) | Q(booking__id__icontains=q))
    if status:
        qs = qs.filter(status=status)
    qs = qs.distinct()

    page_obj = Paginator(qs, 15).get_page(request.GET.get("page"))
    return render(request, "core/tech_report_list.html", {"page_obj": page_obj, "reports": page_obj.object_list})

# Create (upload)
def tech_report_create(request):
    if not _require_technician(request):
        return redirect("employee_login")

    if request.method == "POST":
        form = ReportUploadForm(request.POST, request.FILES)
        if form.is_valid():
            report = form.save(commit=False)
            emp_uid = request.session.get("emp_uid")
            if emp_uid:
                report.uploaded_by_id = emp_uid  # to_field=empUID
            report.save()
            messages.success(request, "Report uploaded successfully.")
            return redirect("tech_report_list")
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = ReportUploadForm()

    return render(request, "core/tech_report_form.html", {"form": form, "mode": "create"})

# Edit
def tech_report_edit(request, report_id):
    if not _require_technician(request):
        return redirect("employee_login")

    report = get_object_or_404(LabReport, id=report_id)
    if request.method == "POST":
        form = ReportUploadForm(request.POST, request.FILES, instance=report)
        if form.is_valid():
            updated = form.save(commit=False)
            # uploader অপরিবর্তিত রাখতে চাইলে সেট কোরো না; নইলে আপডেট করো
            if not updated.uploaded_by_id:
                emp_uid = request.session.get("emp_uid")
                if emp_uid:
                    updated.uploaded_by_id = emp_uid
            updated.save()
            messages.success(request, "Report updated.")
            return redirect("tech_report_list")
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = ReportUploadForm(instance=report)

    return render(request, "core/tech_report_form.html", {"form": form, "mode": "edit", "report": report})

# Delete (optional)
def tech_report_delete(request, report_id):
    if not _require_technician(request):
        return redirect("employee_login")

    report = get_object_or_404(LabReport, id=report_id)
    if request.method == "POST":
        report.delete()
        messages.success(request, "Report deleted.")
        return redirect("tech_report_list")

    return render(request, "core/tech_report_delete.html", {"report": report})






def _require_labtech(request):
    return request.session.get("user_type") == "employee" and request.session.get("emp_role") in ("labtechnician","superadmin")

# 1) Sample Queue: PENDING (and optional REJECTED) বুকিং
def sample_queue_list(request):
    if not _require_labtech(request):
        messages.warning(request, "Unauthorized.")
        return redirect("employee_login")

    qs = (SimpleBooking.objects
          .select_related("patient","doctor")
          .prefetch_related("tests")
          .filter(sample_status__in=["PENDING","REJECTED"])
          .order_by("appointment_date","appointment_time"))

    # ছোট ফিল্টার/সার্চ
    q = (request.GET.get("q") or "").strip()
    if q:
        qs = qs.filter(Q(patient__ptName__icontains=q) | Q(tests__ltName__icontains=q) | Q(id__icontains=q)).distinct()

    page_obj = Paginator(qs, 15).get_page(request.GET.get("page"))
    return render(request, "core/sample_queue_list.html", {"page_obj": page_obj, "bookings": page_obj.object_list})

# 2) Approve
def sample_approve(request, booking_id):
    if not _require_labtech(request):
        return redirect("employee_login")
    booking = get_object_or_404(SimpleBooking, id=booking_id)
    if request.method == "POST":
        note = (request.POST.get("note") or "").strip()
        booking.approve_sample(emp_uid=request.session.get("emp_uid"), note=note)
        messages.success(request, f"Booking #{booking.id} approved for sample collection.")
    return redirect("sample_queue_list")

# 3) Reject
def sample_reject(request, booking_id):
    if not _require_labtech(request):
        return redirect("employee_login")
    booking = get_object_or_404(SimpleBooking, id=booking_id)
    if request.method == "POST":
        note = (request.POST.get("note") or "").strip()
        booking.reject_sample(emp_uid=request.session.get("emp_uid"), note=note)
        messages.info(request, f"Booking #{booking.id} marked as REJECTED.")
    return redirect("sample_queue_list")

# 4) Pending Tests → collection screen (APPROVED)
def pending_tests_list(request):
    if not _require_labtech(request):
        return redirect("employee_login")
    qs = (SimpleBooking.objects
          .select_related("patient","doctor")
          .prefetch_related("tests")
          .filter(sample_status="APPROVED")
          .order_by("appointment_date","appointment_time"))
    page_obj = Paginator(qs, 15).get_page(request.GET.get("page"))
    return render(request, "core/tech_pending_tests_list.html", {"page_obj": page_obj, "bookings": page_obj.object_list})

# 5) Mark Collected
def _require_labtech(request):
    return request.session.get("user_type") == "employee" and request.session.get("emp_role") in ("labtechnician","superadmin")

def mark_sample_collected(request, booking_id):
    if not _require_labtech(request):
        return redirect("employee_login")

    booking = get_object_or_404(SimpleBooking, id=booking_id)
    if request.method == "POST":
        note = (request.POST.get("note") or "").strip()

        # sample_status=COLLECTED + collected_at
        booking.mark_collected(note=note)

        # (ঐচ্ছিক) বুকিং status আপডেট
        if booking.status != "APPROVED":
            booking.status = "APPROVED"
            booking.save(update_fields=["status"])

        # ✅ Auto-create a PENDING report if it doesn't exist yet
        LabReport.objects.get_or_create(
            booking=booking,
            defaults={"status": "PENDING", "result_note": "Auto-created after sample collection."},
        )

        messages.success(request, f"Sample collected for Booking #{booking.id}.")
        # 👉 এখন Completed Tests তালিকায় দেখাতে চাই
        return redirect("completed_tests_list")
    




def completed_tests_list(request):
    if not _require_labtech(request):
        return redirect("employee_login")

    qs = (
        SimpleBooking.objects
        .select_related("patient", "doctor", "invoice")   # ✅ invoice join
        .prefetch_related("tests", "reports")
        .filter(sample_status="COLLECTED")
        .order_by("-sample_collected_at")
    )

    page_obj = Paginator(qs, 15).get_page(request.GET.get("page"))

    return render(request, "core/completed_tests_list.html", {
        "page_obj": page_obj,
        "bookings": page_obj.object_list,   # ✅ তোমার template এ bookings ব্যবহার হচ্ছে
    })








def _require_labtech(request):
    return request.session.get("user_type") == "employee" and request.session.get("emp_role") in ("labtechnician", "superadmin")

def labtech_dashboard(request):
    if not _require_labtech(request):
        return redirect("employee_login")

    # Pending = sample_status "APPROVED" (collection বাকি)
    pending_qs = SimpleBooking.objects.filter(sample_status="APPROVED")

    # Completed reports = রিপোর্ট ফাইনাল হয়ে গেছে
    # তোমার প্রোজেক্টে যে statusগুলো ফাইনাল বোঝায় সেগুলো দাও
    completed_qs = LabReport.objects.filter(status__in=["COMPLETED", "DELIVERED"])

    total_patients_qs = Patient.objects.all()

    context = {
        "pending_count": pending_qs.count(),
        "completed_report_count": completed_qs.count(),
        "total_patients_count": total_patients_qs.count(),

        # চাইলে কার্ডে দেখানোর জন্য ছোট লিস্টও পাঠাতে পারো
        "pending_preview": pending_qs.select_related("patient").order_by("-created_at")[:5],
        "recent_reports": completed_qs.select_related("booking").order_by("-updated_at")[:5],
    }
    return render(request, "core/labtech_dashboard.html", context)





from .forms import LabTechProfileForm, LabTechPasswordForm

def _require_labtech_only(request):
    return request.session.get("user_type") == "employee" and request.session.get("emp_role") in ("labtechnician", "superadmin")


def _get_labtech_employee(request):
    emp_uid = request.session.get("emp_uid")
    if not emp_uid:
        return None
    return Employee.objects.filter(empUID=emp_uid).first()

def labtech_profile(request):
    if not _require_labtech_only(request):
        messages.warning(request, "Unauthorized.")
        return redirect("employee_login")

    emp = _get_labtech_employee(request)
    if not emp:
        messages.error(request, "Employee session invalid.")
        return redirect("employee_login")

    if request.method == "POST":
        form = LabTechProfileForm(request.POST, request.FILES, instance=emp)
        if form.is_valid():
            form.save()

            # ✅ navbar name update (session)
            request.session["user_name"] = emp.empName

            messages.success(request, "Profile updated successfully.")
            return redirect("labtech_profile")
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = LabTechProfileForm(instance=emp)

    return render(request, "core/labtech_profile.html", {
        "form": form,
        "labtech": emp,          # template এ labtech
        "employee": emp,         # base template এ employee fallback
    })


def labtech_change_password(request):
    if not _require_labtech_only(request):
        messages.warning(request, "Unauthorized.")
        return redirect("employee_login")

    emp = _get_labtech_employee(request)
    if not emp:
        messages.error(request, "Employee session invalid.")
        return redirect("employee_login")

    if request.method == "POST":
        form = LabTechPasswordForm(request.POST, employee=emp)
        if form.is_valid():
            new_pw = form.cleaned_data["new_password1"]
            emp.empPassword = hash_password(new_pw)
            emp.save(update_fields=["empPassword"])
            messages.success(request, "Password changed successfully.")
            return redirect("labtech_profile")
        else:
            messages.error(request, "Please fix the errors below.")
    else:
        form = LabTechPasswordForm(employee=emp)

    return render(request, "core/labtech_change_password.html", {
        "form": form,
        "employee": emp
    })

















#Recieptionist Area



from .forms import PatientRegistrationForm

from django.views.decorators.http import require_http_methods
from django.utils.crypto import get_random_string
def _generate_patient_uid():
    # e.g., PT-2025-AB12
    return f"PT-{get_random_string(4).upper()}-{get_random_string(4).upper()}"

@require_http_methods(["GET", "POST"])
def _require_receptionist(request):
    return request.session.get("user_type") == "employee" and request.session.get("emp_role") == "receptionist"

def register_patient(request):
    if not _require_receptionist(request):
        messages.error(request, "You are not allowed to access this page.")
        return redirect("employee_login")

    if request.method == "POST":
        form = PatientRegistrationForm(request.POST)
        if form.is_valid():
            patient = form.save()  # save() ভিতরেই ptAge সেট হচ্ছে
            messages.success(request, f"Patient registered: {patient.ptName}")
            return redirect("receptionist_dashboard")  # বা patient detail/booking
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = PatientRegistrationForm()

    return render(request, "core/receptionist_register_patient.html", {"form": form})


from django.db import transaction
from .forms import ReceptionBookingForm

# Create / Book
def receptionist_book_appointment(request):
    # চাইলে এখানে রিসেপশনিস্ট গার্ড বসাতে পারেন
    # if request.session.get("emp_role") != "receptionist": ...

    tests_qs = LabTest.objects.only("ltID", "ltName", "ltPtCost").order_by("ltName")
    # ✅ NOTE: ltID (NOT id)
    test_prices = {str(t.ltID): float(t.ltPtCost) for t in tests_qs}

    if request.method == "POST":
        try:
            with transaction.atomic():
                patient_id = request.POST.get("patient_id")
                doctor_id  = request.POST.get("doctor_id") or None
                date_str   = request.POST.get("appointment_date")
                time_str   = request.POST.get("appointment_time")
                pay_method = request.POST.get("payment_method") or "CASH"
                remarks    = request.POST.get("remarks") or ""

                # tests[] -> ltID list
                selected = request.POST.getlist("tests")
                if not selected:
                    messages.error(request, "Please select at least one test.")
                    raise ValueError("no-tests")

                patient = get_object_or_404(Patient, pk=patient_id)
                doctor  = Doctor.objects.filter(pk=doctor_id).first() if doctor_id else None

                # বুকিং
                booking = SimpleBooking.objects.create(
                    patient=patient,
                    doctor=doctor,
                    appointment_date=date_str,
                    appointment_time=time_str,
                    payment_method=pay_method,
                    remarks=remarks,
                    status="PENDING",
                    created_at=timezone.now(),
                )
                booking.tests.add(*LabTest.objects.filter(ltID__in=selected))

                # মোট টোটাল (Decimal)
                total_int = sum(t.ltPtCost for t in LabTest.objects.filter(ltID__in=selected))
                total = Decimal(total_int)

                # pay_now (optional)
                raw_pay = (request.POST.get("pay_now") or "0").strip()
                try:
                    pay_now = Decimal(raw_pay)
                except Exception:
                    pay_now = Decimal("0")
                if pay_now < 0: pay_now = Decimal("0")
                if pay_now > total: pay_now = total

                # ইনভয়েস
                inv = Invoice.objects.create(
                    booking=booking,
                    invoice_number=f"INV-{timezone.now().strftime('%Y%m%d')}-{booking.id:04d}",
                    patient_name=patient.ptName,
                    patient_mobile=patient.ptMobile,
                    patient_email=patient.ptEmail,
                    total_amount=total,
                    paid_amount=pay_now,
                    due_amount=total - pay_now,
                    payment_status="PAID" if pay_now >= total else "DUE",
                )

                messages.success(request, f"Booking #{booking.id} & Invoice {inv.invoice_number} created.")
                return redirect("receptionist_booking_list")
        except ValueError:
            # উপরের messages দেখাবে
            pass

    context = {
        "tests": tests_qs,
        "test_prices": test_prices,   # template-এ json_script দিয়ে পড়ব
        "patients": Patient.objects.only("id", "ptName").order_by("ptName"),
        "doctors":  Doctor.objects.only("id", "drName").order_by("drName"),
    }
    return render(request, "core/receptionist_book_appointment.html", context)
# List / Manage
def _require_receptionist_or_admin(request):



    
    # আপনার রোল লজিক অনুযায়ী সামান্য কাস্টমাইজ করতে পারেন
    return (
        (request.session.get("user_type") == "employee" and request.session.get("emp_role") in ("receptionist","superadmin"))
        or request.session.get("user_type") == "admin"
    )

def receptionist_booking_list(request):
    if not _require_receptionist_or_admin(request):
        messages.warning(request, "Unauthorized.")
        return redirect("employee_login")

    q          = (request.GET.get("q") or "").strip()
    status     = (request.GET.get("status") or "").strip()
    start_str  = (request.GET.get("start") or "").strip()
    end_str    = (request.GET.get("end") or "").strip()
    page_size  = (request.GET.get("page_size") or "10").strip()

    # base queryset
    qs = (SimpleBooking.objects
          .select_related("patient", "doctor")
          .prefetch_related("tests")
          .order_by("-created_at"))

    # search
    if q:
        qs = qs.filter(
            Q(id__icontains=q) |
            Q(patient__ptName__icontains=q) |
            Q(patient__ptMobile__icontains=q) |
            Q(doctor__drName__icontains=q) |
            Q(tests__ltName__icontains=q)
        ).distinct()

    # status filter
    if status:
        qs = qs.filter(status=status)

    # date range (appointment_date)
    def _parse(d):
        try:
            return timezone.datetime.strptime(d, "%Y-%m-%d").date()
        except Exception:
            return None

    start_date = _parse(start_str)
    end_date   = _parse(end_str)

    if start_date:
        qs = qs.filter(appointment_date__gte=start_date)
    if end_date:
        qs = qs.filter(appointment_date__lte=end_date)

    # page size
    try:
        page_size = int(page_size)
        if page_size not in (10, 20, 30, 50):
            page_size = 10
    except Exception:
        page_size = 10

    paginator = Paginator(qs, page_size)
    page_obj  = paginator.get_page(request.GET.get("page"))

    # preserve querystring (except page)
    preserved = request.GET.copy()
    if "page" in preserved: preserved.pop("page")
    preserved_qs = preserved.urlencode()

    ctx = {
        "page_obj": page_obj,
        "bookings": page_obj.object_list,
        "q": q, "status": status,
        "start": start_str, "end": end_str,
        "page_size": page_size,
        "total": paginator.count,
        "preserved_qs": preserved_qs,
    }
    return render(request, "core/receptionist_booking_list.html", ctx)


def receptionist_booking_delete(request, booking_id):
    if not _require_receptionist_or_admin(request):
        messages.warning(request, "Unauthorized.")
        return redirect("employee_login")

    booking = get_object_or_404(SimpleBooking, pk=booking_id)
    if request.method == "POST":
        booking.delete()
        messages.success(request, f"Booking #{booking_id} deleted.")
        # ফেরত যাবার সময় querystring রেখে দিন
        redirect_to = request.META.get("HTTP_REFERER") or redirect("receptionist_booking_list")
        return redirect(redirect_to)

    messages.error(request, "Invalid request.")
    return redirect("receptionist_booking_list")






from .forms import ReceptionPaymentLookupForm, ReceptionPaymentForm

def _require_rcpt_or_billing(request):
    """ receptionist / accountant / superadmin / admin """
    ut = request.session.get("user_type")
    role = request.session.get("emp_role")
    if ut == "admin":
        return True
    if ut == "employee" and role in ("receptionist","labtechnician", "accountant", "superadmin"):
        return True
    return False


# ---------- 3.1 Lookup ----------
def receptionist_payment_lookup(request):
    if not _require_rcpt_or_billing(request):
        messages.warning(request, "Unauthorized.")
        return redirect("employee_login")

    results = []
    form = ReceptionPaymentLookupForm(request.GET or None)
    if form.is_valid():
        inv = form.cleaned_data.get("invoice_number") or ""
        mob = form.cleaned_data.get("patient_mobile") or ""

        qs = Invoice.objects.select_related("booking", "booking__patient").all()

        if inv:
            qs = qs.filter(invoice_number__icontains=inv)
        if mob:
            qs = qs.filter(booking__patient__ptMobile__icontains=mob)

        results = qs.order_by("-created_at")[:50]

    return render(request, "core/rcpt_payment_lookup.html", {
        "form": form, "results": results
    })


# ---------- 3.2 Collect ----------
def receptionist_collect_payment(request, invoice_id):
    if not _require_rcpt_or_billing(request):
        messages.warning(request, "Unauthorized.")
        return redirect("employee_login")

    inv = get_object_or_404(Invoice.objects.select_related("booking", "booking__patient"), id=invoice_id)

    if request.method == "POST":
        form = ReceptionPaymentForm(request.POST)
        if form.is_valid():
            amount = form.cleaned_data["amount"]
            method = form.cleaned_data["method"]
            reference = form.cleaned_data.get("reference") or ""
            note = form.cleaned_data.get("note") or ""

            if amount <= 0:
                messages.error(request, "Amount must be greater than 0.")
                return redirect("rcpt_collect_payment", invoice_id=inv.id)

            if amount > inv.due_amount:
                messages.error(request, "Amount cannot exceed current due.")
                return redirect("rcpt_collect_payment", invoice_id=inv.id)

            # Log payment
            Payment.objects.create(
                invoice=inv,
                amount=amount,
                method=method,
                reference=reference,
                note=note,
                received_by=Employee.objects.filter(empUID=request.session.get("emp_uid")).first()
            )

            # Update invoice totals
            inv.paid_amount = (inv.paid_amount or Decimal("0")) + amount
            inv.update_due()  # recalculates due_amount & payment_status + saves()

            messages.success(request, f"৳{amount} received for {inv.invoice_number}.")
            return redirect("rcpt_payment_list")
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = ReceptionPaymentForm(initial={"method": "CASH"})

    return render(request, "core/rcpt_payment_form.html", {
        "invoice": inv,
        "form": form,
    })


# ---------- 3.3 Payments list ----------
def receptionist_payment_list(request):
    if not _require_rcpt_or_billing(request):
        messages.warning(request, "Unauthorized.")
        return redirect("employee_login")

    q = (request.GET.get("q") or "").strip()
    start = request.GET.get("start") or ""
    end = request.GET.get("end") or ""

    qs = (Payment.objects
          .select_related("invoice", "invoice__booking", "invoice__booking__patient", "received_by")
          .order_by("-received_at"))

    if q:
        qs = qs.filter(
            Q(invoice__invoice_number__icontains=q) |
            Q(invoice__booking__patient__ptName__icontains=q) |
            Q(invoice__booking__patient__ptMobile__icontains=q) |
            Q(reference__icontains=q)
        )

    # Date filter (received_at date)
    def _parse(d):
        from datetime import datetime
        try:
            return datetime.strptime(d, "%Y-%m-%d").date()
        except Exception:
            return None

    sd = _parse(start)
    ed = _parse(end)
    if sd:
        qs = qs.filter(received_at__date__gte=sd)
    if ed:
        qs = qs.filter(received_at__date__lte=ed)

    # totals
    totals = qs.aggregate(total_paid=Sum("amount"))

    # pagination
    from django.core.paginator import Paginator
    page_obj = Paginator(qs, 15).get_page(request.GET.get("page"))

    return render(request, "core/rcpt_payment_list.html", {
        "page_obj": page_obj,
        "payments": page_obj.object_list,
        "q": q, "start": start, "end": end,
        "totals": totals,
    })




from .models import ContactMessage, Employee
from .forms import ContactPublicForm, ContactAdminReplyForm

def contact_form(request):
    # simple rate-limit: last 1 minute from same IP
    ip = request.META.get("REMOTE_ADDR")
    if request.method == "POST":
        form = ContactPublicForm(request.POST)
        if form.is_valid():
            cm = form.save(commit=False)
            cm.ip_address = ip
            cm.user_agent = request.META.get("HTTP_USER_AGENT", "")[:255]
            # (Optional) Very basic rate limiting
            recent = ContactMessage.objects.filter(ip_address=ip, created_at__gte=timezone.now()-timezone.timedelta(minutes=1)).count()
            if recent > 5:
                messages.error(request, "Too many messages. Try again later.")
                return redirect("contact_form")
            cm.save()
            messages.success(request, "Thanks! Your message has been received.")
            return redirect("home")
    else:
        form = ContactPublicForm()
    return render(request, "core/contact_form.html", {"form": form})


def _require_admin_or_staff(request):
    ut = request.session.get("user_type")
    role = request.session.get("emp_role")
    return (ut == "admin") or (ut == "employee" and role in ("receptionist","accountant","superadmin"))

def contact_inbox(request):
    if not _require_admin_or_staff(request):
        messages.warning(request, "Unauthorized.")
        return redirect("employee_login")

    q = (request.GET.get("q") or "").strip()
    status = (request.GET.get("status") or "").strip()
    start = request.GET.get("start") or ""
    end   = request.GET.get("end") or ""

    qs = ContactMessage.objects.all()
    if q:
        qs = qs.filter(
            Q(name__icontains=q) | Q(email__icontains=q) | Q(phone__icontains=q) |
            Q(subject__icontains=q) | Q(message__icontains=q)
        )
    if status:
        qs = qs.filter(status=status)

    # date filter
    from datetime import datetime
    def _p(d):
        try: return datetime.strptime(d, "%Y-%m-%d").date()
        except: return None
    sd, ed = _p(start), _p(end)
    if sd: qs = qs.filter(created_at__date__gte=sd)
    if ed: qs = qs.filter(created_at__date__lte=ed)

    paginator = Paginator(qs, 15)
    page_obj = paginator.get_page(request.GET.get("page"))

    # ✅ স্টেটাস লিস্ট ভিউ থেকে পাঠানো হলো
    statuses = [choice[0] for choice in ContactMessage.STATUS]
    # CSV export
    if request.GET.get("export") == "csv":
        import csv
        resp = HttpResponse(content_type="text/csv")
        resp["Content-Disposition"] = 'attachment; filename="contact_messages.csv"'
        w = csv.writer(resp)
        w.writerow(["Created", "Name", "Email", "Phone", "Subject", "Message", "Status"])
        for x in qs:
            w.writerow([x.created_at.strftime("%Y-%m-%d %H:%M"), x.name, x.email, x.phone, x.subject, x.message.replace("\n"," "), x.status])
        return resp

    return render(request, "core/contact_inbox.html", {
        "page_obj": page_obj,
        "messages_list": page_obj.object_list,
        "q": q, "status": status, "start": start, "end": end,
        "statuses": statuses,   # <-- add this
    })


def contact_view_reply(request, pk):
    if not _require_admin_or_staff(request):
        messages.warning(request, "Unauthorized.")
        return redirect("employee_login")

    obj = get_object_or_404(ContactMessage, pk=pk)

    if request.method == "POST":
        form = ContactAdminReplyForm(request.POST, instance=obj)
        if form.is_valid():
            cm = form.save(commit=False)
            cm.replied_by = Employee.objects.filter(empUID=request.session.get("emp_uid")).first()
            cm.replied_at = timezone.now()
            cm.save()
            messages.success(request, "Updated successfully.")
            return redirect("contact_inbox")
        else:
            messages.error(request, "Please fix the errors below.")
    else:
        form = ContactAdminReplyForm(instance=obj)

    return render(request, "core/contact_view_reply.html", {"obj": obj, "form": form})


def contact_delete(request, pk):
    if not _require_admin_or_staff(request):
        messages.warning(request, "Unauthorized.")
        return redirect("employee_login")
    obj = get_object_or_404(ContactMessage, pk=pk)
    if request.method == "POST":
        obj.delete()
        messages.success(request, "Deleted.")
        return redirect("contact_inbox")
    return render(request, "core/contact_confirm_delete.html", {"obj": obj})


def appointment_inbox(request):
    if not _require_receptionist(request):
        messages.warning(request, "Unauthorized.")
        return redirect("employee_login")

    q = (request.GET.get("q") or "").strip()
    qs = AppointmentRequest.objects.all().order_by("-created_at")
    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(phone__icontains=q) | Q(email__icontains=q))

    page_obj = Paginator(qs, 20).get_page(request.GET.get("page"))
    return render(request, "core/receptionist_appointment_inbox.html", {"page_obj": page_obj})




from .forms import EmployeeProfileForm
def receptionist_profile(request):
    if request.session.get("user_type") != "employee" or request.session.get("emp_role") != "receptionist":
        messages.warning(request, "Unauthorized access!")
        return redirect("employee_login")

    emp_uid = request.session.get("emp_uid")
    receptionist = get_object_or_404(Employee, empUID=emp_uid)

    if request.method == "POST":
        form = EmployeeProfileForm(request.POST, request.FILES, instance=receptionist)
        if form.is_valid():
            form.save()
            messages.success(request, "Profile updated successfully.")
            return redirect("receptionist_profile")
    else:
        form = EmployeeProfileForm(instance=receptionist)

    return render(request, "core/receptionist_profile.html", {
        "form": form,
        "receptionist": receptionist
    })


def receptionist_change_password(request):
    # ✅ correct guard
    if request.session.get("user_type") != "employee" or request.session.get("emp_role") != "receptionist":
        messages.warning(request, "Please login as receptionist.")
        return redirect("employee_login")

    emp_uid = request.session.get("emp_uid")
    receptionist = get_object_or_404(Employee, empUID=emp_uid)

    if request.method == "POST":
        current_password = (request.POST.get("current_password") or "").strip()
        new_password = (request.POST.get("new_password") or "").strip()
        confirm_password = (request.POST.get("confirm_password") or "").strip()

        # ✅ verify current password (hashed)
        if not check_password(current_password, receptionist.empPassword):
            messages.error(request, "Current password is incorrect.")
            return redirect("receptionist_change_password")

        if new_password != confirm_password:
            messages.error(request, "New password and confirm password do not match.")
            return redirect("receptionist_change_password")

        if len(new_password) < 4:
            messages.error(request, "Password must be at least 4 characters long.")
            return redirect("receptionist_change_password")

        receptionist.empPassword = hash_password(new_password)
        receptionist.save(update_fields=["empPassword"])

        messages.success(request, "Password updated successfully.")
        return redirect("receptionist_profile")

    return render(request, "core/receptionist_change_password.html")







#doctor area

# ---------- Guard ----------
def _require_doctor(request):
    return request.session.get("user_type") == "doctor" and bool(request.session.get("doctor_id"))

# ---------- Dashboard ----------
def doctor_dashboard(request):
    if not _require_doctor(request):
        messages.warning(request, "Unauthorized access!")
        return redirect("doctor_login")

    did = request.session["doctor_id"]

    assigned_count  = SimpleBooking.objects.filter(doctor_id=did).count()
    pending_count   = (LabReport.objects
                       .filter(booking__doctor_id=did, status__in=["PENDING", "IN_PROGRESS"])
                       .count())
    completed_count = (LabReport.objects
                       .filter(booking__doctor_id=did, status__in=["COMPLETED", "DELIVERED"])
                       .count())

    return render(request, "core/doctor_dashboard.html", {
        "assigned_count": assigned_count,
        "pending_count": pending_count,
        "completed_count": completed_count,
    })

# ---------- Assigned ----------
def doctor_assigned_tests(request):
    if not _require_doctor(request):
        messages.warning(request, "Unauthorized access!")
        return redirect("doctor_login")

    did = request.session["doctor_id"]
    q = (request.GET.get("q") or "").strip()

    qs = (SimpleBooking.objects
          .select_related("patient")
          .prefetch_related("tests")
          .filter(doctor_id=did)
          .order_by("-created_at"))

    if q:
        qs = qs.filter(Q(patient__ptName__icontains=q) | Q(id__icontains=q) | Q(tests__ltName__icontains=q)).distinct()

    page_obj = Paginator(qs, 15).get_page(request.GET.get("page"))
    return render(request, "core/doctor_assigned_list.html",
                  {"page_obj": page_obj, "bookings": page_obj.object_list, "q": q})

# ---------- Pending ----------
def doctor_pending_tests(request):
    if not _require_doctor(request):
        messages.warning(request, "Unauthorized access!")
        return redirect("doctor_login")

    did = request.session["doctor_id"]
    qs = (LabReport.objects
          .select_related("booking", "booking__patient")
          .filter(booking__doctor_id=did, status__in=["PENDING", "IN_PROGRESS"])
          .order_by("-created_at"))

    page_obj = Paginator(qs, 15).get_page(request.GET.get("page"))
    return render(request, "core/doctor_pending_list.html",
                  {"page_obj": page_obj, "reports": page_obj.object_list})

# ---------- Completed ----------
def doctor_completed_tests(request):
    if not _require_doctor(request):
        messages.warning(request, "Unauthorized access!")
        return redirect("doctor_login")

    did = request.session["doctor_id"]
    qs = (LabReport.objects
          .select_related("booking", "booking__patient")
          .filter(booking__doctor_id=did, status__in=["COMPLETED", "DELIVERED"])
          .order_by("-created_at"))

    page_obj = Paginator(qs, 15).get_page(request.GET.get("page"))
    return render(request, "core/doctor_completed_list.html",
                  {"page_obj": page_obj, "reports": page_obj.object_list})

# ---------- Reports to sign ----------
def doctor_reports_to_sign(request):
    """Same as pending list, just a dedicated route/menu name."""
    return doctor_pending_tests(request)

# ---------- Report detail ----------
def doctor_report_detail(request, report_id):
    if not _require_doctor(request):
        messages.warning(request, "Unauthorized access!")
        return redirect("doctor_login")

    report = get_object_or_404(
        LabReport.objects.select_related("booking", "booking__patient"),
        id=report_id, booking__doctor_id=request.session["doctor_id"]
    )
    return render(request, "core/doctor_report_detail.html", {"report": report})

# ---------- Approve & Sign (POST) ----------
def doctor_report_approve(request, report_id):
    if not _require_doctor(request):
        messages.warning(request, "Unauthorized access!")
        return redirect("doctor_login")

    report = get_object_or_404(
        LabReport.objects.select_related("booking"),
        id=report_id, booking__doctor_id=request.session["doctor_id"]
    )

    if request.method != "POST":
        messages.error(request, "Invalid request.")
        return redirect("doctor_report_detail", report_id=report.id)

    # status transition
    if report.status in ["PENDING", "IN_PROGRESS"]:
        report.status = "COMPLETED"        # চাইলে DELIVERED-ও দিতে পারো
        # report.doctor_signed_at = timezone.now()  # যদি এমন ফিল্ড থাকে
        # report.doctor_note = (request.POST.get("note") or "").strip()  # যদি এমন ফিল্ড থাকে
        report.save(update_fields=["status"])
        messages.success(request, "Report approved & signed.")
    else:
        messages.info(request, f"Report is already {report.status}.")

    return redirect("doctor_pending_tests")




# ---------- Doctor: Invoice List ----------
def doctor_invoice_list(request):
    if not _require_doctor(request):
        from django.contrib import messages
        messages.warning(request, "Unauthorized access!")
        return redirect("doctor_login")

    did = request.session["doctor_id"]

    qs = (Invoice.objects
          .select_related("booking", "booking__patient", "approved_by")
          .filter(booking__doctor_id=did)
          .order_by("-created_at"))

    # filters
    q          = (request.GET.get("q") or "").strip()
    status     = (request.GET.get("status") or "").strip()   # PAID / DUE
    date_from  = request.GET.get("from") or ""
    date_to    = request.GET.get("to") or ""
    page_sizes = [10, 15, 20, 30, 50]  
    page_size  = int(request.GET.get("page_size") or 10)

    if q:
        qs = qs.filter(
            Q(invoice_number__icontains=q) |
            Q(booking__id__icontains=q) |
            Q(patient_name__icontains=q) |
            Q(patient_mobile__icontains=q)
        )
    if status:
        qs = qs.filter(payment_status=status)
    if date_from:
        qs = qs.filter(created_at__date__gte=date_from)
    if date_to:
        qs = qs.filter(created_at__date__lte=date_to)

    # summary
    sums = qs.aggregate(
        total_sum=Sum("total_amount"),
        paid_sum=Sum("paid_amount"),
        due_sum=Sum("due_amount"),
    )

    # export csv (optional)
    if request.GET.get("export") == "csv":
        import csv
        resp = HttpResponse(content_type="text/csv")
        resp["Content-Disposition"] = 'attachment; filename="doctor_invoices.csv"'
        w = csv.writer(resp)
        w.writerow(["Invoice#", "Booking", "Patient", "Mobile", "Total", "Paid", "Due", "Status", "Created"])
        for inv in qs:
            w.writerow([
                inv.invoice_number, inv.booking_id, inv.patient_name, inv.patient_mobile,
                inv.total_amount, inv.paid_amount, inv.due_amount, inv.payment_status,
                inv.created_at.strftime("%Y-%m-%d %H:%M")
            ])
        return resp

    page_obj = Paginator(qs, page_size).get_page(request.GET.get("page"))

    return render(request, "core/doctor_billing_invoice_list.html", {
        "page_obj": page_obj,
        "invoices": page_obj.object_list,
        "q": q, "status": status, "date_from": date_from, "date_to": date_to,
        "page_size": page_size, "page_sizes": page_sizes,
        "sums": sums,
    })

# ---------- Doctor: Invoice Detail (read-only) ----------
def doctor_invoice_detail(request, invoice_id):
    if not _require_doctor(request):
        from django.contrib import messages
        messages.warning(request, "Unauthorized access!")
        return redirect("doctor_login")

    did = request.session["doctor_id"]
    inv = get_object_or_404(
        Invoice.objects.select_related("booking", "booking__patient"),
        id=invoice_id, booking__doctor_id=did
    )
    payments = Payment.objects.filter(invoice=inv).order_by("-received_at")

    return render(request, "core/doctor_billing_invoice_detail.html", {
        "invoice": inv,
        "payments": payments,
    })







from django.shortcuts import render, redirect, get_object_or_404
from .forms import DoctorProfileForm, DoctorPasswordForm


def _get_doctor(request):
    did = request.session.get("doctor_id")
    return get_object_or_404(Doctor, id=did)


def doctor_profile(request):
    if not _require_doctor(request):
        messages.warning(request, "Unauthorized access!")
        return redirect("doctor_login")

    doctor = _get_doctor(request)

    if request.method == "POST":
        form = DoctorProfileForm(request.POST, request.FILES, instance=doctor)
        if form.is_valid():
            form.save()

            # ✅ navbar/name update (যদি session এ দেখাও)
            request.session["user_name"] = doctor.drName

            messages.success(request, "Profile updated successfully.")
            return redirect("doctor_profile")
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = DoctorProfileForm(instance=doctor)

    return render(request, "core/doctor_profile.html", {
        "form": form,
        "doctor": doctor
    })

def doctor_change_password(request):
    if not _require_doctor(request):
        messages.warning(request, "Unauthorized access!")
        return redirect("doctor_login")

    doctor = _get_doctor(request)

    if request.method == "POST":
        form = DoctorPasswordForm(request.POST, doctor=doctor)
        if form.is_valid():
            new_pw = form.cleaned_data["new_password1"]
            doctor.drPassword = hash_password(new_pw)
            doctor.save(update_fields=["drPassword"])
            messages.success(request, "Password changed successfully.")
            return redirect("doctor_profile")
        else:
            messages.error(request, "Please fix the errors below.")
    else:
        form = DoctorPasswordForm(doctor=doctor)

    return render(request, "core/doctor_change_password.html", {
        "form": form,
        "doctor": doctor
    })