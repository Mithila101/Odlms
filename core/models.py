from django.db import models
from django.utils import timezone
from decimal import Decimal
from django.db.models import Sum

class Employee(models.Model):
    GENDER_CHOICES = (
        ("Male", "Male"),
        ("Female", "Female"),
        ("Other", "Other"),
    )



    ROLE_CHOICES = (
        ("superadmin", "Super Admin"),
        ("receptionist", "Receptionist"),
        ("labtechnician", "Lab Technician"),
        ("accountant", "Accountant"),
    )

    empUID = models.CharField(max_length=100, unique=True)
    empName = models.CharField(max_length=200)
    empEmail = models.EmailField(unique=True)
    empMobile = models.CharField(max_length=20, unique=True)
    empPassword = models.CharField(max_length=255)  # bcrypt hashed
    empRole = models.CharField(max_length=50, default="employee")  # "admin"/"employee"
    created_at = models.DateTimeField(auto_now_add=True)

    # 🔹 New fields
    designation = models.CharField(max_length=100, null=True, blank=True)
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES, null=True, blank=True)
    department = models.CharField(max_length=100, null=True, blank=True)
    empPhoto = models.ImageField(upload_to="employees/", null=True, blank=True)
    joining_date = models.DateField(null=True, blank=True)
    photo = models.ImageField(
        upload_to="employee_photos/",
        blank=True,
        null=True
    )


    is_active = models.BooleanField(default=True)
    deactivated_at = models.DateTimeField(null=True, blank=True)

    def deactivate(self):
        self.is_active = False
        self.deactivated_at = timezone.now()
        self.save(update_fields=["is_active", "deactivated_at"])

    def activate(self):
        self.is_active = True
        self.deactivated_at = None
        self.save(update_fields=["is_active", "deactivated_at"])

    def __str__(self):
        return f"{self.empName} ({self.empRole})"


class Patient(models.Model):
    GENDER_CHOICES = (
        ("Male", "Male"),
        ("Female", "Female"),
        ("Other", "Other"),
    )

    MARITAL_CHOICES = (
        ("Single", "Single"),
        ("Married", "Married"),
        ("Divorced", "Divorced"),
        ("Widowed", "Widowed"),
    )

    BLOOD_CHOICES = (
        ("A+", "A+"), ("A-", "A-"),
        ("B+", "B+"), ("B-", "B-"),
        ("AB+", "AB+"), ("AB-", "AB-"),
        ("O+", "O+"), ("O-", "O-"),
    )

    ptName = models.CharField(max_length=200)
    ptMobile = models.CharField(max_length=20, unique=True)
    ptEmail = models.EmailField(blank=True, null=True)
    ptAge = models.IntegerField()


    ptGender = models.CharField(max_length=10, choices=GENDER_CHOICES, null=True, blank=True)
    ptMaritalStatus = models.CharField(max_length=10, choices=MARITAL_CHOICES, null=True, blank=True)
    ptBloodGroup = models.CharField(max_length=5, choices=BLOOD_CHOICES, null=True, blank=True)
    ptBirthday = models.DateField(null=True, blank=True)
    ptPhoto = models.ImageField(upload_to="patients/photos/", blank=True, null=True)

    ptPassword = models.CharField(max_length=255)  # bcrypt hashed
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.ptName
    

    @property
    def photo_url(self):
        if self.ptPhoto:
            return self.ptPhoto.url
        return "/static/img/avatar-patient.png"




class Doctor(models.Model):
    drName = models.CharField(max_length=255)
    drGender = models.CharField(max_length=10, null=True, blank=True)
    drReligion = models.CharField(max_length=11, null=True, blank=True)
    drBloodg = models.CharField(max_length=5, null=True, blank=True)
    drAge = models.CharField(max_length=3, null=True, blank=True)
    drBirthday = models.DateField(null=True, blank=True)
    drMobile = models.CharField(max_length=15, unique=True)
    drEmail = models.EmailField(unique=True)
    drMaritals = models.CharField(max_length=10, null=True, blank=True)
    drAddress = models.CharField(max_length=255, null=True, blank=True)
    drPassword = models.CharField(max_length=255)   # bcrypt hashed
    drcreated_at = models.DateTimeField(auto_now_add=True)

    # 🔹 Link with Employee
    emp = models.ForeignKey("Employee", on_delete=models.CASCADE)

    photo = models.ImageField(upload_to="doctors/", null=True, blank=True)

    @property
    def photo_url(self):
        if self.photo:
            return self.photo.url
        return "/static/img/avatar-doctor.png"


    def __str__(self):
        return self.drName



