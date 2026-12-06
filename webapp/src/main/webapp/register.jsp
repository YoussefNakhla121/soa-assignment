<%@ page contentType="text/html; charset=UTF-8" pageEncoding="UTF-8" %>
<!doctype html>
<html>
<head><meta charset="UTF-8"><title>Register | MediBook-33</title></head>
<body>
<h1>MediBook-33 Registration</h1>
<form method="post" action="${pageContext.request.contextPath}/RegisterServlet">
    <label>Name <input type="text" name="name" required></label><br>
    <label>Email <input type="email" name="email" required></label><br>
    <label>Phone <input type="text" name="phone" pattern="01[0-9]{9}" required></label><br>
    <label>Password <input type="password" name="password" minlength="6" required></label><br>
    <label>Insurance
        <select name="insurance_plan_code">
            <option value="NONE">None</option>
            <option value="BASIC">BASIC</option>
            <option value="GOLD">GOLD</option>
            <option value="STAFF">STAFF</option>
        </select>
    </label><br>
    <button type="submit">Register</button>
</form>
<a href="${pageContext.request.contextPath}/login.jsp">Login</a>
</body>
</html>
