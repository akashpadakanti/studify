from flask import Flask, render_template, request, redirect, session, jsonify, Blueprint,send_from_directory,send_file
from utils.penalty import calculate_penalty
import sqlite3
from datetime import date, datetime
import os
from werkzeug.utils import secure_filename
import io
import zipfile
from openpyxl import Workbook

app = Flask(__name__)
app.secret_key = "studify_secret_key"

# Upload folder
UPLOAD_FOLDER = "uploads"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

# Database path
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "database.db")

main = Blueprint('main', __name__)

# ---------------- DATABASE CONNECTION ----------------
def get_connection():
    return sqlite3.connect(DB_PATH)


# ---------------- HOME ----------------
@main.route('/')
def home():
    return render_template('home.html')


# ---------------- FACULTY LOGIN ----------------
@main.route('/faculty_login', methods=['POST'])
def faculty_login():

    username = request.form['username']
    password = request.form['password']

    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        "SELECT * FROM users WHERE username=? AND password=? AND role='faculty'",
        (username, password)
    )

    user = cur.fetchone()
    conn.close()

    if user:
        session['user_id'] = user[0]
        session['role'] = 'faculty'
        return redirect('/faculty_dashboard')

    return render_template('home.html', faculty_error="Invalid Faculty Credentials")

# ---------------- STUDENT LOGIN ----------------
@main.route('/student_login', methods=['POST'])
def student_login():

    username = request.form['username']
    password = request.form['password']

    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        "SELECT * FROM users WHERE username=? AND password=? AND role='student'",
        (username, password)
    )

    user = cur.fetchone()
    conn.close()

    if user:
        session['user_id'] = user[0]
        session['role'] = 'student'
        return redirect('/student_dashboard')

    return render_template('home.html', student_error="Invalid Student Credentials")

# ---------------- FACULTY DASHBOARD ----------------
@main.route('/faculty_dashboard')
def faculty_dashboard():

    if session.get('role') != 'faculty':
        return redirect('/')

    conn = get_connection()
    cursor = conn.cursor()

    user_id = session['user_id']

    # ✅ SAME LOGIC AS STUDENT
    cursor.execute("SELECT username FROM users WHERE id=?", (user_id,))
    data = cursor.fetchone()
    faculty_username = data[0] if data else ""

    # 1️⃣ Get subjects
    cursor.execute(
        "SELECT subject_code FROM faculty_subjects WHERE faculty_username = ?",
        (faculty_username,)
    )
    subjects = cursor.fetchall()

    subject_codes = [s[0] for s in subjects]

    total_tasks = 0
    active_tasks = 0
    expired_tasks = 0

    if subject_codes:
        placeholders = ",".join(["?"] * len(subject_codes))

        # Total
        cursor.execute(
            f"SELECT COUNT(*) FROM task WHERE subject_id IN ({placeholders})",
            subject_codes
        )
        total_tasks = cursor.fetchone()[0]

        # Active
        cursor.execute(
            f"""SELECT COUNT(*) FROM task 
                WHERE subject_id IN ({placeholders}) 
                AND deadline >= DATE('now')""",
            subject_codes
        )
        active_tasks = cursor.fetchone()[0]

        # Expired
        cursor.execute(
            f"""SELECT COUNT(*) FROM task 
                WHERE subject_id IN ({placeholders}) 
                AND deadline < DATE('now')""",
            subject_codes
        )
        expired_tasks = cursor.fetchone()[0]

    conn.close()

    return render_template(
        'faculty_dashboard.html',
        total_tasks=total_tasks,
        active_tasks=active_tasks,
        expired_tasks=expired_tasks
    )
    
    

        

