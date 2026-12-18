package edu.medi.medibook.client;

import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;

import java.io.IOException;

public final class ErrorHelper {
    public static final String UNAVAILABLE_MESSAGE =
            "This service is temporarily unavailable, please try again";
    private static final String DEFAULT_MESSAGE = "An unexpected error occurred.";

    private ErrorHelper() {
    }

    public static void show(
            HttpServletRequest request,
            HttpServletResponse response,
            int status,
            String message
    ) throws ServletException, IOException {
        if (status >= 400) {
            response.setStatus(status);
        }
        request.setAttribute("errorStatus", status);
        request.setAttribute("errorMessage",
                message == null || message.isBlank()
                        ? DEFAULT_MESSAGE
                        : message);
        response.setContentType("text/html;charset=UTF-8");
        request.getRequestDispatcher("/error.jsp").forward(request, response);
    }
}
