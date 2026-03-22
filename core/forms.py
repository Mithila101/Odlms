from django import forms
from .models import Doctor
from django.contrib.auth.hashers import make_password


class DoctorSignupForm(forms.ModelForm):
    drPassword = forms.CharField(widget=forms.PasswordInput)

    class Meta:
        model = Doctor
        fields = [
            "drName", "drGender", "drReligion", "drBloodg", "drAge",
            "drBirthday", "drMobile", "drEmail", "drMaritals",
            "drAddress", "drPassword", "emp"
        ]

    def save(self, commit=True):
        doctor = super().save(commit=False)
        # 🔹 Password hash kore save kora
        doctor.drPassword = make_password(self.cleaned_data["drPassword"])
        if commit:
            doctor.save()
        return doctor





from .models import LabTest

class LabTestForm(forms.ModelForm):
    class Meta:
        model = LabTest
        fields = ["ltName", "ltCode", "ltProdCost", "ltPtCost", "ltCategory", "ltDate"]
        widgets = {
            "ltDate": forms.DateInput(attrs={"type": "date"}),
        }


from django import forms
from .models import TestCategory

class TestCategoryForm(forms.ModelForm):
    class Meta:
        model = TestCategory
        fields = ['tcatName']
        widgets = {
            'tcatName': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter Category Name'}),
        }



from .models import LabInstrument

class LabInstrumentForm(forms.ModelForm):
    class Meta:
        model = LabInstrument
        fields = ["liName", "liCode", "liProdCost", "liPtCost", "empIuid"]  







from datetime import date

class DoctorForm(forms.ModelForm):
    drPassword = forms.CharField(
        widget=forms.PasswordInput(attrs={
            "class": "form-control",
            "autocomplete": "new-password"
        })
    )

    class Meta:
        model = Doctor
        fields = [
            "drName","drGender","drReligion","drBloodg","drBirthday",
            "drMobile","drEmail","drMaritals","drAddress","drPassword","emp"
        ]

    def save(self, commit=True):
        doctor = super().save(commit=False)

        # 🔐 Password hash
        doctor.drPassword = make_password(self.cleaned_data["drPassword"])

        # 🎂 Auto calculate age from birthday
        birthday = self.cleaned_data.get("drBirthday")
        if birthday:
            today = date.today()
            age = today.year - birthday.year - (
                (today.month, today.day) < (birthday.month, birthday.day)
            )
            doctor.drAge = str(max(age, 0))
        else:
            doctor.drAge = None

        if commit:
            doctor.save()
        return doctor



class DoctorProfileForm(forms.ModelForm):
    class Meta:
        model = Doctor
        fields = ["drName", "drMobile", "drEmail", "photo"]
        widgets = {
            "drName": forms.TextInput(attrs={"class": "form-control"}),
            "drMobile": forms.TextInput(attrs={"class": "form-control"}),
            "drEmail": forms.EmailInput(attrs={"class": "form-control"}),
            "photo": forms.ClearableFileInput(attrs={"class": "form-control"}),
        }

