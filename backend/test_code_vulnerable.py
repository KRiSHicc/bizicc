import os
import sqlite3
import pickle
import base64
import subprocess
from flask import Flask, request

app = Flask(__name__)

# 1. SQL Injection (Hardcore)
@app.route('/user')
def get_user():
    user_id = request.args.get('id')
    conn = sqlite3.connect('users.db')
    cursor = conn.cursor()
    # ОШИБКА: f-строка в SQL
    query = f"SELECT name FROM users WHERE id = {user_id}"
    cursor.execute(query)
    return cursor.fetchone()

# 2. Insecure Deserialization (Pickle - ОЧЕНЬ ОПАСНО)
@app.route('/load')
def load_data():
    data = request.args.get('data')
    # ОШИБКА: Загрузка данных через pickle из внешнего источника
    decoded_data = base64.b64decode(data)
    obj = pickle.loads(decoded_data)
    return str(obj)

# 3. Command Injection
@app.route('/ping')
def ping_host():
    host = request.args.get('host')
    # ОШИБКА: Прямая передача данных в shell
    os.system(f"ping -c 1 {host}")
    return "Done"

# 4. Weak Cryptography / Hardcoded Passwords
def connect_to_vault():
    # ОШИБКА: Хардкод пароля
    password = "admin_password_123"
    # ОШИБКА: Использование небезопасного хеша MD5
    import hashlib
    h = hashlib.md5(password.encode()).hexdigest()
    return h

# 5. Directory Traversal
@app.route('/read')
def read_file():
    filename = request.args.get('file')
    # ОШИБКА: Чтение файла без валидации пути
    with open(f"/var/www/uploads/{filename}", "r") as f:
        return f.read()

if __name__ == "__main__":
    app.run(debug=True) # ОШИБКА: debug=True в продакшене (B201)