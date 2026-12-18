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
<%@ include file="/WEB-INF/navigation.jspf" %>
<main>
    <h1>Appointment Confirmation</h1>
    <c:choose>
        <c:when test="${not empty conf}">
            <p><strong>Appointment number:</strong> <c:out value="${conf.appointment_number}"/></p>
            <p><strong>Doctor:</strong> <c:out value="${conf.doctor}"/></p>
            <p><strong>Room:</strong> <c:out value="${conf.room}"/></p>
            <p><strong>Date:</strong> <c:out value="${conf.date}"/></p>
            <p><strong>Time:</strong> <c:out value="${conf.time}"/></p>
            <p><strong>Total to pay:</strong> <c:out value="${conf.total_formatted}"/></p>
            <p><strong>Notification status:</strong> <c:out value="${conf.notification}"/></p>
        </c:when>
        <c:otherwise>
            <p>No active booking confirmation to display.</p>
        </c:otherwise>
    </c:choose>
    <p><a href="<c:url value='/index'/>">Back to doctors</a></p>
</main>
</body>
</html>