class DoctorPasswordForm(forms.Form):
    current_password = forms.CharField(
        widget=forms.PasswordInput(attrs={"class": "form-control"}),
        label="Current Password"
    )
    new_password1 = forms.CharField(
        widget=forms.PasswordInput(attrs={"class": "form-control"}),
        label="New Password"
    )
    new_password2 = forms.CharField(
        widget=forms.PasswordInput(attrs={"class": "form-control"}),
        label="Confirm New Password"
    )

    def __init__(self, *args, doctor=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.doctor = doctor

    def clean_current_password(self):
        cp = self.cleaned_data["current_password"]
        if not self.doctor:
            raise forms.ValidationError("Doctor not found.")
        if not check_password(cp, self.doctor.drPassword):
            raise forms.ValidationError("Current password is incorrect.")
        return cp

    def clean(self):
        cleaned = super().clean()
        p1 = cleaned.get("new_password1")
        p2 = cleaned.get("new_password2")
        if p1 and p2 and p1 != p2:
            self.add_error("new_password2", "Passwords do not match.")
        if p1 and len(p1) < 4:
            self.add_error("new_password1", "Password must be at least 4 characters.")
        return cleaned







from .models import SimpleBooking

class SimpleBookingForm(forms.ModelForm):
    doctor = forms.ModelChoiceField(
        queryset=Doctor.objects.all(),
        required=False,
        widget=forms.Select(attrs={'class': 'form-select form-select-sm'})
    )

    # ✅ ছোট multi-select (height কম), ছোট font/spacing
    tests = forms.ModelMultipleChoiceField(
        queryset=LabTest.objects.all(),
        widget=forms.SelectMultiple(attrs={
            'class': 'form-select form-select-sm compact-select',  # custom class নিচে CSS এ দেয়া আছে
            'multiple': 'multiple',
            'size': '4'  # দৃশ্যমান রো সংখ্যা কমালে বক্স ছোট দেখায়
        })
    )

    appointment_date = forms.DateField(
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control form-control-sm'})
    )
    appointment_time = forms.TimeField(
        widget=forms.TimeInput(attrs={'type': 'time', 'class': 'form-control form-control-sm'})
    )
    payment_method = forms.ChoiceField(
        choices=[("Cash", "Cash"), ("Card", "Card"), ("Bkash", "Bkash"), ("Nagad", "Nagad")],
        widget=forms.Select(attrs={'class': 'form-select form-select-sm'})
    )

    class Meta:
        model = SimpleBooking
        fields = ["doctor", "tests", "appointment_date", "appointment_time", "payment_method"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["tests"].label_from_instance = lambda obj: f"{obj.ltName} (৳{obj.ltPtCost})"





class ReportFilterForm(forms.Form):
    q = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            "class": "form-control",
            "placeholder": "Search by test name..."
        })
    )
    doctor = forms.ModelChoiceField(
        required=False,
        queryset=Doctor.objects.all(),
        widget=forms.Select(attrs={"class": "form-select"})
    )
    status = forms.ChoiceField(
        required=False,
        choices=[("", "All"), ("PENDING", "Pending"), ("COMPLETED", "Completed"), ("DELIVERED", "Delivered")],
        widget=forms.Select(attrs={"class": "form-select"})
    )
    date_from = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={"type": "date", "class": "form-control"})
    )
    date_to = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={"type": "date", "class": "form-control"})
    )        






from .models import LabReport

