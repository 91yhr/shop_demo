202330452041
计科一班杨浩然

# 极简Flask+MySQL购物网站

这是一个极简的购物网站，使用Python Flask + MySQL开发，适合新手学习和部署。

## 更新日志

### v1.1 (2025-12-27)
- 完善了用户注册和登录功能
- 优化了登录后的用户体验
- 确保非管理员用户登录后能正确访问顾客页面
- 添加了详细的部署说明和生产环境配置建议

## 功能特性

- 两种用户角色：管理员、顾客
- 顾客注册与登录功能
- 商品管理：展示商品信息、库存
- 购物功能：选择商品数量、填写地址、下单
- 订单管理：查看订单、标记发货状态
- 数据库自动初始化

## 技术栈

- 后端：Python Flask
- 数据库：MySQL
- 前端：HTML/CSS/JS（无前端框架）
- 安全：Werkzeug加密存储密码

## 文件结构

```
shopping_site/
├── app.py              # Flask应用主文件
├── README.md           # 说明文档
├── requirements.txt    # Python依赖包
├── static/
│   └── style.css       # 样式文件
└── templates/
    ├── login.html      # 登录页面
    ├── register.html   # 注册页面
    ├── customer.html   # 顾客页面
    └── admin.html      # 管理员页面
```

## 本地运行步骤

### 1. 安装依赖

```bash
# 安装Python依赖
pip install -r requirements.txt
```

### 2. 配置MySQL

确保已安装MySQL数据库，并创建用户：

```sql
-- 创建用户（以root为例）
CREATE USER 'root'@'localhost' IDENTIFIED BY 'password';

-- 授权
GRANT ALL PRIVILEGES ON *.* TO 'root'@'localhost';

-- 刷新权限
FLUSH PRIVILEGES;
```

### 3. 数据库初始化说明

应用首次启动时会自动执行以下操作：
- 创建名为 `shopping_db` 的数据库（如果不存在）
- 创建四张表：`users`（用户表）、`products`（商品表）、`orders`（订单表）、`order_items`（订单详情表）
- 插入默认管理员账号：`admin` / `123456`
- 插入测试商品：笔记本电脑和无线鼠标

### 4. 修改数据库配置

在 `app.py` 中修改MySQL配置：

```python
MYSQL_CONFIG = {
    'host': 'localhost',        # MySQL主机
    'user': 'root',             # 用户名
    'password': 'password',     # 密码
    'database': 'shopping_db',  # 数据库名
    'charset': 'utf8mb4'
}
```

### 5. 启动应用

```bash
python app.py
```


访问地址：
- 登录页面：http://localhost:5000/login
- 默认管理员账号：admin / 123456

