package edu.medi.medibook.servlet;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import edu.medi.medibook.client.ApiClient;
import edu.medi.medibook.client.ApiClient.ApiResponse;
import edu.medi.medibook.client.ErrorHelper;
import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

import java.io.IOException;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

@WebServlet("/DoctorDashboardServlet")
public class DoctorDashboardServlet extends HttpServlet {
    private static final String DEFAULT_DATE = "2026-12-27";

    private final ApiClient apiClient = new ApiClient();

    @Override
    protected void doGet(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException {
        String date = request.getParameter("date");
        if (date == null || date.trim().isEmpty()) {
            date = DEFAULT_DATE;
        } else {
            date = date.trim();
        }

        String doctorBase = resolveUrl(apiClient.getDoctorServiceUrl(), "http://localhost:5002");
        String appointmentBase = resolveUrl(apiClient.getAppointmentServiceUrl(), "http://localhost:5001");
        String patientBase = resolveUrl(apiClient.getPatientServiceUrl(), "http://localhost:5004");

        ApiResponse doctorsResp = apiClient.get(doctorBase, "/api/doctors");
        if (doctorsResp.getStatus() != HttpServletResponse.SC_OK) {
            ErrorHelper.show(
                    request,
                    response,
                    doctorsResp.isUnavailable() ? HttpServletResponse.SC_SERVICE_UNAVAILABLE : doctorsResp.getStatus(),
                    doctorsResp.isUnavailable()
                            ? ErrorHelper.UNAVAILABLE_MESSAGE
                            : ApiClient.errorMessage(doctorsResp.getBody())
            );
            return;
        }

        List<Map<String, Object>> doctors = new ArrayList<>();
        Integer selectedDoctorId = null;
        String doctorIdParam = request.getParameter("doctor_id");
        if (doctorIdParam != null && !doctorIdParam.trim().isEmpty()) {
            try {
                selectedDoctorId = Integer.parseInt(doctorIdParam.trim());
            } catch (NumberFormatException ex) {
                ErrorHelper.show(request, response, HttpServletResponse.SC_BAD_REQUEST, "Invalid doctor selection.");
                return;
            }
        }

        JsonElement doctorsJson = doctorsResp.getJson();
        if (doctorsJson != null && doctorsJson.isJsonArray()) {
            JsonArray arr = doctorsJson.getAsJsonArray();
            for (JsonElement el : arr) {
                if (!el.isJsonObject()) {
                    continue;
                }
                JsonObject d = el.getAsJsonObject();
                int id = d.get("doctor_id").getAsInt();
                if (selectedDoctorId == null) {
                    selectedDoctorId = id;
                }
                Map<String, Object> doc = new LinkedHashMap<>();
                doc.put("doctor_id", id);
                doc.put("name", d.has("name") && !d.get("name").isJsonNull() ? d.get("name").getAsString() : "");
                doc.put("specialty", d.has("specialty") && !d.get("specialty").isJsonNull() ? d.get("specialty").getAsString() : "");
                doctors.add(doc);
            }
        }

        List<Map<String, Object>> rows = new ArrayList<>();
        if (selectedDoctorId != null) {
            String path = "/api/appointments?doctor_id=" + selectedDoctorId
                    + "&date=" + URLEncoder.encode(date, StandardCharsets.UTF_8);
            ApiResponse apptResp = apiClient.get(appointmentBase, path);
            if (apptResp.getStatus() != HttpServletResponse.SC_OK) {
                ErrorHelper.show(
                        request,
                        response,
                        apptResp.isUnavailable() ? HttpServletResponse.SC_SERVICE_UNAVAILABLE : apptResp.getStatus(),
                        apptResp.isUnavailable()
                                ? ErrorHelper.UNAVAILABLE_MESSAGE
                                : ApiClient.errorMessage(apptResp.getBody())
                );
                return;
            }

            JsonElement apptJson = apptResp.getJson();
            Map<Integer, String> patientCache = new LinkedHashMap<>();
            if (apptJson != null && apptJson.isJsonArray()) {
                for (JsonElement el : apptJson.getAsJsonArray()) {
                    if (!el.isJsonObject()) {
                        continue;
                    }
                    JsonObject a = el.getAsJsonObject();
                    int patientId = a.get("patient_id").getAsInt();
                    String patientName = patientCache.get(patientId);
                    if (patientName == null) {
                        ApiResponse pResp = apiClient.get(patientBase, "/api/patients/" + patientId);
                        if (pResp.getStatus() == HttpServletResponse.SC_OK && pResp.getBody() != null) {
                            JsonObject pObj = pResp.getBody();
                            patientName = pObj.has("name") && !pObj.get("name").isJsonNull()
                                    ? pObj.get("name").getAsString()
                                    : ("Patient #" + patientId);
                        } else {
                            ErrorHelper.show(
                                    request,
                                    response,
                                    pResp.isUnavailable()
                                            ? HttpServletResponse.SC_SERVICE_UNAVAILABLE
                                            : pResp.getStatus(),
                                    pResp.isUnavailable()
                                            ? ErrorHelper.UNAVAILABLE_MESSAGE
                                            : ApiClient.errorMessage(pResp.getBody())
                            );
                            return;
                        }
                        patientCache.put(patientId, patientName);
                    }

                    Map<String, Object> row = new LinkedHashMap<>();
                    row.put("appointment_id", a.get("appointment_id").getAsInt());
                    row.put("start_time", a.has("start_time") && !a.get("start_time").isJsonNull()
                            ? a.get("start_time").getAsString() : "");
                    row.put("patient_name", patientName);
                    row.put("reason", a.has("reason") && !a.get("reason").isJsonNull()
                            ? a.get("reason").getAsString() : "");
                    row.put("status", a.has("status") && !a.get("status").isJsonNull()
                            ? a.get("status").getAsString() : "");
                    rows.add(row);
                }
            }
        }

        request.setAttribute("doctors", doctors);
        request.setAttribute("selectedDoctorId", selectedDoctorId);
        request.setAttribute("selectedDate", date);
        request.setAttribute("appointments", rows);
        request.getRequestDispatcher("/doctor.jsp").forward(request, response);
    }

    private static String resolveUrl(String configured, String fallback) {
        if (configured == null || configured.trim().isEmpty()) {
            return fallback;
        }
        String trimmed = configured.trim();
        return trimmed.endsWith("/") ? trimmed.substring(0, trimmed.length() - 1) : trimmed;
    }
}