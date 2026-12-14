<%@ page contentType="text/html; charset=UTF-8" pageEncoding="UTF-8" %>
<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<!doctype html>
<html>
<head><meta charset="UTF-8"><title>Error | MediBook-33</title></head>
<body>
<h1>Request could not be completed</h1>
<p><c:out value="${requestScope.errorMessage}" default="An unexpected error occurred"/></p>
<a href="${pageContext.request.contextPath}/login.jsp">Back to login</a>
<c:if test="${not empty sessionScope.patient_id}">
    | <a href="${pageContext.request.contextPath}/doctors">Back to doctors</a>
</c:if>
</body>
</html>
