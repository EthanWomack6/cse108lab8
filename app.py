from flask import Flask, request, jsonify, abort, render_template, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from pathlib import Path
from flask_admin.menu import MenuLink


from flask_admin.contrib.sqla import ModelView
from flask_admin import Admin
from flask_admin import AdminIndexView, expose
#may do something
from flask_admin.contrib.sqla import ModelView
from flask_admin.form import rules
from flask_login import current_user
#for logins
from flask_login import UserMixin, LoginManager, login_user, logout_user, current_user, login_required
from flask_bcrypt import Bcrypt
#for passwords
from wtforms import PasswordField

# config stuff
app = Flask(__name__)
BASE_DIR = (Path(__file__).parent).resolve()
db_path = f"sqlite:///{BASE_DIR / 'app.db'}"
app.config["SQLALCHEMY_DATABASE_URI"] = db_path
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

# can be anything, not good practice to commit to repo, for this it's fine though
app.config["SECRET_KEY"] = "devtoken"

db = SQLAlchemy(app)
#setup for login
bcrypt = Bcrypt(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'
login_manager.session_protection = "strong"

#login manager setup, we've needed this so i added it - ethan
@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

@login_manager.unauthorized_handler
def unauthorized():
    if request.path.startswith('/api/'):
        return json_abort(401, "authenticaton required")
    return redirect(url_for('login'))



#admin class 
class MyAdminIndex(AdminIndexView):
    @expose('/')
    def index(self):
        if not current_user.is_authenticated or current_user.role != 'admin':
            return redirect(url_for('login'))
        return super().index()

    def is_accessible(self):
        return current_user.is_authenticated and current_user.role == 'admin'
    



#user database (added and linked to other tables, you use user as a key for students and classes to know who to add where)
class User(db.Model, UserMixin):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key = True)
    username = db.Column(db.String(80), unique = True, nullable = False)
    password_hash = db.Column(db.String(128), nullable = False)
    role = db.Column(db.String(20), nullable = False) #(admin, teacher, student)

    #relationships waaooowww
    student_enrollment = db.relationship("Student", back_populates = "user", uselist = True, lazy="joined")
    classes_taught = db.relationship("Class", back_populates="teacher_user", lazy = "dynamic")


    def to_dict(self):
        return {
            "id": self.id,
            "username": self.username,
            "role": self.role,
        }
#end login user class
#user db stores the ID in the user table, the username (name of student/teacher/admin) and the role for authentication
#when you want to verify something, just use the users.role 



#edited to have user identification
#had to switch teacher to teacher_id just for convenience 
class Class(db.Model):
    __tablename__ = "classes"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False, unique=True)
    #MODIFIED: Changed 'teacher' string to a Foreign Key 'teacher_id'
    teacher_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    time = db.Column(db.String(120), nullable=False)
    capacity = db.Column(db.Integer, nullable=False, default=0)

    # one to many between Class and Student
    students = db.relationship("Student", back_populates="clazz", lazy="dynamic")
    #added relationship to user for the teacher
    teacher_user = db.relationship("User", back_populates="classes_taught")

    def to_dict(self):
            teacher_name = self.teacher_user.username if self.teacher_user else "N/A"

            # Default: hide student list
            students_list = []

            # Admin or teacher sees full roster
            if current_user.is_authenticated:
                if current_user.role == 'admin' or (
                    current_user.role == 'teacher' and current_user.id == self.teacher_id
                ):
                    students_list = [s.to_dict() for s in self.students.order_by(Student.id).all()]

                # Students only see THEIR enrollment record
                elif current_user.role == 'student':
                    enrollment = self.students.filter_by(user_id=current_user.id).first()
                    if enrollment:
                        students_list = [enrollment.to_dict()]

            return {
                "id": self.id,
                "name": self.name,
                "teacher": teacher_name,
                "time": self.time,
                "capacity": self.capacity,
                "current_students": self.students.count(),
                "students": students_list
            }

#student updated to many to many relationships, idk if I accidentally made it 1 to many 
#but for a bit a student could only be in 1 class at a time, that is fixed
class Student(db.Model):
    __tablename__ = "students"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    grade = db.Column(db.String(20), nullable=True)
    class_id = db.Column(db.Integer, db.ForeignKey("classes.id"), nullable=False)
    #add a foreign key to link enrollment to user
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable = False)

    clazz = db.relationship("Class", back_populates="students")
    user = db.relationship("User", back_populates="student_enrollment")


    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "grade": self.grade,
            "class_id": self.class_id,
            "user_id": self.user_id   
            #added storage for user id 
        }
    

