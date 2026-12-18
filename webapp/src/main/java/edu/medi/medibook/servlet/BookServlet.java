package edu.medi.medibook.servlet;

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
import java.util.LinkedHashMap;
import java.util.Locale;
import java.util.Map;

@WebServlet("/BookServlet")
public class BookServlet extends HttpServlet {
    private final ApiClient apiClient = new ApiClient();

    @Override
    protected void doPost(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException {
        HttpSession session = request.getSession(false);
        if (session == null || session.getAttribute("patient_id") == null) {
            response.sendRedirect(request.getContextPath() + "/login.jsp");
            return;
        }

        int doctorId;
        int slotId;
        try {
            doctorId = positiveInteger(request.getParameter("doctor_id"));
            slotId = positiveInteger(request.getParameter("slot_id"));
        } catch (IllegalArgumentException exception) {
            forwardError(request, response, HttpServletResponse.SC_BAD_REQUEST,
                    "A valid doctor and appointment slot are required.");
            return;
        }

        String reason = request.getParameter("reason");
        if (reason == null || reason.trim().isEmpty() || reason.trim().length() > 255) {
            forwardError(request, response, HttpServletResponse.SC_BAD_REQUEST,
                    "Reason for visit must be a non-empty value of at most 255 characters.");
            return;
        }

        JsonObject body = new JsonObject();
        body.addProperty("patient_id", (Integer) session.getAttribute("patient_id"));
        body.addProperty("doctor_id", doctorId);
        body.addProperty("slot_id", slotId);
        body.addProperty("reason", reason.trim());

        ApiResponse result = apiClient.post(
                apiClient.getAppointmentServiceUrl(),
                "/api/appointments/book",
                body);
        if (result.getStatus() == 409) {
            forwardError(request, response, HttpServletResponse.SC_CONFLICT,
                    "This slot was just taken, pick another");
            return;
        }
        if (result.getStatus() < 200 || result.getStatus() >= 300) {
            forwardError(request, response,
                    result.isUnavailable() ? HttpServletResponse.SC_SERVICE_UNAVAILABLE : result.getStatus(),
                    result.isUnavailable()
                            ? ErrorHelper.UNAVAILABLE_MESSAGE
                            : ApiClient.errorMessage(result.getBody()));
            return;
        }

        JsonObject booking = result.getBody();
        JsonObject doctor = booking.getAsJsonObject("doctor");
        JsonObject slot = booking.getAsJsonObject("slot");
        JsonObject invoice = booking.getAsJsonObject("invoice");

        Map<String, String> confirmation = new LinkedHashMap<>();
        confirmation.put("appointment_number",
                String.valueOf(booking.get("appointment_id").getAsInt()));
        confirmation.put("doctor", doctor.get("name").getAsString());
        confirmation.put("room", doctor.get("room").getAsString());
        confirmation.put("date", slot.get("slot_date").getAsString());
        confirmation.put("time", formatTime(slot.get("start_time").getAsString()));
        confirmation.put("total_formatted",
                String.format(Locale.US, "%.2f EGP", invoice.get("total").getAsDouble()));
        confirmation.put("notification",
                booking.has("notification") ? booking.get("notification").getAsString() : "FAILED");

        session.setAttribute("bookingConfirmation", confirmation);
        response.sendRedirect(request.getContextPath() + "/confirmation.jsp");
    }

    private static int positiveInteger(String value) {
        if (value == null || !value.matches("[1-9][0-9]*")) {
            throw new IllegalArgumentException("Invalid positive integer");
        }
        return Integer.parseInt(value);
    }

    private static String formatTime(String value) {
        return value.matches("[0-9]{2}:[0-9]{2}:[0-9]{2}")
                ? value.substring(0, 5)
                : value;
    }

    private static void forwardError(
            HttpServletRequest request,
            HttpServletResponse response,
            int status,
            String message)
            throws ServletException, IOException {
        ErrorHelper.show(request, response, status, message);
    }
}