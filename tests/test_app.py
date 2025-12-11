import pytest
from app import app, db, User, Post

@pytest.fixture
def client():
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
    app.config['WTF_CSRF_ENABLED'] = False
    
    with app.test_client() as client:
        with app.app_context():
            db.create_all()
            yield client
            db.session.remove()
            db.drop_all()

def test_home_page(client):
    response = client.get('/')
    assert response.status_code == 200
    assert b"Welcome to Flask Auth App" in response.data

def test_register(client):
    response = client.post('/register', data=dict(
        username='testuser',
        password='password'
    ), follow_redirects=True)
    assert b"Registration successful" in response.data
    
    user = User.query.filter_by(username='testuser').first()
    assert user is not None
    assert user.created_at is not None

def test_login_logout(client):
    # Register first
    client.post('/register', data=dict(
        username='testuser',
        password='password'
    ), follow_redirects=True)
    
    # Login
    response = client.post('/login', data=dict(
        username='testuser',
        password='password'
    ), follow_redirects=True)
    assert b"Logged in successfully" in response.data
    assert b"Dashboard" in response.data
    
    # Logout
    response = client.get('/logout', follow_redirects=True)
    assert b"Logged out" in response.data

def test_admin_login_route(client):
    # Try invalid key
    response = client.get('/admin-login/wrong-key', follow_redirects=True)
    assert b"Invalid admin key" in response.data
    
    # Try valid key
    response = client.get('/admin-login/super-secret-admin-key', follow_redirects=True)
    assert b"Admin login successful" in response.data
    assert b"User Analytics" in response.data # Admin dashboard shows analytics

def test_create_post_and_view(client):
    # Login as admin
    client.get('/admin-login/super-secret-admin-key', follow_redirects=True)
    
    # Create Post
    response = client.post('/admin/create-post', data=dict(
        title='Test Post',
        content='This is a test announcement'
    ), follow_redirects=True)
    assert b"Post created successfully" in response.data
    assert b"Test Post" in response.data
    
    # Verify post exists in DB
    post = Post.query.first()
    assert post.title == 'Test Post'
    
    # Logout
    client.get('/logout', follow_redirects=True)
    
    # Login as normal user
    client.post('/register', data=dict(
        username='normaluser',
        password='password'
    ), follow_redirects=True)
    response = client.post('/login', data=dict(
        username='normaluser',
        password='password'
    ), follow_redirects=True)
    
    # Verify user sees the post
    assert b"Test Post" in response.data
    assert b"This is a test announcement" in response.data

def test_access_control(client):
    # Try to access dashboard without login
    response = client.get('/dashboard', follow_redirects=True)
    assert b"Login" in response.data
    
    # Try to access admin dashboard without login
    response = client.get('/admin', follow_redirects=True)
    assert b"Access denied" in response.data or b"Login" in response.data or response.status_code == 302
    
    # Try to access create post without login
    response = client.get('/admin/create-post', follow_redirects=True)
    assert b"Access denied" in response.data or b"Login" in response.data
