<%@ page contentType="text/html; charset=UTF-8" pageEncoding="UTF-8" %>
<%@ taglib prefix="c" uri="jakarta.tags.core" %>
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>MediBook | Available slots</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 2rem auto; max-width: 900px; padding: 0 1rem; color: #233044; }
        h1 { margin-bottom: .4rem; }
        .date-group { border: 1px solid #d6deea; border-radius: 8px; padding: 1rem; margin: .8rem 0; }
        .slots { display: flex; flex-wrap: wrap; gap: .5rem; padding: 0; list-style: none; }
        .slots li { background: #edf5ff; border-radius: 5px; padding: .45rem .7rem; }
        .muted { color: #5b6778; }
    </style>
</head>
<body>
<%@ include file="/WEB-INF/navigation.jspf" %>
<main>
    <h1>Available appointment slots</h1>
    <p class="muted">Doctor <c:out value="${doctorId}"/></p>
    <p><a href="<c:url value='/index'/>">Back to doctors</a></p>

    <form action="<c:url value='/slots'/>" method="get">
        <input type="hidden" name="doctorId" value="<c:out value='${doctorId}'/>">
        <label for="date">Filter by date</label>
        <input id="date" type="date" name="date" value="<c:out value='${selectedDate}'/>">
        <button type="submit">Filter</button>
    </form>

    <c:choose>
        <c:when test="${empty slotsByDate}">
            <p>No available slots were found for this doctor.</p>
        </c:when>
        <c:otherwise>
            <c:forEach items="${slotsByDate}" var="dateGroup">
                <section class="date-group">
                    <h2><c:out value="${dateGroup.key}"/></h2>
                    <ul class="slots">
                        <c:forEach items="${dateGroup.value}" var="slot">
                            <li>
                                <c:out value="${slot.startTime}"/>
                                <a href="<c:url value='/QuoteServlet'><c:param name='doctor_id' value='${doctorId}'/><c:param name='slot_id' value='${slot.slotId}'/></c:url>">Book</a>
                            </li>
                        </c:forEach>
                    </ul>
                </section>
            </c:forEach>
        </c:otherwise>
    </c:choose>
</main>
</body>
</html>
