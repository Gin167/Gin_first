import sqlite3
import json
from flask import Flask, request, jsonify, send_from_directory
import os

app = Flask(__name__, static_url_path='')
DB_FILE = 'todo.db'


def init_db():
    """初始化数据库：确保 completed 字段存在且默认为 0"""
    with sqlite3.connect(DB_FILE) as conn:
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                text TEXT NOT NULL,
                date TEXT,
                start_time TEXT,
                end_time TEXT,
                completed INTEGER DEFAULT 0,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        conn.commit()


init_db()


def get_db_connection():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn


@app.route('/')
def serve_index():
    return send_from_directory('.', 'index.html')


@app.route('/api', methods=['GET', 'POST'])
def api_handler():
    action = request.args.get('action')
    conn = get_db_connection()
    cursor = conn.cursor()
    response = {}
    try:
        # [GET] 获取数据：按“未完成在前、时间早的在前”排序
        # 这样每次打开，未完成的任务都会排在最上面，已勾选的沉底
        if action == 'get':
            cursor.execute("SELECT * FROM tasks ORDER BY completed ASC, date ASC, start_time ASC")
            tasks = [dict(row) for row in cursor.fetchall()]
            return jsonify(tasks)

        data = request.get_json() if request.is_json else {}

        # [POST] 添加任务
        if action == 'add':
            if data.get('text'):
                cursor.execute("INSERT INTO tasks (text, date, start_time, end_time, completed) VALUES (?, ?, ?, ?, 0)",
                               (data['text'], data.get('date'), data.get('start_time'), data.get('end_time')))
                conn.commit()
                response = {'status': 'success', 'id': cursor.lastrowid}

        # [POST] 勾选/取消勾选 (核心保存逻辑)
        # 使用 SQL 逻辑：如果原来是0就变1，是1就变0
        elif action == 'toggle':
            cursor.execute("UPDATE tasks SET completed = CASE WHEN completed = 1 THEN 0 ELSE 1 END WHERE id = ?",
                           (data['id'],))
            conn.commit()
            response = {'status': 'success'}

        # [POST] 删除任务
        elif action == 'delete':
            cursor.execute("DELETE FROM tasks WHERE id = ?", (data['id'],))
            conn.commit()
            response = {'status': 'success'}

    except Exception as e:
        response = {'error': str(e)}
    finally:
        conn.close()
    return jsonify(response)


if __name__ == '__main__':
    print("🚀 流光(Flow) 服务已启动！")
    print("⚠️ 请务必在浏览器访问此地址以保存数据: http://127.0.0.1:54321")
    app.run(debug=True, port=54321)