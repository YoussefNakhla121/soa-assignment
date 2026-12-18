package edu.medi.medibook.servlet;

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

@WebServlet("/CompleteServlet")
public class CompleteServlet extends HttpServlet {
    private final ApiClient apiClient = new ApiClient();

    @Override
    protected void doPost(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException {
        String appointmentIdRaw = request.getParameter("appointment_id");
        String doctorIdRaw = request.getParameter("doctor_id");
        String dateRaw = request.getParameter("date");

        if (appointmentIdRaw == null || !appointmentIdRaw.matches("[1-9][0-9]*")) {
            ErrorHelper.show(request, response, HttpServletResponse.SC_BAD_REQUEST, "Invalid appointment ID.");
            return;
        }

        String appointmentBase = resolveUrl(apiClient.getAppointmentServiceUrl(), "http://localhost:5001");
        ApiResponse resp = apiClient.put(
                appointmentBase,
                "/api/appointments/" + appointmentIdRaw + "/complete",
                null
        );

        if (resp.getStatus() >= 200 && resp.getStatus() < 300) {
            String date = (dateRaw == null || dateRaw.trim().isEmpty()) ? "2026-12-27" : dateRaw.trim();
            String redirect = request.getContextPath()
                    + "/DoctorDashboardServlet?date="
                    + URLEncoder.encode(date, StandardCharsets.UTF_8);
            if (doctorIdRaw != null && doctorIdRaw.matches("[1-9][0-9]*")) {
                redirect += "&doctor_id=" + URLEncoder.encode(doctorIdRaw, StandardCharsets.UTF_8);
            }
            response.sendRedirect(redirect);
            return;
        }

        ErrorHelper.show(
                request,
                response,
                resp.isUnavailable() ? HttpServletResponse.SC_SERVICE_UNAVAILABLE : resp.getStatus(),
                resp.isUnavailable()
                        ? ErrorHelper.UNAVAILABLE_MESSAGE
                        : ApiClient.errorMessage(resp.getBody())
        );
    }

    private static String resolveUrl(String configured, String fallback) {
        if (configured == null || configured.trim().isEmpty()) {
            return fallback;
        }
        String trimmed = configured.trim();
        return trimmed.endsWith("/") ? trimmed.substring(0, trimmed.length() - 1) : trimmed;
    }
}