# Test Category
class TestCategory(models.Model):
    tcatID = models.AutoField(primary_key=True)
    tcatName = models.CharField(max_length=255)
    created_at = models.DateTimeField(default=timezone.now)
   
    empUID = models.ForeignKey(Employee, to_field="empUID", on_delete=models.SET_NULL, null=True, blank=True)

    def __str__(self):
        return self.tcatName


# Lab Tests
class LabTest(models.Model):
    ltID = models.AutoField(primary_key=True)
    ltName = models.CharField(max_length=255)
    ltCode = models.CharField(max_length=255)
    ltProdCost = models.IntegerField()
    ltPtCost = models.IntegerField()
    ltCategory = models.ForeignKey(TestCategory, on_delete=models.CASCADE)
    ltDate = models.DateField()
    created_at = models.DateTimeField(default=timezone.now)
    empUID = models.ForeignKey(Employee, to_field="empUID", on_delete=models.SET_NULL, null=True, blank=True)

    def __str__(self):
        return f"{self.ltName} ({self.ltCode})"




class LabInstrument(models.Model):
    liName = models.CharField(max_length=255)
    liCode = models.CharField(max_length=255, unique=True)
    liProdCost = models.IntegerField()
    liPtCost = models.IntegerField()
    created_at = models.DateTimeField(default=timezone.now)
    empIuid = models.IntegerField()  

    def __str__(self):
        return self.liName     
    





class SimpleBooking(models.Model):
    STATUS_CHOICES = [
        ("PENDING", "Pending"),
        ("APPROVED", "Approved"),
        ("COMPLETED", "Completed"),
        ("CANCELLED", "Cancelled"),
    ]

    SAMPLE_STATUS = [
        ("PENDING", "Pending approval"),
        ("APPROVED", "Approved for collection"),
        ("REJECTED", "Rejected"),
        ("COLLECTED", "Sample collected"),
    ]

    patient = models.ForeignKey("Patient", on_delete=models.CASCADE)
    doctor = models.ForeignKey("Doctor", on_delete=models.SET_NULL, null=True, blank=True)
    tests = models.ManyToManyField("LabTest")

    appointment_date = models.DateField()
    appointment_time = models.TimeField()
    payment_method = models.CharField(max_length=50)
    remarks = models.TextField(null=True, blank=True)
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default="PENDING")
    created_at = models.DateTimeField(default=timezone.now)

    # 🧪 Sample workflow fields
    sample_status = models.CharField(
        max_length=20, choices=SAMPLE_STATUS, default="PENDING"
    )
    sample_note = models.TextField(null=True, blank=True)
    sample_code = models.CharField(max_length=50, null=True, blank=True, unique=True)
    sample_collected_at = models.DateTimeField(null=True, blank=True)
    sample_approved_at = models.DateTimeField(null=True, blank=True)
    sample_approved_by = models.ForeignKey(
        "Employee",
        to_field="empUID",
        db_column="sampleApprovedBy",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="approved_samples",
    )

    def __str__(self):
        return f"Booking #{self.id} - {self.patient.ptName}"

    # ---------- Sample approval workflow ----------
    def approve_sample(self, emp_uid, note=""):
        """Mark booking as approved by technician."""
        self.sample_status = "APPROVED"
        self.sample_approved_by_id = emp_uid
        self.sample_approved_at = timezone.now()
        if note:
            self.sample_note = (self.sample_note or "") + f"\n[APPROVED] {note}"
        if not self.sample_code:
            self.sample_code = f"S{self.id:06d}"
        self.save(update_fields=[
            "sample_status",
            "sample_approved_by",
            "sample_approved_at",
            "sample_note",
            "sample_code"
        ])

    def reject_sample(self, emp_uid, note=""):
        """Reject a booking for sample collection."""
        self.sample_status = "REJECTED"
        if note:
            self.sample_note = (self.sample_note or "") + f"\n[REJECTED] {note}"
        self.save(update_fields=["sample_status", "sample_note"])

    def mark_collected(self, note=""):
        """Mark that sample has been collected."""
        self.sample_status = "COLLECTED"
        self.sample_collected_at = timezone.now()
        if note:
            self.sample_note = (self.sample_note or "") + f"\n[COLLECTED] {note}"
        self.save(update_fields=["sample_status", "sample_collected_at", "sample_note"])