# ---------------- STUDENT DASHBOARD ----------------
@main.route('/student_dashboard')
def student_dashboard():

    if session.get('role') != 'student':
        return redirect('/')

    conn = get_connection()
    cur = conn.cursor()

    user_id = session['user_id']

    # 👤 OLD CODE (kept same)
    cur.execute("SELECT username FROM users WHERE id=?", (user_id,))
    data = cur.fetchone()
    student_id = data[0] if data else "Student"

    # 📊 TOTAL TASKS
    cur.execute("SELECT COUNT(*) FROM task")
    total_tasks = cur.fetchone()[0]

    # 📊 SUBMITTED TASKS (FIXED ONLY THIS PART ✅)
    cur.execute("""
        SELECT COUNT(DISTINCT s.task_id)
        FROM submissions s
        JOIN task t ON s.task_id = t.id
        WHERE s.student_id=?
    """, (user_id,))
    submitted_tasks = cur.fetchone()[0]

    # 📊 PENDING TASKS
    pending_tasks = total_tasks - submitted_tasks


   
    alerts = []

    today = date.today()

    # ✅ UPDATED: also fetch subject_id
    cur.execute("SELECT id, title, deadline, subject_id FROM task")
    tasks = cur.fetchall()

    for task in tasks:
        task_id, title, deadline, subject_code = task

        # convert deadline string → date
        task_deadline = datetime.strptime(deadline, "%Y-%m-%d").date()

        # ✅ NEW: get subject name using subject_code
        cur.execute("SELECT name FROM subjects WHERE code=?", (subject_code,))
        subject = cur.fetchone()
        subject_name = subject[0] if subject else subject_code

        # check if this student submitted
        cur.execute("""
            SELECT COUNT(*) FROM submissions
            WHERE task_id=? AND student_id=?
        """, (task_id, user_id))

        already_submitted = cur.fetchone()[0]

        if already_submitted == 0:
            days_left = (task_deadline - today).days

            if days_left == 0:
                alerts.append(f"⚠️ {subject_name} → '{title}' is due TODAY!")
            elif days_left == 1:
                alerts.append(f"⏳ {subject_name} → '{title}' is due TOMORROW!")
            elif days_left > 1 and days_left <= 3:
                alerts.append(f"📢 {subject_name} → '{title}' is due in {days_left} days")
            elif days_left < 0 and days_left >= -3:
                alerts.append(f"❌ {subject_name} → '{title}' deadline passed!")

    
    conn.close()

    return render_template(
        'student_dashboard.html',
        student_id=student_id,            # OLD
        total_tasks=total_tasks,          # OLD
        submitted_tasks=submitted_tasks,  # OLD
        pending_tasks=pending_tasks,      # OLD
        alerts=alerts                     # NEW
    )
    

    


        
# ================= STUDENT SUBJECTS =================
@main.route('/student_subjects')
def student_subjects():

    if session.get('role') != 'student':
        return redirect('/')

    conn = get_connection()
    cur = conn.cursor()

    student_id = str(session.get('user_id'))

    cur.execute("""
        SELECT subjects.code,
               subjects.name,
               COUNT(task.id)
        FROM subjects
        LEFT JOIN task
        ON subjects.code = task.subject_id
        GROUP BY subjects.code
    """)

    subjects = cur.fetchall()

    subject_list = []

    for sub in subjects:

        subject_code = sub[0]
        subject_name = sub[1]
        total_tasks = sub[2]

        # ✅ Submitted count
        cur.execute("""
            SELECT COUNT(*)
            FROM submissions s
            JOIN task t ON s.task_id = t.id
            WHERE s.student_id=? AND t.subject_id=?
        """, (student_id, subject_code))

        submitted = cur.fetchone()[0]

        # ✅ Pending count
        pending = total_tasks - submitted

        subject_list.append((
            subject_code,
            subject_name,
            total_tasks,
            submitted,
            pending
        ))

    conn.close()

    return render_template(
        "student_subjects.html",
        subjects=subject_list
    )


# ================= STUDENT TASKS =================

@main.route('/student_tasks/<subject_code>')
def student_tasks(subject_code):

    if session.get('role') != 'student':
        return redirect('/')

    conn = get_connection()
    cur = conn.cursor()

    student_id = str(session['user_id'])

    cur.execute("""
    SELECT task.id, task.title, task.description, task.deadline, task.max_marks,task.file_path,task.file_name
    FROM task
    WHERE subject_id=?
    """,(subject_code,))

    tasks = cur.fetchall()

    task_list = []

    for t in tasks:

        deadline_date = datetime.strptime(t[3], "%Y-%m-%d").date()

        cur.execute("""
        SELECT submitted_at
        FROM submissions
        WHERE task_id=? AND student_id=?
        """,(t[0],student_id))

        submission = cur.fetchone()

        status = "Not Submitted"
        submitted_time = None

        if submission:
            status = "Submitted"
            submitted_time = submission[0]

        task_list.append((t[0],t[1],t[2],deadline_date,t[4],t[5],t[6],status,submitted_time))

    conn.close()

    current_date = datetime.today().date()

    return render_template(
        "student_tasks.html",
        tasks=task_list,
        current_date=current_date
    )      


