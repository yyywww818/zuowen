"""
作文批改结果可视化系统 - Web版本
使用 Flask + HTML/CSS/JavaScript
"""

from flask import Flask, render_template, request, jsonify, send_file
import requests
import json
import sqlite3
import os
from datetime import datetime
import csv
import io

app = Flask(__name__)

# 配置文件路径
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, 'correction_data.db')
CONFIG_PATH = os.path.join(BASE_DIR, 'web_config.json')

# API配置
API_BASE_URL = "https://api.ebag-test.readboy.com/homework-refactor"
API_ENDPOINT = "/v1/service/paper/essay"

# 默认请求头
DEFAULT_HEADERS = {
    'user_id': '',
    'user_type': '100',
    'token': '',
    'platform': '1'
}


def get_db_connection():
    """获取数据库连接"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_database():
    """初始化数据库"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # 创建测试批次表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS test_runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            test_name TEXT NOT NULL,
            card_id TEXT,
            paper_title TEXT,
            student_count INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # 创建学生得分表
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS student_scores (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            test_run_id INTEGER NOT NULL,
            student_id TEXT,
            student_name TEXT,
            class_name TEXT,
            score REAL DEFAULT 0,
            src_score REAL DEFAULT 0,
            score_rate REAL DEFAULT 0,
            answer_urls TEXT,
            FOREIGN KEY (test_run_id) REFERENCES test_runs(id) ON DELETE CASCADE
        )
    ''')
    
    # 表结构升级
    upgrade_database(cursor)
    
    conn.commit()
    conn.close()
    print("✅ 数据库初始化成功")


def upgrade_database(cursor):
    """数据库表结构升级"""
    try:
        # 1. 升级 test_runs 表
        cursor.execute("PRAGMA table_info(test_runs)")
        existing_columns = [row[1] for row in cursor.fetchall()]
        
        columns_to_add_test = {
            'school_id': 'TEXT',
            'subject_id': 'TEXT',
            'question_id': 'TEXT',
            'scan_task_id': 'TEXT',
            'version_label': 'TEXT'
        }
        
        for col_name, col_type in columns_to_add_test.items():
            if col_name not in existing_columns:
                print(f"🔧 添加字段: test_runs.{col_name}")
                cursor.execute(f"ALTER TABLE test_runs ADD COLUMN {col_name} {col_type}")
        
        # 2. 升级 student_scores 表
        cursor.execute("PRAGMA table_info(student_scores)")
        existing_columns_scores = [row[1] for row in cursor.fetchall()]
        
        columns_to_add_scores = {
            'scan_task_id': 'TEXT'
        }
        
        for col_name, col_type in columns_to_add_scores.items():
            if col_name not in existing_columns_scores:
                print(f"🔧 添加字段: student_scores.{col_name}")
                cursor.execute(f"ALTER TABLE student_scores ADD COLUMN {col_name} {col_type}")
        
        print("✅ 数据库表结构检查完成")
    except Exception as e:
        print(f"⚠️ 数据库升级警告: {e}")


def load_config():
    """加载配置"""
    # 默认配置（写死）
    default_config = {
        'card_id': '',
        'school_id': '',
        'subject_id': '',
        'user_id': '11049886',
        'token': 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ1c2VyX2lkIjoiMTEwNDk4ODYiLCJ1c2VyX3R5cGUiOiIxMDAiLCJwbGF0Zm9ybSI6IjEiLCJleHAiOjE3NDQ2MjY0MDB9.YjVhNzQ2ZjctNjY5My00YjMwLWE2MjQtMDY1MTk0YmZmZjM3',
        'show_credentials': False  # 控制是否显示敏感信息
    }
    
    if os.path.exists(CONFIG_PATH):
        with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
            saved_config = json.load(f)
            # 合并配置，优先使用保存的配置
            default_config.update(saved_config)
    
    return default_config


def save_config(config):
    """保存配置"""
    with open(CONFIG_PATH, 'w', encoding='utf-8') as f:
        json.dump(config, f, ensure_ascii=False, indent=2)


# ==================== 路由 ====================

@app.route('/')
def index():
    """主页"""
    config = load_config()
    return render_template('index.html', config=config)


@app.route('/api/query', methods=['POST'])
def query_data():
    """查询API数据"""
    data = request.json
    
    # 构建请求头
    headers = {
        'user_id': data.get('user_id', ''),
        'user_type': '100',
        'token': data.get('token', '').strip().replace('\n', '').replace('\r', ''),
        'platform': '1'
    }
    
    # 构建请求参数
    params = {}
    if data.get('card_id'):
        params['card_id'] = int(data['card_id'])
    if data.get('school_id'):
        params['school_id'] = data['school_id']
    if data.get('subject_id'):
        params['subject_id'] = int(data['subject_id'])
    params['page'] = 1
    params['page_size'] = 20
    
    try:
        url = f"{API_BASE_URL}{API_ENDPOINT}"
        response = requests.get(url, headers=headers, params=params, timeout=30)
        response.raise_for_status()
        
        result = response.json()
        
        # 检查响应
        if result.get('code') != 10000:
            return jsonify({
                'success': False,
                'message': f"API错误: {result.get('msg', '未知错误')}"
            })
        
        # 提取数据
        actual_data = result.get('data', result)
        if 'list' not in actual_data or not actual_data['list']:
            return jsonify({
                'success': False,
                'message': '未找到数据'
            })
        
        return jsonify({
            'success': True,
            'data': actual_data
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f"请求失败: {str(e)}"
        })


@app.route('/api/save', methods=['POST'])
def save_to_database():
    """保存数据到数据库"""
    data = request.json
    test_name = data.get('test_name', '').strip()
    paper_data = data.get('paper_data')
    version_label = data.get('version_label', '').strip()  # 版本标识
    
    if not test_name:
        return jsonify({'success': False, 'message': '请填写测试名称'})
    
    if not paper_data:
        return jsonify({'success': False, 'message': '没有可保存的数据'})
    
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # 收集所有学生（去重）并提取 scan_task_id
        students_dict = {}
        scan_tasks = paper_data.get('scan_task_list', [])
        scan_task_id = None
        
        for task in scan_tasks:
            task_id = task.get('scan_task_id')
            if task_id:
                scan_task_id = task_id  # 使用第一个任务的 scan_task_id
            
            for student in task.get('student_detail_list', []):
                student_id = student.get('student_id')
                if student_id and student_id not in students_dict:
                    students_dict[student_id] = student
        
        students = list(students_dict.values())
        
        if not students:
            return jsonify({'success': False, 'message': '没有找到学生数据'})
        
        current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        # 插入测试批次记录（增加 scan_task_id 和 version_label）
        cursor.execute('''
            INSERT INTO test_runs 
            (test_name, card_id, school_id, subject_id, question_id, paper_title, student_count, scan_task_id, version_label, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            test_name,
            str(paper_data.get('card_id', '')),
            str(paper_data.get('school_id', '')),
            str(paper_data.get('subject_id', '')),
            str(paper_data.get('question_id', '')),
            paper_data.get('title', ''),
            len(students),
            str(scan_task_id or ''),
            version_label,
            current_time
        ))
        
        test_run_id = cursor.lastrowid
        
        # 插入学生得分记录（增加 scan_task_id）
        for student in students:
            score = student.get('score', 0)
            src_score = student.get('src_score', 0)
            score_rate = (score / src_score * 100) if src_score > 0 else 0
            
            answer_urls = json.dumps(student.get('answer_url', []), ensure_ascii=False)
            
            cursor.execute('''
                INSERT INTO student_scores
                (test_run_id, student_id, student_name, class_name, score, src_score, score_rate, answer_urls, scan_task_id)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                test_run_id,
                str(student.get('student_id', '')),
                student.get('student_name', ''),
                student.get('class_name', ''),
                score,
                src_score,
                score_rate,
                answer_urls,
                str(scan_task_id or '')
            ))
        
        conn.commit()
        conn.close()
        
        return jsonify({
            'success': True,
            'message': f'成功保存 {len(students)} 条学生记录'
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'保存失败: {str(e)}'
        })


@app.route('/api/history/list', methods=['GET'])
def get_history_list():
    """获取历史记录列表"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT id, test_name, paper_title, student_count, created_at, scan_task_id, version_label
            FROM test_runs 
            ORDER BY created_at DESC
        ''')
        
        records = cursor.fetchall()
        conn.close()
        
        history_list = []
        for record in records:
            history_list.append({
                'id': record['id'],
                'test_name': record['test_name'],
                'paper_title': record['paper_title'] or 'N/A',
                'student_count': record['student_count'],
                'created_at': record['created_at'],
                'scan_task_id': record['scan_task_id'] or 'N/A',
                'version_label': record['version_label'] or 'N/A'
            })
        
        return jsonify({'success': True, 'data': history_list})
        
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})


