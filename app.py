from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from functools import wraps
from datetime import datetime
from collections import Counter
from sqlalchemy import func
import os

app = Flask(__name__)
app.secret_key = "ubuntu_class_secret_2026"
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///school.db'
app.config['UPLOAD_FOLDER'] = 'uploads'
db = SQLAlchemy(app)
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# DATABASE MODELS
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password = db.Column(db.String(50), nullable=False)
    role = db.Column(db.String(20), nullable=False)

class Course(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)

class Class(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False)

class ClassTeacher(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    class_id = db.Column(db.Integer, db.ForeignKey('class.id'), nullable=False)
    teacher_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    course_id = db.Column(db.Integer, db.ForeignKey('course.id'), nullable=False)
    __table_args__ = (db.UniqueConstraint('class_id', 'course_id', name='unique_class_subject'),)

class Enrollment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    class_id = db.Column(db.Integer, db.ForeignKey('class.id'))

class Assignment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    class_id = db.Column(db.Integer, db.ForeignKey('class.id'))
    course_id = db.Column(db.Integer, db.ForeignKey('course.id'))
    teacher_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    deadline = db.Column(db.String(20))

class Submission(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    assignment_id = db.Column(db.Integer, db.ForeignKey('assignment.id'))
    student_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    filename = db.Column(db.String(200))
    submitted_at = db.Column(db.String(20))

class Grade(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    assignment_id = db.Column(db.Integer, db.ForeignKey('assignment.id'))
    score = db.Column(db.Integer)

class Attendance(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    class_id = db.Column(db.Integer, db.ForeignKey('class.id'))
    date = db.Column(db.String(20))
    status = db.Column(db.String(10))

class Schedule(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    class_id = db.Column(db.Integer, db.ForeignKey('class.id'))
    day = db.Column(db.String(10))
    time = db.Column(db.String(20))
    room = db.Column(db.String(20))

class Announcement(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    text = db.Column(db.Text)
    date = db.Column(db.String(20))

with app.app_context():
    db.create_all()
    if not User.query.filter_by(username='admin').first():
        db.session.add(User(username='admin', password='admin', role='Admin'))
        db.session.commit()

def login_required(role=None):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'user_id' not in session: return redirect(url_for('login'))
            if role and session['role']!= role: return redirect(url_for('login'))
            return f(*args, **kwargs)
        return decorated_function
    return decorator

# PAGES
@app.route('/')
def login(): return render_template('login.html')

@app.route('/admin')
@login_required('Admin')
def admin_dashboard(): return render_template('admin.html', username=session['username'], user_id=session['user_id'])

@app.route('/teacher')
@login_required('Teacher')
def teacher_dashboard(): return render_template('teacher.html', username=session['username'], user_id=session['user_id'])

@app.route('/student')
@login_required('Student')
def student_dashboard(): return render_template('student.html', username=session['username'], user_id=session['user_id'])

# AUTH APIs
@app.route('/api/login', methods=['POST'])
def api_login():
    data = request.json
    user = User.query.filter_by(username=data['username'], password=data['password'], role=data['role']).first()
    if user:
        session['user_id'] = user.id
        session['role'] = user.role
        session['username'] = user.username
        return jsonify({'success': True, 'role': user.role})
    return jsonify({'success': False, 'error': 'Invalid credentials'}), 401

@app.route('/api/logout', methods=['POST'])
def logout():
    session.clear()
    return jsonify({'success': True})

# ADMIN APIs
@app.route('/api/users', methods=['GET', 'POST'])
@login_required('Admin')
def users():
    if request.method == 'POST':
        data = request.json
        if User.query.filter_by(username=data['username']).first():
            return jsonify({'error': 'Username exists'}), 400
        db.session.add(User(username=data['username'], password=data['password'], role=data['role']))
        db.session.commit()
        return jsonify({'success': True})
    return jsonify([{'id': u.id, 'username': u.username, 'role': u.role} for u in User.query.all()])

@app.route('/api/courses', methods=['GET', 'POST'])
@login_required('Admin')
def courses():
    if request.method == 'POST':
        db.session.add(Course(name=request.json['name']))
        db.session.commit()
        return jsonify({'success': True})
    return jsonify([{'id': c.id, 'name': c.name} for c in Course.query.all()])

@app.route('/api/classes', methods=['GET', 'POST'])
@login_required()
def classes():
    if request.method == 'POST' and session['role'] == 'Admin':
        db.session.add(Class(name=request.json['name']))
        db.session.commit()
        return jsonify({'success': True})
    return jsonify([{'id': c.id, 'name': c.name} for c in Class.query.all()])

@app.route('/api/assign_teacher', methods=['POST'])
@login_required('Admin')
def assign_teacher():
    data = request.json
    ClassTeacher.query.filter_by(class_id=data['class_id'], course_id=data['course_id']).delete()
    db.session.add(ClassTeacher(class_id=data['class_id'], course_id=data['course_id'], teacher_id=data['teacher_id']))
    db.session.commit()
    return jsonify({'success': True})

@app.route('/api/teacher_classes', methods=['GET'])
@login_required('Teacher')
def teacher_classes():
    assignments = ClassTeacher.query.filter_by(teacher_id=session['user_id']).all()
    result = []
    for a in assignments:
        class_obj = Class.query.get(a.class_id)
        course_obj = Course.query.get(a.course_id)
        result.append({
            'class_id': a.class_id,
            'class_name': class_obj.name,
            'course_id': a.course_id,
            'course_name': course_obj.name
        })
    return jsonify(result)

@app.route('/api/enroll', methods=['POST'])
@login_required('Admin')
def enroll():
    db.session.add(Enrollment(student_id=request.json['student_id'], class_id=request.json['class_id']))
    db.session.commit()
    return jsonify({'success': True})

@app.route('/api/class/<int:class_id>/students', methods=['GET'])
@login_required('Teacher')
def class_students(class_id):
    ct = ClassTeacher.query.filter_by(class_id=class_id, teacher_id=session['user_id']).first()
    if not ct:
        return jsonify({'error': 'Not your class/subject'}), 403
    enrollments = Enrollment.query.filter_by(class_id=class_id).all()
    student_ids = [e.student_id for e in enrollments]
    students = User.query.filter(User.id.in_(student_ids), User.role=='Student').all()
    return jsonify([{'id': s.id, 'username': s.username} for s in students])

@app.route('/api/schedule', methods=['GET', 'POST'])
@login_required()
def schedule():
    if request.method == 'POST' and session['role'] == 'Admin':
        db.session.add(Schedule(class_id=request.json['class_id'], day=request.json['day'], time=request.json['time'], room=request.json['room']))
        db.session.commit()
        return jsonify({'success': True})
    if session['role'] == 'Student':
        class_ids = [e.class_id for e in Enrollment.query.filter_by(student_id=session['user_id']).all()]
    elif session['role'] == 'Teacher':
        class_ids = [ct.class_id for ct in ClassTeacher.query.filter_by(teacher_id=session['user_id']).all()]
    else:
        class_ids = [c.id for c in Class.query.all()]
    sched = Schedule.query.filter(Schedule.class_id.in_(class_ids)).all()
    return jsonify([{'day': s.day, 'time': s.time, 'room': s.room, 'class_id': s.class_id} for s in sched])

@app.route('/api/announcements', methods=['GET', 'POST'])
@login_required()
def announcements():
    if request.method == 'POST' and session['role'] == 'Admin':
        db.session.add(Announcement(text=request.json['text'], date=datetime.now().strftime('%Y-%m-%d')))
        db.session.commit()
        return jsonify({'success': True})
    return jsonify([{'text': a.text, 'date': a.date} for a in Announcement.query.order_by(Announcement.id.desc()).all()])

# TEACHER APIs
@app.route('/api/assignments', methods=['GET', 'POST'])
@login_required()
def assignments():
    if request.method == 'POST' and session['role'] == 'Teacher':
        db.session.add(Assignment(
            title=request.json['title'],
            class_id=request.json['class_id'],
            course_id=request.json['course_id'],
            teacher_id=session['user_id'],
            deadline=request.json['deadline']
        ))
        db.session.commit()
        return jsonify({'success': True})
    if session['role'] == 'Teacher':
        assigns = Assignment.query.filter_by(teacher_id=session['user_id']).all()
    else:
        class_ids = [e.class_id for e in Enrollment.query.filter_by(student_id=session['user_id']).all()]
        assigns = Assignment.query.filter(Assignment.class_id.in_(class_ids)).all()
    return jsonify([{'id': a.id, 'title': a.title, 'deadline': a.deadline, 'class_id': a.class_id, 'course_id': a.course_id} for a in assigns])

@app.route('/api/grades', methods=['GET', 'POST'])
@login_required()
def grades():
    if request.method == 'POST' and session['role'] == 'Teacher':
        db.session.add(Grade(student_id=request.json['student_id'], assignment_id=request.json['assignment_id'], score=request.json['score']))
        db.session.commit()
        return jsonify({'success': True})
    if session['role'] == 'Student':
        grades = Grade.query.filter_by(student_id=session['user_id']).all()
    else:
        grades = Grade.query.all()
    return jsonify([{'student_id': g.student_id, 'assignment_id': g.assignment_id, 'score': g.score} for g in grades])

@app.route('/api/attendance', methods=['POST'])
@login_required('Teacher')
def attendance():
    db.session.add(Attendance(student_id=request.json['student_id'], class_id=request.json['class_id'], date=datetime.now().strftime('%Y-%m-%d'), status=request.json['status']))
    db.session.commit()
    return jsonify({'success': True})

# ANALYTICS APIs
@app.route('/api/class/<int:class_id>/attendance_stats', methods=['GET'])
@login_required('Teacher')
def attendance_stats(class_id):
    ct = ClassTeacher.query.filter_by(class_id=class_id, teacher_id=session['user_id']).first()
    if not ct:
        return jsonify({'error': 'Not your class'}), 403
    today = datetime.now().strftime('%Y-%m-%d')
    records = Attendance.query.filter_by(class_id=class_id, date=today).all()
    if not records:
        return jsonify({'present': 0, 'absent': 0, 'total': 0, 'percent': 0})
    counts = Counter(r.status for r in records)
    present = counts.get('Present', 0)
    absent = counts.get('Absent', 0)
    total = present + absent
    percent = round((present / total) * 100) if total > 0 else 0
    return jsonify({'present': present, 'absent': absent, 'total': total, 'percent': percent})

@app.route('/api/class/<int:class_id>/avg_score', methods=['GET'])
@login_required('Teacher')
def avg_score(class_id):
    ct = ClassTeacher.query.filter_by(class_id=class_id, teacher_id=session['user_id']).first()
    if not ct:
        return jsonify({'error': 'Not your class'}), 403
    assigns = Assignment.query.filter_by(class_id=class_id, course_id=ct.course_id).all()
    assign_ids = [a.id for a in assigns]
    if not assign_ids:
        return jsonify({'avg': 0, 'count': 0})
    avg = db.session.query(func.avg(Grade.score)).filter(Grade.assignment_id.in_(assign_ids)).scalar()
    count = Grade.query.filter(Grade.assignment_id.in_(assign_ids)).count()
    return jsonify({'avg': round(avg, 1) if avg else 0, 'count': count})

@app.route('/api/class/<int:class_id>/completion_rate', methods=['GET'])
@login_required('Teacher')
def completion_rate(class_id):
    ct = ClassTeacher.query.filter_by(class_id=class_id, teacher_id=session['user_id']).first()
    if not ct:
        return jsonify({'error': 'Not your class'}), 403
    assigns = Assignment.query.filter_by(class_id=class_id, course_id=ct.course_id).all()
    assign_ids = [a.id for a in assigns]
    if not assign_ids:
        return jsonify({'rate': 0, 'submitted': 0, 'total': 0})
    total_students = Enrollment.query.filter_by(class_id=class_id).count()
    if total_students == 0:
        return jsonify({'rate': 0, 'submitted': 0, 'total': 0})
    latest_assign = max(assigns, key=lambda x: x.id)
    submitted = Submission.query.filter_by(assignment_id=latest_assign.id).count()
    rate = round((submitted / total_students) * 100) if total_students > 0 else 0
    return jsonify({'rate': rate, 'submitted': submitted, 'total': total_students, 'assignment': latest_assign.title})

# STUDENT APIs
@app.route('/api/submit', methods=['POST'])
@login_required('Student')
def submit():
    file = request.files['file']
    filename = f"{session['user_id']}_{datetime.now().timestamp()}_{file.filename}"
    file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
    db.session.add(Submission(assignment_id=request.form['assignment_id'], student_id=session['user_id'], filename=filename, submitted_at=datetime.now().strftime('%Y-%m-%d %H:%M')))
    db.session.commit()
    return jsonify({'success': True})

@app.route('/api/my_attendance_stats', methods=['GET'])
@login_required('Student')
def my_attendance_stats():
    records = Attendance.query.filter_by(student_id=session['user_id']).all()
    counts = Counter(r.status for r in records)
    present = counts.get('Present', 0)
    absent = counts.get('Absent', 0)
    total = present + absent
    percent = round((present / total) * 100) if total > 0 else 0
    return jsonify({'present': present, 'absent': absent, 'total': total, 'percent': percent})

@app.route('/api/my_rank', methods=['GET'])
@login_required('Student')
def my_rank():
    enrollments = Enrollment.query.filter_by(student_id=session['user_id']).all()
    if not enrollments:
        return jsonify({'rank': 0, 'total': 0, 'avg': 0})
    class_id = enrollments[0].class_id
    student_ids = [e.student_id for e in Enrollment.query.filter_by(class_id=class_id).all()]
    rankings = []
    for sid in student_ids:
        grades = Grade.query.filter_by(student_id=sid).all()
        avg = sum(g.score for g in grades) / len(grades) if grades else 0
        rankings.append({'student_id': sid, 'avg': avg})
    rankings.sort(key=lambda x: x['avg'], reverse=True)
    my_avg = next((r['avg'] for r in rankings if r['student_id'] == session['user_id']), 0)
    rank = next((i+1 for i, r in enumerate(rankings) if r['student_id'] == session['user_id']), 0)
    return jsonify({'rank': rank, 'total': len(rankings), 'avg': round(my_avg, 1)})

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0')