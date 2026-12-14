package edu.medi.medibook.servlet;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import edu.medi.medibook.client.ApiClient;
import edu.medi.medibook.client.ApiClient.ApiResponse;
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
        HttpSession session = request.getSession(false);
        Object patientIdObj = session == null ? null : session.getAttribute("patient_id");
        if (!(patientIdObj instanceof Integer)) {
            response.sendRedirect(request.getContextPath() + "/login.jsp");
            return;
        }
        int patientId = (Integer) patientIdObj;

        Integer doctorId = parsePositiveInt(request.getParameter("doctor_id"));
        Integer slotId = parsePositiveInt(request.getParameter("slot_id"));
        if (doctorId == null || slotId == null) {
            forwardError(request, response, "Invalid doctor or slot selection.");
            return;
        }

        ApiResponse doctorResp = apiClient.get(
                apiClient.getDoctorServiceUrl(), "/api/doctors/" + doctorId);
        if (doctorResp.isUnavailable()) {
            forwardError(request, response, ApiClient.UNAVAILABLE_MESSAGE);
            return;
        }
        if (doctorResp.getStatus() != 200) {
            forwardError(request, response, ApiClient.errorMessage(doctorResp.getBody()));
            return;
        }

        ApiResponse slotResp = apiClient.get(
                apiClient.getDoctorServiceUrl(), "/api/slots/" + slotId);
        if (slotResp.isUnavailable()) {
            forwardError(request, response, ApiClient.UNAVAILABLE_MESSAGE);
            return;
        }
        if (slotResp.getStatus() != 200) {
            forwardError(request, response, ApiClient.errorMessage(slotResp.getBody()));
            return;
        }

        JsonObject slotJson = slotResp.getBody();
        String status = getStringOrEmpty(slotJson, "status");
        if (!"AVAILABLE".equalsIgnoreCase(status)) {
            forwardError(request, response, "This slot is no longer available.");
            return;
        }

        JsonObject quoteReq = new JsonObject();
        quoteReq.addProperty("patient_id", patientId);
        quoteReq.addProperty("doctor_id", doctorId);

        ApiResponse quoteResp = apiClient.post(
                apiClient.getBillingServiceUrl(), "/api/billing/quote", quoteReq);
        if (quoteResp.isUnavailable()) {
            forwardError(request, response, ApiClient.UNAVAILABLE_MESSAGE);
            return;
        }
        if (quoteResp.getStatus() < 200 || quoteResp.getStatus() >= 300) {
            forwardError(request, response, ApiClient.errorMessage(quoteResp.getBody()));
            return;
        }

        JsonObject doctorJson = doctorResp.getBody();
        JsonObject quoteJson = quoteResp.getBody();

        request.setAttribute("doctorId", doctorId);
        request.setAttribute("slotId", slotId);
        request.setAttribute("doctorName", getStringOrEmpty(doctorJson, "name"));
        request.setAttribute("room", getStringOrEmpty(doctorJson, "room"));
        request.setAttribute("slotDate", getFirstNonEmpty(slotJson, "date", "slot_date"));
        request.setAttribute("slotTime", getFirstNonEmpty(slotJson, "start_time", "time", "slot_time"));

        request.setAttribute("consultationFeeFormatted",
                formatEgp(getDoubleOrZero(quoteJson, "consultation_fee")));
        request.setAttribute("loyaltyDiscountFormatted",
                formatEgp(getDoubleOrZero(quoteJson, "loyalty_discount")));
        request.setAttribute("insuranceCoveredFormatted",
                formatEgp(getDoubleOrZero(quoteJson, "insurance_covered")));
        request.setAttribute("bookingFeeFormatted",
                formatEgp(getDoubleOrZero(quoteJson, "booking_fee")));
        request.setAttribute("totalFormatted",
                formatEgp(getDoubleOrZero(quoteJson, "total")));

        request.getRequestDispatcher("/book.jsp").forward(request, response);
    }

    private static String formatEgp(double value) {
        return String.format(Locale.US, "%.2f EGP", value);
    }

    private static Integer parsePositiveInt(String raw) {
        if (raw == null || raw.isBlank()) {
            return null;
        }
        try {
            int val = Integer.parseInt(raw.trim());
            return val > 0 ? val : null;
        } catch (NumberFormatException ex) {
            return null;
        }
    }

    private static String getStringOrEmpty(JsonObject obj, String key) {
        if (obj != null && obj.has(key) && !obj.get(key).isJsonNull()) {
            return obj.get(key).getAsString();
        }
        return "";
    }

    private static String getFirstNonEmpty(JsonObject obj, String... keys) {
        for (String k : keys) {
            String val = getStringOrEmpty(obj, k);
            if (!val.isBlank()) {
                return val;
            }
        }
        return "";
    }

    private static double getDoubleOrZero(JsonObject obj, String key) {
        if (obj != null && obj.has(key) && !obj.get(key).isJsonNull()) {
            JsonElement el = obj.get(key);
            if (el.isJsonPrimitive()) {
                return el.getAsDouble();
            }
        }
        return 0.0;
    }

    private static void forwardError(HttpServletRequest req, HttpServletResponse resp, String msg)
            throws ServletException, IOException {
        req.setAttribute("errorMessage", msg);
        req.getRequestDispatcher("/error.jsp").forward(req, resp);
    }
}