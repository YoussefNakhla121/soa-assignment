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

@WebServlet("/LoginServlet")
public class LoginServlet extends HttpServlet {
    private final ApiClient apiClient = new ApiClient();

    @Override
    protected void doPost(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException {
        JsonObject body = new JsonObject();
        body.addProperty("email", request.getParameter("email"));
        body.addProperty("password", request.getParameter("password"));

        ApiResponse result = apiClient.post(
                apiClient.getPatientServiceUrl(), "/api/patients/login", body);

        if (result.getStatus() >= 200 && result.getStatus() < 300) {
            JsonObject patient = result.getBody();
            HttpSession session = request.getSession();
            session.setAttribute("patient_id",
                    patient.get("patient_id").getAsInt());
            session.setAttribute("patient_name",
                    patient.get("name").getAsString());
            response.sendRedirect(request.getContextPath() + "/doctors");
            return;
        }

        ErrorHelper.show(request, response,
                result.isUnavailable() ? HttpServletResponse.SC_SERVICE_UNAVAILABLE : result.getStatus(),
                result.isUnavailable()
                        ? ErrorHelper.UNAVAILABLE_MESSAGE
                        : ApiClient.errorMessage(result.getBody()));
    }
}
