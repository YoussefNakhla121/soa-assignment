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
import java.util.Locale;

@WebServlet("/QuoteServlet")
public class QuoteServlet extends HttpServlet {
    private final ApiClient apiClient = new ApiClient();

    @Override
    protected void doGet(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException {
        String doctorIdValue = request.getParameter("doctor_id");
        String slotIdValue = request.getParameter("slot_id");

        int doctorId;
        int slotId;
        try {
            doctorId = positiveInteger(doctorIdValue);
            slotId = positiveInteger(slotIdValue);
        } catch (IllegalArgumentException exception) {
            ErrorHelper.show(request, response, HttpServletResponse.SC_BAD_REQUEST,
                    "A valid doctor and appointment slot are required.");
            return;
        }

        HttpSession session = request.getSession(false);
        if (session == null || session.getAttribute("patient_id") == null) {
            response.sendRedirect(request.getContextPath() + "/login.jsp");
            return;
        }
        int patientId = (Integer) session.getAttribute("patient_id");

        ApiResponse doctorResponse = apiClient.get(
                apiClient.getDoctorServiceUrl(), "/api/doctors/" + doctorId);
        if (doctorResponse.isUnavailable()) {
            ErrorHelper.show(request, response, HttpServletResponse.SC_SERVICE_UNAVAILABLE,
                    ErrorHelper.UNAVAILABLE_MESSAGE);
            return;
        }
        if (doctorResponse.getStatus() < 200 || doctorResponse.getStatus() >= 300) {
            ErrorHelper.show(request, response, doctorResponse.getStatus(),
                    ApiClient.errorMessage(doctorResponse.getBody()));
            return;
        }

        ApiResponse slotResponse = apiClient.get(
                apiClient.getDoctorServiceUrl(), "/api/slots/" + slotId);
        if (slotResponse.isUnavailable()) {
            ErrorHelper.show(request, response, HttpServletResponse.SC_SERVICE_UNAVAILABLE,
                    ErrorHelper.UNAVAILABLE_MESSAGE);
            return;
        }
        if (slotResponse.getStatus() < 200 || slotResponse.getStatus() >= 300) {
            ErrorHelper.show(request, response, slotResponse.getStatus(),
                    ApiClient.errorMessage(slotResponse.getBody()));
            return;
        }

        JsonObject doctor = doctorResponse.getBody();
        JsonObject slot = slotResponse.getBody();
        if (!slot.has("doctor_id")
                || slot.get("doctor_id").getAsInt() != doctorId
                || !"AVAILABLE".equals(slot.has("status") ? slot.get("status").getAsString() : "")) {
            ErrorHelper.show(request, response, HttpServletResponse.SC_CONFLICT,
                    "This slot is no longer available.");
            return;
        }

        JsonObject quoteBody = new JsonObject();
        quoteBody.addProperty("patient_id", patientId);
        quoteBody.addProperty("doctor_id", doctorId);
        ApiResponse quoteResponse = apiClient.post(
                apiClient.getBillingServiceUrl(), "/api/billing/quote", quoteBody);
        if (quoteResponse.isUnavailable()) {
            ErrorHelper.show(request, response, HttpServletResponse.SC_SERVICE_UNAVAILABLE,
                    ErrorHelper.UNAVAILABLE_MESSAGE);
            return;
        }
        if (quoteResponse.getStatus() < 200 || quoteResponse.getStatus() >= 300) {
            ErrorHelper.show(request, response, quoteResponse.getStatus(),
                    ApiClient.errorMessage(quoteResponse.getBody()));
            return;
        }

        JsonObject quote = quoteResponse.getBody();
        request.setAttribute("doctorId", doctorId);
        request.setAttribute("slotId", slotId);
        request.setAttribute("doctorName", doctor.get("name").getAsString());
        request.setAttribute("room", doctor.get("room").getAsString());
        request.setAttribute("slotDate", slot.get("slot_date").getAsString());
        request.setAttribute("slotTime", formatTime(slot.get("start_time").getAsString()));
        request.setAttribute("consultationFeeFormatted", money(quote, "consultation_fee"));
        request.setAttribute("loyaltyDiscountFormatted", money(quote, "loyalty_discount"));
        request.setAttribute("insuranceCoveredFormatted", money(quote, "insurance_covered"));
        request.setAttribute("bookingFeeFormatted", money(quote, "booking_fee"));
        request.setAttribute("totalFormatted", money(quote, "total"));
        request.getRequestDispatcher("/book.jsp").forward(request, response);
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

    private static String money(JsonObject object, String field) {
        double value = object.has(field) ? object.get(field).getAsDouble() : 0.0;
        return String.format(Locale.US, "%.2f EGP", value);
    }

}