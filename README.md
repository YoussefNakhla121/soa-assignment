# MediBook Phase 1

IS434 Service-Oriented Architecture project. The project uses MySQL Connector/Python (`mysql-connector-python`) to access MySQL.

## Team

| Member | Name | ID | Responsibility |
|---|---|---|---|
| Member 1 | [Youssef Adel] | [20230500] | Database, Doctor & Schedule Service (`:5002`) |
| Member 2 | [Mahmoud Adel] | [20230617] | Patient Service (`:5004`), Billing Service (`:5003`) |
| Member 3 | [Moaaz Ahmed] | [20230408] | Tomcat webapp core, ApiClient, session/authentication, register and login |
| Member 4 | [Ali Atef] | [20230236] | Repository/service skeletons, browse doctors and available slots |

Replace the name and ID placeholders with the team's details.

## Prerequisites

- Python 3
- MySQL
- Java 11 or later
- Apache Tomcat 10
- Postman

## Database setup

In MySQL, run these scripts in order:

1. `database/schema.sql`
2. `database/sample_data.sql`

The schema creates `clinic_system`. All services connect as MySQL `root` with password `nodecomplete`; ensure the local MySQL root account uses this password before starting the services.

## Run the services

Each Flask service is started from its own directory and listens on:

| Service | Port | Health endpoint |
|---|---:|---|
| Appointment | 5001 | `http://localhost:5001/health` |
| Doctor | 5002 | `http://localhost:5002/health` |
| Billing | 5003 | `http://localhost:5003/health` |
| Patient | 5004 | `http://localhost:5004/health` |
| Notification | 5005 | `http://localhost:5005/health` |

For each service, create and activate a virtual environment, then install its dependencies and run `app.py`. For the services with a dependency manifest:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

Run the commands from that service's directory. The Appointment, Doctor, Notification, and Patient services include `requirements.txt`. Billing does not yet include a manifest; install its current dependencies directly:

```powershell
python -m pip install flask mysql-connector-python
```

Patient uses Flask, MySQL Connector/Python, and Requests, as listed in its manifest. Billing uses Flask and MySQL Connector/Python. Start Billing, Doctor, Patient, Appointment, and Notification in separate terminals as required by the features being tested. The Appointment and Notification `/health` endpoints do not require a live database connection.

## Deploy the webapp

Package/deploy the `webapp` as a WAR to Tomcat 10. The web pages are protected by Member 3's session filter; sign in through the webapp before browsing.

The webapp's `config.properties` must be on the classpath and contain `PATIENT_SERVICE_URL`, `DOCTOR_SERVICE_URL`, `BILLING_SERVICE_URL`, and `TEAM_NUMBER`. The JSPs use Jakarta JSTL tags, which are included in the WAR dependencies.

## Postman

Import `postman/health.postman_collection.json`, `postman/doctor.postman_collection.json`, and `postman/MediBook - Member 1.postman_collection.json` into Postman. Set the Member 1 collection's `appointment_id` and `patient_id` variables to records available in your database. The health collection checks all five `/health` endpoints and verifies a JSON 404 for an unknown Appointment route.

## Integration notes

- The existing Doctor, Patient, and Billing `errors.py` files contain the same shared `error(status, code, message)` helper.
- Existing configuration conventions use `SERVICE_PORT`; the new services follow that naming.
- The new service configurations use team number `33`, matching the current Doctor, Patient, and Billing configs. Update the team number consistently if the team changes it.
- All service configurations use `root` / `nodecomplete`.
- The shared `ApiClient` reads service URLs from `config.properties` and preserves JSON array responses used by the Doctor and slot listings.
- The error page displays the request attribute `errorMessage` using escaped output.
