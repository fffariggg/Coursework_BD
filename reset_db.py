from app import app, db
import os

if __name__ == '__main__':
    with app.app_context():
        # удаление старой бд
        db_path = 'instance/myproject.db'
        if os.path.exists(db_path):
            os.remove(db_path)
            print(f"Удалена старая база данных: {db_path}")

        alt_path = 'myproject.db'
        if os.path.exists(alt_path):
            os.remove(alt_path)
            print(f"Удалена старая база данных: {alt_path}")

        # создание новой бд с обновленной структурой
        db.create_all()
        print("Создана новая база данных с обновленной структурой")

        # Добавляем тестовые данные
        from datetime import date

        # добавление должности
        positions = [
            db.session.query(db.Model).filter_by(name='Парикмахер').first() or
            db.Model.metadata.tables['position'].insert().values(
                name='Парикмахер',
                description='Специалист по стрижке и укладке волос',
                salary=50000
            ),
            db.session.query(db.Model).filter_by(name='Мастер маникюра').first() or
            db.Model.metadata.tables['position'].insert().values(
                name='Мастер маникюра',
                description='Специалист по маникюру и педикюру',
                salary=45000
            ),
            db.session.query(db.Model).filter_by(name='Косметолог').first() or
            db.Model.metadata.tables['position'].insert().values(
                name='Косметолог',
                description='Специалист по уходу за кожей лица',
                salary=60000
            ),
            db.session.query(db.Model).filter_by(name='Администратор').first() or
            db.Model.metadata.tables['position'].insert().values(
                name='Администратор',
                description='Управление записью и прием клиентов',
                salary=40000
            ),
        ]

        # добавление сотрудников с новыми полями
        employees = [
            db.Model.metadata.tables['employee'].insert().values(
                full_name='Иванова Анна Сергеевна',
                hire_date=date(2023, 1, 15),
                status='active',
                phone='+79101112233',
                email='anna@salon.ru',
                description='Специалист по женским стрижкам и окрашиванию',
                position_id=1
            ),
            db.Model.metadata.tables['employee'].insert().values(
                full_name='Петрова Мария Владимировна',
                hire_date=date(2023, 3, 20),
                status='active',
                phone='+79102223344',
                email='maria@salon.ru',
                description='Мастер маникюра и педикюра',
                position_id=2
            ),
            db.Model.metadata.tables['employee'].insert().values(
                full_name='Сидорова Екатерина Андреевна',
                hire_date=date(2022, 11, 10),
                status='active',
                phone='+79103334455',
                email='ekaterina@salon.ru',
                description='Косметолог, специалист по уходу за кожей',
                position_id=3
            ),
        ]

        # добавление услуги
        services = [
            db.Model.metadata.tables['service'].insert().values(
                category='Парикмахерские услуги',
                name='Стрижка женская',
                base_price=1500,
                duration=60
            ),
            db.Model.metadata.tables['service'].insert().values(
                category='Парикмахерские услуги',
                name='Стрижка мужская',
                base_price=800,
                duration=30
            ),
            db.Model.metadata.tables['service'].insert().values(
                category='Маникюр',
                name='Маникюр классический',
                base_price=1200,
                duration=90
            ),
            db.Model.metadata.tables['service'].insert().values(
                category='Маникюр',
                name='Педикюр',
                base_price=1500,
                duration=120
            ),
            db.Model.metadata.tables['service'].insert().values(
                category='Косметология',
                name='Чистка лица',
                base_price=2500,
                duration=90
            ),
            db.Model.metadata.tables['service'].insert().values(
                category='Косметология',
                name='Массаж лица',
                base_price=2000,
                duration=60
            ),
        ]

        # добавление админа
        admin_user = db.session.query(db.Model).filter_by(phone='+71234567890').first()
        if not admin_user:
            from werkzeug.security import generate_password_hash

            admin_user = db.Model.metadata.tables['user'].insert().values(
                phone='+71234567890',
                password=generate_password_hash('admin123'),
                is_admin=True
            )

        db.session.commit()
        print("Тестовые данные добавлены")
        print("Администратор: телефон +71234567890, пароль admin123")