class ReportUploadForm(forms.ModelForm):
    class Meta:
        model = LabReport
        fields = ["booking", "report_file", "result_note", "status"]
        widgets = {
            "booking": forms.Select(attrs={"class": "form-select"}),
            "report_file": forms.ClearableFileInput(attrs={"class": "form-control"}),
            "result_note": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
            "status": forms.Select(attrs={"class": "form-select"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["report_file"].required = False



#Admin billing
PAYMENT_METHODS = [
    ("CASH", "Cash"),
    ("BKASH", "Bkash"),
    ("NAGAD", "Nagad"),
    ("CARD", "Card / POS"),
    ("BANK", "Bank"),
]

class AdminInvoiceCreateForm(forms.Form):
    booking_id = forms.IntegerField(min_value=1, widget=forms.NumberInput(attrs={
        "class": "form-control", "placeholder": "Booking ID"
    }))
    paid_now = forms.DecimalField(
        required=False, min_value=0, max_digits=10, decimal_places=2,
        widget=forms.NumberInput(attrs={"class": "form-control", "placeholder": "0.00"})
    )
    payment_method = forms.ChoiceField(choices=PAYMENT_METHODS, widget=forms.Select(attrs={"class": "form-select"}))
    reference = forms.CharField(required=False, max_length=100, widget=forms.TextInput(attrs={
        "class": "form-control", "placeholder": "Txn/Ref (optional)"
    }))
    note = forms.CharField(required=False, widget=forms.Textarea(attrs={
        "class": "form-control", "rows": 2, "placeholder": "Note (optional)"
    }))



class InvoiceFilterForm(forms.Form):
    q = forms.CharField(required=False, widget=forms.TextInput(attrs={
        "class": "form-control", "placeholder": "Search (inv no / patient / mobile / booking)"
    }))
    status = forms.ChoiceField(
        required=False,
        choices=[("", "All"), ("PAID", "PAID"), ("DUE", "DUE")],
        widget=forms.Select(attrs={"class": "form-select"})
    )
    date_from = forms.DateField(required=False, widget=forms.DateInput(attrs={
        "class": "form-control", "type": "date"
    }))
    date_to = forms.DateField(required=False, widget=forms.DateInput(attrs={
        "class": "form-control", "type": "date"
    }))
    page_size = forms.ChoiceField(
        required=False,
        choices=[("10","10"), ("20","20"), ("30","30"), ("50","50")],
        widget=forms.Select(attrs={"class": "form-select"})
    )    




class LabReportForm(forms.ModelForm):
    class Meta:
        model = LabReport
        fields = ["booking", "result_note", "report_file", "status"]
        widgets = {
            "booking": forms.Select(attrs={"class": "form-select"}),
            "result_note": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
            "status": forms.Select(attrs={"class": "form-select"}),
            "report_file": forms.ClearableFileInput(attrs={"class": "form-control"}),
        } 


from .models import Employee
from django.core.exceptions import ValidationError


class AdminEmployeeCreateForm(forms.ModelForm):
    # extra fields (model এ নেই)
    password = forms.CharField(
        label="Password",
        widget=forms.PasswordInput(attrs={"class": "form-control", "autocomplete": "new-password"}),
    )
    confirm_password = forms.CharField(
        label="Confirm Password",
        widget=forms.PasswordInput(attrs={"class": "form-control", "autocomplete": "new-password"}),
    )
    joining_date = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={"type": "date", "class": "form-control"})
    )

    class Meta:
        model = Employee
        fields = [
            "empUID", "empName", "empEmail", "empMobile",
            "empRole", "designation", "department", "gender", "joining_date"
        ]
        widgets = {
            "empUID":      forms.TextInput(attrs={"class": "form-control"}),
            "empName":     forms.TextInput(attrs={"class": "form-control"}),
            "empEmail":    forms.EmailInput(attrs={"class": "form-control"}),
            "empMobile":   forms.TextInput(attrs={"class": "form-control"}),
            "empRole":     forms.Select(attrs={"class": "form-select"}, choices=[
                ("receptionist", "Receptionist"),
                ("labtechnician", "Lab Technician"),
                ("accountant", "Accountant"),
                ("superadmin", "Super Admin"),
            ]),
            "designation": forms.TextInput(attrs={"class": "form-control"}),
            "department":  forms.TextInput(attrs={"class": "form-control"}),
            "gender":      forms.Select(attrs={"class": "form-select"}, choices=[
                ("male", "Male"),
                ("female", "Female"),
                ("other", "Other"),
            ]),
        }

    def clean(self):
        data = super().clean()
        pwd = data.get("password")
        cpw = data.get("confirm_password")
        if pwd and cpw and pwd != cpw:
            raise ValidationError("Passwords do not match.")
        return data

    def clean_empUID(self):
        uid = self.cleaned_data["empUID"]
        if Employee.objects.filter(empUID=uid).exists():
            raise ValidationError("This Employee UID is already taken.")
        return uid

    def clean_empEmail(self):
        email = self.cleaned_data["empEmail"]
        if email and Employee.objects.filter(empEmail=email).exists():
            raise ValidationError("This email is already used.")
        return email

    def clean_empMobile(self):
        mobile = self.cleaned_data["empMobile"]
        if mobile and Employee.objects.filter(empMobile=mobile).exists():
            raise ValidationError("This mobile is already used.")
        return mobile
    



class AdminEmployeeUpdateForm(forms.ModelForm):
    # password optional (only if changing)
    new_password = forms.CharField(
        label="New Password", required=False,
        widget=forms.PasswordInput(attrs={"class": "form-control", "autocomplete": "new-password"})
    )
    confirm_password = forms.CharField(
        label="Confirm Password", required=False,
        widget=forms.PasswordInput(attrs={"class": "form-control", "autocomplete": "new-password"})
    )
    joining_date = forms.DateField(
        required=False, widget=forms.DateInput(attrs={"type": "date", "class": "form-control"})
    )

    class Meta:
        model = Employee
        fields = [
            "empUID", "empName", "empEmail", "empMobile",
            "empRole", "designation", "department", "gender", "joining_date",
            # (optional) "is_active" – চাইলে ফর্মে টগল আনতে পারেন
        ]
        widgets = {
            "empUID":      forms.TextInput(attrs={"class": "form-control"}),
            "empName":     forms.TextInput(attrs={"class": "form-control"}),
            "empEmail":    forms.EmailInput(attrs={"class": "form-control"}),
            "empMobile":   forms.TextInput(attrs={"class": "form-control"}),
            "empRole":     forms.Select(attrs={"class": "form-select"}, choices=[
                ("receptionist", "Receptionist"),
                ("labtechnician", "Lab Technician"),
                ("accountant", "Accountant"),
                ("superadmin", "Super Admin"),
            ]),
            "designation": forms.TextInput(attrs={"class": "form-control"}),
            "department":  forms.TextInput(attrs={"class": "form-control"}),
            "gender":      forms.Select(attrs={"class": "form-select"}, choices=[
                ("male", "Male"), ("female", "Female"), ("other", "Other"),
            ]),
        }

    def clean(self):
        data = super().clean()
        p = data.get("new_password")
        c = data.get("confirm_password")
        if p or c:
            if p != c:
                raise ValidationError("New password & confirmation do not match.")
        return data

    def clean_empUID(self):
        uid = self.cleaned_data["empUID"]
        qs = Employee.objects.filter(empUID=uid).exclude(pk=self.instance.pk)
        if qs.exists():
            raise ValidationError("This Employee UID is already taken.")
        return uid

    def clean_empEmail(self):
        email = self.cleaned_data.get("empEmail")
        if email:
            qs = Employee.objects.filter(empEmail=email).exclude(pk=self.instance.pk)
            if qs.exists():
                raise ValidationError("This email is already used.")
        return email

    def clean_empMobile(self):
        mobile = self.cleaned_data.get("empMobile")
        if mobile:
            qs = Employee.objects.filter(empMobile=mobile).exclude(pk=self.instance.pk)
            if qs.exists():
                raise ValidationError("This mobile is already used.")
        return mobile    
    

from .models import Department, Designation
class DepartmentForm(forms.ModelForm):
    class Meta:
        model = Department
        fields = ["deptName", "description"]
        widgets = {
            "deptName": forms.TextInput(attrs={"class": "form-control", "placeholder": "Department name"}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 3, "placeholder": "Optional notes"}),
        }

