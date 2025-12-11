import os
# Trigger reload for DB recreation
from flask import Flask, render_template, request, redirect, url_for, flash, session
from models import db, User, Post

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-here'  # Change this in production
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///users.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['ADMIN_SECRET_KEY'] = 'super-secret-admin-key'

db.init_app(app)

with app.app_context():
    db.create_all()

@app.route('/')
def home():
    return render_template('base.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        if User.query.filter_by(username=username).first():
            flash('Username already exists')
            return redirect(url_for('register'))
        
        user = User(username=username)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        
        flash('Registration successful')
        return redirect(url_for('login'))
    
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user = User.query.filter_by(username=username).first()
        
        if user and user.check_password(password):
            session['user_id'] = user.id
            session['is_admin'] = user.is_admin
            flash('Logged in successfully')
            if user.is_admin:
                return redirect(url_for('admin_dashboard'))
            return redirect(url_for('dashboard'))
        
        flash('Invalid username or password')
    
    return render_template('login.html')

@app.route('/admin-login/<key>')
def admin_login(key):
    if key == app.config['ADMIN_SECRET_KEY']:
        admin_user = User.query.filter_by(username='admin').first()
        if not admin_user:
            admin_user = User(username='admin', is_admin=True)
            admin_user.set_password('admin')
            db.session.add(admin_user)
            db.session.commit()
            
        session['user_id'] = admin_user.id
        session['is_admin'] = True
        flash('Admin login successful')
        return redirect(url_for('admin_dashboard'))
    
    flash('Invalid admin key')
    return redirect(url_for('home'))

@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out')
    return redirect(url_for('home'))

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user = User.query.get(session['user_id'])
    # Get all posts from admins
    admin_posts = Post.query.join(User).filter(User.is_admin == True).order_by(Post.created_at.desc()).all()
    
    return render_template('dashboard.html', user=user, admin_posts=admin_posts)

@app.route('/admin')
def admin_dashboard():
    if 'user_id' not in session or not session.get('is_admin'):
        flash('Access denied')
        return redirect(url_for('home'))
    
    user = User.query.get(session['user_id'])
    users = User.query.all()
    
    # Analytics data is basically the users list with their post counts and join dates
    # We can pass 'users' directly as it has 'created_at' and 'posts' relationship
    
    # Also fetch admin posts for the dashboard view
    admin_posts = Post.query.join(User).filter(User.is_admin == True).order_by(Post.created_at.desc()).all()
    
    return render_template('dashboard.html', user=user, users=users, is_admin=True, admin_posts=admin_posts)

@app.route('/admin/create-post', methods=['GET', 'POST'])
def create_post():
    if 'user_id' not in session or not session.get('is_admin'):
        flash('Access denied')
        return redirect(url_for('home'))
    
    if request.method == 'POST':
        title = request.form.get('title')
        content = request.form.get('content')
        
        post = Post(title=title, content=content, user_id=session['user_id'])
        db.session.add(post)
        db.session.commit()
        
        flash('Post created successfully')
        return redirect(url_for('admin_dashboard'))
        
    return render_template('create_post.html')

if __name__ == '__main__':
    app.run(debug=True)
