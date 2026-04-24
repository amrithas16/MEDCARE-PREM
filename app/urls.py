from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('home/', views.home, name='home'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('register/', views.register_patient, name='register'),
    path('doctor/register/', views.register_doctor, name='register_doctor'),
    
    path('admin_dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('doctor_dashboard/', views.doctor_dashboard, name='doctor_dashboard'),
    path('patient_dashboard/', views.patient_dashboard, name='patient_dashboard'),
    
    path('book/', views.book_appointment, name='book_appointment'),
    path('status/<int:id>/<str:status>/', views.update_appointment_status, name='update_status'),
    path('leave/', views.mark_leave, name='mark_leave'),
    path('predict/', views.predict, name='predict'),
    
    path('delete/<int:id>/', views.delete_appointment, name='delete_appointment'),
    path('add_doctor/', views.add_doctor, name='add_doctor'),
    path('update_doctor/', views.update_doctor_profile, name='update_doctor'),
    path('update_patient/', views.update_patient_profile, name='update_patient'),
]