@app.route('/api/history/detail/<int:run_id>', methods=['GET'])
def get_history_detail(run_id):
    """获取历史记录详情"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT student_name, class_name, score, src_score, score_rate, answer_urls
            FROM student_scores
            WHERE test_run_id = ?
            ORDER BY score DESC
        ''', (run_id,))
        
        students = cursor.fetchall()
        conn.close()
        
        student_list = []
        for student in students:
            # 解析图片 URL
            image_urls = []
            try:
                urls_data = json.loads(student['answer_urls'])
                if isinstance(urls_data, list):
                    for group in urls_data:
                        if isinstance(group, dict) and 'urls' in group:
                            image_urls.extend(group['urls'])
            except:
                pass
            
            student_list.append({
                'student_name': student['student_name'],
                'class_name': student['class_name'],
                'score': student['score'],
                'src_score': student['src_score'],
                'score_rate': student['score_rate'],
                'image_urls': image_urls
            })
        
        return jsonify({'success': True, 'data': student_list})
        
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})


@app.route('/api/history/export/<int:run_id>', methods=['GET'])
def export_history(run_id):
    """导出历史记录为CSV"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # 获取测试名称
        cursor.execute('SELECT test_name FROM test_runs WHERE id = ?', (run_id,))
        test_run = cursor.fetchone()
        test_name = test_run['test_name'] if test_run else '导出'
        
        # 获取学生数据
        cursor.execute('''
            SELECT student_name, class_name, score, src_score, score_rate
            FROM student_scores
            WHERE test_run_id = ?
            ORDER BY score DESC
        ''', (run_id,))
        
        students = cursor.fetchall()
        conn.close()
        
        # 生成CSV
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(['姓名', '班级', '得分', '满分', '得分率(%)'])
        
        for student in students:
            writer.writerow([
                student['student_name'],
                student['class_name'],
                student['score'],
                student['src_score'],
                f"{student['score_rate']:.1f}"
            ])
        
        output.seek(0)
        
        return send_file(
            io.BytesIO(output.getvalue().encode('utf-8-sig')),
            mimetype='text/csv',
            as_attachment=True,
            download_name=f'{test_name}_成绩导出.csv'
        )
        
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})