class UserAdmin(ModelView):
    column_list = ['id', 'username', 'role']
    column_exclude_list = ['password_hash']  # Don't show password hash in list view
    form_excluded_columns = ['password_hash', 'student_enrollment', 'classes_taught']
    
    # Add a custom password field
    form_extra_fields = {
        'password': PasswordField('Password')
    }
    
    def on_model_change(self, form, model, is_created):
        # Hash the password before saving
        if form.password.data:
            model.password_hash = bcrypt.generate_password_hash(form.password.data).decode('utf-8')
    
    def is_accessible(self):
        return current_user.is_authenticated and current_user.role == 'admin'

class ClassAdmin(ModelView):
    column_list = ['id', 'name', 'teacher_id', 'time', 'capacity']
    form_columns = ['name', 'teacher_user', 'time', 'capacity']  # Use relationship name, not teacher_id
    
    # This tells Flask-Admin to create a dropdown showing teacher usernames
    form_ajax_refs = {
        'teacher_user': {
            'fields': ['username'],
            'page_size': 10
        }
    }
    
    def is_accessible(self):
        return current_user.is_authenticated and current_user.role == 'admin'
class StudentAdmin(ModelView):
    column_list = ['id', 'name', 'grade', 'class_id', 'user_id']
    
    def is_accessible(self):
        return current_user.is_authenticated and current_user.role == 'admin'

# for flask admin (has to be after model definitions)
admin = Admin(app, name='Admin Panel', index_view=MyAdminIndex())
admin.add_view(UserAdmin(User, db.session))
admin.add_view(ClassAdmin(Class, db.session))
admin.add_view(StudentAdmin(Student, db.session))
admin.add_link(MenuLink(name="Log Out", category="", url="/admin/logout"))

# helper functions


def json_abort(status_code, message):
    response = jsonify({"error": message})
    response.status_code = status_code
    return response

def get_class_or_404(class_id):
    clazz = Class.query.get(class_id)
    if not clazz:
        abort(jsonify({"error": "missing class"}), 404)
    return clazz


def get_student_or_404(student_id):
    s = Student.query.get(student_id)
    if not s:
        abort(jsonify({"error": "missing student"}), 404)
    return s


#all routes updated for /api/
#all routes now have @login_required and have user authentication
#any features you want to add need to pass the user.role in the js so that you can use it here


#frontend view routes,
#added login session management, this triggers when you authenticate, it checks your user role and sends 
#you to the correct dashboard
@app.route("/", methods = ["GET"])
def index():
    """Redirects authenticated users to their dashboard template."""
    if current_user.is_authenticated:
        if current_user.role == 'admin':
            return redirect('/admin')
        elif current_user.role == 'teacher':
            return render_template('teacher_dashboard.html')
        elif current_user.role == 'student':
            return render_template('student_dashboard.html')
    return redirect(url_for('login'))


@app.route("/login", methods=["GET"])
def login():
    """Renders login page"""
    
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    return render_template("login.html")



#for authentication
#this authenticates the user and makes sure that theyre a part of the database
@app.route("/api/login", methods=["POST"])
def api_login():
    data = request.get_json() or {}
    username = data.get("username")
    password = data.get("password")

    user = User.query.filter_by(username=username).first()

    if not user or not bcrypt.check_password_hash(user.password_hash, password):
        return json_abort(401, "invalid username or password")

    # Log user in
    login_user(user)

    # Base data
    response_data = user.to_dict()

    # If student → include ALL enrollment IDs, piles up all enrollments for 
    if user.role == "student":
        enrollments = Student.query.filter_by(user_id=user.id).all()
        response_data["enrollments"] = [e.id for e in enrollments]

    return jsonify(response_data), 200



#logging out
@app.route("/api/logout", methods=["POST"])
@login_required
def api_logout():
    logout_user()
    return jsonify({"message": "Successfully logged out"})

#specifically for admin to log out
@app.route("/admin/logout")
@login_required
def admin_logout():
    logout_user()
    return redirect(url_for("login"))



