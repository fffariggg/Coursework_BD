# app.py - С РАБОЧИМИ БЭКАПАМИ И PDF/DOCX
from flask import Flask, render_template, request, redirect, flash, session, send_file
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
import re
from datetime import datetime, date, timedelta
from sqlalchemy import ForeignKey, text
from sqlalchemy.orm import relationship
import os
import shutil
import zipfile
import io

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///myproject.db'
app.config['SECRET_KEY'] = 'your-secret-key-change-this'
db = SQLAlchemy(app)


# МОДЕЛИ БД (остаются как были)
class Client(db.Model):
    __tablename__ = 'client'
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100))
    phone = db.Column(db.String(20), unique=True, nullable=False)
    birth_date = db.Column(db.Date)

    appointments = relationship('Appointment', backref='client_rel')
    payments = relationship('Payment', backref='client_rel')


class Employee(db.Model):
    __tablename__ = 'employee'
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(100), nullable=False)
    hire_date = db.Column(db.Date, nullable=False)
    status = db.Column(db.String(20), default='active')
    phone = db.Column(db.String(20))
    email = db.Column(db.String(100))
    description = db.Column(db.Text)
    position_id = db.Column(db.Integer, ForeignKey('position.id'))

    position = relationship('Position', backref='employees')
    appointments = relationship('Appointment', backref='employee_rel')
    service_executions = relationship('ServiceExecution', backref='employee_rel')


class Position(db.Model):
    __tablename__ = 'position'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    salary = db.Column(db.Float, nullable=False)


class Room(db.Model):
    __tablename__ = 'room'
    id = db.Column(db.Integer, primary_key=True)
    capacity = db.Column(db.Integer)
    name = db.Column(db.String(100), nullable=False)
    floor = db.Column(db.Integer)


class Service(db.Model):
    __tablename__ = 'service'
    id = db.Column(db.Integer, primary_key=True)
    category = db.Column(db.String(100), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    base_price = db.Column(db.Float, nullable=False)
    duration = db.Column(db.Integer, nullable=False)

    appointments = relationship('Appointment', backref='service_rel')
    service_executions = relationship('ServiceExecution', backref='service_rel')
    product_consumptions = relationship('ProductConsumption', backref='service_rel')


class Product(db.Model):
    __tablename__ = 'product'
    id = db.Column(db.Integer, primary_key=True)
    brand = db.Column(db.String(100))
    purchase_price = db.Column(db.Float, nullable=False)
    balance = db.Column(db.Integer, default=0)
    name = db.Column(db.String(100), nullable=False)

    consumptions = relationship('ProductConsumption', backref='product_rel')


class Appointment(db.Model):
    __tablename__ = 'appointment'
    id = db.Column(db.Integer, primary_key=True)
    source = db.Column(db.String(50), default='website')
    status = db.Column(db.String(20), default='pending')
    start_datetime = db.Column(db.DateTime, nullable=False)
    notes = db.Column(db.Text)
    client_id = db.Column(db.Integer, ForeignKey('client.id'), nullable=False)
    service_id = db.Column(db.Integer, ForeignKey('service.id'), nullable=False)
    employee_id = db.Column(db.Integer, ForeignKey('employee.id'), nullable=False)
    room_id = db.Column(db.Integer, ForeignKey('room.id'))

    room = relationship('Room', backref='appointments')
    service_execution = relationship('ServiceExecution', backref='appointment_rel', uselist=False)
    payment = relationship('Payment', backref='appointment_rel', uselist=False)


class ServiceExecution(db.Model):
    __tablename__ = 'service_execution'
    id = db.Column(db.Integer, primary_key=True)
    duration = db.Column(db.Integer)
    completion_status = db.Column(db.String(20), default='scheduled')
    price = db.Column(db.Float, nullable=False)
    discount = db.Column(db.Float, default=0)
    appointment_id = db.Column(db.Integer, ForeignKey('appointment.id'), nullable=False)
    employee_id = db.Column(db.Integer, ForeignKey('employee.id'), nullable=False)
    service_id = db.Column(db.Integer, ForeignKey('service.id'), nullable=False)


class Payment(db.Model):
    __tablename__ = 'payment'
    id = db.Column(db.Integer, primary_key=True)
    payment_date = db.Column(db.DateTime, default=datetime.utcnow)
    receipt_number = db.Column(db.String(50), unique=True)
    payment_method = db.Column(db.String(30), default='cash')
    status = db.Column(db.String(20), default='pending')
    amount = db.Column(db.Float, nullable=False)
    appointment_id = db.Column(db.Integer, ForeignKey('appointment.id'), nullable=False)
    client_id = db.Column(db.Integer, ForeignKey('client.id'), nullable=False)


class ProductConsumption(db.Model):
    __tablename__ = 'product_consumption'
    id = db.Column(db.Integer, primary_key=True)
    quantity = db.Column(db.Integer, nullable=False)
    usage_date = db.Column(db.DateTime, default=datetime.utcnow)
    service_id = db.Column(db.Integer, ForeignKey('service.id'), nullable=False)
    product_id = db.Column(db.Integer, ForeignKey('product.id'), nullable=False)


class User(db.Model):
    __tablename__ = 'user'
    id = db.Column(db.Integer, primary_key=True)
    phone = db.Column(db.String(20), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)
    client_id = db.Column(db.Integer, ForeignKey('client.id'))

    client = relationship('Client', backref='user_account')


class Post(db.Model):
    __tablename__ = 'post'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(300), nullable=False)
    text = db.Column(db.Text, nullable=False)
    user_id = db.Column(db.Integer, nullable=False)


