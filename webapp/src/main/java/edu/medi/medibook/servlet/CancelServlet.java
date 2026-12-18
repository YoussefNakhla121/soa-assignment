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

@WebServlet("/CancelServlet")
public class CancelServlet extends HttpServlet {
    private final ApiClient apiClient = new ApiClient();

    @Override
    protected void doPost(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException {
        HttpSession session = request.getSession(false);
        if (session == null || session.getAttribute("patient_id") == null) {
            response.sendRedirect(request.getContextPath() + "/login.jsp");
            return;
        }

        int appointmentId;
        try {
            appointmentId = positiveInteger(request.getParameter("appointment_id"));
        } catch (IllegalArgumentException exception) {
            ErrorHelper.show(request, response, HttpServletResponse.SC_BAD_REQUEST,
                    "A valid appointment ID is required.");
            return;
        }
        int patientId = (Integer) session.getAttribute("patient_id");

        ApiResponse appointmentResult = apiClient.get(
                apiClient.getAppointmentServiceUrl(),
                "/api/appointments/" + appointmentId);
        if (appointmentResult.getStatus() < 200 || appointmentResult.getStatus() >= 300) {
            ErrorHelper.show(request, response, appointmentResult.getStatus(),
                    appointmentResult.isUnavailable()
                            ? ErrorHelper.UNAVAILABLE_MESSAGE
                            : ApiClient.errorMessage(appointmentResult.getBody()));
            return;
        }

        JsonObject appointment = appointmentResult.getBody();
        int ownerId;
        try {
            ownerId = requiredPositiveInt(appointment, "patient_id");
        } catch (IllegalArgumentException exception) {
            ErrorHelper.show(request, response, HttpServletResponse.SC_BAD_GATEWAY,
                    "Appointment information could not be loaded.");
            return;
        }
        if (ownerId != patientId) {
            ErrorHelper.show(request, response, HttpServletResponse.SC_FORBIDDEN,
                    "You cannot cancel another patient's appointment.");
            return;
        }

        ApiResponse cancelResult = apiClient.put(
                apiClient.getAppointmentServiceUrl(),
                "/api/appointments/" + appointmentId + "/cancel",
                new JsonObject());
        if (cancelResult.getStatus() < 200 || cancelResult.getStatus() >= 300) {
            ErrorHelper.show(request, response, cancelResult.getStatus(),
                    cancelResult.isUnavailable()
                            ? ErrorHelper.UNAVAILABLE_MESSAGE
                            : ApiClient.errorMessage(cancelResult.getBody()));
            return;
        }

        response.sendRedirect(request.getContextPath() + "/my-appointments");
    }

    private static int positiveInteger(String value) {
        if (value == null || !value.matches("[1-9][0-9]*")) {
            throw new IllegalArgumentException("Invalid positive integer");
        }
        return Integer.parseInt(value);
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
}
