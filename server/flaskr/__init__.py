from werkzeug.security import generate_password_hash, check_password_hash
from flask import Flask, request
from flask_cors import CORS
import sqlite3
import os

app = Flask(__name__)
CORS(app)

def db_connection():
    conn = None

    try:
        conn = sqlite3.connect(os.path.join(os.path.dirname(__file__), '..', 'users.sqlite'))
    except sqlite3.Error as e:
        print(e)
    
    return conn

@app.route('/')
def home():
    return 'Hello from Server!'

@app.route('/register', methods=['POST'])
def register():
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')

    conn = db_connection()
    try:
        cursor = conn.cursor()
        sql = """
            INSERT INTO users (username, password)
            VALUES (?, ?)
        """
        hashed = generate_password_hash(
            password, method='pbkdf2:sha256', salt_length=16
        )
        cursor.execute(sql, (username, hashed))
        conn.commit()
        return {'message': f"User: {cursor.lastrowid} created successfully!", 'success': True}
    except sqlite3.IntegrityError:
        return {'error': 'Username already exists', 'success': False}
    finally:
        conn.close()

@app.route('/login', methods=['POST'])
def login():
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')

    conn = db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, password FROM users WHERE username = ?", (username,)
        )
        row = cursor.fetchone()
        
        if row and check_password_hash(row[1], password):
            return {'message': f"User: {row[0]} logged in successfully!", 'success': True}
        else:
            return {'message': "Invalid username or password.", 'success': False}
    except sqlite3.Error as e:
        return {'error': str(e), 'success': False}
    finally:
        conn.close()

@app.route('/tasks', methods=['GET', 'POST'])
def tasks():
    conn = db_connection()
    try:
        cursor = conn.cursor()

        if request.method == 'GET':
            username = request.args.get('username')
            cursor.execute(
                """
                SELECT t.id, t.name, t.description, t.created_at
                FROM tasks t
                JOIN users u ON t.user_id = u.id
                WHERE u.username = ?
                ORDER BY t.id DESC
                """,
                (username,),
            )
            rows = cursor.fetchall()
            task_list = [
                {
                    'id': row[0],
                    'name': row[1],
                    'description': row[2] or '',
                    'created_at': row[3],
                }
                for row in rows
            ]
            return {'tasks': task_list, 'success': True}

        data = request.get_json()
        username = data.get('username')
        taskName = data.get('taskName')
        taskDescription = data.get('taskDescription', '')

        cursor.execute("SELECT id FROM users WHERE username = ?", (username,))
        user = cursor.fetchone()
        if not user:
            return {'error': 'User not found', 'success': False}

        sql = """
            INSERT INTO tasks (user_id, name, description)
            VALUES (?, ?, ?)
        """
        cursor.execute(sql, (user[0], taskName, taskDescription))
        conn.commit()
        return {'message': f"Task: {cursor.lastrowid} created successfully!", 'success': True}
    except sqlite3.Error as e:
        return {'error': str(e), 'success': False}
    finally:
        conn.close()
