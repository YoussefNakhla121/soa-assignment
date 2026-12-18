<%@ page contentType="text/html; charset=UTF-8" pageEncoding="UTF-8" %>
<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>MediBook | My appointments</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 2rem auto; max-width: 1000px; padding: 0 1rem; color: #233044; }
        header { margin-bottom: 1.5rem; }
        header nav { display: flex; gap: 1rem; }
        table { border-collapse: collapse; width: 100%; }
        th, td { border: 1px solid #d6deea; padding: .7rem; text-align: left; }
        th { background: #edf5ff; }
    </style>
</head>
<body>
<%@ include file="/WEB-INF/navigation.jspf" %>
<main>
    <h1>My appointments</h1>
    <c:choose>
        <c:when test="${empty appointments}">
            <p>You have no appointments yet</p>
        </c:when>
        <c:otherwise>
            <table>
                <thead>
                <tr>
                    <th>Appointment</th>
                    <th>Doctor</th>
                    <th>Date</th>
                    <th>Time</th>
                    <th>Reason</th>
                    <th>Status</th>
                    <th>Action</th>
                </tr>
                </thead>
                <tbody>
                <c:forEach items="${appointments}" var="appointment">
                    <tr>
                        <td>#<c:out value="${appointment.appointmentId}"/></td>
                        <td>
                            <c:out value="${appointment.doctor}"/>
                            <c:if test="${not empty appointment.room}">
                                (Room <c:out value="${appointment.room}"/>)
                            </c:if>
                        </td>
                        <td><c:out value="${appointment.date}"/></td>
                        <td><c:out value="${appointment.time}"/></td>
                        <td><c:out value="${appointment.reason}"/></td>
                        <td><c:out value="${appointment.status}"/></td>
                        <td>
                            <c:if test="${appointment.status == 'CONFIRMED'}">
                                <form action="<c:url value='/CancelServlet'/>" method="post">
                                    <input type="hidden" name="appointment_id"
                                           value="<c:out value='${appointment.appointmentId}'/>">
                                    <button type="submit">Cancel</button>
                                </form>
                            </c:if>
                        </td>
                    </tr>
                </c:forEach>
                </tbody>
            </table>
        </c:otherwise>
    </c:choose>
</main>
</body>
</html>