# class endpoints
@app.route("/api/classes", methods=["GET"])
@login_required
def list_classes():
    if current_user.role == 'teacher':
        classes = Class.query.filter_by(teacher_id=current_user.id).order_by(Class.id).all()
    else:
        classes = Class.query.order_by(Class.id).all()
    return jsonify([c.to_dict() for c in classes]), 200


#only for admins
@app.route("/api/classes", methods=["POST"])
@login_required
def create_class():
    if current_user.role != 'admin':
        return json_abort(403, "Only admins can create classes")
    
    data = request.get_json() or {}
    name = data.get("name")
    teacher_id = data.get("teacher_id")
    time = data.get("time")
    capacity = data.get("capacity")

    if not name or not teacher_id or not time:
        return json_abort(400, "need to have 'name', 'teacher', and 'time'")

    assert capacity is not None
    capacity = int(capacity)

    #ensure if teacher_id is valid
    teacher_user = User.query.get(teacher_id)
    if not teacher_user or teacher_user.role != 'teacher':
        return json_abort(400, "invalid or non-teacher id")

    # ensure unique name
    if Class.query.filter_by(name=name).first():
        return json_abort(400, "duplicate name")

    new_class = Class(name=name, teacher_id=teacher_id, time=time, capacity=capacity)
    db.session.add(new_class)
    db.session.commit()
    return jsonify(new_class.to_dict()), 201

#anyone can access
@app.route("/api/classes/<int:class_id>", methods=["GET"])
@login_required
def get_class(class_id):
    clazz = Class.query.get(class_id)
    if not clazz:
        return json_abort(404, "not found class")
    return jsonify(clazz.to_dict()), 200


#admins can update class times, teachers,schedules, etc
@app.route("/api/classes/<int:class_id>", methods=["PUT"])
@login_required
def update_class(class_id):
    if current_user.role != 'admin':
        return json_abort(403, "only admins can update classes")


    clazz = Class.query.get(class_id)
    if not clazz:
        return json_abort(404, "not found class")
    data = request.get_json() or {}

    name = data.get("name")
    teacher_id = data.get("teacher_id")
    time = data.get("time")
    capacity = data.get("capacity")

    if name:
        # make sure it's unique
        other = Class.query.filter(Class.name == name, Class.id != class_id).first()
        if other:
            return json_abort(400, "class with that name already exists")
        clazz.name = name

    #update teacher call to use teacher_id
    if teacher_id:
        teacher_user = User.query.get(teacher_id)
        if not teacher_user or teacher_user.role != 'teacher':
            return json_abort(400, "invalid or non-teacher")
        clazz.teacher_id = teacher_id
        


    if time:
        clazz.time = time
    if capacity is not None:
        # make sure to pass in integer
        capacity = int(capacity)

        # don't allow setting capacity smaller than current students
        current = clazz.students.count()
        if capacity < current:
            return json_abort(
                400, f"capacity {capacity} is less than current students {current}"
            )
        clazz.capacity = capacity

    db.session.commit()
    return jsonify(clazz.to_dict()), 200


@app.route("/api/classes/<int:class_id>", methods=["DELETE"])
@login_required
def delete_class(class_id):
    #add admin security checks
    if current_user.role != 'admin':
        return json_abort(403, "Only admins can create classes")
    
    clazz = Class.query.get(class_id)
    if not clazz:
        return json_abort(404, "not found class")
    db.session.delete(clazz)
    db.session.commit()
    return jsonify({"message": "Class deleted"}), 200


@app.route("/api/classes/<int:class_id>/students", methods=["GET"])
@login_required
def list_students_in_class(class_id):
    
    clazz = Class.query.get(class_id)
    if not clazz:
        return json_abort(404, "not found class.")
    
    #added teacher/admin permission check 
    #bool to check if you are a teacher AND are the logged in teacher
    is_teacher = current_user.role == 'teacher' and clazz.teacher_id == current_user.id
    if current_user.role != 'admin' and not is_teacher:
        return json_abort(403, "You do not have permission to view this class list.")
    #if so, returns the list of students in class
    students = clazz.students.order_by(Student.id).all()
    return jsonify([s.to_dict() for s in students]), 200

