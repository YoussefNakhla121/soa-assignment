<%@ page contentType="text/html; charset=UTF-8" pageEncoding="UTF-8" %>
<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<!doctype html>
<html>
<head><meta charset="UTF-8"><title>Error | MediBook-33</title></head>
<body>
<c:if test="${not empty sessionScope.patient_id}">
    <%@ include file="/WEB-INF/navigation.jspf" %>
</c:if>
<h1>Request could not be completed</h1>
<p><c:out value="${requestScope.errorMessage}" default="An unexpected error occurred"/></p>
<c:choose>
    <c:when test="${not empty requestScope.errorStatus}">
        <p>HTTP status: <c:out value="${requestScope.errorStatus}"/></p>
    </c:when>
    <c:when test="${not empty requestScope['jakarta.servlet.error.status_code']}">
        <p>HTTP status: <c:out value="${requestScope['jakarta.servlet.error.status_code']}"/></p>
    </c:when>
</c:choose>
<c:choose>
    <c:when test="${not empty sessionScope.patient_id}">
        <a href="<c:url value='/doctors'/>">Back to doctors</a>
    </c:when>
    <c:otherwise>
        <a href="<c:url value='/login.jsp'/>">Back to login</a>
    </c:otherwise>
</c:choose>
</body>
</html>
