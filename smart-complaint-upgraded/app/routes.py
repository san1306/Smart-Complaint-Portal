from flask import Blueprint, render_template, request, redirect, url_for, session, current_app, jsonify
from . import db
from .models import User, Complaint, Department
from .nlp import categorize, detect_priority
from .email_utils import send_email
from passlib.hash import pbkdf2_sha256 as sha256
import os
from datetime import datetime

bp = Blueprint('main', __name__)

def get_dept_email_by_category(category):
    d = Department.query.filter(Department.name.ilike(f"%{category}%")).first()
    if d and d.email:
        return d.email
    mapping = {
        'Electrical': os.getenv('SMTP_USER'),
        'Utilities': os.getenv('SMTP_USER'),
        'Roads': os.getenv('SMTP_USER'),
        'Sanitation': os.getenv('SMTP_USER'),
        'General': os.getenv('SMTP_USER'),
    }
    return mapping.get(category, os.getenv('SMTP_USER'))

@bp.route('/')
def index():
    return render_template('index.html')

@bp.route('/signup', methods=['GET','POST'])
def signup():
    if request.method == 'POST':
        name = request.form.get('name','').strip()
        email = request.form.get('email','').strip()
        password = request.form.get('password','').strip()
        if User.query.filter_by(email=email).first():
            return render_template('signup.html', error='Email already registered')
        user = User(name=name, email=email, password_hash=sha256.hash(password))
        db.session.add(user)
        db.session.commit()
        session['user_id'] = user.id
        return redirect(url_for('main.dashboard'))
    return render_template('signup.html')

@bp.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email','').strip()
        password = request.form.get('password','').strip()
        user = User.query.filter_by(email=email).first()
        if not user or not sha256.verify(password, user.password_hash):
            return render_template('login.html', error='Invalid credentials')
        session['user_id'] = user.id
        return redirect(url_for('main.dashboard'))
    return render_template('login.html')

@bp.route('/logout')
def logout():
    session.pop('user_id', None)
    return redirect(url_for('main.index'))

@bp.route('/dashboard')
def dashboard():
    uid = session.get('user_id')
    if not uid:
        return redirect(url_for('main.login'))
    user = User.query.get(uid)
    complaints = Complaint.query.filter_by(user_id=uid).order_by(Complaint.created_at.desc()).all()
    return render_template('dashboard.html', user=user, complaints=complaints)

@bp.route('/submit', methods=['GET','POST'])
def submit_complaint():
    uid = session.get('user_id')
    if not uid:
        return redirect(url_for('main.login'))
    if request.method == 'POST':
        title = request.form.get('title','').strip()
        desc = request.form.get('description','').strip()
        full = f"{title} {desc}"
        category = categorize(full)
        priority = detect_priority(full)
        dept = Department.query.filter(Department.name.ilike(f"%{category}%")).first()
        comp = Complaint(title=title, description=desc, category=category, priority=priority, user_id=uid, department=dept)
        db.session.add(comp)
        db.session.commit()
        # send emails: to department & to user
        dept_email = get_dept_email_by_category(category)
        user = User.query.get(uid)
        send_email(dept_email, f"New complaint #{comp.id} - {category}", f"Complaint details:\nID: {comp.id}\nTitle: {title}\nDescription: {desc}\nPriority: {priority}")
        send_email(user.email, f"Complaint received: #{comp.id}", f"Your complaint has been received. ID: {comp.id}\nCategory: {category}\nPriority: {priority}\nWe will notify you when status changes.")
        return render_template('submit_success.html', comp=comp)
    return render_template('submit.html')

@bp.route('/admin/login', methods=['GET','POST'])
def admin_login():
    if request.method == 'POST':
        u = request.form.get('username','')
        p = request.form.get('password','')
        if u == os.getenv('ADMIN_USER') and p == os.getenv('ADMIN_PASS'):
            session['admin'] = True
            return redirect(url_for('main.admin_dashboard'))
        return render_template('admin_login.html', error='Invalid credentials')
    return render_template('admin_login.html')

@bp.route('/admin/logout')
def admin_logout():
    session.pop('admin', None)
    return redirect(url_for('main.admin_login'))

@bp.route('/admin')
def admin_dashboard():
    if not session.get('admin'):
        return redirect(url_for('main.admin_login'))
    # basic analytics
    total = Complaint.query.count()
    by_cat = db.session.query(Complaint.category, db.func.count(Complaint.id)).group_by(Complaint.category).all()
    avg_res = None
    res_times = []
    for c in Complaint.query.filter(Complaint.resolved_at.isnot(None)).all():
        res_times.append((c.resolved_at - c.created_at).total_seconds())
    if res_times:
        avg_res = sum(res_times)/len(res_times)
    complaints = Complaint.query.order_by(Complaint.created_at.desc()).all()
    return render_template('admin_dashboard.html', total=total, by_cat=by_cat, avg_res=avg_res, complaints=complaints)

@bp.route('/admin/update_status/<int:c_id>', methods=['POST'])
def update_status(c_id):
    if not session.get('admin'):
        return redirect(url_for('main.admin_login'))
    comp = Complaint.query.get_or_404(c_id)
    new_status = request.form.get('status', comp.status)
    comp.status = new_status
    if new_status.lower() == 'resolved':
        comp.resolved_at = datetime.utcnow()
        # notify user by email
        if comp.user and comp.user.email:
            send_email(comp.user.email, f"Complaint resolved: #{comp.id}", f"Your complaint (ID: {comp.id}) has been resolved. Thank you for using our service.")
    db.session.commit()
    return redirect(url_for('main.admin_dashboard'))

@bp.route('/api/analytics')
def api_analytics():
    by_cat = db.session.query(Complaint.category, db.func.count(Complaint.id)).group_by(Complaint.category).all()
    return jsonify({ 'by_category': [{ 'category': c, 'count': n } for c,n in by_cat] })
