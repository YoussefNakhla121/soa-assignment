<%@ page contentType="text/html; charset=UTF-8" pageEncoding="UTF-8" %>
<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<%@ taglib prefix="fmt" uri="jakarta.tags.fmt" %>
<fmt:setLocale value="en"/>
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>MediBook | Doctors</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 2rem auto; max-width: 900px; padding: 0 1rem; color: #233044; }
        h1 { margin-bottom: .4rem; }
        .filter { margin: 1.5rem 0; display: flex; gap: .6rem; align-items: center; }
        .doctor { border: 1px solid #d6deea; border-radius: 8px; padding: 1rem; margin: .8rem 0; }
        .doctor h2 { margin: 0 0 .4rem; font-size: 1.15rem; }
        a, button { color: #145da0; }
        button { padding: .45rem .8rem; cursor: pointer; }
        .muted { color: #5b6778; }
    </style>
</head>
<body>
<main>
    <h1>Find a doctor</h1>
    <p>Welcome, <c:out value="${sessionScope.patient_name}"/></p>
    <p class="muted">Browse doctors and view their available appointment slots.</p>
    <p><a href="<c:url value='/LogoutServlet'/>">Logout</a></p>

    <form class="filter" action="<c:url value='/doctors'/>" method="get">
        <label for="specialty">Specialty</label>
        <select id="specialty" name="specialty">
            <option value="">All specialties</option>
            <c:forEach items="${specialties}" var="specialty">
                <option value="<c:out value='${specialty}'/>"
                    <c:if test="${specialty eq selectedSpecialty}">selected</c:if>>
                    <c:out value="${specialty}"/>
                </option>
            </c:forEach>
        </select>
        <button type="submit">Filter</button>
    </form>

    <c:choose>
        <c:when test="${empty doctors}">
            <p>No doctors match this specialty.</p>
        </c:when>
        <c:otherwise>
            <c:forEach items="${doctors}" var="doctor">
                <article class="doctor">
                    <h2><c:out value="${doctor.name}"/></h2>
                    <p><strong>Specialty:</strong> <c:out value="${doctor.specialty}"/></p>
                    <p><strong>Consultation fee:</strong>
                        <fmt:formatNumber value="${doctor.consultationFee}" minFractionDigits="2" maxFractionDigits="2"/> EGP
                    </p>
                    <p><strong>Room:</strong> <c:out value="${doctor.room}"/></p>
                    <c:url var="slotsUrl" value="/slots">
                        <c:param name="doctorId" value="${doctor.doctorId}"/>
                    </c:url>
                    <a href="<c:out value='${slotsUrl}'/>">View available slots</a>
                </article>
            </c:forEach>
        </c:otherwise>
    </c:choose>
</main>
</body>
</html>
