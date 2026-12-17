@echo off
setlocal

set "ROOT=%~dp0"

set "DOCTOR_PYTHON=python"
if exist "%ROOT%services\doctor\.venv\Scripts\python.exe" set "DOCTOR_PYTHON=%ROOT%services\doctor\.venv\Scripts\python.exe"

set "BILLING_PYTHON=python"
if exist "%ROOT%services\billing\.venv\Scripts\python.exe" set "BILLING_PYTHON=%ROOT%services\billing\.venv\Scripts\python.exe"

set "PATIENT_PYTHON=python"
if exist "%ROOT%services\patient\.venv\Scripts\python.exe" set "PATIENT_PYTHON=%ROOT%services\patient\.venv\Scripts\python.exe"

set "NOTIFICATION_PYTHON=python"
if exist "%ROOT%services\notification\.venv\Scripts\python.exe" set "NOTIFICATION_PYTHON=%ROOT%services\notification\.venv\Scripts\python.exe"

set "APPOINTMENT_PYTHON=python"
if exist "%ROOT%services\appointment\.venv\Scripts\python.exe" set "APPOINTMENT_PYTHON=%ROOT%services\appointment\.venv\Scripts\python.exe"

start "MediBook Doctor" /D "%ROOT%services\doctor" "%DOCTOR_PYTHON%" app.py
start "MediBook Billing" /D "%ROOT%services\billing" "%BILLING_PYTHON%" app.py
start "MediBook Patient" /D "%ROOT%services\patient" "%PATIENT_PYTHON%" app.py
start "MediBook Notification" /D "%ROOT%services\notification" "%NOTIFICATION_PYTHON%" app.py
start "MediBook Appointment" /D "%ROOT%services\appointment" "%APPOINTMENT_PYTHON%" app.py

endlocal
