# server.py
from flask import Flask, request, jsonify
import mysql.connector
import hashlib
import os
import secrets
from datetime import datetime, timedelta

app = Flask(__name__)

DB_CONFIG = {
    'user': 'root',
    'password': 'CSH@20041004',
    'host': 'localhost',
    'database': 'spatial_quality_db'
}

# 会话超时时间（小时）
SESSION_TIMEOUT_HOURS = 24

def get_db_connection():
    return mysql.connector.connect(**DB_CONFIG)

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def generate_session_token():
    return secrets.token_hex(32)

def cleanup_expired_sessions():
    """清理过期会话"""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM sessions WHERE last_active < %s",
                       (datetime.now() - timedelta(hours=SESSION_TIMEOUT_HOURS),))
        conn.commit()
        print(f"Cleaned up expired sessions")
    except Exception as e:
        print("Cleanup error:", e)
    finally:
        cursor.close()
        conn.close()

def validate_session(user_id, session_token, client_ip):
    """验证会话是否有效"""
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            SELECT session_token FROM sessions 
            WHERE user_id = %s AND session_token = %s AND client_ip = %s
        """, (user_id, session_token, client_ip))
        session = cursor.fetchone()

        if session:
            # 更新最后活动时间
            cursor.execute("UPDATE sessions SET last_active = NOW() WHERE user_id = %s", (user_id,))
            conn.commit()
            return True
        return False
    except Exception as e:
        print("Session validation error:", e)
        return False
    finally:
        cursor.close()
        conn.close()

@app.route('/register', methods=['POST'])
def register():
    data = request.json
    username = data['username']
    password_hash = hash_password(data['password'])
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute("INSERT INTO users (username, password_hash) VALUES (%s, %s)", (username, password_hash))
        conn.commit()
        return jsonify({'message': 'User registered'}), 201
    except mysql.connector.IntegrityError:
        return jsonify({'error': 'Username exists'}), 400
    finally:
        cursor.close()
        conn.close()

@app.route('/login', methods=['POST'])
def login():
    data = request.json
    username = data['username']
    password_hash = hash_password(data['password'])
    client_ip = request.remote_addr

    # 清理过期会话
    cleanup_expired_sessions()

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        # 验证用户凭据
        cursor.execute("SELECT id FROM users WHERE username = %s AND password_hash = %s", (username, password_hash))
        user = cursor.fetchone()

        if not user:
            return jsonify({'error': 'Invalid credentials'}), 401

        user_id = user[0]

        # 检查是否已有活跃会话（无论IP是否相同）
        cursor.execute("SELECT session_token, client_ip FROM sessions WHERE user_id = %s", (user_id,))
        existing_session = cursor.fetchone()

        if existing_session:
            # 无论IP是否相同，都拒绝重复登录
            return jsonify({
                'error': 'Account is already logged in. Please log out first.'
            }), 403

        # 创建新会话
        session_token = generate_session_token()
        cursor.execute(
            "INSERT INTO sessions (user_id, session_token, client_ip) VALUES (%s, %s, %s)",
            (user_id, session_token, client_ip)
        )

        conn.commit()
        print(f"User {username} (ID: {user_id}) logged in from {client_ip}")
        return jsonify({
            'user_id': user_id,
            'session_token': session_token
        })

    except Exception as e:
        print("Login error:", str(e))
        conn.rollback()
        return jsonify({'error': 'Server error'}), 500
    finally:
        cursor.close()
        conn.close()

@app.route('/logout', methods=['POST'])
def logout():
    data = request.json
    user_id = data.get('user_id')
    session_token = data.get('session_token')
    client_ip = request.remote_addr

    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        # 验证会话后再注销
        if validate_session(user_id, session_token, client_ip):
            cursor.execute("DELETE FROM sessions WHERE user_id = %s AND session_token = %s",
                           (user_id, session_token))
            conn.commit()
            print(f"User {user_id} logged out from {client_ip}")
            return jsonify({'message': 'Logged out successfully'})
        else:
            return jsonify({'error': 'Invalid session'}), 401
    except Exception as e:
        print("Logout error:", e)
        return jsonify({'error': 'Logout failed'}), 500
    finally:
        cursor.close()
        conn.close()

@app.route('/save_errors', methods=['POST'])
def save_errors():
    data = request.json
    user_id = data['user_id']
    session_token = data.get('session_token')
    client_ip = request.remote_addr

    # 验证会话
    if not validate_session(user_id, session_token, client_ip):
        return jsonify({'error': 'Invalid or expired session'}), 401

    map_file = data['map_file']
    errors = data['errors']
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        for error in errors:
            error_id = error['error_id']
            error_type = error['error_type']
            error_desc = error['error_desc']
            position = error['position']
            position_str = f"({position[0]},{position[1]})" if isinstance(position, (list, tuple)) else position
            cursor.execute(
                "INSERT INTO errors (map_file, error_id, error_type, error_desc, position, user_id) VALUES (%s, %s, %s, %s, %s, %s)",
                (map_file, error_id, error_type, error_desc, position_str, user_id)
            )
        conn.commit()
        return jsonify({'message': 'Errors saved'})
    except Exception as e:
        print("Save error:", str(e))
        conn.rollback()
        return jsonify({'error': str(e)}), 500
    finally:
        cursor.close()
        conn.close()

@app.route('/load_errors', methods=['GET'])
def load_errors():
    user_id = request.args.get('user_id')
    session_token = request.args.get('session_token')
    client_ip = request.remote_addr

    # 验证会话
    if not validate_session(user_id, session_token, client_ip):
        return jsonify({'error': 'Invalid or expired session'}), 401

    map_file = request.args.get('map_file')
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT error_id, error_type, error_desc, position FROM errors WHERE map_file = %s", (map_file,))
    errors = cursor.fetchall()
    cursor.close()
    conn.close()

    parsed_errors = []
    for e in errors:
        position = e[3]
        if position.startswith("(") and position.endswith(")"):
            try:
                x, y = map(float, position[1:-1].split(","))
                parsed_errors.append((e[0], e[1], e[2], (x, y)))
            except:
                parsed_errors.append((e[0], e[1], e[2], position))
        else:
            parsed_errors.append((e[0], e[1], e[2], position))
    return jsonify({'errors': parsed_errors})

@app.route('/log_action', methods=['POST'])
def log_action():
    data = request.json
    user_id = data['user_id']
    session_token = data.get('session_token')
    client_ip = request.remote_addr

    # 验证会话
    if not validate_session(user_id, session_token, client_ip):
        return jsonify({'error': 'Invalid or expired session'}), 401

    map_file = data['map_file']
    action = data['action']
    details = data.get('details', '')
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO logs (user_id, map_file, action, details) VALUES (%s, %s, %s, %s)",
        (user_id, map_file, action, details)
    )
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({'message': 'Log saved'})

# 添加一个简单的健康检查端点
@app.route('/', methods=['GET'])
def health_check():
    return jsonify({'status': 'ok', 'message': 'Server is running'})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)