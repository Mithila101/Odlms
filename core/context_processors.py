def admin_nav_context(request):
    from .models import Employee

    admin_emp = None
    if request.session.get("user_type") == "admin":
        uid = request.session.get("emp_uid")
        if uid:
            admin_emp = Employee.objects.filter(empUID=uid, empRole="admin").first()
    return {"admin_emp": admin_emp}


def current_patient(request):
    from .models import Patient
    """Navbar/লেআউটের জন্য লগইন করা patient অবজেক্ট (বা None) পাঠায়।"""
    if request.session.get("user_type") == "patient":
        pt_id = request.session.get("pt_id")
        if pt_id:
            try:
                pt = Patient.objects.get(id=pt_id)
                return {"current_patient": pt}
            except Patient.DoesNotExist:
                pass
    return {"current_patient": None}




def receptionist_context(request):
    from .models import Employee
    """
    Logged-in receptionist info (for navbar/avatar etc.)
    Available in ALL templates.
    """
    emp_uid = request.session.get("emp_uid")
    user_type = request.session.get("user_type")
    emp_role = request.session.get("emp_role")

    receptionist_emp = None

    if user_type == "employee" and emp_role == "receptionist" and emp_uid:
        receptionist_emp = Employee.objects.filter(empUID=emp_uid).first()

    return {
        "receptionist_emp": receptionist_emp
    }


def labtechnician_context(request):
    from .models import Employee

    labtech_emp = None
    emp_uid = request.session.get("emp_uid")
    user_type = request.session.get("user_type")
    emp_role = request.session.get("emp_role")

    if user_type == "employee" and emp_role == "labtechnician" and emp_uid:
        labtech_emp = Employee.objects.filter(empUID=emp_uid).first()

    return {"labtech_emp": labtech_emp}


def doctor_context(request):
    from .models import Doctor
    doc = None
    if request.session.get("user_type") == "doctor":
        did = request.session.get("doctor_id")
        if did:
            doc = Doctor.objects.filter(id=did).first()
    return {"current_doctor": doc}