# ================= SUBMIT TASK =================
@main.route('/submit_task/<int:task_id>', methods=['GET','POST'])
def submit_task(task_id):

    if session.get('role') != 'student':
        return redirect('/')

    conn = get_connection()
    cur = conn.cursor()

    student_id = session['user_id']

    cur.execute("SELECT deadline,title,max_marks FROM task WHERE id=?", (task_id,))
    task = cur.fetchone()

    deadline = datetime.strptime(task[0], "%Y-%m-%d").date()
    max_marks = task[2]

    if request.method == "POST":

        file = request.files['file']

        if file:

            filename = secure_filename(file.filename)
            path = os.path.join(app.config["UPLOAD_FOLDER"], filename)

            file.save(path)

            submitted_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            late_days, auto_marks = calculate_penalty(deadline, submitted_at, max_marks)

            is_late = 1 if late_days > 0 else 0

            cur.execute("""
            INSERT INTO submissions(task_id,student_id,file_path,submitted_at,is_late,late_days,auto_marks)
            VALUES(?,?,?,?,?,?,?)
            """,(task_id,student_id,path,submitted_at,is_late,late_days,auto_marks))

            conn.commit()
            conn.close()

            return redirect('/student_subjects')

    conn.close()

    return render_template("submit_task.html",task=task,task_id=task_id)


# ================= CHANGE PASSWORD =================
@main.route('/change_password')
def change_password_page():

    if 'user_id' not in session:
        return redirect('/')

    return render_template('change_password.html')


@main.route('/update_password', methods=['POST'])
def update_password():

    if 'user_id' not in session:
        return redirect('/')

    current_password = request.form['current_password']
    new_password = request.form['new_password']

    user_id = session['user_id']

    conn = get_connection()
    cur = conn.cursor()

    cur.execute("SELECT password FROM users WHERE id=?", (user_id,))
    user = cur.fetchone()

    if user and user[0] == current_password:

        cur.execute(
            "UPDATE users SET password=? WHERE id=?",
            (new_password, user_id)
        )

        conn.commit()
        conn.close()

        session.clear()

        return redirect('/')

    conn.close()

    return "Current password incorrect"


# ================= CREATE TASK =================
@main.route('/create_task', methods=['GET','POST'])
def create_task():

    if session.get('role') != 'faculty':
        return redirect('/')

    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        "SELECT username FROM users WHERE id=?",
        (session['user_id'],)
    )

    faculty_username = cur.fetchone()[0]

    cur.execute("""
    SELECT subjects.code,subjects.name
    FROM subjects
    JOIN faculty_subjects
    ON subjects.code = faculty_subjects.subject_code
    WHERE faculty_subjects.faculty_username=?
    """,(faculty_username,))

    subjects = cur.fetchall()

    

    if request.method == 'POST':

        subject_code = request.form['subject']
        title = request.form['title']
        description = request.form['description']
        file = request.files.get('task_file')

        file_path = None
        file_name = None

        if file and file.filename != "":
            import time
            original_name = file.filename
            unique_name = str(int(time.time())) + "_" + secure_filename(original_name)

            file_path = os.path.join(app.config["UPLOAD_FOLDER"], unique_name)
            file.save(file_path)

            file_name = original_name

        deadline = request.form['deadline']
        max_marks = request.form['max_marks']

        faculty_id = session['user_id']

        cur.execute("""
        INSERT INTO task(title,description,subject_id,deadline,max_marks,created_by,file_path,file_name)
        VALUES(?,?,?,?,?,?,?,?)
        """,(title,description,subject_code,deadline,max_marks,faculty_id,file_path,file_name))

        conn.commit()
        conn.close()

        return redirect('/view_tasks')

    conn.close()

    return render_template("create_task.html", subjects=subjects)


