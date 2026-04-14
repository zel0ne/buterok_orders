from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('catalog', '0002_alter_category_name'),
    ]

    operations = [
        # Add delete_date to Product
        migrations.AddField(
            model_name='product',
            name='delete_date',
            field=models.DateTimeField(blank=True, null=True, verbose_name='Дата удаления'),
        ),
        # Add delete_date to Order
        migrations.AddField(
            model_name='order',
            name='delete_date',
            field=models.DateTimeField(blank=True, null=True, verbose_name='Дата удаления'),
        ),
        # Add last_login_at to User
        migrations.AddField(
            model_name='user',
            name='last_login_at',
            field=models.DateTimeField(blank=True, null=True, verbose_name='Последний вход'),
        ),
        # Add operator role choice to Role
        migrations.AlterField(
            model_name='role',
            name='name',
            field=models.CharField(
                choices=[
                    ('admin', 'Администратор'),
                    ('manager', 'Менеджер'),
                    ('operator', 'Оператор'),
                    ('user', 'Пользователь'),
                ],
                max_length=50,
                unique=True,
                verbose_name='Название',
            ),
        ),
        # Add snack/drink categories
        migrations.AlterField(
            model_name='category',
            name='name',
            field=models.CharField(
                choices=[
                    ('burger', 'Бургеры'),
                    ('donut', 'Пончики'),
                    ('hotdog', 'Хот-доги'),
                    ('salad', 'Салаты'),
                    ('snack', 'Снэки'),
                    ('drink', 'Напитки'),
                ],
                max_length=50,
                unique=True,
                verbose_name='Тип',
            ),
        ),
        # Create Client model
        migrations.CreateModel(
            name='Client',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=255, verbose_name='ФИО / Наименование')),
                ('client_type', models.CharField(
                    choices=[('individual', 'Физическое лицо'), ('legal', 'Юридическое лицо')],
                    default='individual', max_length=20, verbose_name='Тип')),
                ('phone', models.CharField(blank=True, max_length=20, verbose_name='Телефон')),
                ('email', models.EmailField(blank=True, verbose_name='Email')),
                ('address', models.TextField(blank=True, verbose_name='Адрес')),
                ('notes', models.TextField(blank=True, verbose_name='Примечания')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='Дата добавления')),
                ('updated_at', models.DateTimeField(auto_now=True, verbose_name='Дата изменения')),
                ('delete_date', models.DateTimeField(blank=True, null=True, verbose_name='Дата удаления')),
            ],
            options={'verbose_name': 'Клиент', 'verbose_name_plural': 'Клиенты', 'ordering': ['name']},
        ),
        # Add client FK to Order
        migrations.AddField(
            model_name='order',
            name='client',
            field=models.ForeignKey(
                blank=True, null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name='orders',
                to='catalog.client',
                verbose_name='Клиент',
            ),
        ),
    ]
