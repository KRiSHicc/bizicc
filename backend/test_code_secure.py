import sqlite3
from flask import Flask, request, render_template, abort
from markupsafe import escape

app = Flask(__name__)
# DEBUG выключен. В реальных проектах используется переменная окружения.
app.config['DEBUG'] = False

def get_db_connection():
    conn = sqlite3.connect('database.db')
    conn.row_factory = sqlite3.Row
    return conn

@app.route('/user/<int:user_id>') # Валидация типа данных на уровне роутинга
def get_user(user_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # РЕШЕНИЕ 1: Параметризованный запрос. 
    # Драйвер БД сам позаботится о том, чтобы user_id не стал частью команды.
    query = "SELECT name, bio FROM users WHERE id = ?"
    
    try:
        cursor.execute(query, (user_id,))
        user = cursor.fetchone()
        
        if user is None:
            abort(404)

        # РЕШЕНИЕ 2: Использование шаблонизатора (Jinja2) и экранирование.
        # render_template автоматически экранирует спецсимволы HTML.
        # Либо используем escape() при прямой передаче данных.
        return render_template('profile.html', name=user['name'], bio=user['bio'])
        
    except sqlite3.Error:
        # РЕШЕНИЕ 3: Логирование ошибки внутри сервера и нейтральный ответ пользователю.
        app.logger.error("Database error occurred")
        return "Internal Server Error", 500
    finally:
        conn.close()

if __name__ == "__main__":
    app.run(host='127.0.0.1', port=5000)