# ================= FACULTY VIEW TASKS =================
@main.route('/view_tasks')
def view_tasks():

    if session.get('role') != 'faculty':
        return redirect('/')

    faculty_id = session.get('user_id')

    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
    SELECT task.id,
           task.title,
           task.description,
           subjects.name,
           task.deadline,
           task.max_marks,
           task.file_path,
           task.file_name     
    FROM task
    JOIN subjects
    ON task.subject_id = subjects.code
    WHERE task.created_by=?
    """,(faculty_id,))

    tasks = cur.fetchall()

    conn.close()

    today = datetime.today().date()

    updated_tasks = []
    active_count = 0
    expired_count = 0

    for task in tasks:

        deadline_date = datetime.strptime(task[4], "%Y-%m-%d").date()

        status = "Active" if deadline_date >= today else "Expired"

        if status == "Active":
            active_count += 1
        else:
            expired_count += 1

        updated_tasks.append(task + (status,))

    total_count = len(updated_tasks)

    return render_template(
        'view_tasks.html',
        tasks=updated_tasks,
        total_count=total_count,
        active_count=active_count,
        expired_count=expired_count
    )

# ================= TASK LIST FOR SUBMISSIONS =================

@main.route('/tasks_submissions')
def tasks_submissions():

    if session.get('role') != 'faculty':
        return redirect('/')

    conn = get_connection()
    cur = conn.cursor()

    # get faculty username
    cur.execute("SELECT username FROM users WHERE id=?", (session['user_id'],))
    faculty = cur.fetchone()

    if not faculty:
        conn.close()
        return "Faculty not found"

    faculty_username = faculty[0]

    # ✅ FILTER TASKS BASED ON FACULTY SUBJECTS
    cur.execute("""
SELECT 
    task.id,
    task.title,
    task.deadline,

    -- submitted count
    (SELECT COUNT(*) 
     FROM submissions 
     WHERE submissions.task_id = task.id),

    -- total students
    (SELECT COUNT(*) 
     FROM users 
     WHERE role = 'student'),

    -- ✅ NEW: graded count
    (SELECT COUNT(*) 
     FROM submissions 
     WHERE submissions.task_id = task.id 
     AND submissions.faculty_marks IS NOT NULL),

    -- ✅ NEW: not graded count
    (
        (SELECT COUNT(*) FROM users WHERE role='student') 
        -
        (SELECT COUNT(*) 
         FROM submissions 
         WHERE submissions.task_id = task.id 
         AND submissions.faculty_marks IS NOT NULL)
    )

FROM task
JOIN faculty_subjects 
ON task.subject_id = faculty_subjects.subject_code

WHERE faculty_subjects.faculty_username = ?
""", (faculty_username,))

    tasks = cur.fetchall()

    conn.close()

    return render_template("tasks_submissions.html", tasks=tasks)       

# ================= REPORTS PAGE =================
@main.route('/reports')
def reports():

    if session.get('role') != 'faculty':
        return redirect('/')

    conn = get_connection()
    cur = conn.cursor()

    cur.execute("SELECT username FROM users WHERE id=?", (session['user_id'],))
    faculty = cur.fetchone()

    if not faculty:
        return "Faculty not found"

    faculty_username = faculty[0]

    cur.execute("""
        SELECT task.id, task.title
        FROM task
        JOIN faculty_subjects
        ON task.subject_id = faculty_subjects.subject_code
        WHERE faculty_subjects.faculty_username = ?
    """, (faculty_username,))

    tasks = cur.fetchall()
    conn.close()

    return render_template("reports.html", tasks=tasks)

# ================= DOWNLOAD REPORT =================
@main.route('/download_report/<int:task_id>')
def download_report(task_id):

    # ✅ session check (fixed)
    if session.get('role') != 'faculty':
        return redirect('/')

    conn = get_connection()
    cur = conn.cursor()

    # ✅ get task title
    cur.execute("SELECT title FROM task WHERE id=?", (task_id,))
    task_title = cur.fetchone()[0]

    # ✅ get all students (roll numbers)
    cur.execute("SELECT username FROM users WHERE role='student'")
    all_students = [row[0] for row in cur.fetchall()]

    # ✅ get submitted data (ONLY faculty marks)
    cur.execute("""
    SELECT users.username, submissions.submitted_at, submissions.faculty_marks
    FROM submissions
    JOIN users ON submissions.student_id = users.id
    WHERE submissions.task_id = ?
