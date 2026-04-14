from django.contrib import admin
from .models import Role, User, Category, Product, Client, Order, OrderItem


@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    list_display = ['name', 'get_name_display']


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ['login', 'email', 'role', 'is_active', 'date_joined']
    list_filter = ['role', 'is_active']
    search_fields = ['login', 'email']


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'get_name_display']


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['name', 'category', 'price', 'is_active', 'delete_date']
    list_filter = ['category', 'is_active']
    search_fields = ['name']


@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    list_display = ['name', 'client_type', 'phone', 'email', 'delete_date']
    list_filter = ['client_type']
    search_fields = ['name', 'phone', 'email']


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ['pk', 'user', 'client', 'status', 'total_price', 'created_at', 'delete_date']
    list_filter = ['status']
    inlines = [OrderItemInline]
