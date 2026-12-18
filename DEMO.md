# MediBook Phase 3 Demo

Demo accounts use password `Demo123!`:

- `demo1.noinsurance33@example.com` (patient ID 10)
- `demo2.basic33@example.com` (patient ID 11)
- `demo3.gold33@example.com` (patient ID 12)

1. **Login**
   - Open `http://localhost:8080/medibook/login.jsp`.
   - Say: “The user logs in through the Patient service, and the session is used across the JSP pages.”

2. **Browse**
   - Open Doctors and choose a specialty or doctor.
   - Say: “The webapp reads doctors and available slots from the Doctor service.”

3. **Book**
   - Select an available slot, enter a reason, review the quote, and confirm.
   - Say: “Booking reserves the slot, creates an appointment and invoice, and sends a notification with compensation if a required step fails.”

4. **My appointments**
   - Open My Appointments.
   - Say: “This list comes from the Appointment service and includes the patient’s newest appointments.”

5. **Cancel**
   - Cancel one confirmed appointment.
   - Say: “Cancel releases the Doctor slot and cancels the invoice. If either required service fails, the appointment is restored.”

6. **Rebook the same slot**
   - Return to Doctors, select the released slot, and book it again.
   - Say: “The cancellation restores availability, so the same slot can be reserved again.”

7. **Doctor dashboard**
   - Open the doctor dashboard and choose a date.
   - Say: “The dashboard selects this doctor’s appointments and joins slot date and time through the Doctor service.”

8. **Mark completed**
   - Mark a confirmed appointment completed.
   - Say: “Completion updates the Patient visit count. A failure restores CONFIRMED instead of reporting success.”

9. **Clean 503**
   - Stop one required service, such as Patient or Doctor.
   - Send the matching Patient or doctor-by-date request and show `503 SERVICE_UNAVAILABLE`.
   - Say: “The system fails clearly, without inventing success or changing the database state.”

## Verified Phase 3 evidence

- Happy path: booking returned `201`, invoice and two notification rows were created, cancel returned `200`, slot 4 became `AVAILABLE`, rebooking returned `201`, and completion returned `200`.
- Doctor down: doctor-by-date and cancel returned `503`; appointment 3 remained `CONFIRMED` and slot 3 remained `BOOKED`.
- Billing down: cancel returned `503`; appointment 4 remained `CONFIRMED` and slot 2 remained `BOOKED`.
- Patient down: complete returned `503`; appointment 5 remained `CONFIRMED`.
- Notification down: complete still returned `200`.
- Appointment down: patient appointments returned `503`.
