from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from .models import Doctor, Appointment, Profile, Patient, DoctorLeave
import joblib
import os
from django.contrib import messages

def index(request):
    return render(request, 'index.html')

def home(request):
    return render(request, 'home.html')

def register_doctor(request):
    if request.method == 'POST':
        u = request.POST.get('username')
        p = request.POST.get('password')
        e = request.POST.get('email')
        name = request.POST.get('name')
        contact = request.POST.get('contact')
        gender = request.POST.get('gender')
        spec = request.POST.get('specialization')
        exp = request.POST.get('experience')
        dept = request.POST.get('department')
        room = request.POST.get('room_cabin')
        
        if User.objects.filter(username=u).exists():
            messages.error(request, "Username already exists")
            return render(request, 'register_doctor.html')
            
        user = User.objects.create_user(username=u, password=p, email=e)
        Profile.objects.create(user=user, user_type='DOCTOR')
        Doctor.objects.create(
            user=user, 
            name=name, 
            contact=contact,
            gender=gender,
            specialization=spec, 
            experience=exp,
            department=dept,
            room_cabin=room
        )
        
        login(request, user)
        return redirect('doctor_dashboard')
        
    return render(request, 'register_doctor.html')

def register_patient(request):
    if request.method == 'POST':
        u = request.POST.get('username')
        p = request.POST.get('password')
        e = request.POST.get('email')
        full_name = request.POST.get('full_name')
        contact = request.POST.get('contact')
        age = request.POST.get('age')
        gender = request.POST.get('gender')
        
        if User.objects.filter(username=u).exists():
            messages.error(request, "Username already exists")
            return render(request, 'register.html')
            
        user = User.objects.create_user(username=u, password=p, email=e)
        Profile.objects.create(user=user, user_type='PATIENT')
        Patient.objects.create(
            user=user, 
            full_name=full_name,
            contact=contact,
            age=age, 
            gender=gender
        )
        
        login(request, user)
        return redirect('patient_dashboard')
        
    return render(request, 'register.html')


def login_view(request):
    if request.method == 'POST':
        u = request.POST.get('username')
        p = request.POST.get('password')
        user = authenticate(username=u, password=p)
        if user:
            login(request, user)
            try:
                profile = Profile.objects.get(user=user)
                if profile.user_type == 'ADMIN':
                    return redirect('admin_dashboard')
                elif profile.user_type == 'DOCTOR':
                    return redirect('doctor_dashboard')
                else:
                    return redirect('patient_dashboard')
            except Profile.DoesNotExist:
                # If user is superuser but has no profile, treat as Admin
                if user.is_superuser:
                    Profile.objects.create(user=user, user_type='ADMIN')
                    return redirect('admin_dashboard')
                return redirect('index')
        else:
            messages.error(request, "Invalid credentials")
    return render(request, 'login.html')

def logout_view(request):
    logout(request)
    return redirect('index')

@login_required
def admin_dashboard(request):
    if not Profile.objects.filter(user=request.user, user_type='ADMIN').exists():
        return redirect('index')
    doctors = Doctor.objects.all()
    appointments = Appointment.objects.all().order_by('-appointment_date')
    patients = Patient.objects.all()
    return render(request, 'dashboard_admin.html', {
        'doctors': doctors,
        'appointments': appointments,
        'patients': patients
    })

@login_required
def doctor_dashboard(request):
    if not Profile.objects.filter(user=request.user, user_type='DOCTOR').exists():
        return redirect('index')
    doctor = get_object_or_404(Doctor, user=request.user)
    appointments = Appointment.objects.filter(doctor=doctor).order_by('-appointment_date')
    leaves = DoctorLeave.objects.filter(doctor=doctor)
    return render(request, 'dashboard_doctor.html', {
        'doctor': doctor,
        'appointments': appointments,
        'leaves': leaves
    })

@login_required
def patient_dashboard(request):
    if not Profile.objects.filter(user=request.user, user_type='PATIENT').exists():
        return redirect('index')
    patient = get_object_or_404(Patient, user=request.user)
    appointments = Appointment.objects.filter(patient=patient).order_by('-appointment_date')
    dept = request.GET.get('dept')
    if dept:
        doctors = Doctor.objects.filter(department__icontains=dept)
    else:
        doctors = Doctor.objects.all()
    
    return render(request, 'dashboard_patient.html', {
        'patient': patient,
        'appointments': appointments,
        'doctors': doctors
    })