# УТИЛИТЫ
def format_price(price):
    if price is None:
        return "0"
    if isinstance(price, (int, float)):
        if price.is_integer():
            return f"{int(price)}"
        else:
            return f"{price:.2f}"
    return str(price)


# КЛАСС ДЛЯ ВЫГРУЗКИ В НАСТОЯЩИЙ PDF (REPORTLAB)
class PDFExport:
    @staticmethod
    def create_pdf(data, filename, title):
        try:
            from reportlab.lib.pagesizes import A4
            from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
            from reportlab.lib.styles import getSampleStyleSheet
            from reportlab.lib import colors
            from reportlab.lib.units import inch

            if not os.path.exists('exports'):
                os.makedirs('exports')

            filepath = f"exports/{filename}.pdf"

            # Создаем PDF документ
            doc = SimpleDocTemplate(
                filepath,
                pagesize=A4,
                rightMargin=30,
                leftMargin=30,
                topMargin=30,
                bottomMargin=30
            )

            elements = []
            styles = getSampleStyleSheet()

            # Заголовок
            elements.append(Paragraph(title, styles['Title']))
            elements.append(Paragraph(f"Дата выгрузки: {datetime.now().strftime('%d.%m.%Y %H:%M')}", styles['Normal']))
            elements.append(Paragraph(f"Количество записей: {len(data)}", styles['Normal']))
            elements.append(Spacer(1, 20))

            # Создаем таблицу
            if data and len(data) > 0 and isinstance(data[0], dict):
                headers = list(data[0].keys())
                table_data = [headers]

                # Добавляем данные
                for row in data:
                    row_data = []
                    for header in headers:
                        value = row.get(header, '')
                        if hasattr(value, 'strftime'):
                            value = value.strftime('%d.%m.%Y')
                        row_data.append(str(value))
                    table_data.append(row_data)

                # Создаем таблицу
                table = Table(table_data)
                table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, 0), 10),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                    ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                    ('GRID', (0, 0), (-1, -1), 1, colors.black),
                    ('FONTSIZE', (0, 1), (-1, -1), 8),
                    ('PADDING', (0, 0), (-1, -1), 6),
                ]))
                elements.append(table)

            # Генерируем PDF
            doc.build(elements)
            return filepath

        except Exception as e:
            print(f"PDF ошибка: {e}")
            return None


