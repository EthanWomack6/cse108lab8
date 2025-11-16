from flask import Flask, request, jsonify, abort
from flask_sqlalchemy import SQLAlchemy
from pathlib import Path

from flask_admin.contrib.sqla import ModelView
from flask_admin import Admin

# config stuff
app = Flask(__name__)
BASE_DIR = (Path(__file__).parent).resolve()
db_path = f"sqlite:///{BASE_DIR / 'app.db'}"
app.config["SQLALCHEMY_DATABASE_URI"] = db_path
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

# can be anything, not good practice to commit to repo, for this it's fine though
app.config["SECRET_KEY"] = "devtoken"

db = SQLAlchemy(app)

# flask admin
admin = Admin(app, name="Admin Panel")



class Class(db.Model):
    __tablename__ = "classes"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False, unique=True)
    teacher = db.Column(db.String(120), nullable=False)
    time = db.Column(db.String(120), nullable=False)
    capacity = db.Column(db.Integer, nullable=False, default=0)

    # one to many between Class and Student
    students = db.relationship("Student", back_populates="clazz", lazy="dynamic")

    def to_dict(self):
        d = {
            "id": self.id,
            "name": self.name,
            "teacher": self.teacher,
            "time": self.time,
            "capacity": self.capacity,
            "current_students": self.students.count(),
        }
        d["students"] = [s.to_dict() for s in self.students.order_by(Student.id).all()]
        return d


class Student(db.Model):
    __tablename__ = "students"
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    grade = db.Column(db.String(20), nullable=True)
    class_id = db.Column(db.Integer, db.ForeignKey("classes.id"), nullable=False)

    clazz = db.relationship("Class", back_populates="students")

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "grade": self.grade,
            "class_id": self.class_id,
        }

# for flask admin (has to be after model definitions)
admin.add_view(ModelView(Class, db.session))
admin.add_view(ModelView(Student, db.session))

# helper functions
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


def json_abort(status_code, message):
    response = jsonify({"error": message})
    response.status_code = status_code
    return response


# class endpoints
@app.route("/classes", methods=["GET"])
def list_classes():
    classes = Class.query.order_by(Class.id).all()
    return jsonify([c.to_dict() for c in classes]), 200


@app.route("/classes", methods=["POST"])
def create_class():
    data = request.get_json() or {}
    name = data.get("name")
    teacher = data.get("teacher")
    time = data.get("time")
    capacity = data.get("capacity")

    if not name or not teacher or not time:
        return json_abort(400, "need to have 'name', 'teacher', and 'time'")

    assert capacity is not None
    capacity = int(capacity)

    # ensure unique name
    if Class.query.filter_by(name=name).first():
        return json_abort(400, "duplicate name")

    new_class = Class(name=name, teacher=teacher, time=time, capacity=capacity)
    db.session.add(new_class)
    db.session.commit()
    return jsonify(new_class.to_dict()), 201


@app.route("/classes/<int:class_id>", methods=["GET"])
def get_class(class_id):
    clazz = Class.query.get(class_id)
    if not clazz:
        return json_abort(404, "not found class")
    return jsonify(clazz.to_dict()), 200


@app.route("/classes/<int:class_id>", methods=["PUT"])
def update_class(class_id):
    clazz = Class.query.get(class_id)
    if not clazz:
        return json_abort(404, "not found class")
    data = request.get_json() or {}

    name = data.get("name")
    teacher = data.get("teacher")
    time = data.get("time")
    capacity = data.get("capacity")

    if name:
        # make sure it's unique
        other = Class.query.filter(Class.name == name, Class.id != class_id).first()
        if other:
            return json_abort(400, "class with that name already exists")
        clazz.name = name
    if teacher:
        clazz.teacher = teacher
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


@app.route("/classes/<int:class_id>", methods=["DELETE"])
def delete_class(class_id):
    clazz = Class.query.get(class_id)
    if not clazz:
        return json_abort(404, "not found class")
    db.session.delete(clazz)
    db.session.commit()
    return jsonify({"message": "Class deleted"}), 200


@app.route("/classes/<int:class_id>/students", methods=["GET"])
def list_students_in_class(class_id):
    clazz = Class.query.get(class_id)
    if not clazz:
        return json_abort(404, "not found class.")
    students = clazz.students.order_by(Student.id).all()
    return jsonify([s.to_dict() for s in students]), 200


@app.route("/classes/<int:class_id>/students", methods=["POST"])
def add_student_to_class(class_id):
    clazz = Class.query.get(class_id)
    if not clazz:
        return json_abort(404, "not found class")
    data = request.get_json() or {}
    name = data.get("name")
    grade = data.get("grade")

    if not name:
        return json_abort(400, "Field 'name' is required for a student")

    # enforce capacity
    if clazz.capacity is not None and clazz.students.count() >= clazz.capacity:
        return json_abort(400, "class is full")

    student = Student(name=name, grade=grade, class_id=clazz.id)
    db.session.add(student)
    db.session.commit()
    return jsonify(student.to_dict()), 201


@app.route("/students/<int:student_id>", methods=["GET"])
def get_student(student_id):
    s = Student.query.get(student_id)
    if not s:
        return json_abort(404, "can't find student")
    return jsonify(s.to_dict()), 200


@app.route("/students/<int:student_id>", methods=["PUT"])
def update_student(student_id):
    s = Student.query.get(student_id)
    if not s:
        return json_abort(404, "can't find student")
    data = request.get_json() or {}
    name = data.get("name")
    grade = data.get("grade")
    target_class_id = data.get("class_id")

    if name:
        s.name = name
    if grade is not None:
        s.grade = grade

    if target_class_id is not None and int(target_class_id) != s.class_id:
        new_class = Class.query.get(int(target_class_id))
        if not new_class:
            return json_abort(404, "can't find class requested")
        if new_class.students.count() >= new_class.capacity:
            return json_abort(400, "class is full")
        s.class_id = new_class.id

    db.session.commit()
    return jsonify(s.to_dict()), 200


@app.route("/students/<int:student_id>", methods=["DELETE"])
def delete_student(student_id):
    s = Student.query.get(student_id)
    if not s:
        return json_abort(404, "student not found")
    db.session.delete(s)
    db.session.commit()
    return jsonify({"message": "successfully deleted"}), 200


@app.route("/", methods=["GET"])
def index():
    return jsonify({"message": "Student Course Registration REST API"}), 200


# only do on startup
initialized_db = False


@app.before_request
def init_db():
    global initialized_db
    if not initialized_db:
        db.create_all()
        initialized_db = True


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
