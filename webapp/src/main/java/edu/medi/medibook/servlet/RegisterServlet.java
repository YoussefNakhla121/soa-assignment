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

import java.io.IOException;

@WebServlet("/RegisterServlet")
public class RegisterServlet extends HttpServlet {
    private final ApiClient apiClient = new ApiClient();

    @Override
    protected void doPost(HttpServletRequest request, HttpServletResponse response)
            throws ServletException, IOException {
        JsonObject body = new JsonObject();
        body.addProperty("name", request.getParameter("name"));
        body.addProperty("email", request.getParameter("email"));
        body.addProperty("phone", request.getParameter("phone"));
        body.addProperty("password", request.getParameter("password"));

        String plan = request.getParameter("insurance_plan_code");
        if (plan != null && !plan.isBlank() && !"NONE".equalsIgnoreCase(plan)) {
            body.addProperty("insurance_plan_code", plan);
        }

        ApiResponse result = apiClient.post(
                apiClient.getPatientServiceUrl(), "/api/patients/register", body);

        if (result.getStatus() >= 200 && result.getStatus() < 300) {
            response.sendRedirect(request.getContextPath() + "/login.jsp");
            return;
        }

        ErrorHelper.show(request, response,
                result.isUnavailable() ? HttpServletResponse.SC_SERVICE_UNAVAILABLE : result.getStatus(),
                result.isUnavailable()
                        ? ErrorHelper.UNAVAILABLE_MESSAGE
                        : ApiClient.errorMessage(result.getBody()));
    }
}
