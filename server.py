# server.py
from flask import Flask, request, jsonify
import mysql.connector
import hashlib
import os

app = Flask(__name__)

DB_CONFIG = {
    'user': 'root',
    'password': 'CSH@20041004',
    'host': 'localhost',
    'database': 'spatial_quality_db'
}

def get_db_connection():
    return mysql.connector.connect(**DB_CONFIG)

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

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
    client_ip = request.remote_addr  # 获取客户端IP
    conn = None  # 初始化为None
    cursor = None  # 初始化为None
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM users WHERE username = %s AND password_hash = %s", (username, password_hash))
        user = cursor.fetchone()
        if user:
            user_id = user[0]
            # 检查现有会话
            cursor.execute("SELECT last_active, client_ip FROM sessions WHERE user_id = %s", (user_id,))
            existing_session = cursor.fetchone()
            if existing_session:
                last_active, old_ip = existing_session
                # 如果已有会话，检查是否为同一IP（可选优化）
                if old_ip != client_ip:
                    return jsonify({'error': 'Account is already logged in from another device. Please log out first.'}), 403
            # 更新或插入会话
            cursor.execute("REPLACE INTO sessions (user_id, last_active, client_ip) VALUES (%s, NOW(), %s)", (user_id, client_ip))
            conn.commit()
            return jsonify({'user_id': user_id})
        return jsonify({'error': 'Invalid credentials'}), 401
    except Exception as e:
        print("Login error:", str(e))
        return jsonify({'error': 'Server error'}), 500
    finally:
        # 确保cursor和conn存在再关闭
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()

@app.route('/save_errors', methods=['POST'])
def save_errors():
    data = request.json
    print("Received save request:", data)
    user_id = data['user_id']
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
        print("Errors saved to DB")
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
    print("Loaded errors for", map_file, ":", parsed_errors)
    return jsonify({'errors': parsed_errors})

@app.route('/log_action', methods=['POST'])
def log_action():
    data = request.json
    user_id = data['user_id']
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

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)