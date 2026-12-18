package medibook.web;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import edu.medi.medibook.client.ApiClient;
import edu.medi.medibook.client.ErrorHelper;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

import java.io.IOException;

final class BrowseSupport {
    private BrowseSupport() {
    }

    static String doctorServiceUrl() throws IOException {
        String url = new ApiClient().getDoctorServiceUrl();
        if (url == null || url.isBlank()) {
            throw new IOException("Missing DOCTOR_SERVICE_URL in config.properties");
        }
        return url.replaceAll("/+$", "");
    }

    static String errorMessage(JsonElement json, int status) {
        if (json != null && json.isJsonObject()) {
            JsonObject root = json.getAsJsonObject();
            if (root.has("error") && root.get("error").isJsonObject()) {
                JsonObject error = root.getAsJsonObject("error");
                if (error.has("message") && error.get("message").isJsonPrimitive()) {
                    return error.get("message").getAsString();
                }
            }
        }
        return "Doctor service returned HTTP " + status;
    }

    static void forwardError(
            HttpServletRequest request,
            HttpServletResponse response,
            String message
    ) throws ServletException, IOException {
        forwardError(request, response, HttpServletResponse.SC_INTERNAL_SERVER_ERROR, message);
    }

    static void forwardError(
            HttpServletRequest request,
            HttpServletResponse response,
            int status,
            String message
    ) throws ServletException, IOException {
        ErrorHelper.show(request, response, status, message);
    }

    static int responseStatus(ApiClient.ApiResponse apiResponse) {
        return apiResponse.isUnavailable()
                ? HttpServletResponse.SC_SERVICE_UNAVAILABLE
                : apiResponse.getStatus();
    }

    static String requiredString(JsonObject object, String field) {
        if (!object.has(field) || !object.get(field).isJsonPrimitive()) {
            throw new IllegalArgumentException("Invalid Doctor service response");
        }
        return object.get(field).getAsString();
    }

    static String optionalString(JsonObject object, String field) {
        if (!object.has(field) || object.get(field).isJsonNull()) {
            return "";
        }
        return requiredString(object, field);
    }
}
