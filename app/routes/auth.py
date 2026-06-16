from functools import wraps
from flask import Blueprint, render_template, request, session, redirect, url_for, jsonify, current_app

auth_bp = Blueprint('auth', __name__)

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get('admin_logged_in'):
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated_function

@auth_bp.route('/login', methods=['GET'])
def login():
    # If already logged in, redirect to admin dashboard
    if session.get('admin_logged_in'):
        return redirect(url_for('dashboard.index'))
        
    firebase_config = {
        'apiKey': current_app.config['FIREBASE_API_KEY'],
        'authDomain': current_app.config['FIREBASE_AUTH_DOMAIN'],
        'projectId': current_app.config['FIREBASE_PROJECT_ID'],
        'storageBucket': current_app.config['FIREBASE_STORAGE_BUCKET'],
        'messagingSenderId': current_app.config['FIREBASE_MESSAGING_SENDER_ID'],
        'appId': current_app.config['FIREBASE_APP_ID']
    }
    
    # Check if keys are default placeholders to trigger Demo Mode
    is_demo = (
        firebase_config['apiKey'] in ('YOUR_FIREBASE_API_KEY', 'MOCK_API_KEY', '')
    )
    
    return render_template('login.html', firebase_config=firebase_config, is_demo=is_demo)

@auth_bp.route('/api/auth/session', methods=['POST'])
def session_login():
    import urllib.request
    import json
    
    data = request.get_json() or {}
    success = data.get('success')
    id_token = data.get('idToken')
    username = data.get('username')
    password = data.get('password')
    fallback = data.get('fallback')
    
    # ── Local Credentials Fallback Check ──
    # If fallback check or direct credentials match 'manager'/'admin' + 'adminpass'
    if fallback or username or password:
        clean_user = username.split('@')[0].strip().lower() if username else ''
        if clean_user in ('manager', 'admin') and password == 'adminpass':
            session['admin_logged_in'] = True
            return jsonify({'status': 'success', 'redirect': url_for('dashboard.index')})
            
    firebase_api_key = current_app.config['FIREBASE_API_KEY']
    is_demo = firebase_api_key in ('YOUR_FIREBASE_API_KEY', 'MOCK_API_KEY', '')
    
    if is_demo:
        # Demo mode bypass
        if success:
            session['admin_logged_in'] = True
            return jsonify({'status': 'success', 'redirect': url_for('dashboard.index')})
        return jsonify({'status': 'error', 'message': 'Invalid session'}), 401

    # Real mode: Token validation required
    if not id_token:
        # If they posted local credentials but they didn't match the check above
        if username or password:
            return jsonify({'status': 'error', 'message': 'Invalid local credentials'}), 401
        return jsonify({'status': 'error', 'message': 'Missing authentication token'}), 400

    try:
        # Query Google Auth REST endpoint to verify the ID Token
        url = f"https://identitytoolkit.googleapis.com/v1/accounts:lookup?key={firebase_api_key}"
        payload = json.dumps({'idToken': id_token}).encode('utf-8')
        req = urllib.request.Request(
            url,
            data=payload,
            headers={'Content-Type': 'application/json'}
        )
        with urllib.request.urlopen(req, timeout=5) as res:
            res_data = json.loads(res.read().decode('utf-8'))
            users = res_data.get('users', [])
            if users:
                # Token verified successfully! Set admin session.
                session['admin_logged_in'] = True
                return jsonify({'status': 'success', 'redirect': url_for('dashboard.index')})
    except Exception as e:
        current_app.logger.error(f"Firebase token verification failed: {e}")
        return jsonify({'status': 'error', 'message': 'Token validation failed'}), 401

    return jsonify({'status': 'error', 'message': 'Invalid session'}), 401

@auth_bp.route('/logout', methods=['GET', 'POST'])
def logout():
    session.pop('admin_logged_in', None)
    return redirect(url_for('catalog.index'))