class DesignationForm(forms.ModelForm):
    class Meta:
        model = Designation
        fields = ["title", "description"]
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-control", "placeholder": "Designation title"}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 3, "placeholder": "Optional notes"}),

        }
    

from .utils import check_password
class AdminProfileForm(forms.ModelForm):
    class Meta:
        model = Employee
        fields = ["empName", "empEmail", "empMobile", "gender", "department", "designation", "joining_date"]
        widgets = {
            "empName": forms.TextInput(attrs={"class": "form-control"}),
            "empEmail": forms.EmailInput(attrs={"class": "form-control"}),
            "empMobile": forms.TextInput(attrs={"class": "form-control"}),
            "gender": forms.Select(attrs={"class": "form-select"}),
            "department": forms.TextInput(attrs={"class": "form-control"}),
            "designation": forms.TextInput(attrs={"class": "form-control"}),
            "joining_date": forms.DateInput(attrs={"class": "form-control", "type": "date"}),
        }

class AdminPasswordForm(forms.Form):
    old_password = forms.CharField(widget=forms.PasswordInput(attrs={"class": "form-control"}))
    new_password1 = forms.CharField(widget=forms.PasswordInput(attrs={"class": "form-control"}))
    new_password2 = forms.CharField(widget=forms.PasswordInput(attrs={"class": "form-control"}))

    def __init__(self, *args, **kwargs):
        self.employee = kwargs.pop("employee", None)
        super().__init__(*args, **kwargs)

    def clean_old_password(self):
        old = self.cleaned_data.get("old_password")
        if not self.employee or not check_password(old, self.employee.empPassword):
            raise forms.ValidationError("Old password does not match.")
        return old

    def clean(self):
        cleaned = super().clean()
        p1 = cleaned.get("new_password1")
        p2 = cleaned.get("new_password2")
        if p1 and p2 and p1 != p2:
            self.add_error("new_password2", "Passwords do not match.")
        return cleaned    
    

from .models import Patient
class AdminProfileForm(forms.ModelForm):
    class Meta:
        model = Employee
        fields = ["empName", "empEmail", "empMobile", "empPhoto"] 





class PatientProfileForm(forms.ModelForm):
    class Meta:
        model = Patient
        fields = [
            "ptName", "ptMobile", "ptEmail", "ptAge",
            "ptGender", "ptMaritalStatus", "ptBloodGroup",
            "ptPhoto",   # NEW
        ]
        widgets = {
            "ptName": forms.TextInput(attrs={"class": "form-control"}),
            "ptMobile": forms.TextInput(attrs={"class": "form-control"}),
            "ptEmail": forms.EmailInput(attrs={"class": "form-control"}),
            "ptAge": forms.NumberInput(attrs={"class": "form-control"}),
            "ptGender": forms.Select(attrs={"class": "form-select"}),
            "ptMaritalStatus": forms.Select(attrs={"class": "form-select"}),
            "ptBloodGroup": forms.Select(attrs={"class": "form-select"}),
            "ptPhoto": forms.ClearableFileInput(attrs={"class": "form-control"}),
        }

