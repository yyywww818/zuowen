"""
作文批改结果可视化工具
用于展示先批后扫包含作文的试卷批改结果
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import requests
import json
from PIL import Image, ImageTk
import io
import threading
from datetime import datetime
import os
import sqlite3


class EssayCorrectionViewer:
    """作文批改结果查看器"""
    
    def __init__(self, root):
        self.root = root
        self.root.title("作文批改结果可视化系统")
        self.root.geometry("1400x900")
        
        # API配置
        self.base_url = "https://api.ebag-test.readboy.com/homework-refactor"
        self.api_endpoint = "/v1/service/paper/essay"
        self.headers = {
            'user_id': '',
            'user_type': '100',
            'token': '',
            'platform': '1'
        }
        
        # 数据存储
        self.paper_data = []
        self.current_paper_index = 0
        self.current_student_index = 0
        
        # 图片缓存
        self.image_cache = {}
        
        # 数据库相关
        self.db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'correction_data.db')
        self.current_test_run_id = None
        
        # 初始化数据库
        self.init_database()
        
        # 创建界面
        self.create_widgets()
        
    def create_widgets(self):
        """创建界面组件"""
        # 顶部配置区域
        config_frame = ttk.LabelFrame(self.root, text="API配置", padding=10)
        config_frame.pack(fill=tk.X, padx=10, pady=5)
        
        # API参数输入
        ttk.Label(config_frame, text="Card ID:").grid(row=0, column=0, sticky=tk.W, padx=5, pady=2)
        self.card_id_var = tk.StringVar()
        ttk.Entry(config_frame, textvariable=self.card_id_var, width=20).grid(row=0, column=1, padx=5, pady=2)
        
        ttk.Label(config_frame, text="School ID:").grid(row=0, column=2, sticky=tk.W, padx=5, pady=2)
        self.school_id_var = tk.StringVar()
        ttk.Entry(config_frame, textvariable=self.school_id_var, width=20).grid(row=0, column=3, padx=5, pady=2)
        
        ttk.Label(config_frame, text="Subject ID:").grid(row=0, column=4, sticky=tk.W, padx=5, pady=2)
        self.subject_id_var = tk.StringVar()
        ttk.Entry(config_frame, textvariable=self.subject_id_var, width=20).grid(row=0, column=5, padx=5, pady=2)
        
        ttk.Label(config_frame, text="User ID:").grid(row=1, column=0, sticky=tk.W, padx=5, pady=2)
        self.user_id_var = tk.StringVar()
        ttk.Entry(config_frame, textvariable=self.user_id_var, width=20).grid(row=1, column=1, padx=5, pady=2)
        
        ttk.Label(config_frame, text="Token:").grid(row=1, column=2, sticky=tk.W, padx=5, pady=2)
        self.token_var = tk.StringVar()
        ttk.Entry(config_frame, textvariable=self.token_var, width=20, show="*").grid(row=1, column=3, padx=5, pady=2)
        
        # 按钮区域
        btn_frame = ttk.Frame(config_frame)
        btn_frame.grid(row=1, column=4, columnspan=2, padx=5, pady=2)
        
        ttk.Button(btn_frame, text="查询数据", command=self.fetch_data).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="保存配置", command=self.save_config).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="加载配置", command=self.load_config).pack(side=tk.LEFT, padx=5)
        
        # 数据库保存区域
        db_frame = ttk.Frame(config_frame)
        db_frame.grid(row=2, column=0, columnspan=6, padx=5, pady=10, sticky=tk.W)
        
        ttk.Label(db_frame, text="测试名称:").pack(side=tk.LEFT, padx=5)
        self.test_name_var = tk.StringVar()
        ttk.Entry(db_frame, textvariable=self.test_name_var, width=30).pack(side=tk.LEFT, padx=5)
        
        self.save_db_btn = ttk.Button(db_frame, text="💾 保存到数据库", command=self.save_to_database, state=tk.DISABLED)
        self.save_db_btn.pack(side=tk.LEFT, padx=5)
        
        self.view_db_btn = ttk.Button(db_frame, text="📋 查看历史数据", command=self.show_history_window)
        self.view_db_btn.pack(side=tk.LEFT, padx=5)
        
        # 主内容区域 - 使用PanedWindow实现可调整大小
        main_paned = ttk.PanedWindow(self.root, orient=tk.HORIZONTAL)
        main_paned.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        # 左侧：学生列表
        left_frame = ttk.Frame(main_paned)
        main_paned.add(left_frame, weight=1)
        
        ttk.Label(left_frame, text="学生列表", font=("Arial", 12, "bold")).pack(pady=5)
        
        # 学生信息表格
        tree_frame = ttk.Frame(left_frame)
        tree_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        columns = ("姓名", "班级", "得分", "总分", "得分率")
        self.student_tree = ttk.Treeview(tree_frame, columns=columns, show="headings", height=20)
        
        # 保存排序状态
        self.sort_column = None
        self.sort_reverse = False
        
        for col in columns:
            self.student_tree.heading(col, text=col, command=lambda c=col: self.sort_treeview(c))
            self.student_tree.column(col, width=80, anchor=tk.CENTER)
        
        scrollbar = ttk.Scrollbar(tree_frame, orient=tk.VERTICAL, command=self.student_tree.yview)
        self.student_tree.configure(yscrollcommand=scrollbar.set)
        
        self.student_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.student_tree.bind('<<TreeviewSelect>>', self.on_student_select)
        
        # 右侧：详细信息和图片展示
        right_frame = ttk.Frame(main_paned)
        main_paned.add(right_frame, weight=3)
        
        # 试卷信息
        info_frame = ttk.LabelFrame(right_frame, text="试卷信息", padding=10)
        info_frame.pack(fill=tk.X, padx=5, pady=5)
        
        self.paper_info_text = tk.Text(info_frame, height=6, wrap=tk.WORD, state=tk.DISABLED)
        self.paper_info_text.pack(fill=tk.X)
        
        # 图片对比区域
        image_frame = ttk.LabelFrame(right_frame, text="学生试卷", padding=10)
        image_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # 图片导航
        nav_frame = ttk.Frame(image_frame)
        nav_frame.pack(fill=tk.X, pady=5)
        
        self.prev_btn = ttk.Button(nav_frame, text="◀ 上一页", command=self.prev_page)
        self.prev_btn.pack(side=tk.LEFT, padx=5)
        self.page_label = ttk.Label(nav_frame, text="第 0/0 页")
        self.page_label.pack(side=tk.LEFT, padx=10)
        self.next_btn = ttk.Button(nav_frame, text="下一页 ▶", command=self.next_page)
        self.next_btn.pack(side=tk.LEFT, padx=5)
        
        # 图片显示区域（左右并排显示两张图片）
        images_paned = ttk.PanedWindow(image_frame, orient=tk.HORIZONTAL)
        images_paned.pack(fill=tk.BOTH, expand=True)
        
        # 左侧画布（显示当前页第1张图）
        left_image_frame = ttk.Frame(images_paned)
        images_paned.add(left_image_frame, weight=1)
        ttk.Label(left_image_frame, text="作答图1", font=("Arial", 10, "bold")).pack(pady=2)
        self.original_canvas = tk.Canvas(left_image_frame, bg='white')
        self.original_canvas.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # 右侧画布（显示当前页第2张图）
        right_image_frame = ttk.Frame(images_paned)
        images_paned.add(right_image_frame, weight=1)
        ttk.Label(right_image_frame, text="作答图2", font=("Arial", 10, "bold")).pack(pady=2)
        self.marked_canvas = tk.Canvas(right_image_frame, bg='white')
        self.marked_canvas.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # 底部状态栏
        status_frame = ttk.Frame(self.root)
        status_frame.pack(fill=tk.X, padx=10, pady=5)
        
        self.status_label = ttk.Label(status_frame, text="就绪", foreground="blue")
        self.status_label.pack(side=tk.LEFT)
        
        # 进度条
        self.progress = ttk.Progressbar(status_frame, mode='indeterminate', length=200)
        self.progress.pack(side=tk.RIGHT, padx=10)
        
    def show_history_window(self):
        """显示历史数据查看窗口"""
        history_window = tk.Toplevel(self.root)
        history_window.title("历史测试记录")
        history_window.geometry("900x600")
        
        # 左侧：测试记录列表
        left_frame = ttk.Frame(history_window)
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        ttk.Label(left_frame, text="测试记录列表", font=("Arial", 11, "bold")).pack(pady=5)
        
        # 测试记录表格
        columns = ("测试名称", "试卷名称", "学生数", "保存时间")
        history_tree = ttk.Treeview(left_frame, columns=columns, show="headings", height=20)
        
        for col in columns:
            history_tree.heading(col, text=col)
            history_tree.column(col, width=120, anchor=tk.CENTER)
        
        history_tree.column("试卷名称", width=200)
        
        scrollbar = ttk.Scrollbar(left_frame, orient=tk.VERTICAL, command=history_tree.yview)
        history_tree.configure(yscrollcommand=scrollbar.set)
        
        history_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 右侧：详情和操作
        right_frame = ttk.Frame(history_window)
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        ttk.Label(right_frame, text="学生成绩详情", font=("Arial", 11, "bold")).pack(pady=5)
        
        # 详情表格
        detail_columns = ("姓名", "班级", "得分", "满分", "得分率")
        detail_tree = ttk.Treeview(right_frame, columns=detail_columns, show="headings", height=15)
        
        for col in detail_columns:
            detail_tree.heading(col, text=col)
            detail_tree.column(col, width=80, anchor=tk.CENTER)
        
        detail_tree.column("姓名", width=100)
        detail_tree.column("班级", width=100)
        
        detail_scrollbar = ttk.Scrollbar(right_frame, orient=tk.VERTICAL, command=detail_tree.yview)
        detail_tree.configure(yscrollcommand=detail_scrollbar.set)
        
        detail_tree.pack(side=tk.TOP, fill=tk.BOTH, expand=True)
        detail_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 操作按钮
        btn_frame = ttk.Frame(right_frame)
        btn_frame.pack(fill=tk.X, pady=10)
        
        def export_csv():
            selected = history_tree.selection()
            if not selected:
                messagebox.showwarning("提示", "请先选择一条测试记录")
                return
            
            item = history_tree.item(selected[0])
            test_run_id = item['values'][-1]  # 假设最后一列存储了 ID（后面会改）
            # 实际上我们需要从 tags 或其他方式获取 ID
            
        ttk.Button(btn_frame, text="📥 导出当前选中记录为 CSV", command=lambda: self.export_history_csv(history_tree, detail_tree)).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="🗑️ 删除选中记录", command=lambda: self.delete_history_record(history_tree, detail_tree)).pack(side=tk.LEFT, padx=5)
        
        # 加载数据
        self.load_history_records(history_tree, detail_tree)
        
        # 绑定选择事件
        def on_select(event):
            selected = history_tree.selection()
            if selected:
                item = history_tree.item(selected[0])
                # 从 tags 中获取 test_run_id
                test_run_id = item['tags'][0] if item['tags'] else None
                if test_run_id:
                    self.load_student_details(detail_tree, test_run_id)
        
        history_tree.bind('<<TreeviewSelect>>', on_select)
    
    def load_history_records(self, history_tree, detail_tree):
        """从数据库加载历史记录到列表"""
        # 清空现有数据
        for item in history_tree.get_children():
            history_tree.delete(item)
        for item in detail_tree.get_children():
            detail_tree.delete(item)
        
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 查询所有测试记录，按时间倒序
            cursor.execute('SELECT id, test_name, paper_title, student_count, created_at FROM test_runs ORDER BY created_at DESC')
            records = cursor.fetchall()
            
            for record in records:
                run_id, test_name, paper_title, student_count, created_at = record
                # 使用 tags 存储 ID，方便后续查询
                history_tree.insert("", tk.END, 
                                   values=(test_name, paper_title or 'N/A', student_count, created_at),
                                   tags=(str(run_id),))
            
            conn.close()
            
        except Exception as e:
            messagebox.showerror("错误", f"加载历史记录失败: {str(e)}")
    
    def load_student_details(self, detail_tree, test_run_id):
        """加载指定测试的学生成绩详情"""
        # 清空现有数据
        for item in detail_tree.get_children():
            detail_tree.delete(item)
        
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 查询该测试的所有学生成绩
            cursor.execute('''
                SELECT student_name, class_name, score, src_score, score_rate 
                FROM student_scores 
                WHERE test_run_id = ? 
                ORDER BY score DESC
            ''', (test_run_id,))
            
            students = cursor.fetchall()
            
            for student in students:
                name, class_name, score, src_score, score_rate = student
                detail_tree.insert("", tk.END, values=(
                    name,
                    class_name,
                    score,
                    src_score,
                    f"{score_rate:.1f}%"
                ))
            
            conn.close()
            
        except Exception as e:
            messagebox.showerror("错误", f"加载学生详情失败: {str(e)}")
    
    def export_history_csv(self, history_tree, detail_tree):
        """导出当前选中的测试记录为 CSV 文件"""
        selected = history_tree.selection()
        if not selected:
            messagebox.showwarning("提示", "请先选择一条测试记录")
            return
        
        item = history_tree.item(selected[0])
        test_run_id = item['tags'][0] if item['tags'] else None
        test_name = item['values'][0]
        
        if not test_run_id:
            messagebox.showerror("错误", "无法获取测试记录 ID")
            return
        
        # 选择保存路径
        filename = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
            initialfile=f"{test_name}_成绩导出.csv"
        )
        
        if not filename:
            return
        
        try:
            import csv
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT student_name, class_name, score, src_score, score_rate 
                FROM student_scores 
                WHERE test_run_id = ? 
                ORDER BY score DESC
            ''', (test_run_id,))
            
            students = cursor.fetchall()
            
            with open(filename, 'w', encoding='utf-8-sig', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(['姓名', '班级', '得分', '满分', '得分率(%)'])
                for student in students:
                    name, class_name, score, src_score, score_rate = student
                    writer.writerow([name, class_name, score, src_score, f"{score_rate:.1f}"])
            
            conn.close()
            messagebox.showinfo("成功", f"已导出 {len(students)} 条记录到:\n{filename}")
            
        except Exception as e:
            messagebox.showerror("错误", f"导出失败: {str(e)}")
    
    def delete_history_record(self, history_tree, detail_tree):
        """删除选中的测试记录"""
        selected = history_tree.selection()
        if not selected:
            messagebox.showwarning("提示", "请先选择一条测试记录")
            return
        
        item = history_tree.item(selected[0])
        test_run_id = item['tags'][0] if item['tags'] else None
        test_name = item['values'][0]
        
        if not test_run_id:
            return
        
        confirm = messagebox.askyesno("确认删除", f"确定要删除测试记录 '{test_name}' 吗？\n该操作不可恢复！")
        if not confirm:
            return
        
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 删除学生成绩（外键级联删除）
            cursor.execute('DELETE FROM test_runs WHERE id = ?', (test_run_id,))
            conn.commit()
            conn.close()
            
            # 刷新列表
            self.load_history_records(history_tree, detail_tree)
            messagebox.showinfo("成功", "记录已删除")
            
        except Exception as e:
            messagebox.showerror("错误", f"删除失败: {str(e)}")
    
    def init_database(self):
        """初始化数据库，创建必要的表并处理表结构升级"""
        try:
            conn = sqlite3.connect(self.db_path)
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
            
            # 检查并添加缺失的字段（表结构升级）
            self._upgrade_database(cursor)
            
            conn.commit()
            conn.close()
            print(f"✅ 数据库初始化成功: {self.db_path}")
            
        except Exception as e:
            print(f"❌ 数据库初始化失败: {e}")
            import traceback
            traceback.print_exc()
            messagebox.showerror("数据库错误", f"数据库初始化失败: {str(e)}")
    
    def _upgrade_database(self, cursor):
        """数据库表结构升级，添加缺失的字段"""
        try:
            # 检查 test_runs 表的字段
            cursor.execute("PRAGMA table_info(test_runs)")
            existing_columns = [row[1] for row in cursor.fetchall()]
            
            # 需要添加的字段列表
            columns_to_add = {
                'school_id': 'TEXT',
                'subject_id': 'TEXT',
                'question_id': 'TEXT'
            }
            
            for col_name, col_type in columns_to_add.items():
                if col_name not in existing_columns:
                    print(f"🔧 添加字段: test_runs.{col_name}")
                    cursor.execute(f"ALTER TABLE test_runs ADD COLUMN {col_name} {col_type}")
            
            # 检查 student_scores 表的字段
            cursor.execute("PRAGMA table_info(student_scores)")
            existing_columns = [row[1] for row in cursor.fetchall()]
            
            # student_scores 表如果有缺失字段也可以在这里添加
            # 例如：
            # if 'new_column' not in existing_columns:
            #     cursor.execute("ALTER TABLE student_scores ADD COLUMN new_column TEXT")
            
            print("✅ 数据库表结构检查完成")
            
        except Exception as e:
            print(f"⚠️ 数据库升级警告: {e}")
            # 不抛出异常，允许程序继续运行
    
    def save_to_database(self):
        """将当前查询的数据保存到数据库"""
        test_name = self.test_name_var.get().strip()
        
        if not test_name:
            messagebox.showwarning("提示", "请填写测试名称")
            return
        
        if not self.paper_data or self.current_paper_index >= len(self.paper_data):
            messagebox.showwarning("提示", "没有可保存的数据，请先查询数据")
            return
        
        try:
            paper = self.paper_data[self.current_paper_index]
            
            # 收集所有学生（去重）
            students_dict = {}
            scan_tasks = paper.get('scan_task_list', [])
            for task in scan_tasks:
                for student in task.get('student_detail_list', []):
                    student_id = student.get('student_id')
                    if student_id and student_id not in students_dict:
                        students_dict[student_id] = student
            
            students = list(students_dict.values())
            
            if not students:
                messagebox.showwarning("提示", "没有找到学生数据")
                return
            
            # 确认保存
            confirm = messagebox.askyesno(
                "确认保存",
                f"测试名称: {test_name}\n"
                f"试卷: {paper.get('title', 'N/A')}\n"
                f"学生数量: {len(students)}\n\n"
                f"是否保存到数据库？"
            )
            
            if not confirm:
                return
            
            # 显示保存进度
            self.status_label.config(text="正在保存到数据库...")
            self.progress.start()
            
            # 在后台线程中执行保存操作
            thread = threading.Thread(
                target=self._save_to_db_thread,
                args=(test_name, paper, students)
            )
            thread.daemon = True
            thread.start()
            
        except Exception as e:
            messagebox.showerror("错误", f"保存准备失败: {str(e)}")
    
    def _save_to_db_thread(self, test_name, paper, students):
        """在线程中执行数据库保存操作"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 插入测试批次记录
            cursor.execute('''
                INSERT INTO test_runs 
                (test_name, card_id, school_id, subject_id, question_id, paper_title, student_count)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                test_name,
                str(paper.get('card_id', '')),
                str(paper.get('school_id', '')),
                str(paper.get('subject_id', '')),
                str(paper.get('question_id', '')),
                paper.get('title', ''),
                len(students)
            ))
            
            test_run_id = cursor.lastrowid
            
            # 插入学生得分记录
            for student in students:
                score = student.get('score', 0)
                src_score = student.get('src_score', 0)
                score_rate = (score / src_score * 100) if src_score > 0 else 0
                
                # 将answer_url转换为JSON字符串存储
                answer_urls = json.dumps(student.get('answer_url', []), ensure_ascii=False)
                
                cursor.execute('''
                    INSERT INTO student_scores
                    (test_run_id, student_id, student_name, class_name, score, src_score, score_rate, answer_urls)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    test_run_id,
                    str(student.get('student_id', '')),
                    student.get('student_name', ''),
                    student.get('class_name', ''),
                    score,
                    src_score,
                    score_rate,
                    answer_urls
                ))
            
            conn.commit()
            conn.close()
            
            # 在主线程中更新UI
            self.root.after(0, lambda: self._save_success(test_name, len(students)))
            
        except Exception as e:
            error_msg = str(e)
            self.root.after(0, lambda msg=error_msg: self._save_failed(msg))
    
    def _save_success(self, test_name, student_count):
        """保存成功的回调"""
        self.progress.stop()
        self.status_label.config(text=f"✅ 已保存: {test_name} ({student_count}名学生)", foreground="green")
        messagebox.showinfo("成功", f"数据已成功保存到数据库！\n\n测试名称: {test_name}\n学生数量: {student_count}")
    
    def _save_failed(self, error_msg):
        """保存失败的回调"""
        self.progress.stop()
        self.status_label.config(text=f"❌ 保存失败: {error_msg}", foreground="red")
        messagebox.showerror("错误", f"保存到数据库失败: {error_msg}")
    
    def sort_treeview(self, col):
        """Treeview 列排序"""
        # 切换排序方向
        if self.sort_column == col:
            self.sort_reverse = not self.sort_reverse
        else:
            self.sort_column = col
            self.sort_reverse = False  # 默认升序
        
        # 获取所有数据
        data = [(self.student_tree.set(item, col), item) for item in self.student_tree.get_children('')]
        
        # 根据列类型转换数据
        if col in ["得分", "总分"]:
            # 数值排序
            data.sort(key=lambda x: float(x[0]) if x[0] else 0, reverse=self.sort_reverse)
        elif col == "得分率":
            # 百分比排序（去掉%符号）
            data.sort(key=lambda x: float(x[0].replace('%', '')) if x[0] and x[0] != '0%' else 0, reverse=self.sort_reverse)
        else:
            # 字符串排序
            data.sort(key=lambda x: x[0], reverse=self.sort_reverse)
        
        # 重新排列
        for index, (val, item) in enumerate(data):
            self.student_tree.move(item, '', index)
        
        # 更新表头显示
        arrow = " ▼" if self.sort_reverse else " ▲"
        for c in self.student_tree["columns"]:
            current_text = self.student_tree.heading(c)["text"]
            # 移除旧的箭头
            clean_text = current_text.replace(" ▲", "").replace(" ▼", "")
            if c == col:
                self.student_tree.heading(c, text=clean_text + arrow)
            else:
                self.student_tree.heading(c, text=clean_text)
    
    def fetch_data(self):
        """从 API 获取数据"""
        # 验证配置
        if not self.user_id_var.get() or not self.token_var.get():
            messagebox.showerror("错误", "请填写 User ID 和 Token")
            return
            
        # 清理 token 中的空白字符和换行符
        token = self.token_var.get().strip().replace('\n', '').replace('\r', '')
            
        # 更新 headers（只更新动态值，保持其他默认值）
        self.headers['user_id'] = self.user_id_var.get().strip()
        self.headers['token'] = token
        # user_type 和 platform 使用默认值（100 和 1），如需修改可在界面添加
        
        # 构建请求参数
        params = {}
        if self.card_id_var.get():
            params['card_id'] = int(self.card_id_var.get())
        if self.school_id_var.get():
            params['school_id'] = self.school_id_var.get()
        if self.subject_id_var.get():
            params['subject_id'] = int(self.subject_id_var.get())
        
        # 添加默认分页参数
        params.setdefault('page', 1)
        params.setdefault('page_size', 20)
        
        # 显示加载状态
        self.status_label.config(text="正在获取数据...")
        self.progress.start()
        
        # 在后台线程中执行请求
        thread = threading.Thread(target=self._fetch_data_thread, args=(params,))
        thread.daemon = True
        thread.start()
        
    def _fetch_data_thread(self, params):
        """在线程中获取数据"""
        try:
            url = f"{self.base_url}{self.api_endpoint}"
            
            # 打印调试信息
            print(f"\n{'='*60}")
            print(f"请求URL: {url}")
            print(f"请求Headers: {self.headers}")
            print(f"请求参数: {params}")
            print(f"{'='*60}\n")
            
            response = requests.get(url, headers=self.headers, params=params, timeout=30)
            
            # 打印响应信息
            print(f"\n{'='*60}")
            print(f"响应状态码: {response.status_code}")
            print(f"响应内容: {response.text[:500]}")
            print(f"{'='*60}\n")
            
            response.raise_for_status()
            
            data = response.json()
            
            # 在主线程中更新UI
            self.root.after(0, lambda d=data: self.process_data(d))
            
        except Exception as e:
            error_msg = str(e)
            self.root.after(0, lambda msg=error_msg: self.show_error(f"获取数据失败: {msg}"))
    
    def process_data(self, data):
        """处理返回的数据"""
        try:
            # 检查响应格式：{"code": 10000, "msg": "OK", "data": {...}}
            if 'code' in data and data['code'] != 10000:
                messagebox.showerror("API错误", f"接口返回错误: {data.get('msg', '未知错误')}")
                self.status_label.config(text=f"API错误: {data.get('msg')}", foreground="red")
                self.progress.stop()
                return
            
            # 获取实际数据（可能在 data 字段中）
            actual_data = data.get('data', data)
            
            if 'list' not in actual_data or not actual_data['list']:
                messagebox.showinfo("提示", "未找到数据\n\n可能原因：\n1. Card ID 不正确\n2. 该题卡没有作文批改记录\n3. 请检查筛选条件")
                self.status_label.config(text="未找到数据")
                self.progress.stop()
                return
            
            self.paper_data = actual_data['list']
            self.current_paper_index = 0
            
            # 显示第一份试卷
            self.display_paper(0)
            
            count = actual_data.get('count', len(self.paper_data))
            self.status_label.config(text=f"成功获取 {count} 条记录", foreground="green")
            
            # 启用保存按钮
            self.save_db_btn.config(state=tk.NORMAL)
            
        except Exception as e:
            self.show_error(f"处理数据失败: {str(e)}")
        finally:
            self.progress.stop()
    
    def display_paper(self, paper_index):
        """显示指定索引的试卷"""
        if paper_index < 0 or paper_index >= len(self.paper_data):
            return
        
        self.current_paper_index = paper_index
        paper = self.paper_data[paper_index]
        
        # 显示试卷信息
        self.display_paper_info(paper)
        
        # 显示学生列表
        self.display_student_list(paper)
        
    def display_paper_info(self, paper):
        """显示试卷详细信息"""
        # 统计实际学生数（去重后）
        students_dict = {}
        scan_tasks = paper.get('scan_task_list', [])
        for task in scan_tasks:
            for student in task.get('student_detail_list', []):
                student_id = student.get('student_id')
                if student_id and student_id not in students_dict:
                    students_dict[student_id] = student
        
        actual_student_count = len(students_dict)
        scan_task_count = len(scan_tasks)
        
        info_text = f"""题卡ID: {paper.get('card_id', 'N/A')}
题卡名称: {paper.get('title', 'N/A')}
学校ID: {paper.get('school_id', 'N/A')}
学科ID: {paper.get('subject_id', 'N/A')}
问题ID: {paper.get('question_id', 'N/A')}
扫描任务数: {scan_task_count}
实际学生数: {actual_student_count}"""
        
        # 添加题目详情
        if 'question_detail' in paper:
            qd = paper['question_detail']
            info_text += f"\n\n题目信息:\n"
            info_text += f"题型: {qd.get('question_type', 'N/A')}\n"
            info_text += f"题类: {qd.get('category_name', 'N/A')}\n"
            info_text += f"年级: {qd.get('grade', 'N/A')}\n"
            
            # 获取满分分值（优先使用 question_detail.score，如果为 0 则使用学生的 src_score）
            score = qd.get('score', 0)
            if not score or score == 0:
                # 从学生数据中获取满分
                if students_dict:
                    first_student = list(students_dict.values())[0]
                    score = first_student.get('src_score', 0)
            
            info_text += f"满分: {score}\n"
            
            # 题干内容（去除HTML标签）
            content = qd.get('content', '')
            if content:
                import re
                clean_content = re.sub(r'<[^>]+>', '', content)
                if clean_content:
                    info_text += f"\n📄 题目要求:\n{clean_content[:200]}{'...' if len(clean_content) > 200 else ''}\n"
            
            # 思路分析/评分标准
            idea = qd.get('idea', '')
            if idea:
                import re
                clean_idea = re.sub(r'<[^>]+>', '', idea)
                if clean_idea:
                    info_text += f"\n💡 评分标准/思路分析:\n{clean_idea[:300]}{'...' if len(clean_idea) > 300 else ''}\n"
        
        self.paper_info_text.config(state=tk.NORMAL)
        self.paper_info_text.delete(1.0, tk.END)
        self.paper_info_text.insert(tk.END, info_text)
        self.paper_info_text.config(state=tk.DISABLED)
    
    def display_student_list(self, paper):
        """显示学生列表"""
        # 清空现有数据
        for item in self.student_tree.get_children():
            self.student_tree.delete(item)
        
        # 收集所有学生（使用字典去重，key为student_id）
        students_dict = {}
        scan_tasks = paper.get('scan_task_list', [])
        
        for task in scan_tasks:
            for student in task.get('student_detail_list', []):
                student_id = student.get('student_id')
                if student_id:
                    # 如果该学生还未添加，则添加；否则跳过（去重）
                    if student_id not in students_dict:
                        students_dict[student_id] = student
        
        # 转换为列表
        students = list(students_dict.values())
        
        # 添加到表格
        for idx, student in enumerate(students):
            score = student.get('score', 0)
            src_score = student.get('src_score', 0)
            score_rate = f"{(score/src_score*100):.1f}%" if src_score > 0 else "0%"
            
            self.student_tree.insert("", tk.END, iid=idx, values=(
                student.get('student_name', 'N/A'),
                student.get('class_name', 'N/A'),
                score,
                src_score,
                score_rate
            ))
        
        # 自动选择第一个学生
        if students:
            self.student_tree.selection_set(0)
            self.display_student_details(students[0])
    
    def on_student_select(self, event):
        """学生选择事件"""
        selected = self.student_tree.selection()
        if not selected:
            return
        
        paper = self.paper_data[self.current_paper_index]
        
        # 使用字典去重
        students_dict = {}
        for task in paper.get('scan_task_list', []):
            for student in task.get('student_detail_list', []):
                student_id = student.get('student_id')
                if student_id and student_id not in students_dict:
                    students_dict[student_id] = student
        
        students = list(students_dict.values())
        
        idx = int(selected[0])
        if idx < len(students):
            self.current_student_index = idx
            self.display_student_details(students[idx])
    
    def display_student_details(self, student):
        """显示学生详细信息和图片"""
        answer_urls = student.get('answer_url', [])
        
        if not answer_urls:
            self.clear_images()
            return
        
        # 收集所有原始图片URL（展平所有答案组中的图片）
        all_original_urls = []
        for answer_group in answer_urls:
            urls = answer_group.get('urls', [])
            all_original_urls.extend(urls)
        
        if not all_original_urls:
            self.clear_images()
            return
        
        # 保存所有图片URL，并重置到第0页
        self.all_image_urls = all_original_urls
        self.current_page = 0
        self.images_per_page = 2
        
        # 显示第0页（前两张图）
        self.display_page(0)
    
    def display_page(self, page_index):
        """显示指定页的图片（每页2张）"""
        total_pages = (len(self.all_image_urls) + self.images_per_page - 1) // self.images_per_page
        
        if page_index < 0 or page_index >= total_pages:
            return
        
        self.current_page = page_index
        
        # 更新页码标签
        self.page_label.config(text=f"第 {page_index + 1}/{total_pages} 页")
        
        # 更新按钮状态
        self.prev_btn.config(state=tk.NORMAL if page_index > 0 else tk.DISABLED)
        self.next_btn.config(state=tk.NORMAL if page_index < total_pages - 1 else tk.DISABLED)
        
        # 计算当前页应该显示的图片索引
        start_idx = page_index * self.images_per_page
        end_idx = min(start_idx + self.images_per_page, len(self.all_image_urls))
        
        # 显示第1张图片（左侧）
        if start_idx < len(self.all_image_urls):
            url1 = self.all_image_urls[start_idx]
            self.load_and_display_image(url1, self.original_canvas, "page_img1")
        else:
            self.original_canvas.delete("all")
        
        # 显示第2张图片（右侧）
        if start_idx + 1 < len(self.all_image_urls):
            url2 = self.all_image_urls[start_idx + 1]
            self.load_and_display_image(url2, self.marked_canvas, "page_img2")
        else:
            self.marked_canvas.delete("all")
            # 如果只有1张图，清空右侧
            self.marked_canvas.create_text(
                self.marked_canvas.winfo_width() // 2,
                self.marked_canvas.winfo_height() // 2,
                text="无更多图片",
                anchor=tk.CENTER,
                fill="gray",
                font=("Arial", 12)
            )
    
    def load_and_display_image(self, url, canvas, cache_key_prefix):
        """加载并显示图片"""
        try:
            # 检查缓存
            cache_key = f"{cache_key_prefix}_{url}"
            if cache_key in self.image_cache:
                photo = self.image_cache[cache_key]
                self.display_photo(canvas, photo)
                return
            
            print(f"\n📥 开始下载图片: {url[:100]}...")
            
            # 下载图片（尝试带token和不带token两种方式）
            try:
                # 先尝试不带headers下载
                response = requests.get(url, timeout=15, allow_redirects=True)
                
                # 如果401或403，尝试带token
                if response.status_code in [401, 403]:
                    print(f"⚠️ 需要认证，尝试带token下载")
                    headers = {'Authorization': f'Bearer {self.headers.get("token", "")}'}
                    response = requests.get(url, headers=headers, timeout=15, allow_redirects=True)
                
                response.raise_for_status()
                
            except requests.exceptions.RequestException as e:
                print(f"❌ 图片下载失败: {e}")
                print(f"URL: {url}")
                print(f"状态码: {response.status_code if 'response' in locals() else 'N/A'}")
                if 'response' in locals():
                    print(f"响应内容: {response.text[:200]}")
                raise
            
            # 检查Content-Type
            content_type = response.headers.get('Content-Type', '')
            print(f"✅ 下载成功 | 大小: {len(response.content)} bytes | 类型: {content_type}")
            
            # 转换为PIL Image
            image = Image.open(io.BytesIO(response.content))
            
            # 调整大小以适应画布
            canvas_width = canvas.winfo_width()
            canvas_height = canvas.winfo_height()
            
            if canvas_width <= 1 or canvas_height <= 1:
                canvas_width = 400
                canvas_height = 300
            
            # 保持宽高比缩放
            img_ratio = image.width / image.height
            canvas_ratio = canvas_width / canvas_height
            
            if img_ratio > canvas_ratio:
                new_width = canvas_width - 20
                new_height = int(new_width / img_ratio)
            else:
                new_height = canvas_height - 20
                new_width = int(new_height * img_ratio)
            
            image = image.resize((new_width, new_height), Image.LANCZOS)
            
            # 转换为PhotoImage
            photo = ImageTk.PhotoImage(image)
            
            # 缓存
            self.image_cache[cache_key] = photo
            
            # 显示
            self.display_photo(canvas, photo)
            print(f"✅ 图片显示成功")
            
        except Exception as e:
            error_msg = str(e)
            print(f"\n❌ 加载图片失败:")
            print(f"错误: {error_msg}")
            print(f"URL: {url[:150]}\n")
            
            canvas.delete("all")
            # 在画布上显示错误信息
            canvas.create_text(
                canvas.winfo_width() // 2,
                canvas.winfo_height() // 2,
                text=f"加载失败\n{error_msg[:50]}",
                anchor=tk.CENTER,
                fill="red",
                font=("Arial", 10)
            )
    
    def display_photo(self, canvas, photo):
        """在画布上显示图片"""
        canvas.delete("all")
        canvas.create_image(
            canvas.winfo_width() // 2,
            canvas.winfo_height() // 2,
            image=photo,
            anchor=tk.CENTER
        )
        canvas.image = photo  # 保持引用
    
    def clear_images(self):
        """清除图片显示"""
        self.original_canvas.delete("all")
        self.marked_canvas.delete("all")
        self.page_label.config(text="第 0/0 页")
        self.prev_btn.config(state=tk.DISABLED)
        self.next_btn.config(state=tk.DISABLED)
    
    def prev_page(self):
        """上一页"""
        if self.current_page > 0:
            self.display_page(self.current_page - 1)
    
    def next_page(self):
        """下一页"""
        total_pages = (len(self.all_image_urls) + self.images_per_page - 1) // self.images_per_page
        if self.current_page < total_pages - 1:
            self.display_page(self.current_page + 1)
    
    def save_config(self):
        """保存配置到文件"""
        config = {
            'card_id': self.card_id_var.get(),
            'school_id': self.school_id_var.get(),
            'subject_id': self.subject_id_var.get(),
            'user_id': self.user_id_var.get(),
            'token': self.token_var.get()
        }
        
        filename = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        
        if filename:
            try:
                with open(filename, 'w', encoding='utf-8') as f:
                    json.dump(config, f, ensure_ascii=False, indent=2)
                messagebox.showinfo("成功", "配置已保存")
            except Exception as e:
                messagebox.showerror("错误", f"保存失败: {str(e)}")
    
    def load_config(self):
        """从文件加载配置"""
        filename = filedialog.askopenfilename(
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        
        if filename:
            try:
                with open(filename, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                
                self.card_id_var.set(config.get('card_id', ''))
                self.school_id_var.set(config.get('school_id', ''))
                self.subject_id_var.set(config.get('subject_id', ''))
                self.user_id_var.set(config.get('user_id', ''))
                self.token_var.set(config.get('token', ''))
                
                messagebox.showinfo("成功", "配置已加载")
            except Exception as e:
                messagebox.showerror("错误", f"加载失败: {str(e)}")
    
    def show_error(self, message):
        """显示错误信息"""
        messagebox.showerror("错误", message)
        self.status_label.config(text=message, foreground="red")


def main():
    """主函数"""
    root = tk.Tk()
    
    # 设置主题
    style = ttk.Style()
    style.theme_use('clam')
    
    app = EssayCorrectionViewer(root)
    root.mainloop()


if __name__ == "__main__":
    main()
