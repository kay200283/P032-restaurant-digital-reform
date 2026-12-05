#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Flask - P032 Restaurant Digital Reform"""

from flask import Flask, render_template, jsonify, request, session, redirect, url_for, send_from_directory
import os, logging, traceback, hashlib
from datetime import datetime, timedelta

from init_db import init_database
init_database()

app = Flask(__name__)
app.json.ensure_ascii = False  # JSON 中文直出UTF-8, 响应体缩小(11-29 kay 提速)
app.config['TEMPLATES_AUTO_RELOAD'] = True
# secret_key 文件化(2026-11-13 安全整改): instance_secret.key 权限600, 首次启动自动生成
_secret_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'instance_secret.key')
try:
    with open(_secret_file) as _sf:
        app.secret_key = _sf.read().strip()
except FileNotFoundError:
    import secrets as _secrets
    app.secret_key = _secrets.token_hex(32)
    with open(_secret_file, 'w') as _sf:
        _sf.write(app.secret_key)
    os.chmod(_secret_file, 0o600)
app.config['SESSION_COOKIE_SECURE'] = False
app.config['SESSION_COOKIE_NAME'] = 'p032_session'
app.permanent_session_lifetime = timedelta(hours=12)

LOG_DIR = os.path.join(os.path.dirname(__file__), 'logs')
os.makedirs(LOG_DIR, exist_ok=True)

app_logger = logging.getLogger('p032')
app_logger.setLevel(logging.INFO)
app_handler = logging.FileHandler(os.path.join(LOG_DIR, 'app.log'), encoding='utf-8')
app_handler.setFormatter(logging.Formatter('[%(asctime)s] %(levelname)s %(message)s'))
app_logger.addHandler(app_handler)

err_logger = logging.getLogger('p032.error')
err_logger.setLevel(logging.ERROR)
err_handler = logging.FileHandler(os.path.join(LOG_DIR, 'error.log'), encoding='utf-8')
err_handler.setFormatter(logging.Formatter('[%(asctime)s] %(levelname)s %(message)s'))
err_logger.addHandler(err_handler)


# 全局登录门(2026-11-13 安全整改, 参照P027): 白名单严格相等/login /api/login, 前缀/static/、/uploads/与/favicon.ico
# 2026-11-25 补 /uploads/ 附件白名单: nginx alias 正常时静态直出不经过此处, 直连 Flask(8007/其他反代)时避免附件被 302 到 /login 导致"附件打不开"(hexin 反馈)
_PUBLIC_PATHS = ('/login', '/api/login')

@app.before_request
def global_auth_gate():
    _p = request.path
    if _p in _PUBLIC_PATHS or _p.startswith('/static/') or _p.startswith('/uploads/') or _p == '/favicon.ico':
        return None
    if session.get('user_id') or session.get('user'):
        return None
    if _p.startswith('/api/'):
        return jsonify({'success': False, 'message': '请先登录'}), 401
    return redirect('/login')

@app.after_request
def _etag_conditional(resp):
    # ETag/304: GET+200响应按内容hash打版本指纹,数据未变时浏览器条件请求命中304零传输;
    # 实时性=服务器每次请求实时比对当前内容,任何变更hash即变,其他端立即拿到新数据(11-29 kay 性能优化)
    try:
        if (request.method == 'GET' and resp.status_code == 200
                and not resp.direct_passthrough
                and not request.path.startswith('/static/')
                and not request.path.startswith('/uploads/')
                and 'no-store' not in resp.headers.get('Cache-Control', '')):
            resp.headers['Cache-Control'] = 'no-cache'
            resp.set_etag(hashlib.md5(resp.get_data()).hexdigest())
            resp.make_conditional(request.environ)
    except Exception:
        pass
    return resp

@app.after_request
def log_request(resp):
    user = session.get('user', 'anonymous')
    app_logger.info(f'{request.method} {request.path} -> {resp.status_code} [user={user}]')
    if resp.content_type and 'text/html' in resp.content_type:
        resp.headers['Cache-Control'] = 'no-cache, must-revalidate'
        resp.headers['Pragma'] = 'no-cache'
        resp.headers['Expires'] = '0'
    return resp

@app.errorhandler(404)
def not_found(e):
    if request.path.startswith('/api/') or request.path.startswith('/work-mgmt/api/'):
        return jsonify({'success': False, 'message': 'not found'}), 404
    return render_template('login.html'), 404

@app.errorhandler(500)
def internal_error(e):
    tb = traceback.format_exc()
    user = session.get('user', 'anonymous')
    err_logger.error(f'500 | {request.method} {request.path} | user={user}\n{tb}')
    if request.path.startswith('/api/') or request.path.startswith('/work-mgmt/api/'):
        return jsonify({'success': False, 'message': 'internal error'}), 500
    return render_template('login.html'), 500

app.config['UPLOAD_FOLDER'] = os.path.join(os.path.dirname(__file__), 'uploads')

@app.route('/uploads/<path:filename>')
def serve_upload(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

from modules.auth import auth_bp
from modules.system import system_bp
from modules.work_mgmt import work_mgmt_bp
from modules.dim_date import dim_date_bp
from modules.issues import issues_bp
from modules.qa import qa_bp
from modules.gantt import gantt_bp
from modules.topic_report import topic_report_bp
app.register_blueprint(auth_bp)
app.register_blueprint(system_bp)
app.register_blueprint(work_mgmt_bp)
app.register_blueprint(dim_date_bp)
app.register_blueprint(issues_bp)
app.register_blueprint(qa_bp)
app.register_blueprint(gantt_bp)
app.register_blueprint(topic_report_bp)

@app.context_processor
def inject_user():
    user = session.get('user')
    role = session.get('role')
    if user and not role:
        try:
            import sqlite3 as _sq2
            _db2 = os.path.join(os.path.dirname(__file__), 'database.db')
            _c2 = _sq2.connect(_db2)
            _c2.row_factory = _sq2.Row
            _r2 = _c2.execute('SELECT role, display_name FROM users WHERE username = ?', (user,)).fetchone()
            _c2.close()
            if _r2:
                role = _r2['role']
                session['role'] = role
                if _r2['display_name'] and not session.get('display_name'):
                    session['display_name'] = _r2['display_name']
        except: pass
    return {'current_user': user or '', 'current_role': role or '', 'display_name': session.get('display_name', user or '') or ''}


@app.route('/')
def index():
    return redirect(url_for('work_mgmt.calendar_page'))

@app.route('/api/upload_image', methods=['POST'])
def api_upload_image():
    # kay 12-06: 富文本粘贴截图上传为文件, 替代 base64 内联(防报告HTML膨胀)
    import uuid, datetime
    f = request.files.get('file')
    if not f or not f.filename:
        return jsonify({'success': False, 'error': 'no file'}), 400
    ext = os.path.splitext(f.filename)[1].lower()
    if ext not in ('.png', '.jpg', '.jpeg', '.gif', '.webp'):
        ext = '.png'
    sub = datetime.date.today().strftime('%Y%m')
    d = os.path.join(app.static_folder, 'uploads', 'editor', sub)
    os.makedirs(d, exist_ok=True)
    fn = uuid.uuid4().hex + ext
    f.save(os.path.join(d, fn))
    return jsonify({'success': True, 'url': '/static/uploads/editor/%s/%s' % (sub, fn)})

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
