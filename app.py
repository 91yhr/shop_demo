import os
import mysql.connector
from flask import Flask, render_template, request, redirect, url_for, flash, session
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = 'your-secret-key-change-in-production'

# MySQL配置 - 用户可以修改这些值
MYSQL_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': 'ywrj5201314...',
    'database': 'shopping_db',
    'charset': 'utf8mb4'
}

def get_db_connection():
    """获取数据库连接"""
    connection = mysql.connector.connect(**MYSQL_CONFIG)
    return connection

def init_database():
    """初始化数据库表和初始数据"""
    try:
        # 连接MySQL服务器（不指定数据库）
        config_without_db = MYSQL_CONFIG.copy()
        config_without_db.pop('database')
        connection = mysql.connector.connect(**config_without_db)
        cursor = connection.cursor()

        # 创建数据库
        cursor.execute("CREATE DATABASE IF NOT EXISTS shopping_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        cursor.close()
        connection.close()

        # 连接到新创建的数据库
        connection = get_db_connection()
        cursor = connection.cursor()

        # 创建用户表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INT AUTO_INCREMENT PRIMARY KEY,
                username VARCHAR(50) UNIQUE NOT NULL,
                password VARCHAR(255) NOT NULL,
                role ENUM('admin', 'customer') NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # 创建商品表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS products (
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(100) NOT NULL,
                price DECIMAL(10, 2) NOT NULL,
                stock INT NOT NULL DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # 创建订单表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NULL,  -- 允许为空，适配匿名下单
                customer_name VARCHAR(100) NOT NULL,
                address TEXT NOT NULL,
                status ENUM('pending', 'shipped') DEFAULT 'pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                -- 添加外键关联（可选，不强制）
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
            )
        """)

        # 创建订单详情表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS order_items (
                id INT AUTO_INCREMENT PRIMARY KEY,
                order_id INT NOT NULL,
                product_id INT NOT NULL,
                quantity INT NOT NULL,
                price DECIMAL(10, 2) NOT NULL,
                FOREIGN KEY (order_id) REFERENCES orders(id),
                FOREIGN KEY (product_id) REFERENCES products(id)
            )
        """)

        # 插入管理员用户（如果不存在）
        cursor.execute("SELECT id FROM users WHERE username = 'admin'")
        if not cursor.fetchone():
            hashed_password = generate_password_hash('123456')
            cursor.execute(
                "INSERT INTO users (username, password, role) VALUES (%s, %s, %s)",
                ('admin', hashed_password, 'admin')
            )

        # 插入测试商品（如果不存在）
        cursor.execute("SELECT COUNT(*) FROM products")
        if cursor.fetchone()[0] == 0:
            cursor.execute(
                "INSERT INTO products (name, price, stock) VALUES (%s, %s, %s), (%s, %s, %s)",
                ('笔记本电脑', 5000.00, 10, '无线鼠标', 100.00, 50)
            )

        connection.commit()
        cursor.close()
        connection.close()
        print("数据库初始化完成")
        return True
    except Exception as e:
        print(f"数据库初始化失败: {e}")
        return False

def require_login(role=None):
    """登录验证装饰器"""
    def decorator(func):
        def wrapper(*args, **kwargs):
            if 'user_id' not in session:
                flash('请先登录')
                return redirect(url_for('login'))

            if role and session.get('role') != role:
                flash('权限不足')
                return redirect(url_for('login'))

            return func(*args, **kwargs)
        wrapper.__name__ = func.__name__
        return wrapper
    return decorator

@app.route('/')
def index():
    """首页重定向到登录页"""
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    """登录页面"""
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        try:
            connection = get_db_connection()
            cursor = connection.cursor(dictionary=True)
            cursor.execute(
                "SELECT id, username, password, role FROM users WHERE username = %s",
                (username,)
            )
            user = cursor.fetchone()
            cursor.close()
            connection.close()

            if user and check_password_hash(user['password'], password):
                session['user_id'] = user['id']
                session['username'] = user['username']
                session['role'] = user['role']

                if user['role'] == 'admin':
                    return redirect(url_for('admin'))
                else:
                    return redirect(url_for('customer'))
            else:
                flash('用户名或密码错误')
        except Exception as e:
            flash(f'登录出现错误: {e}')

    return render_template('login.html')

@app.route('/logout')
def logout():
    """登出"""
    session.clear()
    flash('您已成功登出')
    return redirect(url_for('login'))

@app.route('/register', methods=['GET', 'POST'])
def register():
    """顾客注册页面"""
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        confirm_password = request.form['confirm_password']

        # 验证输入
        if not username or not password:
            flash('用户名和密码不能为空')
            return render_template('register.html')

        if password != confirm_password:
            flash('两次输入的密码不一致')
            return render_template('register.html')

        if len(password) < 6:
            flash('密码长度不能少于6位')
            return render_template('register.html')

        try:
            connection = get_db_connection()
            cursor = connection.cursor()

            # 检查用户名是否已存在
            cursor.execute("SELECT id FROM users WHERE username = %s", (username,))
            if cursor.fetchone():
                flash('用户名已存在')
                cursor.close()
                connection.close()
                return render_template('register.html')

            # 插入新用户
            hashed_password = generate_password_hash(password)
            cursor.execute(
                "INSERT INTO users (username, password, role) VALUES (%s, %s, %s)",
                (username, hashed_password, 'customer')
            )

            connection.commit()
            cursor.close()
            connection.close()

            flash('注册成功，请登录')
            return redirect(url_for('login'))

        except Exception as e:
            flash(f'注册失败: {e}')
            return render_template('register.html')

    return render_template('register.html')

