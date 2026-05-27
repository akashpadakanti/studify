from flask import Blueprint, render_template, request, redirect, session
from models.user_model import verify_user, update_password

auth = Blueprint("auth", __name__)


@auth.route('/student_login', methods=['POST'])
def student_login():
    username = request.form['username']
    password = request.form['password']

    user = verify_user(username, password)

    if user and user[3] == "student":
        session['user_id'] = user[0]
        session['role'] = "student"
        return redirect('/student_dashboard')

    return "Invalid Credentials"


@auth.route('/faculty_login', methods=['POST'])
def faculty_login():
    username = request.form['username']
    password = request.form['password']

    user = verify_user(username, password)

    if user and user[3] == "faculty":
        session['user_id'] = user[0]
        session['role'] = "faculty"
        return redirect('/faculty_dashboard')

    return "Invalid Credentials"


@auth.route('/change_password', methods=['POST'])
def change_password():
    if not session.get('user_id'):
        return redirect('/')

    new_password = request.form['new_password']
    update_password(session['user_id'], new_password)

    return redirect('/')