@app.route('/api/history/delete/<int:run_id>', methods=['DELETE'])
def delete_history(run_id):
    """删除历史记录"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('DELETE FROM test_runs WHERE id = ?', (run_id,))
        conn.commit()
        conn.close()
        
        return jsonify({'success': True, 'message': '删除成功'})
        
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})


@app.route('/api/history/compare', methods=['POST'])
def compare_history():
    """对比两个版本的批改结果"""
    data = request.json
    run_id_1 = data.get('run_id_1')
    run_id_2 = data.get('run_id_2')
    
    if not run_id_1 or not run_id_2:
        return jsonify({'success': False, 'message': '请选择两条记录进行对比'})
    
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # 获取两个版本的信息
        cursor.execute('SELECT id, test_name, version_label, scan_task_id FROM test_runs WHERE id = ?', (run_id_1,))
        info1 = cursor.fetchone()
        cursor.execute('SELECT id, test_name, version_label, scan_task_id FROM test_runs WHERE id = ?', (run_id_2,))
        info2 = cursor.fetchone()
        
        if not info1 or not info2:
            return jsonify({'success': False, 'message': '记录不存在'})
        
        # 获取两个版本的学生成绩
        cursor.execute('''
            SELECT student_id, student_name, class_name, score, src_score, score_rate
            FROM student_scores WHERE test_run_id = ?
        ''', (run_id_1,))
        students1 = {row['student_id']: dict(row) for row in cursor.fetchall()}
        
        cursor.execute('''
            SELECT student_id, student_name, class_name, score, src_score, score_rate
            FROM student_scores WHERE test_run_id = ?
        ''', (run_id_2,))
        students2 = {row['student_id']: dict(row) for row in cursor.fetchall()}
        
        conn.close()
        
        # 按 student_id 匹配并计算差值
        all_student_ids = set(students1.keys()) | set(students2.keys())
        compare_data = []
        
        for sid in all_student_ids:
            s1 = students1.get(sid, {})
            s2 = students2.get(sid, {})
            
            score1 = s1.get('score', 0)
            score2 = s2.get('score', 0)
            diff = score1 - score2
            
            compare_data.append({
                'student_id': sid,
                'student_name': s1.get('student_name') or s2.get('student_name', 'N/A'),
                'class_name': s1.get('class_name') or s2.get('class_name', 'N/A'),
                'score1': score1,
                'score2': score2,
                'diff': diff,
                'src_score': s1.get('src_score') or s2.get('src_score', 0)
            })
        
        # 按差值绝对值排序（差异大的在前）
        compare_data.sort(key=lambda x: abs(x['diff']), reverse=True)
        
        return jsonify({
            'success': True,
            'data': {
                'version1': {'test_name': info1['test_name'], 'version_label': info1['version_label'] or 'N/A', 'scan_task_id': info1['scan_task_id'] or 'N/A'},
                'version2': {'test_name': info2['test_name'], 'version_label': info2['version_label'] or 'N/A', 'scan_task_id': info2['scan_task_id'] or 'N/A'},
                'students': compare_data
            }
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)})


@app.route('/api/config/save', methods=['POST'])
def save_api_config():
    """保存API配置"""
    config = request.json
    save_config(config)
    return jsonify({'success': True, 'message': '配置已保存'})


@app.route('/api/config/load', methods=['GET'])
def load_api_config():
    """加载API配置"""
    config = load_config()
    return jsonify({'success': True, 'data': config})


if __name__ == '__main__':
    # 初始化数据库
    init_database()
    
    print("\n" + "="*60)
    print("🚀 作文批改结果可视化系统 - Web版")
    print("="*60)
    print(f"📍 访问地址: http://127.0.0.1:5000")
    print("="*60 + "\n")
    
    # 启动服务
    app.run(host='0.0.0.0', port=5000, debug=True)