class PatientPasswordForm(forms.Form):
    current_password = forms.CharField(widget=forms.PasswordInput(attrs={"class":"form-control"}))
    new_password1    = forms.CharField(widget=forms.PasswordInput(attrs={"class":"form-control"}))
    new_password2    = forms.CharField(widget=forms.PasswordInput(attrs={"class":"form-control"}))

    def __init__(self, *args, **kwargs):
        self.patient = kwargs.pop("patient")
        super().__init__(*args, **kwargs)

    def clean(self):
        cleaned = super().clean()
        cur = cleaned.get("current_password")
        p1  = cleaned.get("new_password1")
        p2  = cleaned.get("new_password2")

        if not check_password(cur, self.patient.ptPassword):
            self.add_error("current_password", "Current password is incorrect.")

        if p1 and len(p1) < 6:
            self.add_error("new_password1", "Password must be at least 6 characters.")

        if p1 != p2:
            self.add_error("new_password2", "Passwords do not match.")

        return cleaned        
    


from django.core.validators import RegexValidator
from datetime import date
from .utils import hash_password 
phone_validator = RegexValidator(r'^\+?\d{10,15}$', "Valid phone required (10-15 digits).")

class PatientRegistrationForm(forms.ModelForm):
    # Extra fields for password input
    password = forms.CharField(
        label="Password",
        widget=forms.PasswordInput(attrs={"class": "form-control"}),
        required=True,
    )
    confirm_password = forms.CharField(
        label="Confirm Password",
        widget=forms.PasswordInput(attrs={"class": "form-control"}),
        required=True,
    )

    class Meta:
        model = Patient
        fields = [
            "ptName",
            "ptGender",
            "ptBirthday",
            "ptMobile",
            "ptEmail",
            "ptBloodGroup",
            "password",
            "confirm_password",
        ]
        widgets = {
            "ptName": forms.TextInput(attrs={"class": "form-control"}),
            "ptGender": forms.Select(attrs={"class": "form-select"}),
            "ptBirthday": forms.DateInput(
                attrs={"type": "date", "class": "form-control"}
            ),
            "ptMobile": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "+8801XXXXXXXXX",
                }
            ),
            "ptEmail": forms.EmailInput(attrs={"class": "form-control"}),
            "ptBloodGroup": forms.Select(attrs={"class": "form-select"}),
        }

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        confirm_password = cleaned_data.get("confirm_password")

        # Password match check
        if password and confirm_password and password != confirm_password:
            self.add_error("confirm_password", "Passwords do not match!")

        return cleaned_data

    def save(self, commit=True):
        """Save patient with hashed password and auto-age calculation"""
        patient = super().save(commit=False)

        # ✅ Password hashing
        patient.ptPassword = hash_password(self.cleaned_data["password"])

        # ✅ Auto-calculate age from birthday
        bday = self.cleaned_data.get("ptBirthday")
        if bday:
            today = date.today()
            age = today.year - bday.year - (
                (today.month, today.day) < (bday.month, bday.day)
            )
            patient.ptAge = max(age, 0)
        else:
            patient.ptAge = 0

        if commit:
            patient.save()
        return patient
    

from django.utils import timezone
PAYMENT_CHOICES = [
    ("CASH", "Cash"),
    ("BKASH", "bKash"),
    ("NAGAD", "Nagad"),
    ("CARD", "Card"),
    ("OTHER", "Other"),
]

