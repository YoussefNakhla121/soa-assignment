<%@ page contentType="text/html; charset=UTF-8" pageEncoding="UTF-8" %>
<!doctype html>
<html>
<head><meta charset="UTF-8"><title>MediBook-33</title></head>
<body>
<h1>MediBook-33</h1>
<p>Welcome, ${sessionScope.patient_name}</p>
<p>Browse doctors and appointments through the webapp.</p>
<a href="${pageContext.request.contextPath}/LogoutServlet">Logout</a>
</body>
</html>
