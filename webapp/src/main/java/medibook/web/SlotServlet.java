package medibook.web;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import edu.medi.medibook.client.ApiClient;
import jakarta.servlet.ServletException;
import jakarta.servlet.annotation.WebServlet;
import jakarta.servlet.http.HttpServlet;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

import java.io.IOException;
import java.net.URLEncoder;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;

@WebServlet("/slots")
public class SlotServlet extends HttpServlet {
    private final ApiClient apiClient = new ApiClient();

    @Override
    protected void doGet(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException {
        String doctorId = request.getParameter("doctorId");
        if (doctorId == null || !doctorId.matches("[1-9][0-9]*")) {
            BrowseSupport.forwardError(request, response,
                    HttpServletResponse.SC_BAD_REQUEST, "A valid doctor ID is required.");
            return;
        }

        String baseUrl;
        try {
            baseUrl = BrowseSupport.doctorServiceUrl();
        } catch (IOException exception) {
            BrowseSupport.forwardError(request, response, exception.getMessage());
            return;
        }

        String path = "/api/doctors/" + doctorId + "/slots";
        String date = request.getParameter("date");
        if (date != null && !date.isBlank()) {
            date = date.trim();
            path += "?date=" + URLEncoder.encode(date, StandardCharsets.UTF_8);
        }

        ApiClient.ApiResponse slotsResponse = apiClient.get(baseUrl, path);
        if (slotsResponse.getStatus() != HttpServletResponse.SC_OK) {
            BrowseSupport.forwardError(
                    request,
                    response,
                    BrowseSupport.responseStatus(slotsResponse),
                    BrowseSupport.errorMessage(slotsResponse.getJson(), slotsResponse.getStatus())
            );
            return;
        }

        TreeMap<String, List<Map<String, Object>>> slotsByDate = new TreeMap<>();
        try {
            JsonElement json = slotsResponse.getJson();
            if (json == null || !json.isJsonArray()) {
                throw new IllegalArgumentException("Invalid Doctor service response");
            }

            JsonArray slots = json.getAsJsonArray();
            for (JsonElement element : slots) {
                if (!element.isJsonObject()) {
                    throw new IllegalArgumentException("Invalid Doctor service response");
                }
                JsonObject slot = element.getAsJsonObject();
                String status = BrowseSupport.requiredString(slot, "status");
                if (!"AVAILABLE".equals(status)) {
                    continue;
                }

                String slotDate = BrowseSupport.requiredString(slot, "slot_date");
                String startTime = BrowseSupport.requiredString(slot, "start_time");
                if (startTime.matches("[0-9]{2}:[0-9]{2}:[0-9]{2}")) {
                    startTime = startTime.substring(0, 5);
                }

                Map<String, Object> values = new LinkedHashMap<>();
                values.put("slotId", BrowseSupport.requiredString(slot, "slot_id"));
                values.put("startTime", startTime);
                slotsByDate.computeIfAbsent(slotDate, _key -> new ArrayList<>()).add(values);
            }
        } catch (IllegalArgumentException exception) {
            BrowseSupport.forwardError(request, response,
                    HttpServletResponse.SC_BAD_GATEWAY, exception.getMessage());
            return;
        }

        for (List<Map<String, Object>> slots : slotsByDate.values()) {
            slots.sort(Comparator.comparing(slot -> (String) slot.get("startTime")));
        }

        request.setAttribute("doctorId", doctorId);
        request.setAttribute("selectedDate", date == null ? "" : date);
        request.setAttribute("slotsByDate", slotsByDate);
        request.getRequestDispatcher("/slots.jsp").forward(request, response);
    }
}
