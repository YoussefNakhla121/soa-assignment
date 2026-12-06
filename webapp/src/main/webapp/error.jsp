<%@ page contentType="text/html; charset=UTF-8" pageEncoding="UTF-8" %>
<!doctype html>
<html>
<head><meta charset="UTF-8"><title>Error | MediBook-33</title></head>
<body>
<h1>Request could not be completed</h1>
<p><%= request.getAttribute("errorMessage") != null
        ? request.getAttribute("errorMessage")
        : "An unexpected error occurred" %></p>
<a href="${pageContext.request.contextPath}/login.jsp">Back to login</a>
</body>
</html>
