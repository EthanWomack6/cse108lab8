// ======================================================
//  Student Dashboard - Fully Correct + Multi-Enrollment
// ======================================================

const BASE_URL = "http://127.0.0.1:5000";

document.addEventListener("DOMContentLoaded", init);

//initialize everything and fetch the classes, which will update the table
function init() {
    console.log("Student Dashboard Loaded");

    if (localStorage.getItem("userRole") !== "student") {
        window.location.href = "/login";
        return;
    }

    document.getElementById("logoutBtn").addEventListener("click", handleLogout);

    fetchClasses();
}

//helper functions


//shows error message
function showMessage(msg, error = false) {
    const m = document.getElementById("message");
    m.textContent = msg;
    m.style.color = error ? "red" : "green";
}

function getEnrollmentIds() {
    return JSON.parse(localStorage.getItem("studentEnrollmentIds") || "[]");
}

function saveEnrollmentIds(list) {
    localStorage.setItem("studentEnrollmentIds", JSON.stringify(list));
}

//async call to fetch the class list and update the table with it

async function fetchClasses() {
    showMessage("Loading...");

    try {
        const r = await fetch(`${BASE_URL}/api/classes`);
        const data = await r.json();

        if (!r.ok) throw new Error(data.error || "Failed to load classes");

        // Extract enrollment IDs each time from server response
        //enrollment id is the listing in the user database iirc
        updateEnrollmentIdsFromServer(data);

        renderClasses(data);
        showMessage("");

    } catch (err) {
        console.error(err);
        showMessage(err.message, true);
    }
}
// extract User Enrollment IDs from /api/classes
//checks what classes youre enrolled in
function updateEnrollmentIdsFromServer(classes) {
    const userId = parseInt(localStorage.getItem("currentUserId"));
    const myEnrollmentIds = [];

    classes.forEach(c => {
        c.students.forEach(s => {
            if (s.user_id === userId) {
                myEnrollmentIds.push(s.id);
            }
        });
    });

    saveEnrollmentIds(myEnrollmentIds);
}


// actually render the classes table
function renderClasses(classes) {
    const tbody = document.querySelector("#courseTable tbody");
    tbody.innerHTML = "";

    const myEnrollmentIds = getEnrollmentIds();
    const userId = parseInt(localStorage.getItem("currentUserId"));

    classes.forEach(c => {
        const row = tbody.insertRow();

        // Determine if the student is enrolled in this class using user id  and enrollment id 
        const myEnrollmentRecord = c.students.find(s => s.user_id === userId);

        const isEnrolled = Boolean(myEnrollmentRecord);

        row.insertCell().textContent = c.name;
        row.insertCell().textContent = c.teacher;
        row.insertCell().textContent = c.time;
        row.insertCell().textContent = `${c.current_students} / ${c.capacity}`;

        const actionCell = row.insertCell();
        const button = document.createElement("button");

        // if youre enrolled, show a drop button
        if (isEnrolled) {
            // DROP button
            button.textContent = "Drop";
            button.className = "drop-btn";

            button.onclick = () => dropClass(myEnrollmentRecord.id);
            // if youre not enrolled, show an enroll button 
        } else if (c.current_students < c.capacity) {
            // ENROLL button
            button.textContent = "Enroll";
            button.className = "enroll-btn";

            button.onclick = () => enrollClass(c.id);

        } else {
            button.textContent = "Full";
            button.disabled = true;
        }

        actionCell.appendChild(button);
    });
}


// actually enroll in the class
async function enrollClass(classId) {
    try {
        const r = await fetch(`${BASE_URL}/api/classes/${classId}/students`, {
            method: "POST"
        });

        const data = await r.json();
        if (!r.ok) throw new Error(data.error);

        const ids = getEnrollmentIds();
        ids.push(data.id);
        saveEnrollmentIds(ids);

        fetchClasses();

    } catch (err) {
        showMessage(err.message, true);
    }
}


//drop a class youre in
async function dropClass(enrollmentId) {
    try {
        const r = await fetch(`${BASE_URL}/api/students/${enrollmentId}`, {
            method: "DELETE"
        });

        const data = await r.json();
        if (!r.ok) throw new Error(data.error);

        const ids = getEnrollmentIds().filter(id => id !== enrollmentId);
        saveEnrollmentIds(ids);

        fetchClasses();

    } catch (err) {
        showMessage(err.message, true);
    }
}

//when you press logout button, clear the local storage and go back to login page
async function handleLogout() {
    try { await fetch(`${BASE_URL}/api/logout`, { method: "POST" }); } catch {}

    localStorage.clear();
    window.location.href = "/login";
}
