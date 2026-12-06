package medibook.web;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

import java.io.IOException;
import java.io.InputStream;
import java.util.Properties;

final class BrowseSupport {
    private BrowseSupport() {
    }

    static String doctorServiceUrl() throws IOException {
        Properties properties = new Properties();
        try (InputStream input = BrowseSupport.class.getClassLoader()
                .getResourceAsStream("config.properties")) {
            if (input == null) {
                throw new IOException("Missing config.properties");
            }
            properties.load(input);
        }

        String url = properties.getProperty("doctor.url");
        if (url == null || url.isBlank()) {
            throw new IOException("Missing doctor.url in config.properties");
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
        request.setAttribute("errorMessage", message);
        request.getRequestDispatcher("/error.jsp").forward(request, response);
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
