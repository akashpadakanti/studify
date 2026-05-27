@faculty.route('/view_submissions/<int:task_id>')
def view_submissions(task_id):

    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
    SELECT users.username,
           submissions.submitted_at,
           submissions.late_days,
           submissions.auto_marks,
           submissions.faculty_marks,
           submissions.file_path,
           submissions.id
    FROM submissions
    JOIN users ON submissions.student_id = users.id
    WHERE submissions.task_id=?
    """,(task_id,))

    submissions = cur.fetchall()

    conn.close()

    return render_template(
        "view_submissions.html",
        submissions=submissions,
        task_id=task_id
    )