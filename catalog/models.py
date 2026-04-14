from django.db import models
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.utils import timezone


class Role(models.Model):
    ADMIN = 'admin'
    MANAGER = 'manager'
    OPERATOR = 'operator'
    USER = 'user'

    ROLE_CHOICES = [
        (ADMIN, 'Администратор'),
        (MANAGER, 'Менеджер'),
        (OPERATOR, 'Оператор'),
        (USER, 'Пользователь'),
    ]

    name = models.CharField('Название', max_length=50, choices=ROLE_CHOICES, unique=True)

    class Meta:
        verbose_name = 'Роль'
        verbose_name_plural = 'Роли'

    def __str__(self):
        return self.get_name_display()


class UserManager(BaseUserManager):
    def create_user(self, login, email, password=None, **extra_fields):
        if not login:
            raise ValueError('Логин обязателен')
        email = self.normalize_email(email)
        user = self.model(login=login, email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, login, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        role, _ = Role.objects.get_or_create(name=Role.ADMIN)
        extra_fields.setdefault('role', role)
        return self.create_user(login, email, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    login = models.CharField('Логин', max_length=100, unique=True)
    email = models.EmailField('Email', unique=True)
    role = models.ForeignKey(
        Role, on_delete=models.SET_NULL, null=True, blank=True,
        verbose_name='Роль', related_name='users'
    )
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    date_joined = models.DateTimeField(default=timezone.now)
    last_login_at = models.DateTimeField('Последний вход', null=True, blank=True)

    USERNAME_FIELD = 'login'
    REQUIRED_FIELDS = ['email']

    objects = UserManager()

    class Meta:
        verbose_name = 'Пользователь'
        verbose_name_plural = 'Пользователи'

    def __str__(self):
        return self.login

    @property
    def role_name(self):
        return self.role.name if self.role else 'user'

    def is_admin(self):
        return self.role_name == Role.ADMIN

    def is_manager(self):
        return self.role_name in (Role.ADMIN, Role.MANAGER, Role.OPERATOR)

    def is_operator(self):
        return self.role_name in (Role.ADMIN, Role.MANAGER, Role.OPERATOR)


class Category(models.Model):
    BURGER = 'burger'
    DONUT = 'donut'
    HOTDOG = 'hotdog'
    SALAD = 'salad'
    SNACK = 'snack'
    DRINK = 'drink'

    CATEGORY_CHOICES = [
        (BURGER, 'Бургеры'),
        (DONUT, 'Пончики'),
        (HOTDOG, 'Хот-доги'),
        (SALAD, 'Салаты'),
        (SNACK, 'Снэки'),
        (DRINK, 'Напитки'),
    ]

    name = models.CharField('Тип', max_length=50, choices=CATEGORY_CHOICES, unique=True)

    class Meta:
        verbose_name = 'Категория'
        verbose_name_plural = 'Категории'

    def __str__(self):
        return self.get_name_display()


class Product(models.Model):
    name = models.CharField('Название', max_length=200)
    description = models.TextField('Описание', blank=True)
    price = models.DecimalField('Цена', max_digits=10, decimal_places=2)
    image = models.ImageField('Изображение', upload_to='products/', blank=True, null=True)
    category = models.ForeignKey(
        Category, on_delete=models.SET_NULL, null=True, blank=True,
        verbose_name='Категория', related_name='products'
    )
    is_active = models.BooleanField('Активен', default=True)
    created_at = models.DateTimeField('Дата добавления', auto_now_add=True)
    updated_at = models.DateTimeField('Дата изменения', auto_now=True)
    delete_date = models.DateTimeField('Дата удаления', null=True, blank=True)

    class Meta:
        verbose_name = 'Товар'
        verbose_name_plural = 'Товары'
        ordering = ['-created_at']

    def __str__(self):
        return self.name

    def soft_delete(self):
        self.delete_date = timezone.now()
        self.save(update_fields=['delete_date'])

    def restore(self):
        self.delete_date = None
        self.save(update_fields=['delete_date'])


class Client(models.Model):
    CLIENT_TYPE_INDIVIDUAL = 'individual'
    CLIENT_TYPE_LEGAL = 'legal'
    CLIENT_TYPE_CHOICES = [
        (CLIENT_TYPE_INDIVIDUAL, 'Физическое лицо'),
        (CLIENT_TYPE_LEGAL, 'Юридическое лицо'),
    ]

    name = models.CharField('ФИО / Наименование', max_length=255)
    client_type = models.CharField('Тип', max_length=20, choices=CLIENT_TYPE_CHOICES, default=CLIENT_TYPE_INDIVIDUAL)
    phone = models.CharField('Телефон', max_length=20, blank=True)
    email = models.EmailField('Email', blank=True)
    address = models.TextField('Адрес', blank=True)
    notes = models.TextField('Примечания', blank=True)
    created_at = models.DateTimeField('Дата добавления', auto_now_add=True)
    updated_at = models.DateTimeField('Дата изменения', auto_now=True)
    delete_date = models.DateTimeField('Дата удаления', null=True, blank=True)

    class Meta:
        verbose_name = 'Клиент'
        verbose_name_plural = 'Клиенты'
        ordering = ['name']

    def __str__(self):
        return self.name

    def soft_delete(self):
        self.delete_date = timezone.now()
        self.save(update_fields=['delete_date'])

    def restore(self):
        self.delete_date = None
        self.save(update_fields=['delete_date'])


class Order(models.Model):
    STATUS_NEW = 'new'
    STATUS_PROCESSING = 'processing'
    STATUS_DONE = 'done'
    STATUS_CANCELLED = 'cancelled'

    STATUS_CHOICES = [
        (STATUS_NEW, 'Новый'),
        (STATUS_PROCESSING, 'В обработке'),
        (STATUS_DONE, 'Выполнен'),
        (STATUS_CANCELLED, 'Отменён'),
    ]

    user = models.ForeignKey(
        User, on_delete=models.CASCADE,
        verbose_name='Пользователь', related_name='orders'
    )
    client = models.ForeignKey(
        Client, on_delete=models.SET_NULL, null=True, blank=True,
        verbose_name='Клиент', related_name='orders'
    )
    products = models.ManyToManyField(
        Product, through='OrderItem',
        verbose_name='Товары', related_name='orders'
    )
    status = models.CharField('Статус', max_length=20, choices=STATUS_CHOICES, default=STATUS_NEW)
    total_price = models.DecimalField('Сумма заказа', max_digits=10, decimal_places=2, default=0)
    created_at = models.DateTimeField('Дата заказа', auto_now_add=True)
    updated_at = models.DateTimeField('Дата изменения', auto_now=True)
    comment = models.TextField('Комментарий', blank=True)
    delete_date = models.DateTimeField('Дата удаления', null=True, blank=True)

    class Meta:
        verbose_name = 'Заказ'
        verbose_name_plural = 'Заказы'
        ordering = ['-created_at']

    def __str__(self):
        return f'Заказ #{self.pk} — {self.user.login}'

    def recalculate_total(self):
        total = sum(item.get_subtotal() for item in self.items.all())
        self.total_price = total
        self.save(update_fields=['total_price'])

    def get_status_color(self):
        colors = {
            'new': 'primary',
            'processing': 'warning',
            'done': 'success',
            'cancelled': 'danger',
        }
        return colors.get(self.status, 'default')

    def get_items_count(self):
        return sum(item.quantity for item in self.items.all())

    def soft_delete(self):
        self.delete_date = timezone.now()
        self.save(update_fields=['delete_date'])

    def restore(self):
        self.delete_date = None
        self.save(update_fields=['delete_date'])


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='order_items')
    quantity = models.PositiveIntegerField('Количество', default=1)
    price_at_order = models.DecimalField('Цена на момент заказа', max_digits=10, decimal_places=2)

    class Meta:
        verbose_name = 'Позиция заказа'
        verbose_name_plural = 'Позиции заказа'

    def __str__(self):
        return f'{self.product.name} x{self.quantity}'

    def get_subtotal(self):
        return self.price_at_order * self.quantity
