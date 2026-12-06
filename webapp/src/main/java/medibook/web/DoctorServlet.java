package medibook.web;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import medibook.web.ApiClient;

import java.io.IOException;
import java.math.BigDecimal;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.TreeSet;

@WebServlet(urlPatterns = {"/index", "/doctors"})
public class DoctorServlet extends HttpServlet {
    @Override
    protected void doGet(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException {
        String baseUrl;
        try {
            baseUrl = BrowseSupport.doctorServiceUrl();
        } catch (IOException exception) {
            BrowseSupport.forwardError(request, response, exception.getMessage());
            return;
        }

        ApiClient.ApiResponse allResponse = ApiClient.get(baseUrl + "/api/doctors");
        if (allResponse.getStatusCode() != HttpServletResponse.SC_OK) {
            BrowseSupport.forwardError(
                    request,
                    response,
                    BrowseSupport.errorMessage(allResponse.getJson(), allResponse.getStatusCode())
            );
            return;
        }

        List<Map<String, Object>> allDoctors;
        try {
            allDoctors = doctorList(allResponse.getJson());
        } catch (IllegalArgumentException exception) {
            BrowseSupport.forwardError(request, response, exception.getMessage());
            return;
        }

        TreeSet<String> specialties = new TreeSet<>();
        for (Map<String, Object> doctor : allDoctors) {
            specialties.add((String) doctor.get("specialty"));
        }

        String selectedSpecialty = request.getParameter("specialty");
        if (selectedSpecialty == null) {
            selectedSpecialty = "";
        } else {
            selectedSpecialty = selectedSpecialty.trim();
        }

        List<Map<String, Object>> doctors = allDoctors;
        if (!selectedSpecialty.isEmpty()) {
            String url = baseUrl + "/api/doctors?specialty="
                    + URLEncoder.encode(selectedSpecialty, StandardCharsets.UTF_8);
            ApiClient.ApiResponse filteredResponse = ApiClient.get(url);
            if (filteredResponse.getStatusCode() != HttpServletResponse.SC_OK) {
                BrowseSupport.forwardError(
                        request,
                        response,
                        BrowseSupport.errorMessage(
                                filteredResponse.getJson(),
                                filteredResponse.getStatusCode()
                        )
                );
                return;
            }
            try {
                doctors = doctorList(filteredResponse.getJson());
            } catch (IllegalArgumentException exception) {
                BrowseSupport.forwardError(request, response, exception.getMessage());
                return;
            }
        }

        request.setAttribute("doctors", doctors);
        request.setAttribute("specialties", new ArrayList<>(specialties));
        request.setAttribute("selectedSpecialty", selectedSpecialty);
        request.getRequestDispatcher("/index.jsp").forward(request, response);
    }

    private static List<Map<String, Object>> doctorList(JsonElement json) {
        if (json == null || !json.isJsonArray()) {
            throw new IllegalArgumentException("Invalid Doctor service response");
        }

        List<Map<String, Object>> doctors = new ArrayList<>();
        JsonArray array = json.getAsJsonArray();
        for (JsonElement element : array) {
            if (!element.isJsonObject()) {
                throw new IllegalArgumentException("Invalid Doctor service response");
            }
            JsonObject doctor = element.getAsJsonObject();
            Map<String, Object> values = new LinkedHashMap<>();
            values.put("doctorId", BrowseSupport.requiredString(doctor, "doctor_id"));
            values.put("name", BrowseSupport.requiredString(doctor, "name"));
            values.put("specialty", BrowseSupport.requiredString(doctor, "specialty"));
            values.put("consultationFee", feeValue(doctor));
            values.put("room", BrowseSupport.optionalString(doctor, "room"));
            doctors.add(values);
        }
        return doctors;
    }

    private static BigDecimal feeValue(JsonObject doctor) {
        if (!doctor.has("consultation_fee") || !doctor.get("consultation_fee").isJsonPrimitive()) {
            throw new IllegalArgumentException("Invalid Doctor service response");
        }
        try {
            return doctor.get("consultation_fee").getAsBigDecimal();
        } catch (NumberFormatException exception) {
            throw new IllegalArgumentException("Invalid Doctor service response");
        }
    }
}
