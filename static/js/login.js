const BASE_URL = 'http://127.0.0.1:5000'; 

document.addEventListener('DOMContentLoaded', function() {
    const loginForm = document.getElementById('loginForm');
    const messageElement = document.getElementById('message');
    
    // Helper to redirect based on role
    function redirectToDashboard(role) {
        window.location.href = '/'; 
    }
    //event listener for submitting the password
    loginForm.addEventListener('submit', function(event) {
        event.preventDefault(); // Stop the default browser form submission
        messageElement.textContent = ''; // Clear previous messages

        const username = document.getElementById('username').value;
        const password = document.getElementById('password').value;

        //send the username/password as a json to the flask api
        fetch(`${BASE_URL}/api/login`, { // Target the secure Flask API endpoint
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ username: username, password: password })
        }) //flask authenticates
        .then(response => {
            if (response.ok) {
                return response.json();
            } else {
                // If login fails (e.g., 401 Unauthorized), extract the error message
                return response.json().then(data => { throw new Error(data.error || 'Login failed'); });
            }
        })
        .then(data => {
            // --- SUCCESSFUL LOGIN ---
            
            // 1. Store the user's role and database ID
            localStorage.setItem('userRole', data.role);
            localStorage.setItem('currentUserId', data.id);
            
            // 2. If the user is a student, store the enrollment ID needed for dropping classes, theres probably a better way 
            // to do this but this works
            if (data.role === 'student') {
                localStorage.setItem('studentEnrollmentId', data.student_enrollment_id);
                localStorage.setItem('studentName', data.student_name);
            }

            if (data.role === "admin") {
                window.location.href = "/admin";
            } else {
                window.location.href = "/";
            }

            messageElement.textContent = `Login successful! Redirecting...`;
            
            // 3. Redirect to the Flask root route
            redirectToDashboard(data.role);
        })
        .catch(error => {
            // Display any errors
            console.error('Login Error:', error);
            messageElement.textContent = `Error: ${error.message}`;
        });
    });
});