const BASE_URL = "http://127.0.0.1:5000";



document.addEventListener("DOMContentLoaded", () => {
    if (localStorage.getItem("userRole") !== "teacher") {
        window.location.href = "/login";
        return;
    }

    document.getElementById("logoutBtn").addEventListener("click", handleLogout);
    loadClasses();
});

//show message
function showMessage(msg, err = false) {
    const m = document.getElementById("message");
    m.textContent = msg;
    m.style.color = err ? "red" : "green";
}
//load classes in a similar way to students
async function loadClasses() {
    try {
        const r = await fetch(`${BASE_URL}/api/classes`);
        const data = await r.json();

        renderTeacherClasses(data);
    } catch (e) {
        showMessage("Failed to load classes", true);
    }
}
//render the classes that you reach
function renderTeacherClasses(classes) {
    const tbody = document.querySelector("#teacherClassTable tbody");
    tbody.innerHTML = "";

    classes.forEach(c => {
        const row = tbody.insertRow();
        row.insertCell().textContent = c.name;
        row.insertCell().textContent = c.time;
        row.insertCell().textContent = `${c.current_students}/${c.capacity}`;

        const btn = document.createElement("button");
        btn.textContent = "View Students";
        btn.onclick = () => loadStudents(c.id);

        row.insertCell().appendChild(btn);
    });
}

//loads the students in the class by fetching from classes/students junction
async function loadStudents(classId) {
    try {
        const r = await fetch(`${BASE_URL}/api/classes/${classId}/students`);
        const students = await r.json();

        renderStudents(students, classId);
    } catch (e) {
        showMessage("Unable to load student list", true);
    }
}
//display the student table
function renderStudents(students, classId) {
    const tbody = document.querySelector("#studentTable tbody");
    tbody.innerHTML = "";

    students.forEach(s => {
        const row = tbody.insertRow();
        row.insertCell().textContent = s.name;

        // Input for editing grade
        const gradeInput = document.createElement("input");
        gradeInput.type = "text";
        gradeInput.value = s.grade || "";
        row.insertCell().appendChild(gradeInput);

        // Update button to change students grades
        const updateBtn = document.createElement("button");
        updateBtn.textContent = "Save";
        updateBtn.onclick = () => updateGrade(s.id, gradeInput.value);

        row.insertCell().appendChild(updateBtn);
    });
}

//push the updated grade to the server 
async function updateGrade(studentId, newGrade) {
    try {
        const r = await fetch(`${BASE_URL}/api/students/${studentId}`, {
            method: "PUT",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ grade: newGrade })
        });

        const data = await r.json();

        if (!r.ok) throw new Error(data.error);

        showMessage("Grade updated!");
    } catch (e) {
        showMessage(`Update failed: ${e.message}`, true);
    }
}


//logout 
async function handleLogout() {
    try {
        await fetch(`${BASE_URL}/api/logout`, { method: "POST" });
    } catch {}

    localStorage.clear();
    window.location.href = "/login";
}