""", (task_id,))
    submitted_data = cur.fetchall()

    # convert to string for safety
    submitted_ids = [str(row[0]) for row in submitted_data]

    # ✅ not submitted
    not_submitted = [stu for stu in all_students if stu not in submitted_ids]

    # ---------------- SECTION SPLIT ----------------
    def get_section(stu):
        stu = str(stu)
        last_part = stu[-3:]

        try:
            num = int(last_part)
            if 201 <= num <= 264:
                return 'A'
            else:
                return 'B'
        except:
            return 'B'

    A_sub = [r for r in submitted_data if get_section(r[0]) == 'A']
    B_sub = [r for r in submitted_data if get_section(r[0]) == 'B']

    A_not = [s for s in not_submitted if get_section(s) == 'A']
    B_not = [s for s in not_submitted if get_section(s) == 'B']

    # ---------------- EXCEL: SUBMITTED ----------------
    def create_sub_excel(data):
        wb = Workbook()
        ws = wb.active

        ws.append(["S.No", "Task", "Student ID", "Submitted At", "Marks"])

        for i, r in enumerate(data, 1):
            student_id = str(r[0])
            submitted_at = r[1]
            marks = r[2] if r[2] is not None else "NA"

            ws.append([i, task_title, student_id, submitted_at, marks])

        file = io.BytesIO()
        wb.save(file)
        file.seek(0)
        return file

    # ---------------- EXCEL: NOT SUBMITTED ----------------
    def create_not_excel(data):
        wb = Workbook()
        ws = wb.active

        ws.append(["S.No", "Task", "Student ID"])

        for i, s in enumerate(data, 1):
            ws.append([i, task_title, str(s)])

        file = io.BytesIO()
        wb.save(file)
        file.seek(0)
        return file

    # ---------------- ZIP FILE ----------------
    zip_buffer = io.BytesIO()

    with zipfile.ZipFile(zip_buffer, 'w') as z:
        z.writestr("A_submitted.xlsx", create_sub_excel(A_sub).getvalue())
        z.writestr("A_not_submitted.xlsx", create_not_excel(A_not).getvalue())
        z.writestr("B_submitted.xlsx", create_sub_excel(B_sub).getvalue())
        z.writestr("B_not_submitted.xlsx", create_not_excel(B_not).getvalue())

    zip_buffer.seek(0)
    conn.close()

    return send_file(
        zip_buffer,
        mimetype='application/zip',
        as_attachment=True,
        download_name=f"{task_title}_report.zip"
    )
 



    
    
    # =======STUDENT SUBMISSIONS

@main.route('/task_submissions/<int:task_id>')
def task_submissions(task_id):

    if session.get('role') != 'faculty':
        return redirect('/')

    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
    SELECT 
        s.id,
        u.username,
        t.title,
        s.file_path,
        s.submitted_at,
        s.late_days,
        s.auto_marks,
        s.faculty_marks,
        s.remark        
    FROM submissions s
    JOIN task t ON s.task_id = t.id
    JOIN users u ON s.student_id = u.id
    WHERE s.task_id = ?
    """, (task_id,))

    submissions = cur.fetchall()

    conn.close()

    return render_template("faculty_submissions.html", submissions=submissions)    
    
    
# ================= DELETE TASK =================
@main.route('/delete_task/<int:task_id>')
def delete_task(task_id):

    if session.get('role') != 'faculty':
        return redirect('/')

    conn = get_connection()
    cur = conn.cursor()

    cur.execute("DELETE FROM task WHERE id=?", (task_id,))

    conn.commit()
    conn.close()

    return redirect('/view_tasks')


