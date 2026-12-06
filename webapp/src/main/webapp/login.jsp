<%@ page contentType="text/html; charset=UTF-8" pageEncoding="UTF-8" %>
<!doctype html>
<html>
<head><meta charset="UTF-8"><title>Login | MediBook-33</title></head>
<body>
<h1>MediBook-33 Login</h1>
<form method="post" action="${pageContext.request.contextPath}/LoginServlet">
    <label>Email <input type="email" name="email" required></label><br>
    <label>Password <input type="password" name="password" required></label><br>
    <button type="submit">Login</button>
</form>
<a href="${pageContext.request.contextPath}/register.jsp">Register</a>
</body>
</html>