@login_required
def book_appointment(request):
    if request.method == 'POST':
        doctor_id = request.POST.get('doctor')
        date = request.POST.get('date')
        msg = request.POST.get('message')
        
        doctor = get_object_or_404(Doctor, id=doctor_id)
        
        # Check if doctor is on leave
        if DoctorLeave.objects.filter(doctor=doctor, date=date).exists():
            messages.error(request, "Doctor is on leave on this date. Please choose another date.")
            return redirect('patient_dashboard')
            
        patient = Patient.objects.get(user=request.user)
        
        Appointment.objects.create(
            patient=patient,
            patient_name=patient.full_name,
            age=patient.age or 0,

            appointment_date=date,
            doctor=doctor,
            message=msg
        )
        messages.success(request, "Appointment booked successfully!")
        return redirect('patient_dashboard')
    
    return redirect('patient_dashboard')

@login_required
def mark_leave(request):
    if request.method == 'POST':
        date = request.POST.get('date')
        doctor = get_object_or_404(Doctor, user=request.user)
        DoctorLeave.objects.create(doctor=doctor, date=date)
        messages.success(request, "Leave marked successfully")
    return redirect('doctor_dashboard')

@login_required
def update_appointment_status(request, id, status):
    appointment = get_object_or_404(Appointment, id=id)
    if appointment.doctor.user == request.user or Profile.objects.filter(user=request.user, user_type='ADMIN').exists():
        appointment.status = status
        appointment.save()
        messages.success(request, f"Appointment {status}")
    
    if Profile.objects.get(user=request.user).user_type == 'ADMIN':
        return redirect('admin_dashboard')
    return redirect('doctor_dashboard')

@login_required
def predict(request):
    if request.method == 'POST':
        try:
            inputs = [
                float(request.POST.get('age', 0)),
                float(request.POST.get('sex', 0)),
                float(request.POST.get('bmi', 0)),
                float(request.POST.get('bp', 0)),
                float(request.POST.get('s1', 0)),
                float(request.POST.get('s2', 0)),
                float(request.POST.get('s3', 0)),
                float(request.POST.get('s4', 0)),
                float(request.POST.get('s5', 0)),
                float(request.POST.get('s6', 0)),
            ]
            
            model_path = os.path.join(os.path.dirname(__file__), 'diabetes_model.pkl')
            model = joblib.load(model_path)
            prediction = model.predict([inputs])[0]
            
            patient = Patient.objects.get(user=request.user)
            res_str = f"Diabetes Risk Score: {prediction:.2f}"
            patient.prediction_result = res_str
            patient.save()
            
            return render(request, 'result.html', {'result': res_str})
        except Exception as e:
            messages.error(request, f"Error in prediction: {str(e)}")
            return redirect('patient_dashboard')

    return render(request, 'predict.html')

def add_doctor(request):
    if not request.user.is_authenticated or not Profile.objects.filter(user=request.user, user_type='ADMIN').exists():
        return redirect('index')
        
    if request.method == 'POST':
        name = request.POST.get('name')
        spec = request.POST.get('specialization')
        dept = request.POST.get('department')
        Doctor.objects.create(name=name, specialization=spec, department=dept)
        return redirect('admin_dashboard')
    return render(request, 'doctor.html')

@login_required
def update_doctor_profile(request):
    doctor = get_object_or_404(Doctor, user=request.user)
    if request.method == 'POST':
        doctor.name = request.POST.get('name')
        doctor.contact = request.POST.get('contact')
        doctor.specialization = request.POST.get('specialization')
        doctor.experience = request.POST.get('experience')
        doctor.department = request.POST.get('department')
        doctor.room_cabin = request.POST.get('room_cabin')
        doctor.bio = request.POST.get('bio')
        doctor.save()
        messages.success(request, "Profile updated successfully")
        return redirect('doctor_dashboard')
    return render(request, 'update_doctor.html', {'doctor': doctor})

@login_required
def update_patient_profile(request):
    patient = get_object_or_404(Patient, user=request.user)
    if request.method == 'POST':
        patient.full_name = request.POST.get('full_name')
        patient.contact = request.POST.get('contact')
        patient.age = request.POST.get('age')
        patient.gender = request.POST.get('gender')
        patient.save()
        messages.success(request, "Profile updated successfully")
        return redirect('patient_dashboard')
    return render(request, 'update_patient.html', {'patient': patient})

def delete_appointment(request, id):

    ap = get_object_or_404(Appointment, id=id)
    ap.delete()
    return redirect('admin_dashboard')
