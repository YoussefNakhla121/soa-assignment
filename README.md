# MediBook — Phase 1 & Phase 2

IS434 Service-Oriented Architecture project (Team 33). All services use MySQL Connector/Python (`mysql-connector-python`) to access MySQL (`clinic_system`), and the frontend is a Java Jakarta EE JSP/Servlet web application deployed on Apache Tomcat 10.

## Team

| Member | Name | ID | Phase 1 | Phase 2 |
|---|---|---|---|---|
| Member 1 | Youssef Adel | 20230500 | Database, Doctor & Schedule Service (`:5002`) | Notification Service (`:5005`), Appointment GET endpoints |
| Member 2 | Mahmoud Adel | 20230617 | Patient Service (`:5004`), Billing Service (`:5003`) | Billing quote, create invoice, get invoice |
| Member 3 | Moaaz Ahmed | 20230408 | Tomcat webapp core, `ApiClient`, session/auth, register & login | Book button, `QuoteServlet`, `book.jsp`, `BookServlet`, `confirmation.jsp`, Postman merge, README, zip |
| Member 4 | Ali Atef | 20230236 | Service skeletons, browse doctors & available slots | Appointment `POST /api/appointments/book` with compensation |

## Prerequisites

- Python 3
- MySQL 8
- Java 11 or later + Maven 3.x
- Apache Tomcat 10
- Postman

## Database setup

On an **empty** database only, run these scripts in order:

1. `database/schema.sql`
2. `database/sample_data.sql`

> **Important:** Never re-run `database/schema.sql` on an existing database; it recreates `clinic_system` and deletes registered patients, appointments, invoices, and notification logs.

All services connect to `clinic_system` on `localhost:3306` as configured in each service's `config.py` (`root` / `nodecomplete`).

## Configuration & Team Parameters

Team number `TEAM_NUMBER = 33` is configured in each `services/*/config.py` and in `webapp/src/main/resources/config.properties`:

- Clinic name: `MediBook-33`
- Booking fee: `20 + 33 = 53.00 EGP`
- Loyalty threshold: `3 + (33 mod 3) = 3` completed visits (`10%` discount)
- Inter-service HTTP timeout: `TIMEOUT = 3` seconds

## Start Order and Ports

Start all 5 Flask microservices from their own directories (`services/<name>`) before using the web application:

| Start Order | Service | Directory | Port | Health Endpoint | Calls |
|---:|---|---|---:|---|---|
| 1 | Doctor & Schedule | `services/doctor` | `5002` | `http://localhost:5002/health` | MySQL only |
| 2 | Billing | `services/billing` | `5003` | `http://localhost:5003/health` | Doctor (`5002`), Patient (`5004`) |
| 3 | Patient | `services/patient` | `5004` | `http://localhost:5004/health` | Billing (`5003`) |
| 4 | Notification | `services/notification` | `5005` | `http://localhost:5005/health` | Appointment (`5001`), Patient (`5004`), Doctor (`5002`), Billing (`5003`) |
| 5 | Appointment | `services/appointment` | `5001` | `http://localhost:5001/health` | Patient (`5004`), Doctor (`5002`), Billing (`5003`), Notification (`5005`) |

In each service directory:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

All 5 services include `requirements.txt`. Ensure Flask threading remains enabled (default) on Appointment (`:5001`) because Notification (`:5005`) calls `GET /api/appointments/{id}` while `POST /api/appointments/book` is in progress.

## Build and Deploy the Webapp (Tomcat 10)

1. Verify `webapp/src/main/resources/config.properties` contains:
   - `TEAM_NUMBER=33`
   - `PATIENT_SERVICE_URL=http://127.0.0.1:5004`
   - `DOCTOR_SERVICE_URL=http://127.0.0.1:5002`
   - `BILLING_SERVICE_URL=http://127.0.0.1:5003`
   - `APPOINTMENT_SERVICE_URL=http://127.0.0.1:5001`
2. Build the WAR from `webapp/`:
   ```powershell
   mvn clean package
   ```
3. Copy `webapp/target/medibook.war` into Tomcat 10's `webapps/` folder and start Tomcat (port `8080`).
4. Open `http://localhost:8080/medibook/login.jsp`, register or log in, browse doctors, view available slots, click **Book**, review the price breakdown, and confirm the booking.

## Postman

Import the merged Phase 1 + Phase 2 collection:

- `postman/medibook-33.postman_collection.json`

Make sure `slot_id` (default `2` for Doctor `1`) is `AVAILABLE` before running the collection; the Appointment booking folder releases `slot_id` at the end so the collection can be re-run cleanly. Individual member collections remain in `postman/` for reference.
