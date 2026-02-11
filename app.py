from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
from datetime import datetime

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///notes.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'dev-secret-change-me'

db = SQLAlchemy(app)


class User(db.Model):
	id = db.Column(db.Integer, primary_key=True)
	username = db.Column(db.String(80), unique=True, nullable=False)
	password_hash = db.Column(db.String(128), nullable=False)


class Note(db.Model):
	id = db.Column(db.Integer, primary_key=True)
	title = db.Column(db.String(200), nullable=False)
	content = db.Column(db.Text, nullable=True)
	created_at = db.Column(db.DateTime, default=datetime.utcnow)
	user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)


def login_required(f):
	@wraps(f)
	def decorated(*args, **kwargs):
		if 'user_id' not in session:
			return redirect(url_for('login'))
		return f(*args, **kwargs)

	return decorated


with app.app_context():
	db.create_all()


@app.route('/')
def index():
	if 'user_id' in session:
		return redirect(url_for('notes'))
	return redirect(url_for('login'))


@app.route('/register', methods=['GET', 'POST'])
def register():
	if request.method == 'POST':
		username = request.form['username'].strip()
		password = request.form['password']
		if not username or not password:
			flash('Username and password required')
			return redirect(url_for('register'))
		if User.query.filter_by(username=username).first():
			flash('Username already taken')
			return redirect(url_for('register'))
		user = User(username=username, password_hash=generate_password_hash(password))
		db.session.add(user)
		db.session.commit()
		flash('Registration successful. Please log in.')
		return redirect(url_for('login'))
	return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
	if request.method == 'POST':
		username = request.form['username']
		password = request.form['password']
		user = User.query.filter_by(username=username).first()
		if user and check_password_hash(user.password_hash, password):
			session.clear()
			session['user_id'] = user.id
			session['username'] = user.username
			return redirect(url_for('notes'))
		flash('Invalid credentials')
		return redirect(url_for('login'))
	return render_template('login.html')


@app.route('/logout')
def logout():
	session.clear()
	return redirect(url_for('login'))


@app.route('/notes')
@login_required
def notes():
	user_id = session['user_id']
	notes = Note.query.filter_by(user_id=user_id).order_by(Note.created_at.desc()).all()
	return render_template('notes_list.html', notes=notes)


@app.route('/notes/create', methods=['GET', 'POST'])
@login_required
def create_note():
	if request.method == 'POST':
		title = request.form['title'].strip()
		content = request.form.get('content', '').strip()
		if not title:
			flash('Title is required')
			return redirect(url_for('create_note'))
		note = Note(title=title, content=content, user_id=session['user_id'])
		db.session.add(note)
		db.session.commit()
		return redirect(url_for('notes'))
	return render_template('note_form.html', action='Create')


@app.route('/notes/<int:note_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_note(note_id):
	note = Note.query.get_or_404(note_id)
	if note.user_id != session['user_id']:
		flash('Not authorized')
		return redirect(url_for('notes'))
	if request.method == 'POST':
		title = request.form['title'].strip()
		content = request.form.get('content', '').strip()
		if not title:
			flash('Title is required')
			return redirect(url_for('edit_note', note_id=note_id))
		note.title = title
		note.content = content
		db.session.commit()
		return redirect(url_for('notes'))
	return render_template('note_form.html', action='Edit', note=note)


@app.route('/notes/<int:note_id>/delete', methods=['POST'])
@login_required
def delete_note(note_id):
	note = Note.query.get_or_404(note_id)
	if note.user_id != session['user_id']:
		flash('Not authorized')
		return redirect(url_for('notes'))
	db.session.delete(note)
	db.session.commit()
	return redirect(url_for('notes'))


if __name__ == '__main__':
	app.run(debug=True)

