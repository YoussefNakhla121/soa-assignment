# MediBook Phase 1

IS434 Service-Oriented Architecture project. The project uses MySQL Connector/Python (`mysql-connector-python`) to access MySQL.

## Team

| Member | Name | ID | Responsibility |
|---|---|---|---|
| Member 1 | [Name] | [ID] | Database, Doctor & Schedule Service (`:5002`) |
| Member 2 | [Name] | [ID] | Patient Service (`:5004`), Billing Service (`:5003`) |
| Member 3 | [Name] | [ID] | Tomcat webapp core, ApiClient, session/authentication, register and login |
| Member 4 | [Name] | [ID] | Repository/service skeletons, browse doctors and available slots |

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

The schema creates `clinic_system`, the `clinic_user` account, and the required grant. The Doctor service's existing `config.py` currently uses a different database user; see the integration note below.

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

Run the commands from that service's directory. The Appointment and Notification skeletons, and the Doctor service, include `requirements.txt`. The existing Patient and Billing directories currently do not; until their owners add manifests, install their current dependencies directly:

```powershell
python -m pip install flask mysql-connector-python requests
```

Patient uses Flask, MySQL Connector/Python, and Requests. Billing uses Flask and MySQL Connector/Python. Start Billing, Doctor, Patient, Appointment, and Notification in separate terminals as required by the features being tested. The Appointment and Notification `/health` endpoints do not require a live database connection.

## Deploy the webapp

Package/deploy the `webapp` as a WAR to Tomcat 10. The web pages are protected by Member 3's session filter; sign in through the webapp before browsing.

The browse servlets expect Member 3's `config.properties` to be on the webapp classpath and contain `doctor.url` (for example, the Doctor service base URL), and expect the shared `ApiClient` contract described below. Keep all service URLs and `TEAM_NUMBER` in the shared webapp configuration. The JSPs use Jakarta JSTL tags for escaped output and number formatting.

## Postman

Import `postman/health.postman_collection.json` and `postman/doctor.postman_collection.json` into Postman. The health collection checks all five `/health` endpoints and verifies a JSON 404 for an unknown Appointment route.

## Integration notes

- The existing Doctor, Patient, and Billing `errors.py` files contain the same shared `error(status, code, message)` helper.
- Existing configuration conventions use `SERVICE_PORT`; the new services follow that naming.
- The new service configurations use team number `33`, matching the current Doctor, Patient, and Billing configs. Update the team number consistently if the team changes it.
- The existing Doctor configuration uses `root` with a different password, while Patient and Billing use `clinic_user` / `medibook_pass`. Confirm that Doctor's credentials match the local MySQL setup before starting it.
- No Member 3 webapp core or `config.properties` was present when these browse pages were added. They do not create or replace `ApiClient`, `config.properties`, `error.jsp`, or authentication/filter code.
- The browse servlets assume `medibook.web.ApiClient.get(String)` returns `medibook.web.ApiClient.ApiResponse`, with `getStatusCode()` and `getJson()` methods; `getJson()` returns Gson `JsonElement` because the Doctor endpoints return top-level JSON arrays. The error page is expected to display the request attribute `errorMessage`. Adjust these integration points to Member 3's actual API without changing their owned files here.
