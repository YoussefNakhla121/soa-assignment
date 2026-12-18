<%@ page contentType="text/html; charset=UTF-8" pageEncoding="UTF-8" %>
<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Confirm Booking | MediBook-33</title>
</head>
<body>
<%@ include file="/WEB-INF/navigation.jspf" %>
<main>
    <h1>Review &amp; Confirm Appointment</h1>

    <p><strong>Doctor:</strong> <c:out value="${doctorName}"/></p>
    <p><strong>Room:</strong> <c:out value="${room}"/></p>
    <p><strong>Date:</strong> <c:out value="${slotDate}"/></p>
    <p><strong>Time:</strong> <c:out value="${slotTime}"/></p>

    <h2>Price Breakdown</h2>
    <ul>
        <li>Consultation fee: <c:out value="${consultationFeeFormatted}"/></li>
        <li>Loyalty discount: <c:out value="${loyaltyDiscountFormatted}"/></li>
        <li>Insurance covered: <c:out value="${insuranceCoveredFormatted}"/></li>
        <li>Booking fee: <c:out value="${bookingFeeFormatted}"/></li>
        <li><strong>Total: <c:out value="${totalFormatted}"/></strong></li>
    </ul>

    <form id="bookForm" method="post" action="<c:url value='/BookServlet'/>">
        <input type="hidden" name="doctor_id" value="<c:out value='${doctorId}'/>">
        <input type="hidden" name="slot_id" value="<c:out value='${slotId}'/>">

        <label for="reason">Reason for visit</label>
        <input id="reason" type="text" name="reason" maxlength="255" required>

        <button id="confirmBtn" type="submit">Confirm</button>
    </form>
</main>
<script>
    document.getElementById("bookForm").addEventListener("submit", function () {
        var btn = document.getElementById("confirmBtn");
        if (btn) {
            btn.disabled = true;
        }
    });
</script>
</body>
</html>