# КЛАСС ДЛЯ ВЫГРУЗКИ В НАСТОЯЩИЙ DOCX (PYTHON-DOCX)
class DOCXExport:
    @staticmethod
    def create_docx(data, filename, title):
        try:
            from docx import Document
            from docx.shared import Inches, Pt
            from docx.enum.text import WD_ALIGN_PARAGRAPH

            if not os.path.exists('exports'):
                os.makedirs('exports')

            filepath = f"exports/{filename}.docx"

            # Создаем Word документ
            doc = Document()

            # Заголовок
            title_para = doc.add_heading(title, 0)
            title_para.alignment = WD_ALIGN_PARAGRAPH.CENTER

            # Информация
            doc.add_paragraph(f"Дата выгрузки: {datetime.now().strftime('%d.%m.%Y %H:%M')}")
            doc.add_paragraph(f"Количество записей: {len(data)}")
            doc.add_paragraph()

            # Создаем таблицу
            if data and len(data) > 0 and isinstance(data[0], dict):
                headers = list(data[0].keys())
                table = doc.add_table(rows=1, cols=len(headers))
                table.style = 'Table Grid'

                # Заголовки
                hdr_cells = table.rows[0].cells
                for i, header in enumerate(headers):
                    hdr_cells[i].text = str(header)
                    hdr_cells[i].paragraphs[0].runs[0].font.bold = True

                # Данные
                for row in data:
                    row_cells = table.add_row().cells
                    for i, header in enumerate(headers):
                        value = row.get(header, '')
                        if hasattr(value, 'strftime'):
                            value = value.strftime('%d.%m.%Y')
                        row_cells[i].text = str(value)

            doc.save(filepath)
            return filepath

        except Exception as e:
            print(f"DOCX ошибка: {e}")
            return None