# 🧾 Invoice Table (Separate)
class Invoice(models.Model):
    PAYMENT_STATUS = [
        ("PAID", "Paid"),
        ("DUE", "Due"),
    ]

    booking = models.OneToOneField(SimpleBooking, on_delete=models.CASCADE, related_name="invoice")
    invoice_number = models.CharField(max_length=30, unique=True)
    patient_name = models.CharField(max_length=200)
    patient_mobile = models.CharField(max_length=20)
    patient_email = models.EmailField(null=True, blank=True)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    paid_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    due_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    payment_status = models.CharField(max_length=10, choices=PAYMENT_STATUS, default="DUE")
    created_at = models.DateTimeField(default=timezone.now)
    approved_by = models.ForeignKey("Employee", on_delete=models.SET_NULL, null=True, blank=True)

    def __str__(self):
        return f"Invoice {self.invoice_number}"

    def update_due(self):
        self.due_amount = self.total_amount - self.paid_amount
        self.payment_status = "PAID" if self.due_amount <= 0 else "DUE"
        self.save()





class Payment(models.Model):
    METHOD = (("Cash","Cash"),("Bkash","Bkash"),("Nagad","Nagad"),("Card","Card"))
    TYPE   = (("RECEIVE","RECEIVE"),("REFUND","REFUND"))

    invoice = models.ForeignKey("Invoice", on_delete=models.CASCADE, related_name="payments")
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    method = models.CharField(max_length=20, choices=METHOD)
    type   = models.CharField(max_length=10, choices=TYPE, default="RECEIVE")
    note   = models.TextField(blank=True, null=True)
    received_at = models.DateTimeField(auto_now_add=True)
    reference = models.CharField(max_length=64, blank=True, null=True)     # ট্রানজ্যাকশন/চেক নম্বর
    received_by = models.ForeignKey("Employee", null=True, blank=True, on_delete=models.SET_NULL)


    class Meta:
        ordering = ["-received_at"]

    def __str__(self):
        sign = "-" if self.type == "REFUND" else ""
        return f"{self.method} {sign}{self.amount} on {self.received_at:%Y-%m-%d}"

# 🔸 Helper: Invoice টেবিলের টোটাল Paid/ Due আবার ক্যাল্কুলেট করে সেভ করবে
def recompute_invoice_totals(invoice: "Invoice"):
    recv = invoice.payments.filter(type="RECEIVE").aggregate(s=Sum("amount"))["s"] or Decimal("0")
    refd = invoice.payments.filter(type="REFUND").aggregate(s=Sum("amount"))["s"] or Decimal("0")
    invoice.paid_amount = (recv - refd)
    invoice.update_due()   # তোমার Invoice.update_due() due_amount + payment_status সেট করে দেয়        









        
class LabReport(models.Model):
    STATUS_CHOICES = (
        ("PENDING", "Pending"),
        ("COMPLETED", "Completed"),
        ("DELIVERED", "Delivered"),
    )

    # কোন বুকিংয়ের রিপোর্ট
    booking = models.ForeignKey("SimpleBooking", on_delete=models.CASCADE, related_name="reports")

    # কে আপলোড করেছে (Employee.empUID কে FK হিসেবে ব্যবহার)
    uploaded_by = models.ForeignKey(
        "Employee",
        to_field="empUID",          # Employee.empUID রেফারেন্স
        db_column="empUID",         # টেবিলে কলামের নাম
        on_delete=models.SET_NULL,  # এমপ্লয়ি মুছে গেলে রিপোর্ট থাকবে, আপলোডার null হবে
        null=True, blank=True,
        related_name="uploaded_reports",
    )

    report_file = models.FileField(upload_to="lab_reports/", blank=True, null=True)  # PDF/ইমেজ ইত্যাদি
    result_note = models.TextField(blank=True, null=True)                            # টেক্সট রিপোর্ট (ঐচ্ছিক)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="PENDING")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


     # ✅ Doctor sign/approve metadata
    doctor_signed_at = models.DateTimeField(null=True, blank=True)
    doctor_signed_by = models.ForeignKey(
        "Doctor", null=True, blank=True, on_delete=models.SET_NULL,
        related_name="signed_reports"
    )
    doctor_note = models.TextField(null=True, blank=True)

    def sign_by_doctor(self, doctor, note=""):
        self.doctor_signed_by = doctor
        self.doctor_signed_at = timezone.now()
        if note:
            self.doctor_note = (self.doctor_note or "") + (f"\n{note}" if self.doctor_note else note)
        # সাইন দিলে অন্তত COMPLETED করে দিই (তোমার ইচ্ছায় DELIVERED-ও করতে পারো)
        if self.status in ("PENDING", "IN_PROGRESS"):
            self.status = "COMPLETED"
        self.save(update_fields=["doctor_signed_by", "doctor_signed_at", "doctor_note", "status"])

    def __str__(self):
        return f"Report #{self.id} for Booking {self.booking_id}"
    




