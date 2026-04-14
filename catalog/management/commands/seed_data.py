"""
Команда для заполнения базы данных тестовыми данными.
Запуск: python manage.py seed_data
"""
from django.core.management.base import BaseCommand
from catalog.models import Role, User, Category, Product, Client, Order, OrderItem
from decimal import Decimal
import random


class Command(BaseCommand):
    help = 'Заполняет БД тестовыми данными'

    def handle(self, *args, **options):
        self.stdout.write('🌱 Заполнение базы данных...')

        # Roles
        roles = {}
        for name, _ in Role.ROLE_CHOICES:
            r, _ = Role.objects.get_or_create(name=name)
            roles[name] = r
        self.stdout.write('  ✅ Роли созданы')

        # Users
        def make_user(login, email, password, role_name, staff=False, superuser=False):
            if not User.objects.filter(login=login).exists():
                u = User(login=login, email=email, is_staff=staff, is_superuser=superuser)
                u.set_password(password)
                u.role = roles[role_name]
                u.save()
                return u
            return User.objects.get(login=login)

        admin = make_user('admin', 'admin@buterok.ru', 'admin123', 'admin', staff=True, superuser=True)
        manager = make_user('manager', 'manager@buterok.ru', 'manager123', 'manager')
        operator1 = make_user('operator1', 'op1@buterok.ru', 'oper123', 'operator')
        operator2 = make_user('operator2', 'op2@buterok.ru', 'oper123', 'operator')
        user1 = make_user('ivan_petrov', 'ivan@mail.ru', 'user123', 'user')
        user2 = make_user('anna_s', 'anna@mail.ru', 'user123', 'user')
        self.stdout.write('  ✅ Пользователи созданы')

        # Categories
        cat_data = ['burger', 'donut', 'hotdog', 'salad', 'snack', 'drink']
        cats = {}
        for c in cat_data:
            obj, _ = Category.objects.get_or_create(name=c)
            cats[c] = obj

        # Products
        products_data = [
            ('Классический бургер', 'Сочная котлета, свежие овощи, фирменный соус', Decimal('189.00'), 'burger'),
            ('Двойной чизбургер', 'Двойная котлета и двойной сыр — для настоящих ценителей', Decimal('249.00'), 'burger'),
            ('Бургер с беконом', 'Хрустящий бекон, сыр чеддер, соус барбекю', Decimal('229.00'), 'burger'),
            ('Острый бургер', 'Пикантная котлета с халапеньо и острым соусом', Decimal('219.00'), 'burger'),
            ('Хот-дог классический', 'Сосиска в мягкой булочке с горчицей и кетчупом', Decimal('129.00'), 'hotdog'),
            ('Хот-дог с сыром', 'Сосиска, расплавленный сыр, хрустящий лук', Decimal('149.00'), 'hotdog'),
            ('Пончик глазурованный', 'Классический американский пончик с сахарной глазурью', Decimal('79.00'), 'donut'),
            ('Пончик шоколадный', 'Пончик с шоколадной глазурью и посыпкой', Decimal('89.00'), 'donut'),
            ('Пончик клубничный', 'Нежный пончик с клубничной начинкой', Decimal('95.00'), 'donut'),
            ('Салат Цезарь', 'Листья романо, куриное филе, пармезан, сухарики', Decimal('199.00'), 'salad'),
            ('Греческий салат', 'Свежие овощи, оливки, фета, оливковое масло', Decimal('179.00'), 'salad'),
            ('Снэк набор', 'Картофель фри, луковые кольца, соус на выбор', Decimal('159.00'), 'snack'),
            ('Кола 0.5 л', 'Классическая кола со льдом', Decimal('89.00'), 'drink'),
            ('Свежевыжатый апельсин', 'Натуральный апельсиновый сок 300 мл', Decimal('149.00'), 'drink'),
        ]

        products = []
        for name, desc, price, cat_name in products_data:
            p, _ = Product.objects.get_or_create(
                name=name,
                defaults={'description': desc, 'price': price, 'category': cats[cat_name], 'is_active': True}
            )
            products.append(p)
        self.stdout.write(f'  ✅ Товаров: {len(products)}')

        # Clients
        clients_data = [
            ('Иванов Иван Иванович', 'individual', '+7 (923) 111-22-33', 'ivanov@mail.ru', 'г. Абакан, ул. Пушкина, 10'),
            ('Петрова Анна Сергеевна', 'individual', '+7 (923) 222-33-44', 'petrova@mail.ru', 'г. Абакан, ул. Ленина, 5'),
            ('ООО «Алтайские продукты»', 'legal', '+7 (383) 333-44-55', 'altai@firm.ru', 'г. Барнаул, пр. Красноармейский, 45'),
            ('Сидоров Петр Алексеевич', 'individual', '+7 (923) 444-55-66', 'sidorov@gmail.com', 'г. Абакан, ул. Советская, 22'),
            ('ИП Захарова Т.Н.', 'legal', '+7 (923) 555-66-77', 'zakharova@biz.ru', 'г. Абакан, ул. Щетинкина, 17'),
            ('Кузнецов Дмитрий Павлович', 'individual', '+7 (923) 666-77-88', 'kuzd@yandex.ru', 'г. Абакан, ул. Катанова, 3'),
            ('ООО «Хакасская торговля»', 'legal', '+7 (39022) 77-88-99', 'khaktorg@mail.ru', 'г. Абакан, пр. Дружбы народов, 100'),
            ('Новикова Елена Викторовна', 'individual', '+7 (923) 888-99-00', 'novikova@inbox.ru', 'г. Абакан, ул. Вяткина, 8'),
            ('Морозов Алексей Иванович', 'individual', '+7 (923) 900-11-22', 'morozov@mail.ru', 'г. Абакан, ул. Пирятинская, 12'),
            ('АО «Абаканский рынок»', 'legal', '+7 (39022) 12-34-56', 'abak_market@corp.ru', 'г. Абакан, ул. Торговая, 1'),
            ('Лебедева Светлана Юрьевна', 'individual', '+7 (923) 123-45-67', 'lebedeva@gmail.com', 'г. Абакан, ул. Аскизская, 30'),
            ('Козлов Роман Николаевич', 'individual', '+7 (923) 234-56-78', 'kozlov@yandex.ru', 'г. Абакан, ул. Хакасская, 5'),
        ]

        clients = []
        for name, ctype, phone, email, addr in clients_data:
            c, _ = Client.objects.get_or_create(
                name=name,
                defaults={'client_type': ctype, 'phone': phone, 'email': email, 'address': addr}
            )
            clients.append(c)
        self.stdout.write(f'  ✅ Клиентов: {len(clients)}')

        # Orders
        statuses = [Order.STATUS_NEW, Order.STATUS_PROCESSING, Order.STATUS_DONE, Order.STATUS_CANCELLED]
        operators = [admin, manager, operator1, operator2]
        comments = [
            'Без лука, пожалуйста',
            'Срочный заказ',
            'Доставка до 18:00',
            '',
            'Позвонить за 30 минут до доставки',
            'Оплата картой',
            '',
            'Корпоративный заказ',
        ]
        created_orders = []
        for i in range(20):
            if Order.objects.count() >= 20:
                break
            status = statuses[i % 4]
            op = operators[i % len(operators)]
            client = clients[i % len(clients)]
            order = Order.objects.create(
                user=op,
                client=client,
                status=status,
                comment=comments[i % len(comments)],
                total_price=0,
            )
            # Add 1-4 items
            chosen = random.sample(products, min(random.randint(1, 4), len(products)))
            for prod in chosen:
                qty = random.randint(1, 3)
                OrderItem.objects.create(
                    order=order,
                    product=prod,
                    quantity=qty,
                    price_at_order=prod.price,
                )
            order.recalculate_total()
            created_orders.append(order)

        self.stdout.write(f'  ✅ Заказов: {Order.objects.count()}')
        self.stdout.write('\n✅ База данных заполнена успешно!\n')
        self.stdout.write('Учётные данные:')
        self.stdout.write('  Администратор: admin / admin123')
        self.stdout.write('  Менеджер:      manager / manager123')
        self.stdout.write('  Оператор:      operator1 / oper123')
        self.stdout.write('  Пользователь:  ivan_petrov / user123')
