<%@ page contentType="text/html; charset=UTF-8" %>
  <%@ page import="java.util.List, java.util.Map" %>
    <!DOCTYPE html>
    <html>

    <head>
      <title>MediBook - Doctor Dashboard</title>
    </head>

    <body>
      <nav>
        <a href="<%= request.getContextPath() %>/doctors">Doctors</a> |
        <a href="<%= request.getContextPath() %>/my-appointments">My appointments</a> |
        <a href="<%= request.getContextPath() %>/DoctorDashboardServlet">Doctor dashboard</a> |
        <a href="<%= request.getContextPath() %>/LogoutServlet">Logout</a>
      </nav>

      <h1>Doctor Dashboard</h1>

      <form method="get" action="<%= request.getContextPath() %>/DoctorDashboardServlet">
        <label for="doctor_id">Doctor:</label>
        <select id="doctor_id" name="doctor_id">
          <% List<Map<String, Object>> doctors =
            (List<Map<String, Object>>) request.getAttribute("doctors");
              Integer selectedDoctorId = (Integer) request.getAttribute("selectedDoctorId");
              if (doctors != null) {
              for (Map<String, Object> d : doctors) {
                Integer id = (Integer) d.get("doctor_id");
                String sel = (selectedDoctorId != null && selectedDoctorId.equals(id)) ? " selected" : "";
                %>
                <option value="<%= id %>" <%=sel %>><%= d.get("name") %> (<%= d.get("specialty") %>)</option>
                <% } } %>
        </select>

        <label for="date">Date:</label>
        <input type="date" id="date" name="date" value="<%= request.getAttribute("selectedDate") %>" />
        <button type="submit">Load</button>
      </form>

      <% List<Map<String, Object>> appointments =
        (List<Map<String, Object>>) request.getAttribute("appointments");
          if (appointments == null || appointments.isEmpty()) {
          %>
          <p>No appointments on this date</p>
          <% } else { %>
            <table border="1" cellpadding="6">
              <thead>
                <tr>
                  <th>Time</th>
                  <th>Patient</th>
                  <th>Reason</th>
                  <th>Status</th>
                  <th>Action</th>
                </tr>
              </thead>
              <tbody>
                <% for (Map<String, Object> row : appointments) {
                  String status = String.valueOf(row.get("status"));
                  %>
                  <tr>
                    <td>
                      <%= row.get("start_time") %>
                    </td>
                    <td>
                      <%= row.get("patient_name") %>
                    </td>
                    <td>
                      <%= row.get("reason") %>
                    </td>
                    <td>
                      <%= status %>
                    </td>
                    <td>
                      <% if ("CONFIRMED".equals(status)) { %>
                        <form method="post" action="<%= request.getContextPath() %>/CompleteServlet"
                          style="display:inline;">
                          <input type="hidden" name="appointment_id" value="<%= row.get("appointment_id") %>" />
                          <input type="hidden" name="doctor_id" value="<%= selectedDoctorId %>" />
                          <input type="hidden" name="date" value="<%= request.getAttribute("selectedDate") %>" />
                          <button type="submit">Mark completed</button>
                        </form>
                        <% } %>
                    </td>
                  </tr>
                  <% } %>
              </tbody>
            </table>
            <% } %>
    </body>

    </html>