@app.route('/customer')
def customer():
    """顾客购物页面 - 游客也可访问"""
    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute("SELECT id, name, price, stock FROM products")
        products = cursor.fetchall()
        cursor.close()
        connection.close()

        # 检查是否有登录用户
        username = session.get('username') if 'user_id' in session else None
        return render_template('customer.html', products=products, username=username)
    except Exception as e:
        flash(f'获取商品信息失败: {e}')
        return render_template('customer.html', products=[])

@app.route('/customer/order', methods=['POST'])
def create_order():
    """创建订单 - 游客也可下单"""
    try:
        address = request.form['address']
        customer_name = request.form.get('customer_name', '匿名顾客')

        # 获取商品数量
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)
        cursor.execute("SELECT id, name, price, stock FROM products")
        products = cursor.fetchall()

        order_items = []

        for product in products:
            product_id = product['id']
            quantity = int(request.form.get(f'quantity_{product_id}', 0))
            if quantity > 0:
                if quantity > product['stock']:
                    flash(f'商品 {product["name"]} 库存不足')
                    cursor.close()
                    connection.close()
                    return redirect(url_for('customer'))

                order_items.append({
                    'product_id': product_id,
                    'quantity': quantity,
                    'price': product['price']
                })

        if not order_items:
            flash('请选择至少一个商品')
            cursor.close()
            connection.close()
            return redirect(url_for('customer'))

        if not address.strip():
            flash('请输入收货地址')
            cursor.close()
            connection.close()
            return redirect(url_for('customer'))

        # 如果用户已登录，使用用户名；否则使用表单中的姓名
        if 'user_id' in session and session.get('role') == 'customer':
            customer_name = session['username']
        elif request.form.get('customer_name'):
            customer_name = request.form['customer_name']
        else:
            customer_name = '匿名顾客'

        # 获取当前登录用户ID（未登录则为None）
        user_id = session.get('user_id')  # 关键：获取user_id，未登录为None

        # 创建订单：添加user_id字段的插入
        cursor.execute(
            "INSERT INTO orders (user_id, customer_name, address) VALUES (%s, %s, %s)",
            (user_id, customer_name, address)  # 传入user_id（None则插入NULL）
        )
        order_id = cursor.lastrowid

        # 插入订单详情并更新库存
        for item in order_items:
            cursor.execute(
                "INSERT INTO order_items (order_id, product_id, quantity, price) VALUES (%s, %s, %s, %s)",
                (order_id, item['product_id'], item['quantity'], item['price'])
            )

            # 更新库存
            cursor.execute(
                "UPDATE products SET stock = stock - %s WHERE id = %s",
                (item['quantity'], item['product_id'])
            )

        connection.commit()
        cursor.close()
        connection.close()

        flash('订单创建成功！')
        return redirect(url_for('customer'))

    except Exception as e:
        flash(f'创建订单失败: {e}')
        return redirect(url_for('customer'))

@app.route('/admin')
@require_login(role='admin')
def admin():
    """管理员页面"""
    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        # 获取商品信息
        cursor.execute("SELECT id, name, price, stock FROM products")
        products = cursor.fetchall()

        # 获取订单信息
        cursor.execute("""
            SELECT o.id, o.customer_name, o.address, o.status, o.created_at
            FROM orders o
            ORDER BY o.created_at DESC
        """)
        orders = cursor.fetchall()

        cursor.close()
        connection.close()

        return render_template('admin.html', products=products, orders=orders)
    except Exception as e:
        flash(f'获取数据失败: {e}')
        return render_template('admin.html', products=[], orders=[])

@app.route('/admin/update_stock', methods=['POST'])
@require_login(role='admin')
def update_stock():
    """更新商品库存"""
    try:
        product_id = request.form['product_id']
        new_stock = request.form['new_stock']

        connection = get_db_connection()
        cursor = connection.cursor()
        cursor.execute(
            "UPDATE products SET stock = %s WHERE id = %s",
            (new_stock, product_id)
        )
        connection.commit()
        cursor.close()
        connection.close()

        flash('库存更新成功')
    except Exception as e:
        flash(f'更新库存失败: {e}')

    return redirect(url_for('admin'))

@app.route('/admin/ship_order/<int:order_id>')
@require_login(role='admin')
def ship_order(order_id):
    """标记订单为已发货"""
    try:
        connection = get_db_connection()
        cursor = connection.cursor()
        cursor.execute(
            "UPDATE orders SET status = 'shipped' WHERE id = %s",
            (order_id,)
        )
        connection.commit()
        cursor.close()
        connection.close()

        flash('订单已标记为已发货')
    except Exception as e:
        flash(f'标记订单失败: {e}')

    return redirect(url_for('admin'))

# 初始化数据库（云端Gunicorn加载时自动执行）
init_database()

if __name__ == '__main__':
    # 本地启动应用
    app.run(debug=True, host='0.0.0.0', port=5000)