class ReceptionBookingForm(forms.ModelForm):
    patient = forms.ModelChoiceField(
        queryset=Patient.objects.order_by("ptName"),
        label="Patient",
        widget=forms.Select(attrs={"class": "form-select"})
    )
    doctor = forms.ModelChoiceField(
        queryset=Doctor.objects.order_by("drName"),
        required=False,
        label="Doctor",
        widget=forms.Select(attrs={"class": "form-select"})
    )

    class Meta:
        model = SimpleBooking
        fields = [
            "patient", "doctor", "tests",
            "appointment_date", "appointment_time",
            "payment_method", "remarks",
        ]
        widgets = {
            "tests": forms.CheckboxSelectMultiple(attrs={"class": "form-check-input"}),
            "appointment_date": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
            "appointment_time": forms.TimeInput(attrs={"type": "time", "class": "form-control"}),
            "payment_method": forms.Select(attrs={"class": "form-select"}),
            "remarks": forms.Textarea(attrs={"rows": 2, "class": "form-control"}),
        }
        labels = {
            "tests": "Select Tests",
            "appointment_date": "Appointment Date",
            "appointment_time": "Appointment Time",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # টেস্টগুলোর পাশে দাম দেখানোর জন্য choice label টিউন করি
        self.fields["tests"].queryset = LabTest.objects.order_by("ltName")
        self.fields["tests"].label_from_instance = lambda obj: f"{obj.ltName} (৳ {obj.ltPtCost})"



class ReceptionPaymentLookupForm(forms.Form):
    invoice_number = forms.CharField(required=False, label="Invoice #")
    patient_mobile = forms.CharField(required=False, label="Patient Mobile")

    def clean(self):
        data = super().clean()
        if not data.get("invoice_number") and not data.get("patient_mobile"):
            raise forms.ValidationError("Please enter Invoice # or Patient Mobile.")
        return data


class ReceptionPaymentForm(forms.Form):
    amount = forms.DecimalField(max_digits=10, decimal_places=2, min_value=0.01, label="Pay Now (৳)")
    method = forms.ChoiceField(choices=PAYMENT_METHODS, label="Method")
    reference = forms.CharField(required=False, label="Reference / Txn ID")
    note = forms.CharField(required=False, widget=forms.Textarea(attrs={"rows": 2}), label="Note")




from .models import ContactMessage

class ContactPublicForm(forms.ModelForm):
    # honeypot
    website = forms.CharField(required=False, widget=forms.HiddenInput())

    class Meta:
        model = ContactMessage
        fields = ["name", "email", "phone", "subject", "message"]
        widgets = {
            "message": forms.Textarea(attrs={"rows": 4}),
        }

    def clean(self):
        data = super().clean()
        if data.get("website"):  # bot filled honeypot
            raise forms.ValidationError("Suspicious activity detected.")
        if not data.get("email") and not data.get("phone"):
            raise forms.ValidationError("Provide at least an email or phone.")
        return data


class ContactAdminReplyForm(forms.ModelForm):
    class Meta:
        model = ContactMessage
        fields = ["status", "internal_note"]
        widgets = {"internal_note": forms.Textarea(attrs={"rows": 3})}



from .models import AppointmentRequest

class AppointmentRequestForm(forms.ModelForm):
    preferred_datetime = forms.DateTimeField(
        widget=forms.DateTimeInput(attrs={"type": "datetime-local"})
    )
    doctor = forms.ModelChoiceField(
        queryset=Doctor.objects.all(), required=False, empty_label="Select Doctor"
    )

    class Meta:
        model = AppointmentRequest
        fields = ["name", "email", "phone", "preferred_datetime", "department", "doctor", "message"]                    






class EmployeeProfileForm(forms.ModelForm):
    class Meta:
        model = Employee
        fields = ["empName","empMobile","empEmail","gender","department","designation","photo"]
        widgets = {
            "empName": forms.TextInput(attrs={"class":"form-control"}),
            "empMobile": forms.TextInput(attrs={"class":"form-control"}),
            "empEmail": forms.EmailInput(attrs={"class":"form-control"}),
            "gender": forms.Select(attrs={"class":"form-select"}),
            "department": forms.Select(attrs={"class":"form-select"}),
            "designation": forms.Select(attrs={"class":"form-select"}),
            "photo": forms.ClearableFileInput(attrs={"class":"form-control"}),
        }



class LabTechProfileForm(forms.ModelForm):
    class Meta:
        model = Employee
        fields = ["empName", "empMobile", "empEmail", "gender", "photo"]  # ✅ photo field
        widgets = {
            "empName": forms.TextInput(attrs={"class": "form-control"}),
            "empMobile": forms.TextInput(attrs={"class": "form-control"}),
            "empEmail": forms.EmailInput(attrs={"class": "form-control"}),
            "gender": forms.Select(attrs={"class": "form-select"}),
            "photo": forms.ClearableFileInput(attrs={"class": "form-control"}),
        }

class LabTechPasswordForm(forms.Form):
    current_password = forms.CharField(
        widget=forms.PasswordInput(attrs={"class": "form-control"}),
        label="Current Password"
    )
    new_password1 = forms.CharField(
        widget=forms.PasswordInput(attrs={"class": "form-control"}),
        label="New Password"
    )
    new_password2 = forms.CharField(
        widget=forms.PasswordInput(attrs={"class": "form-control"}),
        label="Confirm New Password"
    )

    def __init__(self, *args, employee=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.employee = employee

    def clean_current_password(self):
        cur = self.cleaned_data["current_password"]
        # ✅ employee.empPassword hash match
        if not check_password(cur, self.employee.empPassword):
            raise ValidationError("Current password is incorrect.")
        return cur

    def clean(self):
        cleaned = super().clean()
        p1 = cleaned.get("new_password1")
        p2 = cleaned.get("new_password2")
        if p1 and p2 and p1 != p2:
            raise ValidationError("New password and confirm password do not match.")
        if p1 and len(p1) < 4:
            raise ValidationError("Password must be at least 4 characters.")
        return cleaned
    






class AdminPatientCreateForm(forms.ModelForm):
    password = forms.CharField(
        label="Password",
        widget=forms.PasswordInput(attrs={"class": "form-control"}),
        required=True
    )
    confirm_password = forms.CharField(
        label="Confirm Password",
        widget=forms.PasswordInput(attrs={"class": "form-control"}),
        required=True
    )

    class Meta:
        model = Patient
        fields = [
            "ptName", "ptGender", "ptBirthday", "ptMobile", "ptEmail",
            "ptBloodGroup", "ptMaritalStatus", "ptPhoto",
            "password", "confirm_password"
        ]
        widgets = {
            "ptName": forms.TextInput(attrs={"class": "form-control"}),
            "ptGender": forms.Select(attrs={"class": "form-select"}),
            "ptBirthday": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
            "ptMobile": forms.TextInput(attrs={"class": "form-control", "placeholder": "+8801XXXXXXXXX"}),
            "ptEmail": forms.EmailInput(attrs={"class": "form-control"}),
            "ptBloodGroup": forms.Select(attrs={"class": "form-select"}),
            "ptMaritalStatus": forms.Select(attrs={"class": "form-select"}),
            "ptPhoto": forms.ClearableFileInput(attrs={"class": "form-control"}),
        }

    def clean(self):
        cleaned = super().clean()
        p1 = cleaned.get("password")
        p2 = cleaned.get("confirm_password")
        if p1 and p2 and p1 != p2:
            self.add_error("confirm_password", "Passwords do not match.")
        return cleaned

    def save(self, commit=True):
        patient = super().save(commit=False)

        # ✅ password hash
        patient.ptPassword = make_password(self.cleaned_data["password"])

        # ✅ auto age calculate
        bday = self.cleaned_data.get("ptBirthday")
        if bday:
            today = date.today()
            patient.ptAge = today.year - bday.year - ((today.month, today.day) < (bday.month, bday.day))
        else:
            patient.ptAge = 0

        if commit:
            patient.save()
        return patient






from .models import SiteSettings

class SiteSettingsForm(forms.ModelForm):
    class Meta:
        model = SiteSettings
        fields = [
            "lab_name","lab_address","lab_phone","lab_email","logo",
            "currency_symbol",
            "invoice_prefix","vat_percent","allow_partial_payment",
            "enable_cash","enable_bkash","enable_nagad","enable_card","enable_bank",
            "slot_minutes","max_bookings_per_day",
            "doctor_sign_required","report_disclaimer",
        ]
        widgets = {
            "lab_name": forms.TextInput(attrs={"class":"form-control"}),
            "lab_address": forms.Textarea(attrs={"class":"form-control","rows":3}),
            "lab_phone": forms.TextInput(attrs={"class":"form-control"}),
            "lab_email": forms.EmailInput(attrs={"class":"form-control"}),
            "logo": forms.ClearableFileInput(attrs={"class":"form-control"}),

            "currency_symbol": forms.TextInput(attrs={"class":"form-control"}),

            "invoice_prefix": forms.TextInput(attrs={"class":"form-control"}),
            "vat_percent": forms.NumberInput(attrs={"class":"form-control","step":"0.01"}),

            "slot_minutes": forms.NumberInput(attrs={"class":"form-control","min":"5"}),
            "max_bookings_per_day": forms.NumberInput(attrs={"class":"form-control","min":"1"}),

            "report_disclaimer": forms.Textarea(attrs={"class":"form-control","rows":3}),
        }