from django import forms
from django.contrib.auth import authenticate
from .models import User, Role, Product, Order, OrderItem, Category, Client
import os
from PIL import Image as PILImage


class LoginForm(forms.Form):
    login = forms.CharField(
        label='Логин',
        widget=forms.TextInput(attrs={'placeholder': 'Введите логин', 'class': 'auth-input', 'autocomplete': 'username'})
    )
    password = forms.CharField(
        label='Пароль',
        widget=forms.PasswordInput(attrs={'placeholder': '••••••••', 'class': 'auth-input', 'autocomplete': 'current-password'})
    )

    def clean(self):
        cleaned = super().clean()
        login_val = cleaned.get('login')
        password = cleaned.get('password')
        if login_val and password:
            user = authenticate(username=login_val, password=password)
            if user is None:
                raise forms.ValidationError('Неверный логин или пароль')
            if not user.is_active:
                raise forms.ValidationError('Аккаунт отключён администратором')
            cleaned['user'] = user
        return cleaned


class RegisterForm(forms.ModelForm):
    password = forms.CharField(
        label='Пароль',
        widget=forms.PasswordInput(attrs={'placeholder': 'Минимум 6 символов', 'class': 'auth-input'})
    )
    password_confirm = forms.CharField(
        label='Повторите пароль',
        widget=forms.PasswordInput(attrs={'placeholder': 'Повторите пароль', 'class': 'auth-input'})
    )

    class Meta:
        model = User
        fields = ['login', 'email']
        widgets = {
            'login': forms.TextInput(attrs={'placeholder': 'Придумайте логин', 'class': 'auth-input'}),
            'email': forms.EmailInput(attrs={'placeholder': 'example@mail.ru', 'class': 'auth-input'}),
        }

    def clean_login(self):
        login = self.cleaned_data.get('login', '').strip()
        if len(login) < 3:
            raise forms.ValidationError('Логин должен содержать не менее 3 символов')
        return login

    def clean_password(self):
        pw = self.cleaned_data.get('password')
        if len(pw) < 6:
            raise forms.ValidationError('Пароль должен быть не менее 6 символов')
        return pw

    def clean(self):
        cleaned = super().clean()
        pw = cleaned.get('password')
        pw2 = cleaned.get('password_confirm')
        if pw and pw2 and pw != pw2:
            raise forms.ValidationError('Пароли не совпадают')
        return cleaned

    def save(self, commit=True):
        user = super().save(commit=False)
        role, _ = Role.objects.get_or_create(name=Role.USER)
        user.role = role
        user.set_password(self.cleaned_data['password'])
        if commit:
            user.save()
        return user


def resize_image(image_field, width=300, height=200):
    """Resize uploaded image to 300x200"""
    try:
        img = PILImage.open(image_field.path)
        img = img.convert('RGB')
        img.thumbnail((width, height), PILImage.LANCZOS)
        # Center crop
        if img.width != width or img.height != height:
            left = (img.width - min(img.width, width)) // 2
            top = (img.height - min(img.height, height)) // 2
            right = left + min(img.width, width)
            bottom = top + min(img.height, height)
            img = img.crop((left, top, right, bottom))
        img.save(image_field.path, quality=85, optimize=True)
    except Exception:
        pass


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ['name', 'description', 'price', 'category', 'image', 'is_active']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'Название товара'}),
            'description': forms.Textarea(attrs={'class': 'form-textarea', 'rows': 3, 'placeholder': 'Описание товара'}),
            'price': forms.NumberInput(attrs={'class': 'form-input', 'placeholder': '0.00', 'step': '0.01', 'min': '0'}),
            'category': forms.Select(attrs={'class': 'form-select'}),
            'image': forms.FileInput(attrs={'class': 'form-file', 'accept': 'image/*'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-checkbox'}),
        }
        labels = {
            'name': 'Название',
            'description': 'Описание',
            'price': 'Цена (₽)',
            'category': 'Категория',
            'image': 'Изображение',
            'is_active': 'Активен',
        }

    def clean_price(self):
        price = self.cleaned_data.get('price')
        if price is not None and price < 0:
            raise forms.ValidationError('Цена не может быть отрицательной')
        return price

    def clean_name(self):
        name = self.cleaned_data.get('name', '').strip()
        if not name:
            raise forms.ValidationError('Название обязательно')
        return name

    def save(self, commit=True):
        instance = super().save(commit=False)
        # Delete old image if replaced
        if self.instance.pk and 'image' in self.changed_data:
            try:
                old = Product.objects.get(pk=self.instance.pk)
                if old.image and os.path.isfile(old.image.path):
                    os.remove(old.image.path)
            except Exception:
                pass
        if commit:
            instance.save()
            if instance.image:
                resize_image(instance.image)
        return instance


class ClientForm(forms.ModelForm):
    class Meta:
        model = Client
        fields = ['name', 'client_type', 'phone', 'email', 'address', 'notes']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'ФИО или наименование организации'}),
            'client_type': forms.Select(attrs={'class': 'form-select'}),
            'phone': forms.TextInput(attrs={'class': 'form-input', 'placeholder': '+7 (000) 000-00-00'}),
            'email': forms.EmailInput(attrs={'class': 'form-input', 'placeholder': 'email@example.ru'}),
            'address': forms.Textarea(attrs={'class': 'form-textarea', 'rows': 2, 'placeholder': 'Адрес доставки'}),
            'notes': forms.Textarea(attrs={'class': 'form-textarea', 'rows': 2, 'placeholder': 'Дополнительные сведения'}),
        }
        labels = {
            'name': 'ФИО / Наименование',
            'client_type': 'Тип клиента',
            'phone': 'Телефон',
            'email': 'Email',
            'address': 'Адрес',
            'notes': 'Примечания',
        }

    def clean_name(self):
        name = self.cleaned_data.get('name', '').strip()
        if not name:
            raise forms.ValidationError('Имя клиента обязательно')
        return name


class OrderForm(forms.ModelForm):
    class Meta:
        model = Order
        fields = ['user', 'client', 'status', 'comment']
        widgets = {
            'user': forms.Select(attrs={'class': 'form-select'}),
            'client': forms.Select(attrs={'class': 'form-select'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
            'comment': forms.Textarea(attrs={'class': 'form-textarea', 'rows': 3, 'placeholder': 'Комментарий к заказу'}),
        }
        labels = {
            'user': 'Оператор',
            'client': 'Клиент',
            'status': 'Статус',
            'comment': 'Комментарий',
        }


class OrderItemForm(forms.ModelForm):
    class Meta:
        model = OrderItem
        fields = ['product', 'quantity']
        widgets = {
            'product': forms.Select(attrs={'class': 'form-select'}),
            'quantity': forms.NumberInput(attrs={'class': 'form-input', 'min': 1}),
        }
        labels = {
            'product': 'Товар',
            'quantity': 'Количество',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['product'].queryset = Product.objects.filter(is_active=True, delete_date__isnull=True)
