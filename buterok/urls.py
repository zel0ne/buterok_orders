from django.contrib import admin
from django.urls import path
from catalog import views
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic import RedirectView

urlpatterns = [
    path('admin/', admin.site.urls),
    # Root redirect
    path('', RedirectView.as_view(url='/dashboard/', permanent=False)),
    # Auth
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('register/', views.register_view, name='register'),
    # Dashboard
    path('dashboard/', views.dashboard_view, name='dashboard'),
    # Catalog
    path('catalog/', views.catalog_view, name='catalog'),
    path('catalog/product/<int:pk>/', views.product_detail, name='product_detail'),
    path('catalog/product/add/', views.product_create, name='product_create'),
    path('catalog/product/<int:pk>/edit/', views.product_edit, name='product_edit'),
    path('catalog/product/<int:pk>/delete/', views.product_delete, name='product_delete'),
    path('catalog/product/<int:pk>/restore/', views.product_restore, name='product_restore'),
    path('catalog/product/<int:product_pk>/add-to-order/', views.add_to_order, name='add_to_order'),
    path('catalog/deleted/', views.deleted_products, name='deleted_products'),
    # Clients
    path('clients/', views.clients_view, name='clients'),
    path('clients/add/', views.client_create, name='client_create'),
    path('clients/<int:pk>/edit/', views.client_edit, name='client_edit'),
    path('clients/<int:pk>/delete/', views.client_delete, name='client_delete'),
    path('clients/<int:pk>/restore/', views.client_restore, name='client_restore'),
    path('clients/deleted/', views.deleted_clients, name='deleted_clients'),
    # Orders
    path('orders/', views.orders_view, name='orders'),
    path('orders/<int:pk>/', views.order_detail, name='order_detail'),
    path('orders/create/', views.order_create, name='order_create'),
    path('orders/<int:pk>/edit/', views.order_edit, name='order_edit'),
    path('orders/<int:pk>/delete/', views.order_delete, name='order_delete'),
    path('orders/<int:pk>/restore/', views.order_restore, name='order_restore'),
    path('orders/<int:pk>/status/', views.order_status_change, name='order_status_change'),
    path('orders/deleted/', views.deleted_orders, name='deleted_orders'),
    # Statistics
    path('statistics/', views.statistics_view, name='statistics'),
]
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