class Department(models.Model):
    deptName = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    def __str__(self):
        return self.deptName

class Designation(models.Model):
    title = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    def __str__(self):
        return self.title
    




class ContactMessage(models.Model):
    STATUS = (
        ("NEW", "New"),
        ("IN_REVIEW", "In Review"),
        ("RESOLVED", "Resolved"),
        ("REJECTED", "Rejected"),
    )
    name = models.CharField(max_length=120)
    email = models.EmailField(blank=True, null=True)
    phone = models.CharField(max_length=30, blank=True, null=True)
    subject = models.CharField(max_length=200)
    message = models.TextField()

    status = models.CharField(max_length=12, choices=STATUS, default="NEW")
    internal_note = models.TextField(blank=True, null=True)

    replied_by = models.ForeignKey(
        "Employee", to_field="empUID", db_column="repliedBy",
        on_delete=models.SET_NULL, null=True, blank=True, related_name="contact_replies"
    )
    replied_at = models.DateTimeField(null=True, blank=True)

    # spam control / meta
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=255, blank=True, null=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"[{self.status}] {self.subject} - {self.name}"




class AppointmentRequest(models.Model):
    STATUS_CHOICES = [
        ("NEW", "New"),
        ("IN_REVIEW", "In review"),
        ("CONFIRMED", "Confirmed"),
        ("REJECTED", "Rejected"),
    ]

    # যদি Patient সেশনে থাকে, লিঙ্ক করে নেব—নাহলে null
    patient = models.ForeignKey("Patient", null=True, blank=True, on_delete=models.SET_NULL)

    name       = models.CharField(max_length=120)
    email      = models.EmailField()
    phone      = models.CharField(max_length=20)
    department = models.CharField(max_length=120, blank=True)  # বা Department FK থাকলে সেটাও দিতে পারো
    doctor     = models.ForeignKey("Doctor", null=True, blank=True, on_delete=models.SET_NULL)

    preferred_datetime = models.DateTimeField()
    message    = models.TextField(blank=True)

    status     = models.CharField(max_length=20, choices=STATUS_CHOICES, default="NEW")
    source     = models.CharField(max_length=30, default="home")  # ট্র্যাকিংয়ের জন্য
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"{self.name} ({self.phone}) - {self.preferred_datetime:%Y-%m-%d %H:%M}"





class SiteSettings(models.Model):
    # ---------- Lab / Company ----------
    lab_name = models.CharField(max_length=200, default="ODLMS Lab")
    lab_address = models.TextField(blank=True, default="")
    lab_phone = models.CharField(max_length=30, blank=True, default="")
    lab_email = models.EmailField(blank=True, default="")
    logo = models.ImageField(upload_to="settings/", null=True, blank=True)

    currency_symbol = models.CharField(max_length=5, default="৳")

    # ---------- Billing / Invoice ----------
    invoice_prefix = models.CharField(max_length=20, default="INV")
    vat_percent = models.DecimalField(max_digits=5, decimal_places=2, default=0)

    allow_partial_payment = models.BooleanField(default=True)

    enable_cash  = models.BooleanField(default=True)
    enable_bkash = models.BooleanField(default=True)
    enable_nagad = models.BooleanField(default=True)
    enable_card  = models.BooleanField(default=True)
    enable_bank  = models.BooleanField(default=False)

    # ---------- Booking / Appointment ----------
    slot_minutes = models.PositiveIntegerField(default=15)
    max_bookings_per_day = models.PositiveIntegerField(default=200)

    # ---------- Reports ----------
    doctor_sign_required = models.BooleanField(default=True)
    report_disclaimer = models.TextField(blank=True, default="")

    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return "Site Settings"