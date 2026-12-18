package edu.medi.medibook.client;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import java.io.IOException;
import java.io.InputStream;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;
import java.util.Properties;

public class ApiClient {
    public static final String UNAVAILABLE_MESSAGE = "This service is temporarily unavailable, please try again";

    private static final Properties CONFIG = loadConfig();
    private final HttpClient httpClient;

    public ApiClient() {
        this.httpClient = HttpClient.newBuilder()
                .connectTimeout(Duration.ofSeconds(3))
                .build();
    }

    public ApiResponse get(String baseUrl, String path) {
        return send(baseUrl, path, "GET", null);
    }

    public ApiResponse post(String baseUrl, String path, JsonObject body) {
        return send(baseUrl, path, "POST", body);
    }

    public ApiResponse put(String baseUrl, String path, JsonObject body) {
        return send(baseUrl, path, "PUT", body);
    }

    public String getPatientServiceUrl() {
        return CONFIG.getProperty("PATIENT_SERVICE_URL");
    }

    public String getDoctorServiceUrl() {
        return CONFIG.getProperty("DOCTOR_SERVICE_URL");
    }

    public String getBillingServiceUrl() {
        return CONFIG.getProperty("BILLING_SERVICE_URL");
    }

    public String getAppointmentServiceUrl() {
        return CONFIG.getProperty("APPOINTMENT_SERVICE_URL");
    }

    public static String errorMessage(JsonObject body) {
        if (body != null && body.has("error")
                && body.get("error").isJsonObject()) {
            JsonObject error = body.getAsJsonObject("error");
            if (error.has("message") && error.get("message").isJsonPrimitive()
                    && !error.get("message").isJsonNull()) {
                return error.get("message").getAsString();
            }
        }
        return "The service request failed";
    }

    private ApiResponse send(String baseUrl, String path, String method, JsonObject body) {
        HttpRequest.Builder builder = HttpRequest.newBuilder()
                .uri(URI.create(baseUrl + path))
                .timeout(Duration.ofSeconds(3))
                .header("Accept", "application/json");

        if ("GET".equals(method)) {
            builder.GET();
        } else if ("PUT".equals(method)) {
            builder.PUT(HttpRequest.BodyPublishers.ofString(
                    body == null ? "{}" : body.toString()));
            builder.header("Content-Type", "application/json");
        } else {
            builder.POST(HttpRequest.BodyPublishers.ofString(
                    body == null ? "{}" : body.toString()));
            builder.header("Content-Type", "application/json");
        }

        try {
            HttpResponse<String> response = httpClient.send(
                    builder.build(), HttpResponse.BodyHandlers.ofString());
            JsonElement parsed = parseJson(response.body());
            JsonObject objectBody = parsed.isJsonObject()
                    ? parsed.getAsJsonObject()
                    : new JsonObject();
            return new ApiResponse(response.statusCode(), objectBody, parsed, false);
        } catch (IOException exception) {
            return ApiResponse.unavailable();
        } catch (InterruptedException exception) {
            Thread.currentThread().interrupt();
            return ApiResponse.unavailable();
        }
    }

    private static JsonElement parseJson(String json) {
        if (json == null || json.isBlank()) {
            return new JsonObject();
        }
        return JsonParser.parseString(json);
    }

    private static Properties loadConfig() {
        Properties properties = new Properties();
        try (InputStream input = ApiClient.class.getClassLoader()
                .getResourceAsStream("config.properties")) {
            if (input != null) {
                properties.load(input);
            }
        } catch (IOException exception) {
            throw new IllegalStateException("Unable to load config.properties", exception);
        }
        return properties;
    }

    public static final class ApiResponse {
        private final int status;
        private final JsonObject body;
        private final JsonElement json;
        private final boolean unavailable;

        public ApiResponse(int status, JsonObject body) {
            this(status, body, body, false);
        }

        private ApiResponse(
                int status,
                JsonObject body,
                JsonElement json,
                boolean unavailable
        ) {
            this.status = status;
            this.body = body;
            this.json = json;
            this.unavailable = unavailable;
        }

        public static ApiResponse unavailable() {
            JsonObject body = new JsonObject();
            JsonObject error = new JsonObject();
            error.addProperty("code", "SERVICE_UNAVAILABLE");
            error.addProperty("message", UNAVAILABLE_MESSAGE);
            body.add("error", error);
            return new ApiResponse(503, body, body, true);
        }

        public int getStatus() {
            return status;
        }

        public JsonObject getBody() {
            return body;
        }

        public JsonElement getJson() {
            return json;
        }

        public boolean isUnavailable() {
            return unavailable;
        }
    }
}