#how students add themselves into classes
@app.route("/api/classes/<int:class_id>/students", methods=["POST"])
@login_required
def add_student_to_class(class_id):
    if current_user.role != 'student':
        return json_abort(403, "Only students can enroll.")

    clazz = Class.query.get(class_id)
    if not clazz:
        return json_abort(404, "Class not found")

    # allows a student to enroll in multiple classes, but not the same class multiple times
    already_enrolled = Student.query.filter_by(
        user_id=current_user.id,
        class_id=class_id
    ).first()

    if already_enrolled:
        return json_abort(400, "Already enrolled in this class")

    # Capacity check
    if clazz.students.count() >= clazz.capacity:
        return json_abort(400, "Class is full")

    # Create NEW enrollment
    new_enrollment = Student(
        name=current_user.username,
        grade="N/A",
        class_id=class_id,
        user_id=current_user.id
    )

    db.session.add(new_enrollment)
    db.session.commit()
    return jsonify(new_enrollment.to_dict()), 201




#returns student id if youre a teacher or an admin
@app.route("/api/students/<int:student_id>", methods=["GET"])
@login_required
def get_student(student_id):
    s = Student.query.get(student_id)
    if not s:
        return json_abort(404, "can't find student")
    
    is_teacher = s.clazz and s.clazz.teacher_id == current_user.id
    if current_user.role != 'admin' and not is_teacher and current_user.id != s.user_id:
         return json_abort(403, "You do not have permission to view this student.")
    

    return jsonify(s.to_dict()), 200

#modifies grade of student
@app.route("/api/students/<int:student_id>", methods=["PUT"])
@login_required
def update_student(student_id):
    s = Student.query.get(student_id)
    if not s:
        return json_abort(404, "can't find student")
    #only admin or teacher can update grade
    is_teacher = s.clazz and s.clazz.teacher_id == current_user.id
    if current_user.role != 'admin' and not is_teacher:
         return json_abort(403, "You do not have permission to modify this record.")

    data = request.get_json() or {}
    name = data.get("name")
    grade = data.get("grade")
    
    if name:
        s.name = name

    if grade is not None:
        s.grade = grade

    db.session.commit()
    return jsonify(s.to_dict()), 200

#"delete student" this one just unenrolls the student from the class, caused a little bit of confusion
@app.route("/api/students/<int:student_id>", methods=["DELETE"])
@login_required
def delete_student(student_id):
    s = Student.query.get(student_id)
    if not s:
        return json_abort(404, "student not found")
    
    # Students can delete THEIR OWN enrollment
    if current_user.role == 'student' and current_user.id == s.user_id:
        db.session.delete(s)
        db.session.commit()
        return jsonify({"message": "successfully dropped class"}), 200

    # Admins can delete any record
    if current_user.role == 'admin':
        db.session.delete(s)
        db.session.commit()
        return jsonify({"message": "successfully deleted"}), 200

    return json_abort(403, "unauthorized to delete")

#dont need this
#@app.route("/", methods=["GET"])
#def index():
#    return jsonify({"message": "Student Course Registration REST API"}), 200
# --- DATABASE INITIALIZATION ---


#just creates the sample users and passwords to use the database
def create_sample_users_and_data():
    """Creates sample users and data if the User table is empty."""
    if User.query.count() == 0:
        # Create Users
        admin_user = User(username='admin', password_hash=bcrypt.generate_password_hash('password').decode('utf-8'), role='admin')
        teacher_user = User(username='professor', password_hash=bcrypt.generate_password_hash('password').decode('utf-8'), role='teacher')
        student_user = User(username='student1', password_hash=bcrypt.generate_password_hash('password').decode('utf-8'), role='student')
        
        db.session.add_all([admin_user, teacher_user, student_user])
        db.session.commit()

        # Create Classes (linked to the teacher)
        math_class = Class(name='Calculus I', teacher_id=teacher_user.id, time='MWF 9:00', capacity=2)
        history_class = Class(name='World History', teacher_id=teacher_user.id, time='TTH 14:00', capacity=30)
        
        db.session.add_all([math_class, history_class])
        db.session.commit()

        # Create Student Enrollment (linked to student user and a class)
        student_enrollment = Student(
            name=student_user.username, 
            class_id=math_class.id, 
            user_id=student_user.id,
            grade='B+'
        )
        db.session.add(student_enrollment)
        db.session.commit()
        print("Sample data (admin/professor/student1, password='password') created.")



# Hook to initialize the database
with app.app_context():
    db.create_all()
    create_sample_users_and_data()

#port to run it on
if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
