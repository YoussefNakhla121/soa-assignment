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
import jakarta.servlet.http.HttpSession;

import java.io.IOException;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

@WebServlet("/my-appointments")
public class MyAppointmentsServlet extends HttpServlet {
    private final ApiClient apiClient = new ApiClient();

    @Override
    protected void doGet(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException {
        HttpSession session = request.getSession(false);
        if (session == null || session.getAttribute("patient_id") == null) {
            response.sendRedirect(request.getContextPath() + "/login.jsp");
            return;
        }

        int patientId = (Integer) session.getAttribute("patient_id");
        ApiResponse patientResult = apiClient.get(
                apiClient.getPatientServiceUrl(),
                "/api/patients/" + patientId + "/appointments");
        if (patientResult.getStatus() < 200 || patientResult.getStatus() >= 300) {
            ErrorHelper.show(request, response, patientResult.getStatus(),
                    patientResult.isUnavailable()
                            ? ErrorHelper.UNAVAILABLE_MESSAGE
                            : ApiClient.errorMessage(patientResult.getBody()));
            return;
        }

        JsonArray appointments;
        try {
            JsonObject patient = patientResult.getBody();
            if (!patient.has("appointments") || !patient.get("appointments").isJsonArray()) {
                throw new IllegalArgumentException("Invalid Patient service response");
            }
            appointments = patient.getAsJsonArray("appointments");
        } catch (IllegalArgumentException exception) {
            ErrorHelper.show(request, response, HttpServletResponse.SC_BAD_GATEWAY,
                    "Appointment information could not be loaded.");
            return;
        }

        Map<Integer, JsonObject> doctorCache = new LinkedHashMap<>();
        Map<Integer, JsonObject> slotCache = new LinkedHashMap<>();
        List<Map<String, Object>> rows = new ArrayList<>();

        try {
            for (JsonElement element : appointments) {
                if (!element.isJsonObject()) {
                    throw new IllegalArgumentException("Invalid appointment response");
                }
                JsonObject appointment = element.getAsJsonObject();
                int appointmentId = requiredPositiveInt(appointment, "appointment_id");
                int doctorId = requiredPositiveInt(appointment, "doctor_id");
                int slotId = requiredPositiveInt(appointment, "slot_id");

                JsonObject doctor = doctorCache.get(doctorId);
                if (doctor == null) {
                    ApiResponse doctorResult = apiClient.get(
                            apiClient.getDoctorServiceUrl(),
                            "/api/doctors/" + doctorId);
                    if (doctorResult.getStatus() < 200 || doctorResult.getStatus() >= 300) {
                        ErrorHelper.show(request, response, doctorResult.getStatus(),
                                doctorResult.isUnavailable()
                                        ? ErrorHelper.UNAVAILABLE_MESSAGE
                                        : ApiClient.errorMessage(doctorResult.getBody()));
                        return;
                    }
                    doctor = doctorResult.getBody();
                    doctorCache.put(doctorId, doctor);
                }

                JsonObject slot = slotCache.get(slotId);
                if (slot == null) {
                    ApiResponse slotResult = apiClient.get(
                            apiClient.getDoctorServiceUrl(),
                            "/api/slots/" + slotId);
                    if (slotResult.getStatus() < 200 || slotResult.getStatus() >= 300) {
                        ErrorHelper.show(request, response, slotResult.getStatus(),
                                slotResult.isUnavailable()
                                        ? ErrorHelper.UNAVAILABLE_MESSAGE
                                        : ApiClient.errorMessage(slotResult.getBody()));
                        return;
                    }
                    slot = slotResult.getBody();
                    slotCache.put(slotId, slot);
                }

                Map<String, Object> row = new LinkedHashMap<>();
                row.put("appointmentId", appointmentId);
                row.put("doctor", requiredString(doctor, "name"));
                row.put("room", optionalString(doctor, "room"));
                row.put("date", requiredString(slot, "slot_date"));
                row.put("time", formatTime(requiredString(slot, "start_time")));
                row.put("reason", optionalString(appointment, "reason"));
                row.put("status", requiredString(appointment, "status"));
                rows.add(row);
            }
        } catch (IllegalArgumentException exception) {
            ErrorHelper.show(request, response, HttpServletResponse.SC_BAD_GATEWAY,
                    "Appointment information could not be loaded.");
            return;
        }

        request.setAttribute("appointments", rows);
        request.getRequestDispatcher("/my-appointments.jsp").forward(request, response);
    }

    private static String formatTime(String value) {
        return value != null && value.matches("[0-9]{2}:[0-9]{2}:[0-9]{2}")
                ? value.substring(0, 5)
                : value;
    }

    private static int requiredPositiveInt(JsonObject object, String field) {
        if (!object.has(field) || !object.get(field).isJsonPrimitive()
                || !object.getAsJsonPrimitive(field).isNumber()) {
            throw new IllegalArgumentException("Invalid service response");
        }
        try {
            int value = object.get(field).getAsBigDecimal().intValueExact();
            if (value <= 0) {
                throw new IllegalArgumentException("Invalid service response");
            }
            return value;
        } catch (ArithmeticException exception) {
            throw new IllegalArgumentException("Invalid service response");
        }
    }

    private static String requiredString(JsonObject object, String field) {
        if (!object.has(field) || !object.get(field).isJsonPrimitive()
                || !object.getAsJsonPrimitive(field).isString()) {
            throw new IllegalArgumentException("Invalid service response");
        }
        return object.get(field).getAsString();
    }

    private static String optionalString(JsonObject object, String field) {
        if (!object.has(field) || object.get(field).isJsonNull()) {
            return "";
        }
        return requiredString(object, field);
    }
}