# ================= EDIT TASK PAGE =================
@main.route('/edit_task/<int:task_id>')
def edit_task(task_id):

    if session.get('role') != 'faculty':
        return redirect('/')

    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
    SELECT id, title, description, subject_id, deadline, max_marks
    FROM task
    WHERE id=?
    """, (task_id,))

    task = cur.fetchone()
    conn.close()

    return render_template('edit_task.html', task=task)


# ================= UPDATE TASK =================
@main.route('/update_task/<int:task_id>', methods=['POST'])
def update_task(task_id):

    if session.get('role') != 'faculty':
        return redirect('/')

    title = request.form['title']
    description = request.form['description']
    deadline = request.form['deadline']
    max_marks = request.form['max_marks']

    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
    UPDATE task
    SET title=?, description=?, deadline=?, max_marks=?
    WHERE id=?
    """, (title, description, deadline, max_marks, task_id))

    conn.commit()
    conn.close()

    return redirect('/view_tasks')


# ================= FACULTY SUBMISSIONS =================
@main.route('/faculty_submissions')
def faculty_submissions():

    if session.get('role') != 'faculty':
        return redirect('/')

    faculty_id = session.get('user_id')

    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
    SELECT 
        submissions.id,
        users.username,
        task.title,
        submissions.file_path,
        submissions.submitted_at,
        submissions.late_days,
        submissions.auto_marks,
        submissions.faculty_marks
    FROM submissions
    JOIN users ON submissions.student_id = users.id
    JOIN task ON submissions.task_id = task.id
    WHERE task.created_by=?
    ORDER BY submissions.submitted_at DESC
    """,(faculty_id,))

    submissions = cur.fetchall()

    conn.close()

    return render_template(
        "faculty_submissions.html",
        submissions=submissions
    )


# ================= ASSIGN MARKS =================
@main.route('/assign_marks/<int:submission_id>', methods=['POST'])
def assign_marks(submission_id):

    marks = request.form['marks']
    feedback = request.form.get('feedback')   # ✅ NEW (optional)

    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
    UPDATE submissions
    SET faculty_marks=?, remark=?   -- ✅ added remark
    WHERE id=?
    """,(marks, feedback, submission_id))

    conn.commit()
    conn.close()

    return redirect(request.referrer)
# ================= STUDENT MARKS =================
@main.route('/student_marks')
def student_marks():

    if session.get('role') != 'student':
        return redirect('/')

    student_id = session.get('user_id')

    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
    SELECT DISTINCT subjects.code, subjects.name
    FROM submissions
    JOIN task ON submissions.task_id = task.id
    JOIN subjects ON task.subject_id = subjects.code
    WHERE submissions.student_id = ?
    """, (student_id,))

    subjects = cur.fetchall()
    conn.close()

    return render_template("student_marks_subjects.html", subjects=subjects)
# ================= SUBJECT MARKS =================
@main.route('/subject_marks/<subject_code>')
def subject_marks(subject_code):

    if session.get('role') != 'student':
        return redirect('/')

    student_id = session.get('user_id')

    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
    SELECT 
        task.title,
        submissions.file_path,
        submissions.faculty_marks,
        submissions.remark        
    FROM submissions
    JOIN task ON submissions.task_id = task.id
    WHERE submissions.student_id = ?
    AND task.subject_id = ?
    """, (student_id, subject_code))

    data = cur.fetchall()
    conn.close()

    return render_template("subject_marks.html", data=data)

# VIEW FILE
@main.route('/view_file/<path:filename>')
def view_file(filename):

    filename = filename.replace("\\", "/").split("/")[-1]

    file_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)

    if not os.path.exists(file_path):
        return "File not found"

    return send_from_directory(app.config["UPLOAD_FOLDER"], filename)

# DOWNLOAD FILE
@main.route('/download_file/<path:filename>')
def download_file(filename):

    # FIX PATH ISSUE
    filename = filename.replace("\\", "/").split("/")[-1]

    file_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)

    if not os.path.exists(file_path):
        return "File not found"

    return send_from_directory(app.config["UPLOAD_FOLDER"], filename, as_attachment=True)
# ---------------- LOGOUT ----------------
@main.route('/logout')
def logout():

    session.clear()
    return redirect('/')


app.register_blueprint(main)

if __name__ == "__main__":
    app.run(debug=True)
    print(app.url_map)