# КЛАСС ДЛЯ СОЗДАНИЯ РАБОЧИХ ZIP БЭКАПОВ
class WorkingBackup:
    def __init__(self):
        self.backup_dir = 'backups'
        if not os.path.exists(self.backup_dir):
            os.makedirs(self.backup_dir)

    def create_proper_zip(self):
        # Создает правильный ZIP архив который открывается в Windows
        try:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            backup_name = f"backup_{timestamp}.zip"
            backup_path = os.path.join(self.backup_dir, backup_name)

            # Проверяем что файл БД существует
            if not os.path.exists('myproject.db'):
                print("Ошибка: Файл БД не найден!")
                return None

            # Создаем правильный ZIP архив
            with zipfile.ZipFile(backup_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                # Добавляем файл БД с правильным путем
                db_file_path = 'myproject.db'
                arcname = 'database.db'  # Имя файла внутри архива
                zipf.write(db_file_path, arcname)

                # Добавляем файл с информацией о бэкапе
                info_content = f"""Резервная копия базы данных салона красоты
Дата создания: {datetime.now().strftime('%d.%m.%Y %H:%M:%S')}
Имя файла БД: database.db
Размер: {os.path.getsize('myproject.db')} байт
Создано системой автоматического бэкапа
"""
                zipf.writestr('INFO.txt', info_content)

            print(f"Бэкап создан: {backup_path}")
            print(f"Размер: {os.path.getsize(backup_path)} байт")

            # Проверяем что архив валидный
            if self.test_zip_file(backup_path):
                return backup_path
            else:
                print("Ошибка: Созданный архив поврежден!")
                return None

        except Exception as e:
            print(f"Ошибка создания бэкапа: {e}")
            return None

    def test_zip_file(self, zip_path):
        # Проверяет что ZIP файл можно открыть
        try:
            with zipfile.ZipFile(zip_path, 'r') as zipf:
                # Проверяем список файлов
                file_list = zipf.namelist()
                print(f"Файлы в архиве: {file_list}")

                # Проверяем что архив не пустой
                if len(file_list) == 0:
                    return False

                # Проверяем что можем прочитать файлы
                for file_name in file_list:
                    zipf.read(file_name)

                return True
        except Exception as e:
            print(f"Ошибка проверки ZIP: {e}")
            return False

    def copy_to_network(self, backup_file, network_path):
        # Копирует бэкап в сетевую папку
        try:
            if network_path:
                # Проверяем путь
                if not os.path.exists(network_path):
                    print(f"Создаем сетевую папку: {network_path}")
                    os.makedirs(network_path, exist_ok=True)

                dest = os.path.join(network_path, os.path.basename(backup_file))
                shutil.copy2(backup_file, dest)
                print(f"Скопировано в сеть: {dest}")
                return True
            return False
        except Exception as e:
            print(f"Ошибка копирования в сеть: {e}")
            return False

    def cleanup_old_backups(self, days_to_keep=7):
        # Удаляет старые бэкапы
        try:
            cutoff_time = datetime.now() - timedelta(days=days_to_keep)
            deleted_count = 0

            for filename in os.listdir(self.backup_dir):
                if filename.startswith('backup_') and filename.endswith('.zip'):
                    file_path = os.path.join(self.backup_dir, filename)
                    file_time = datetime.fromtimestamp(os.path.getctime(file_path))

                    if file_time < cutoff_time:
                        try:
                            os.remove(file_path)
                            deleted_count += 1
                            print(f"Удален старый бэкап: {filename}")
                        except Exception as e:
                            print(f"Ошибка удаления {filename}: {e}")

            return deleted_count
        except Exception as e:
            print(f"Ошибка очистки бэкапов: {e}")
            return 0

    def auto_backup(self, network_path=None):
        # Полный процесс автоматического бэкапа
        print("=" * 50)
        print("НАЧАЛО АВТОМАТИЧЕСКОГО БЭКАПА")
        print(f"Время: {datetime.now().strftime('%d.%m.%Y %H:%M:%S')}")

        # 1. Создаем бэкап
        backup_file = self.create_proper_zip()

        if backup_file:
            print(f"✓ Бэкап создан: {os.path.basename(backup_file)}")
            print(f"  Размер: {os.path.getsize(backup_file) / 1024:.1f} KB")

            # 2. Копируем в сеть если указан путь
            if network_path:
                if self.copy_to_network(backup_file, network_path):
                    print(f"✓ Скопировано в сеть: {network_path}")
                else:
                    print(f"✗ Ошибка копирования в сеть")

            # 3. Очищаем старые бэкапы
            deleted = self.cleanup_old_backups(7)
            print(f"✓ Удалено старых бэкапов: {deleted}")
        else:
            print("✗ Ошибка создания бэкапа!")

        print("ЗАВЕРШЕНИЕ АВТОМАТИЧЕСКОГО БЭКАПА")
        print("=" * 50)

        return backup_file


# СОЗДАЕМ ОБЪЕКТЫ
pdf_export = PDFExport()
docx_export = DOCXExport()
backup_system = WorkingBackup()


# СОЗДАНИЕ ТАБЛИЦ И ДАННЫХ
def create_tables_and_sample_data():
    with app.app_context():
        db.create_all()

        admin_user = User.query.filter_by(phone='+71234567890').first()
        if not admin_user:
            hashed_password = generate_password_hash('admin123')
            admin_user = User(phone='+71234567890', password=hashed_password,
                              is_admin=True)
            try:
                db.session.add(admin_user)
                db.session.commit()
                print("Админ создан: +71234567890, пароль admin123")
            except Exception as e:
                db.session.rollback()
                print(f"Ошибка админа: {e}")

        if Position.query.count() == 0:
            try:
                positions = [
                    Position(name='Парикмахер', description='Стрижка и укладка', salary=50000),
                    Position(name='Мастер маникюра', description='Маникюр и педикюр', salary=45000),
                    Position(name='Косметолог', description='Уход за кожей', salary=60000),
                    Position(name='Администратор', description='Прием клиентов', salary=40000),
                ]
                for pos in positions:
                    db.session.add(pos)
                db.session.commit()
            except Exception as e:
                db.session.rollback()
                print(f"Ошибка должностей: {e}")

        if Employee.query.count() == 0 and Position.query.count() > 0:
            try:
                employees = [
                    Employee(full_name='Иванова Анна Сергеевна', hire_date=date(2023, 1, 15),
                             status='active', phone='+79101112233', position_id=1),
                    Employee(full_name='Петрова Мария Владимировна', hire_date=date(2023, 3, 20),
                             status='active', phone='+79102223344', position_id=2),
                    Employee(full_name='Сидорова Екатерина Андреевна', hire_date=date(2022, 11, 10),
                             status='active', phone='+79103334455', position_id=3),
                ]
                for emp in employees:
                    db.session.add(emp)
                db.session.commit()
            except Exception as e:
                db.session.rollback()
                print(f"Ошибка сотрудников: {e}")

        if Service.query.count() == 0:
            try:
                services = [
                    Service(category='Парикмахерские', name='Стрижка женская', base_price=1500, duration=60),
                    Service(category='Парикмахерские', name='Стрижка мужская', base_price=800, duration=30),
                    Service(category='Маникюр', name='Маникюр классический', base_price=1200, duration=90),
                    Service(category='Косметология', name='Чистка лица', base_price=2500, duration=90),
                ]
                for service in services:
                    db.session.add(service)
                db.session.commit()
            except Exception as e:
                db.session.rollback()
                print(f"Ошибка услуг: {e}")


# МАРШРУТЫ САЙТА (оставляем все как было до выгрузки)
@app.route("/")
@app.route("/index")
def index():
    return render_template('index.html')


@app.route('/book', methods=['GET', 'POST'])
def book_appointment():
    if request.method == 'POST':
        try:
            phone = request.form.get('phone', '').strip()
            full_name = request.form.get('full_name', '').strip()
            service_id = request.form.get('service_id')
            employee_id = request.form.get('employee_id')
            appointment_date = request.form.get('appointment_date')
            appointment_time = request.form.get('appointment_time')
            notes = request.form.get('notes', '').strip()

            if not all([phone, full_name, service_id, employee_id, appointment_date, appointment_time]):
                flash('Заполните все поля', 'danger')
                return redirect('/book')

            if not re.match(r'^\+7\d{10}$', phone):
                flash('Номер в формате +7XXXXXXXXXX', 'danger')
                return redirect('/book')

            client = Client.query.filter_by(phone=phone).first()
            if not client:
                client = Client(phone=phone, full_name=full_name)
                db.session.add(client)
                db.session.commit()

            start_datetime_str = f"{appointment_date} {appointment_time}"
            start_datetime = datetime.strptime(start_datetime_str, '%Y-%m-%d %H:%M')

            appointment = Appointment(
                client_id=client.id,
                service_id=int(service_id),
                employee_id=int(employee_id),
                start_datetime=start_datetime,
                notes=notes,
                source='website',
                status='pending'
            )

            db.session.add(appointment)
            db.session.commit()

            flash('Запись создана!', 'success')
            return redirect('/')

        except Exception as e:
            db.session.rollback()
            flash(f'Ошибка: {str(e)}', 'danger')
            return redirect('/book')

    try:
        services = Service.query.all()
        employees = Employee.query.filter_by(status='active').all()

        for service in services:
            service.formatted_price = format_price(service.base_price)

        return render_template('book.html', services=services, employees=employees)
    except Exception as e:
        flash(f'Ошибка: {str(e)}', 'danger')
        return redirect('/')


@app.route('/my_appointments')
def my_appointments():
    if 'user_id' not in session:
        flash('Войдите в систему', 'warning')
        return redirect('/login')

    try:
        user = User.query.get(session['user_id'])
        if not user or not user.client_id:
            flash('Нет записей', 'info')
            return render_template('my_appointments.html', appointments=[])

        appointments = Appointment.query.filter_by(client_id=user.client_id).order_by(
            Appointment.start_datetime.desc()).all()
        return render_template('my_appointments.html', appointments=appointments)
    except Exception as e:
        flash(f'Ошибка: {str(e)}', 'danger')
        return redirect('/')


@app.route('/admin/appointments')
def admin_appointments():
    if 'user_id' not in session:
        flash('Войдите в систему', 'warning')
        return redirect('/login')

    try:
        user = User.query.get(session['user_id'])
        if not user or not user.is_admin:
            flash('Доступ запрещен', 'danger')
            return redirect('/')

        appointments = Appointment.query.order_by(Appointment.start_datetime.desc()).all()
        return render_template('admin_appointments.html', appointments=appointments)
    except Exception as e:
        flash(f'Ошибка: {str(e)}', 'danger')
        return redirect('/')


@app.route('/admin/services')
def admin_services():
    if 'user_id' not in session:
        return redirect('/login')

    user = User.query.get(session['user_id'])
    if not user or not user.is_admin:
        flash('Доступ запрещен', 'danger')
        return redirect('/')

    try:
        services = Service.query.all()
        for service in services:
            service.formatted_price = format_price(service.base_price)
        return render_template('admin_services.html', services=services)
    except Exception as e:
        flash(f'Ошибка: {str(e)}', 'danger')
        return redirect('/')


@app.route('/admin/employees')
def admin_employees():
    if 'user_id' not in session:
        return redirect('/login')

    user = User.query.get(session['user_id'])
    if not user or not user.is_admin:
        flash('Доступ запрещен', 'danger')
        return redirect('/')

    try:
        employees = Employee.query.all()
        current_date = datetime.now()
        return render_template('admin_employees.html',
                               employees=employees,
                               current_date=current_date)
    except Exception as e:
        flash(f'Ошибка: {str(e)}', 'danger')
        return redirect('/')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        phone = request.form.get('phone', '').strip()
        password = request.form.get('password', '')

        if not re.match(r'^\+7\d{10}$', phone):
            flash('Номер в формате +7XXXXXXXXXX', 'danger')
            return render_template('login.html')

        user = User.query.filter_by(phone=phone).first()

        if user and check_password_hash(user.password, password):
            session['user_id'] = user.id
            session['is_admin'] = user.is_admin
            session['phone'] = user.phone
            flash('Вход выполнен!', 'success')
            return redirect('/')
        else:
            flash('Неверный телефон или пароль', 'danger')

    return render_template('login.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        phone = request.form.get('phone', '').strip()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')
        full_name = request.form.get('full_name', '').strip()

        if not re.match(r'^\+7\d{10}$', phone):
            flash('Номер в формате +7XXXXXXXXXX', 'danger')
            return render_template('register.html')

        if len(password) < 6:
            flash('Пароль не менее 6 символов', 'danger')
            return render_template('register.html')

        if password != confirm_password:
            flash('Пароли не совпадают', 'danger')
            return render_template('register.html')

        existing_user = User.query.filter_by(phone=phone).first()
        if existing_user:
            flash('Номер уже зарегистрирован', 'danger')
            return render_template('register.html')

        client = Client(phone=phone, full_name=full_name)
        db.session.add(client)
        db.session.flush()

        hashed_password = generate_password_hash(password)
        new_user = User(phone=phone, password=hashed_password,
                        is_admin=False, client_id=client.id)

        try:
            db.session.add(new_user)
            db.session.commit()
            flash('Регистрация успешна!', 'success')
            return redirect('/login')
        except Exception as e:
            db.session.rollback()
            flash(f'Ошибка: {str(e)}', 'danger')

    return render_template('register.html')


@app.route("/create", methods=['GET', 'POST'])
def create():
    if 'user_id' not in session:
        flash('Войдите в систему', 'warning')
        return redirect('/login')

    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        text = request.form.get('text', '').strip()

        if not title or not text:
            flash('Заполните все поля', 'warning')
            return render_template('create.html')

        post = Post(title=title, text=text, user_id=session['user_id'])

        try:
            db.session.add(post)
            db.session.commit()
            flash('Статья добавлена!', 'success')
            return redirect('/')
        except:
            flash('Ошибка', 'danger')

    return render_template('create.html')


@app.route('/logout')
def logout():
    session.clear()
    flash('Вы вышли', 'info')
    return redirect('/')


@app.errorhandler(404)
def not_found_error(error):
    return render_template('404.html'), 404


@app.errorhandler(500)
def internal_error(error):
    db.session.rollback()
    flash('Внутренняя ошибка', 'danger')
    return redirect('/')


@app.context_processor
def utility_processor():
    return dict(format_price=format_price)


# ============================================
# МАРШРУТЫ ДЛЯ ВЫГРУЗКИ
# ============================================

@app.route('/admin/export')
def export_page():
    if 'user_id' not in session:
        flash('Войдите в систему', 'warning')
        return redirect('/login')

    user = User.query.get(session['user_id'])
    if not user or not user.is_admin:
        flash('Доступ запрещен', 'danger')
        return redirect('/')

    return render_template('admin_export.html')


@app.route('/admin/export/<report_type>/<format>')
def export_report(report_type, format):
    if 'user_id' not in session:
        return redirect('/login')

    user = User.query.get(session['user_id'])
    if not user or not user.is_admin:
        flash('Доступ запрещен', 'danger')
        return redirect('/')

    try:
        sql = ""
        title = ""

        if report_type == 'employees':
            sql = """
                  SELECT e.id        as ID, \
                         e.full_name as "ФИО", \
                         p.name      as "Должность",
                         e.hire_date as "Дата найма", \
                         e.phone     as "Телефон", \
                         e.status    as "Статус"
                  FROM employee e
                           LEFT JOIN position p ON e.position_id = p.id
                  ORDER BY e.full_name \
                  """
            title = "Список сотрудников"

        elif report_type == 'services':
            sql = """
                  SELECT id         as ID, \
                         name       as "Название услуги", \
                         category   as "Категория",
                         base_price as "Цена", \
                         duration   as "Длительность (мин)"
                  FROM service
                  ORDER BY category, name \
                  """
            title = "Список услуг"

        elif report_type == 'appointments':
            sql = """
                  SELECT a.id as "ID записи", DATE (a.start_datetime) as "Дата", a.status as "Статус", c.full_name as "Клиент", e.full_name as "Мастер", s.name as "Услуга"
                  FROM appointment a
                      LEFT JOIN client c \
                  ON a.client_id = c.id
                      LEFT JOIN employee e ON a.employee_id = e.id
                      LEFT JOIN service s ON a.service_id = s.id
                  WHERE date (a.start_datetime) >= date ('now', '-30 days')
                  ORDER BY a.start_datetime DESC
                      LIMIT 100 \
                  """
            title = "Записи за месяц"

        elif report_type == 'clients':
            sql = """
                  SELECT id as ID, full_name as "ФИО", phone as "Телефон", email as "Email"
                  FROM client
                  ORDER BY full_name LIMIT 100 \
                  """
            title = "Список клиентов"

        else:
            flash('Неизвестный отчет', 'danger')
            return redirect('/admin/export')

        # Выполняем запрос
        result = db.session.execute(text(sql))
        data = []
        for row in result.fetchall():
            row_dict = {}
            for i, col in enumerate(result.keys()):
                val = row[i]
                if val is None:
                    val = ""
                elif hasattr(val, 'strftime'):
                    val = val.strftime('%d.%m.%Y')
                row_dict[col] = val
            data.append(row_dict)

        # Создаем файл
        timestamp = datetime.now().strftime('%Y%m%d_%H%M')
        filename = f"{report_type}_{timestamp}"
        filepath = None

        if format == 'pdf':
            filepath = pdf_export.create_pdf(data, filename, title)
        elif format == 'docx':
            filepath = docx_export.create_docx(data, filename, title)
        else:
            flash('Неизвестный формат', 'danger')
            return redirect('/admin/export')

        # Отправляем файл
        if filepath and os.path.exists(filepath):
            return send_file(filepath, as_attachment=True)
        else:
            flash('Ошибка создания файла', 'danger')
            return redirect('/admin/export')

    except Exception as e:
        flash(f'Ошибка: {str(e)}', 'danger')
        return redirect('/admin/export')


# ============================================
# МАРШРУТЫ ДЛЯ РАБОЧИХ БЭКАПОВ
# ============================================

@app.route('/admin/backup')
def backup_page():
    # Страница бэкапов
    if 'user_id' not in session:
        flash('Войдите в систему', 'warning')
        return redirect('/login')

    user = User.query.get(session['user_id'])
    if not user or not user.is_admin:
        flash('Доступ запрещен', 'danger')
        return redirect('/')

    # Список бэкапов
    backups = []
    if os.path.exists('backups'):
        for file in sorted(os.listdir('backups'), reverse=True):
            if file.startswith('backup_') and file.endswith('.zip'):
                path = os.path.join('backups', file)
                file_size = os.path.getsize(path)
                backups.append({
                    'name': file,
                    'size_kb': f"{file_size / 1024:.0f}",
                    'size_mb': f"{file_size / (1024 * 1024):.2f}",
                    'date': datetime.fromtimestamp(os.path.getctime(path)).strftime('%d.%m.%Y %H:%M')
                })

    return render_template('admin_backup.html', backups=backups)


@app.route('/admin/create_backup', methods=['POST'])
def create_backup():
    # Создание бэкапа вручную
    if 'user_id' not in session:
        return redirect('/login')

    user = User.query.get(session['user_id'])
    if not user or not user.is_admin:
        flash('Доступ запрещен', 'danger')
        return redirect('/')

    try:
        network_path = request.form.get('network_path', '').strip()

        # Создаем правильный ZIP бэкап
        backup_file = backup_system.create_proper_zip()

        if backup_file:
            flash(f'Бэкап создан успешно! Файл: {os.path.basename(backup_file)}', 'success')

            # Копируем в сеть если указан путь
            if network_path:
                if backup_system.copy_to_network(backup_file, network_path):
                    flash(f'Бэкап скопирован в сетевую папку: {network_path}', 'info')
                else:
                    flash('Не удалось скопировать в сетевую папку', 'warning')
        else:
            flash('Ошибка создания бэкапа. Проверьте наличие файла БД.', 'danger')

    except Exception as e:
        flash(f'Ошибка: {str(e)}', 'danger')

    return redirect('/admin/backup')


@app.route('/admin/backup/download/<filename>')
def download_backup(filename):
    # Скачивание бэкапа - теперь ZIP файлы открываются!
    if 'user_id' not in session:
        return redirect('/login')

    user = User.query.get(session['user_id'])
    if not user or not user.is_admin:
        flash('Доступ запрещен', 'danger')
        return redirect('/')

    # Безопасность - проверяем имя файла
    if not filename.startswith('backup_') or not filename.endswith('.zip'):
        flash('Некорректное имя файла', 'danger')
        return redirect('/admin/backup')

    filepath = os.path.join('backups', filename)

    if os.path.exists(filepath):
        # Отправляем файл с правильными заголовками для ZIP
        return send_file(
            filepath,
            as_attachment=True,
            download_name=filename,
            mimetype='application/zip'
        )
    else:
        flash('Файл не найден', 'danger')
        return redirect('/admin/backup')


@app.route('/admin/auto_backup')
def auto_backup():
    # Автоматический бэкап
    if 'user_id' not in session:
        return redirect('/login')

    user = User.query.get(session['user_id'])
    if not user or not user.is_admin:
        flash('Доступ запрещен', 'danger')
        return redirect('/')

    try:
        network_path = request.args.get('network_path', '')

        # Запускаем автоматический бэкап
        backup_file = backup_system.auto_backup(network_path if network_path else None)

        if backup_file:
            flash(f'Автоматический бэкап выполнен! Файл: {os.path.basename(backup_file)}', 'success')
        else:
            flash('Ошибка автоматического бэкапа', 'danger')
    except Exception as e:
        flash(f'Ошибка: {str(e)}', 'danger')

    return redirect('/admin/backup')


@app.route('/admin/cleanup_backups')
def cleanup_backups():
    # Очистка старых бэкапов
    if 'user_id' not in session:
        return redirect('/login')

    user = User.query.get(session['user_id'])
    if not user or not user.is_admin:
        flash('Доступ запрещен', 'danger')
        return redirect('/')

    try:
        deleted_count = backup_system.cleanup_old_backups(7)
        flash(f'Удалено старых бэкапов: {deleted_count}', 'success')
    except Exception as e:
        flash(f'Ошибка очистки: {str(e)}', 'danger')

    return redirect('/admin/backup')


# ============================================
# ЗАПУСК СЕРВЕРА
# ============================================

if __name__ == '__main__':
    create_tables_and_sample_data()
    app.run(debug=True, port=5000)