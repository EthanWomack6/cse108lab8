// ======================================================
//  Student Dashboard - Fully Correct + Multi-Enrollment
// ======================================================

const BASE_URL = "http://127.0.0.1:5000";

document.addEventListener("DOMContentLoaded", init);
let currentMode = "your"; 

//initialize everything and fetch the classes, which will update the table
function init() {
    console.log("Student Dashboard Loaded");

    if (localStorage.getItem("userRole") !== "student") {
        window.location.href = "/login";
        return;
    }

    function updateNavHighlight() {
        document.getElementById("yourCoursesBtn").classList.toggle("active", currentMode === "your");
        document.getElementById("addCoursesBtn").classList.toggle("active", currentMode === "add");
    }

    document.getElementById("logoutBtn").addEventListener("click", handleLogout);
    document.getElementById("yourCoursesBtn").addEventListener("click", () => {
        currentMode = "your";
        updateNavHighlight();
        fetchClasses();
    });

    document.getElementById("addCoursesBtn").addEventListener("click", () => {
        currentMode = "add";
        updateNavHighlight();
        fetchClasses();
});
    updateNavHighlight();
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


function renderClasses(classes) {
    const tbody = document.querySelector("#courseTable tbody");
    tbody.innerHTML = "";

    const userId = parseInt(localStorage.getItem("currentUserId"));

    const actionHeader = document.querySelector("#courseTable thead tr th:last-child");

    if (currentMode === "your") {

        classes = classes.filter(c =>
            c.students.some(s => s.user_id === userId)
        );

        actionHeader.style.display = "none";

        classes.forEach(c => {
            const row = tbody.insertRow();
            row.insertCell().textContent = c.name;
            row.insertCell().textContent = c.teacher;
            row.insertCell().textContent = c.time;
            row.insertCell().textContent = `${c.current_students} / ${c.capacity}`;

            const actionCell = row.insertCell();
            actionCell.style.display = "none";
        });

        return;
    }


    classes.forEach(c => {
        const row = tbody.insertRow();

        const myEnrollmentRecord = c.students.find(s => s.user_id === userId);
        const isEnrolled = Boolean(myEnrollmentRecord);

        row.insertCell().textContent = c.name;
        row.insertCell().textContent = c.teacher;
        row.insertCell().textContent = c.time;
        row.insertCell().textContent = `${c.current_students} / ${c.capacity}`;

        const actionCell = row.insertCell();
        const button = document.createElement("button");

        if (isEnrolled) {
            button.textContent = "Drop";
            button.className = "drop-btn";
            button.onclick = () => dropClass(myEnrollmentRecord.id);

        } else if (c.current_students < c.capacity) {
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
