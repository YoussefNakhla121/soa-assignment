<%@ page contentType="text/html; charset=UTF-8" pageEncoding="UTF-8" %>
<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<c:set var="conf" value="${sessionScope.bookingConfirmation}"/>
<c:remove var="bookingConfirmation" scope="session"/>
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Booking Confirmed | MediBook-33</title>
</head>
<body>
<main>
    <h1>Appointment Confirmation</h1>
    <c:choose>
        <c:when test="${not empty conf}">
            <p><strong>Appointment number:</strong> <c:out value="${conf['appointment_number'].asString}"/></p>
            <p><strong>Doctor:</strong> <c:out value="${conf['doctor'].asString}"/></p>
            <p><strong>Room:</strong> <c:out value="${conf['room'].asString}"/></p>
            <p><strong>Date:</strong> <c:out value="${conf['date'].asString}"/></p>
            <p><strong>Time:</strong> <c:out value="${conf['time'].asString}"/></p>
            <p><strong>Total to pay:</strong> <c:out value="${conf['total_formatted'].asString}"/></p>
            <p><strong>Notification status:</strong> <c:out value="${conf['notification'].asString}"/></p>
        </c:when>
        <c:otherwise>
            <p>No active booking confirmation to display.</p>
        </c:otherwise>
    </c:choose>
    <p><a href="<c:url value='/index'/>">Back to doctors</a></p>
</main>
</body>
</html>