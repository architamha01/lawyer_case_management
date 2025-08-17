import os
import uuid
from datetime import datetime
from flask import Flask, render_template, redirect, url_for, request, session, flash, send_from_directory
from flask_bcrypt import Bcrypt
from flask_sqlalchemy import SQLAlchemy
from functools import wraps
from werkzeug.utils import secure_filename

# ===================== CONFIG =====================
app = Flask(__name__)
app.secret_key = "super_secret_key"

# Database Config
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///lawyer.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Initialize DB
db = SQLAlchemy(app)

# File Upload Settings
UPLOAD_FOLDER = "uploads"
ALLOWED_EXTENSIONS = {'pdf', 'docx', 'jpg', 'png'}
MAX_CONTENT_LENGTH = 5 * 1024 * 1024  # 5 MB limit
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Bcrypt for password hashing
bcrypt = Bcrypt(app)

# ===================== MODELS =====================
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)

class Client(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    contact = db.Column(db.String(100))
    email = db.Column(db.String(100))
    cases = db.relationship('Case', backref='client_ref', lazy=True)

class Case(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    client_id = db.Column(db.Integer, db.ForeignKey('client.id'), nullable=False)

class CaseFile(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    filename = db.Column(db.String(200), nullable=False)  # Stored filename
    original_name = db.Column(db.String(200), nullable=False)  # Original uploaded name
    case_id = db.Column(db.Integer, db.ForeignKey('case.id'), nullable=False)
    case = db.relationship('Case', backref=db.backref('files', lazy=True))

class CaseHistory(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    original_case_id = db.Column(db.Integer, nullable=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    client_name = db.Column(db.String(200), nullable=False)
    deleted_at = db.Column(db.DateTime, default=datetime.utcnow)

# ===================== HELPERS =====================
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash("Please log in first", "danger")
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# ===================== ROUTES =====================
@app.route('/')
def home():
    return redirect(url_for('login'))

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = bcrypt.generate_password_hash(request.form['password']).decode('utf-8')
        if User.query.filter_by(username=username).first():
            flash("Username already exists!", "danger")
            return redirect(url_for('register'))
        new_user = User(username=username, password=password)
        db.session.add(new_user)
        db.session.commit()
        flash("Registered successfully!", "success")
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user = User.query.filter_by(username=username).first()
        if user and bcrypt.check_password_hash(user.password, password):
            session['user_id'] = user.id
            flash("Logged in successfully!", "success")
            return redirect(url_for('dashboard'))
        else:
            flash("Invalid credentials", "danger")
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash("Logged out successfully", "info")
    return redirect(url_for('login'))

@app.route("/dashboard")
@login_required
def dashboard():
    clients = Client.query.all()
    cases = Case.query.all()
    return render_template("dashboard.html", clients=clients, cases=cases)

@app.route('/add_client', methods=['POST'])
@login_required
def add_client():
    name = request.form['name']
    contact = request.form['contact']
    email = request.form['email']
    client = Client(name=name, contact=contact, email=email)
    db.session.add(client)
    db.session.commit()
    flash("Client added successfully!", "success")
    return redirect(url_for('dashboard'))

@app.route('/add_case', methods=['POST'])
@login_required
def add_case():
    title = request.form['title']
    description = request.form['description']
    client_id = request.form['client_id']
    case = Case(title=title, description=description, client_id=client_id)
    db.session.add(case)
    db.session.commit()
    flash("Case added successfully!", "success")
    return redirect(url_for('dashboard'))

@app.route('/upload_file/<int:case_id>', methods=['POST'])
@login_required
def upload_file(case_id):
    if 'file' not in request.files:
        flash("No file part", "danger")
        return redirect(url_for('dashboard'))
    file = request.files['file']
    if file.filename == '':
        flash("No selected file", "danger")
        return redirect(url_for('dashboard'))
    if file and allowed_file(file.filename):
        original_name = secure_filename(file.filename)
        unique_name = str(uuid.uuid4()) + "_" + original_name
        file.save(os.path.join(app.config['UPLOAD_FOLDER'], unique_name))
        new_file = CaseFile(filename=unique_name, original_name=original_name, case_id=case_id)
        db.session.add(new_file)
        db.session.commit()
        flash("File uploaded successfully!", "success")
    else:
        flash("Invalid file type", "danger")
    return redirect(url_for('dashboard'))

@app.route('/download_file/<filename>')
@login_required
def download_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename, as_attachment=True)

@app.route('/delete_file/<int:file_id>')
@login_required
def delete_file(file_id):
    file_record = CaseFile.query.get_or_404(file_id)
    file_path = os.path.join(app.config['UPLOAD_FOLDER'], file_record.filename)
    if os.path.exists(file_path):
        os.remove(file_path)
    db.session.delete(file_record)
    db.session.commit()
    flash("File deleted successfully!", "success")
    return redirect(url_for('dashboard'))

@app.route("/delete_case/<int:case_id>", methods=["POST"])
@login_required
def delete_case(case_id):
    case = Case.query.get_or_404(case_id)
    db.session.delete(case)
    db.session.commit()
    flash("Case deleted successfully!", "info")
    return redirect(url_for("dashboard"))

@app.route("/cases")
@login_required
def show_cases():
    cases = Case.query.all()
    return render_template("cases.html", cases=cases)

@app.route("/history")
@login_required
def history():
    history_cases = CaseHistory.query.order_by(CaseHistory.deleted_at.desc()).all()
    return render_template("history.html", history_cases=history_cases)

@app.route("/view_history")
@login_required
def view_history():
    histories = CaseHistory.query.order_by(CaseHistory.deleted_at.desc()).all()
    return render_template("view_history.html", histories=histories)

# ===================== MAIN =====================
if __name__ == '__main__':
    if not os.path.exists('lawyer.db'):
        with app.app_context():
            db.create_all()
    if not os.path.exists(UPLOAD_FOLDER):
        os.makedirs(UPLOAD_FOLDER)
    app.run(debug=True)
