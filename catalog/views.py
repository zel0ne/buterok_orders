from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q, Count, Sum
from django.http import HttpResponseForbidden, JsonResponse
from django.forms import inlineformset_factory
from django.utils import timezone
import os
from datetime import timedelta
from io import BytesIO
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import base64
from .models import User, Role, Product, Category, Order, OrderItem, Client
from .forms import LoginForm, RegisterForm, ProductForm, OrderForm, OrderItemForm, ClientForm


# ─────────────── AUTH ───────────────

def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            user = form.cleaned_data.get('user')
            if user:
                login(request, user)
                user.last_login_at = timezone.now()
                user.save(update_fields=['last_login_at'])
                return redirect('dashboard')
    else:
        form = LoginForm()
    return render(request, 'catalog/login.html', {'form': form})


def logout_view(request):
    logout(request)
    return redirect('login')


def register_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    form = RegisterForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        login(request, user)
        return redirect('dashboard')
    return render(request, 'catalog/register.html', {'form': form})


# ─────────────── DASHBOARD ───────────────

def dashboard_view(request):
    try:
        total_products = Product.objects.filter(delete_date__isnull=True, is_active=True).count()
        total_clients = Client.objects.filter(delete_date__isnull=True).count()
        total_orders = Order.objects.filter(delete_date__isnull=True).count()
        orders_today = Order.objects.filter(
            delete_date__isnull=True,
            created_at__date=timezone.now().date()
        ).count()
        revenue = Order.objects.filter(
            delete_date__isnull=True, status=Order.STATUS_DONE
        ).aggregate(total=Sum('total_price'))['total'] or 0
        orders_new = Order.objects.filter(delete_date__isnull=True, status=Order.STATUS_NEW).count()
        orders_processing = Order.objects.filter(delete_date__isnull=True, status=Order.STATUS_PROCESSING).count()
        recent_orders = Order.objects.filter(delete_date__isnull=True).select_related('user', 'client').order_by('-created_at')[:5]
    except Exception:
        total_products = total_clients = total_orders = orders_today = 0
        revenue = orders_new = orders_processing = 0
        recent_orders = []

    ctx = {
        'total_products': total_products,
        'total_clients': total_clients,
        'total_orders': total_orders,
        'orders_today': orders_today,
        'revenue': revenue,
        'orders_new': orders_new,
        'orders_processing': orders_processing,
        'recent_orders': recent_orders,
    }
    return render(request, 'catalog/dashboard.html', ctx)


# ─────────────── CATALOG ───────────────

def catalog_view(request):
    try:
        products = Product.objects.filter(is_active=True, delete_date__isnull=True).select_related('category')

        query = request.GET.get('q', '').strip()
        if query:
            products = products.filter(
                Q(name__icontains=query) | Q(description__icontains=query)
            )

        cat_id = request.GET.get('category', '')
        if cat_id:
            try:
                products = products.filter(category__id=int(cat_id))
            except (ValueError, TypeError):
                pass

        sort = request.GET.get('sort', '')
        if sort == 'price_asc':
            products = products.order_by('price')
        elif sort == 'price_desc':
            products = products.order_by('-price')
        elif sort == 'name':
            products = products.order_by('name')
        else:
            products = products.order_by('-created_at')

        categories = Category.objects.all()
    except Exception:
        products = []
        categories = []
        query = ''
        cat_id = ''
        sort = ''

    ctx = {
        'products': products,
        'categories': categories,
        'query': query,
        'selected_cat': cat_id,
        'sort': sort,
    }
    return render(request, 'catalog/catalog.html', ctx)


def product_detail(request, pk):
    try:
        product = get_object_or_404(Product, pk=pk, is_active=True, delete_date__isnull=True)
    except Exception:
        return redirect('catalog')
    return render(request, 'catalog/product_detail.html', {'product': product})


@login_required
def product_create(request):
    if not request.user.is_manager():
        return HttpResponseForbidden()
    form = ProductForm(request.POST or None, request.FILES or None)
    if request.method == 'POST' and form.is_valid():
        try:
            form.save()
            messages.success(request, 'Товар успешно добавлен!')
            return redirect('catalog')
        except Exception as e:
            messages.error(request, f'Ошибка при сохранении: {e}')
    return render(request, 'catalog/product_form.html', {'form': form, 'title': 'Добавить товар'})


@login_required
def product_edit(request, pk):
    if not request.user.is_manager():
        return HttpResponseForbidden()
    try:
        product = get_object_or_404(Product, pk=pk, delete_date__isnull=True)
        form = ProductForm(request.POST or None, request.FILES or None, instance=product)
        if request.method == 'POST' and form.is_valid():
            form.save()
            messages.success(request, 'Товар обновлён!')
            return redirect('catalog')
    except Exception as e:
        messages.error(request, f'Ошибка: {e}')
        return redirect('catalog')
    return render(request, 'catalog/product_form.html', {
        'form': form, 'title': 'Редактировать товар', 'product': product, 'is_edit': True
    })


@login_required
def product_delete(request, pk):
    try:
        product = get_object_or_404(Product, pk=pk)
        if request.user.is_admin():
            if request.method == 'POST':
                action = request.POST.get('action', 'soft')
                if action == 'hard':
                    if product.image and os.path.isfile(product.image.path):
                        os.remove(product.image.path)
                    product.delete()
                    messages.success(request, f'Товар «{product.name}» окончательно удалён')
                else:
                    product.soft_delete()
                    messages.success(request, f'Товар «{product.name}» удалён')
                return redirect('catalog')
        elif request.user.is_manager():
            if request.method == 'POST':
                product.soft_delete()
                messages.success(request, f'Товар «{product.name}» удалён')
                return redirect('catalog')
        else:
            return HttpResponseForbidden()
    except Exception as e:
        messages.error(request, f'Ошибка: {e}')
        return redirect('catalog')
    return render(request, 'catalog/product_confirm_delete.html', {
        'product': product, 'is_admin': request.user.is_admin()
    })


@login_required
def product_restore(request, pk):
    if not request.user.is_admin():
        return HttpResponseForbidden()
    try:
        product = get_object_or_404(Product, pk=pk)
        product.restore()
        messages.success(request, f'Товар «{product.name}» восстановлен')
    except Exception as e:
        messages.error(request, f'Ошибка: {e}')
    return redirect('deleted_products')


@login_required
def deleted_products(request):
    if not request.user.is_admin():
        return HttpResponseForbidden()
    try:
        products = Product.objects.filter(delete_date__isnull=False).select_related('category').order_by('-delete_date')
        query = request.GET.get('q', '').strip()
        if query:
            products = products.filter(Q(name__icontains=query))
        sort = request.GET.get('sort', '')
        if sort == 'name':
            products = products.order_by('name')
        elif sort == 'date':
            products = products.order_by('-delete_date')
    except Exception:
        products = []
        query = ''
        sort = ''
    return render(request, 'catalog/deleted_products.html', {
        'products': products, 'query': request.GET.get('q', ''), 'sort': sort
    })


# ─────────────── CLIENTS ───────────────

@login_required
def clients_view(request):
    if not request.user.is_manager():
        return HttpResponseForbidden()
    try:
        clients = Client.objects.filter(delete_date__isnull=True)
        query = request.GET.get('q', '').strip()
        if query:
            clients = clients.filter(
                Q(name__icontains=query) | Q(phone__icontains=query) | Q(email__icontains=query)
            )
        type_filter = request.GET.get('type', '')
        if type_filter:
            clients = clients.filter(client_type=type_filter)
        sort = request.GET.get('sort', 'name')
        if sort == 'name':
            clients = clients.order_by('name')
        elif sort == 'date':
            clients = clients.order_by('-created_at')
        else:
            clients = clients.order_by('name')
    except Exception:
        clients = []
        query = ''
        type_filter = ''
        sort = 'name'
    return render(request, 'catalog/clients.html', {
        'clients': clients,
        'query': request.GET.get('q', ''),
        'type_filter': type_filter,
        'sort': sort,
        'type_choices': Client.CLIENT_TYPE_CHOICES,
    })


@login_required
def client_create(request):
    if not request.user.is_manager():
        return HttpResponseForbidden()
    form = ClientForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        try:
            form.save()
            messages.success(request, 'Клиент успешно добавлен!')
            return redirect('clients')
        except Exception as e:
            messages.error(request, f'Ошибка: {e}')
    return render(request, 'catalog/client_form.html', {'form': form, 'title': 'Добавить клиента'})


@login_required
def client_edit(request, pk):
    if not request.user.is_manager():
        return HttpResponseForbidden()
    try:
        client = get_object_or_404(Client, pk=pk, delete_date__isnull=True)
        form = ClientForm(request.POST or None, instance=client)
        if request.method == 'POST' and form.is_valid():
            form.save()
            messages.success(request, 'Данные клиента обновлены!')
            return redirect('clients')
    except Exception as e:
        messages.error(request, f'Ошибка: {e}')
        return redirect('clients')
    return render(request, 'catalog/client_form.html', {
        'form': form, 'title': 'Редактировать клиента', 'client': client, 'is_edit': True
    })


@login_required
def client_delete(request, pk):
    try:
        client = get_object_or_404(Client, pk=pk)
        if request.user.is_admin():
            if request.method == 'POST':
                action = request.POST.get('action', 'soft')
                if action == 'hard':
                    client.delete()
                    messages.success(request, f'Клиент «{client.name}» окончательно удалён')
                else:
                    client.soft_delete()
                    messages.success(request, f'Клиент «{client.name}» удалён')
                return redirect('clients')
        elif request.user.is_manager():
            if request.method == 'POST':
                client.soft_delete()
                messages.success(request, f'Клиент «{client.name}» удалён')
                return redirect('clients')
        else:
            return HttpResponseForbidden()
    except Exception as e:
        messages.error(request, f'Ошибка: {e}')
        return redirect('clients')
    return render(request, 'catalog/client_confirm_delete.html', {
        'client': client, 'is_admin': request.user.is_admin()
    })


@login_required
def client_restore(request, pk):
    if not request.user.is_admin():
        return HttpResponseForbidden()
    try:
        client = get_object_or_404(Client, pk=pk)
        client.restore()
        messages.success(request, f'Клиент «{client.name}» восстановлен')
    except Exception as e:
        messages.error(request, f'Ошибка: {e}')
    return redirect('deleted_clients')


@login_required
def deleted_clients(request):
    if not request.user.is_admin():
        return HttpResponseForbidden()
    try:
        clients = Client.objects.filter(delete_date__isnull=False).order_by('-delete_date')
        query = request.GET.get('q', '').strip()
        if query:
            clients = clients.filter(Q(name__icontains=query))
    except Exception:
        clients = []
        query = ''
    return render(request, 'catalog/deleted_clients.html', {
        'clients': clients, 'query': request.GET.get('q', '')
    })


# ─────────────── ORDERS ───────────────

@login_required
def orders_view(request):
    try:
        user = request.user
        if user.is_admin():
            orders = Order.objects.filter(delete_date__isnull=True).select_related('user', 'client').prefetch_related('items__product')
        else:
            orders = Order.objects.filter(user=user, delete_date__isnull=True).prefetch_related('items__product')

        status_filter = request.GET.get('status', '')
        if status_filter:
            orders = orders.filter(status=status_filter)

        query = request.GET.get('q', '').strip()
        if query:
            orders = orders.filter(
                Q(user__login__icontains=query) |
                Q(client__name__icontains=query) |
                Q(comment__icontains=query) |
                Q(pk__icontains=query)
            )

        sort = request.GET.get('sort', '')
        if sort == 'price_asc':
            orders = orders.order_by('total_price')
        elif sort == 'price_desc':
            orders = orders.order_by('-total_price')
        elif sort == 'date_asc':
            orders = orders.order_by('created_at')
        else:
            orders = orders.order_by('-created_at')
    except Exception:
        orders = []
        status_filter = ''
        query = ''
        sort = ''

    ctx = {
        'orders': orders,
        'status_choices': Order.STATUS_CHOICES,
        'selected_status': status_filter,
        'query': request.GET.get('q', ''),
        'sort': sort,
    }
    return render(request, 'catalog/orders.html', ctx)


@login_required
def order_detail(request, pk):
    try:
        user = request.user
        if user.is_admin():
            order = get_object_or_404(Order, pk=pk)
        else:
            order = get_object_or_404(Order, pk=pk, user=user, delete_date__isnull=True)
    except Exception:
        return redirect('orders')
    return render(request, 'catalog/order_detail.html', {'order': order})


OrderItemFormSet = inlineformset_factory(
    Order, OrderItem,
    form=OrderItemForm,
    extra=1,
    can_delete=True,
    fields=['product', 'quantity'],
)


@login_required
def order_create(request):
    try:
        form = OrderForm(request.POST or None)
        if not request.user.is_admin():
            form.fields['user'].queryset = User.objects.filter(pk=request.user.pk)
            form.initial['user'] = request.user
        if request.method == 'POST':
            formset = OrderItemFormSet(request.POST, prefix='items')
            if form.is_valid() and formset.is_valid():
                order = form.save(commit=False)
                if not request.user.is_admin():
                    order.user = request.user
                order.save()
                instances = formset.save(commit=False)
                for item in instances:
                    item.order = order
                    item.price_at_order = item.product.price
                    item.save()
                order.recalculate_total()
                messages.success(request, f'Заказ #{order.pk} создан!')
                return redirect('orders')
        else:
            formset = OrderItemFormSet(prefix='items')
    except Exception as e:
        messages.error(request, f'Ошибка создания заказа: {e}')
        return redirect('orders')

    return render(request, 'catalog/order_form.html', {
        'form': form, 'formset': formset, 'title': 'Новый заказ',
    })


@login_required
def order_edit(request, pk):
    if not request.user.is_admin():
        return HttpResponseForbidden()
    try:
        order = get_object_or_404(Order, pk=pk, delete_date__isnull=True)
        form = OrderForm(request.POST or None, instance=order)
        formset = OrderItemFormSet(request.POST or None, instance=order, prefix='items')
        if request.method == 'POST' and form.is_valid() and formset.is_valid():
            form.save()
            items = formset.save(commit=False)
            for item in items:
                item.order = order
                if not item.price_at_order:
                    item.price_at_order = item.product.price
                item.save()
            for deleted in formset.deleted_objects:
                deleted.delete()
            order.recalculate_total()
            messages.success(request, 'Заказ обновлён!')
            return redirect('orders')
    except Exception as e:
        messages.error(request, f'Ошибка: {e}')
        return redirect('orders')
    return render(request, 'catalog/order_form.html', {
        'form': form, 'formset': formset,
        'title': f'Редактировать заказ #{order.pk}', 'order': order, 'is_edit': True,
    })


@login_required
def order_delete(request, pk):
    try:
        order = get_object_or_404(Order, pk=pk)
        if request.user.is_admin():
            if request.method == 'POST':
                action = request.POST.get('action', 'soft')
                if action == 'hard':
                    order.delete()
                    messages.success(request, f'Заказ #{pk} окончательно удалён')
                else:
                    order.soft_delete()
                    messages.success(request, f'Заказ #{pk} удалён')
                return redirect('orders')
        elif request.user.is_manager():
            if request.method == 'POST':
                order.soft_delete()
                messages.success(request, f'Заказ #{pk} удалён')
                return redirect('orders')
        else:
            return HttpResponseForbidden()
    except Exception as e:
        messages.error(request, f'Ошибка: {e}')
        return redirect('orders')
    return render(request, 'catalog/order_confirm_delete.html', {
        'order': order, 'is_admin': request.user.is_admin()
    })


@login_required
def order_restore(request, pk):
    if not request.user.is_admin():
        return HttpResponseForbidden()
    try:
        order = get_object_or_404(Order, pk=pk)
        order.restore()
        messages.success(request, f'Заказ #{pk} восстановлен')
    except Exception as e:
        messages.error(request, f'Ошибка: {e}')
    return redirect('deleted_orders')


@login_required
def deleted_orders(request):
    if not request.user.is_admin():
        return HttpResponseForbidden()
    try:
        orders = Order.objects.filter(delete_date__isnull=False).select_related('user', 'client').order_by('-delete_date')
        status_filter = request.GET.get('status', '')
        if status_filter:
            orders = orders.filter(status=status_filter)
        query = request.GET.get('q', '').strip()
        if query:
            orders = orders.filter(Q(user__login__icontains=query) | Q(pk__icontains=query))
    except Exception:
        orders = []
        status_filter = ''
        query = ''
    return render(request, 'catalog/deleted_orders.html', {
        'orders': orders, 'status_choices': Order.STATUS_CHOICES,
        'selected_status': status_filter, 'query': request.GET.get('q', ''),
    })


@login_required
def order_status_change(request, pk):
    if not request.user.is_manager():
        return HttpResponseForbidden()
    try:
        order = get_object_or_404(Order, pk=pk, delete_date__isnull=True)
        new_status = request.POST.get('status')
        if new_status in dict(Order.STATUS_CHOICES):
            order.status = new_status
            order.save(update_fields=['status'])
            messages.success(request, f'Статус заказа #{pk} изменён')
    except Exception as e:
        messages.error(request, f'Ошибка: {e}')
    return redirect('order_detail', pk=pk)


@login_required
def add_to_order(request, product_pk):
    try:
        product = get_object_or_404(Product, pk=product_pk, is_active=True, delete_date__isnull=True)
        order, created = Order.objects.get_or_create(
            user=request.user,
            status=Order.STATUS_NEW,
            delete_date__isnull=True,
            defaults={'total_price': 0}
        )
        item, item_created = OrderItem.objects.get_or_create(
            order=order, product=product,
            defaults={'price_at_order': product.price, 'quantity': 1}
        )
        if not item_created:
            item.quantity += 1
            item.save()
        order.recalculate_total()
        messages.success(request, f'«{product.name}» добавлен в заказ!')
    except Exception as e:
        messages.error(request, f'Ошибка: {e}')
    return redirect('catalog')


# ─────────────── STATISTICS ───────────────

def _make_chart(fig):
    buf = BytesIO()
    fig.savefig(buf, format='png', bbox_inches='tight', dpi=100, facecolor='white')
    buf.seek(0)
    data = base64.b64encode(buf.read()).decode('utf-8')
    plt.close(fig)
    return data


@login_required
def statistics_view(request):
    if not request.user.is_manager():
        return HttpResponseForbidden()

    period = request.GET.get('period', '30')
    try:
        days = int(period)
    except ValueError:
        days = 30

    since = timezone.now() - timedelta(days=days)

    # ── Chart 1: Orders by status ──
    try:
        status_data = (
            Order.objects.filter(delete_date__isnull=True)
            .values('status')
            .annotate(cnt=Count('id'))
            .order_by('status')
        )
        status_labels = [dict(Order.STATUS_CHOICES).get(d['status'], d['status']) for d in status_data]
        status_counts = [d['cnt'] for d in status_data]

        fig1, ax1 = plt.subplots(figsize=(5, 4))
        colors_pie = ['#3b82f6', '#f59e0b', '#10b981', '#ef4444']
        if status_counts:
            ax1.pie(status_counts, labels=status_labels, autopct='%1.1f%%',
                    colors=colors_pie[:len(status_labels)], startangle=90,
                    textprops={'fontsize': 10})
        ax1.set_title('Заказы по статусам', fontsize=12, fontweight='bold')
        chart1 = _make_chart(fig1)
    except Exception:
        chart1 = None

    # ── Chart 2: Orders per day last N days ──
    try:
        from django.db.models.functions import TruncDate
        daily = (
            Order.objects.filter(delete_date__isnull=True, created_at__gte=since)
            .annotate(day=TruncDate('created_at'))
            .values('day')
            .annotate(cnt=Count('id'))
            .order_by('day')
        )
        days_list = [d['day'].strftime('%d.%m') for d in daily]
        counts_list = [d['cnt'] for d in daily]

        fig2, ax2 = plt.subplots(figsize=(7, 4))
        if days_list:
            ax2.bar(days_list, counts_list, color='#3b82f6', edgecolor='white', linewidth=0.5)
            ax2.yaxis.set_major_locator(ticker.MaxNLocator(integer=True))
            if len(days_list) > 10:
                ax2.set_xticks(ax2.get_xticks()[::max(1, len(days_list)//10)])
            plt.xticks(rotation=45, ha='right', fontsize=8)
        else:
            ax2.text(0.5, 0.5, 'Нет данных за период', ha='center', va='center', transform=ax2.transAxes)
        ax2.set_title(f'Заказы за последние {days} дней', fontsize=12, fontweight='bold')
        ax2.set_ylabel('Количество заказов')
        ax2.grid(axis='y', alpha=0.3)
        fig2.tight_layout()
        chart2 = _make_chart(fig2)
    except Exception:
        chart2 = None

    # ── Chart 3: Revenue by category ──
    try:
        cat_revenue = (
            OrderItem.objects
            .filter(order__delete_date__isnull=True, order__status=Order.STATUS_DONE)
            .select_related('product__category')
            .values('product__category__name')
            .annotate(total=Sum('price_at_order'))
            .order_by('-total')
        )
        cat_labels = []
        cat_totals = []
        cat_display = dict(Category.CATEGORY_CHOICES)
        for d in cat_revenue:
            raw = d['product__category__name']
            cat_labels.append(cat_display.get(raw, raw or 'Без категории'))
            cat_totals.append(float(d['total'] or 0))

        fig3, ax3 = plt.subplots(figsize=(6, 4))
        if cat_labels:
            bars = ax3.barh(cat_labels, cat_totals, color='#10b981', edgecolor='white')
            ax3.bar_label(bars, fmt='%.0f ₽', padding=4, fontsize=9)
        else:
            ax3.text(0.5, 0.5, 'Нет выполненных заказов', ha='center', va='center', transform=ax3.transAxes)
        ax3.set_title('Выручка по категориям (выполненные)', fontsize=12, fontweight='bold')
        ax3.set_xlabel('Сумма, ₽')
        ax3.grid(axis='x', alpha=0.3)
        fig3.tight_layout()
        chart3 = _make_chart(fig3)
    except Exception:
        chart3 = None

    # ── Chart 4: Top products ──
    try:
        top_products = (
            OrderItem.objects
            .filter(order__delete_date__isnull=True)
            .values('product__name')
            .annotate(qty=Sum('quantity'))
            .order_by('-qty')[:8]
        )
        tp_names = [d['product__name'] for d in top_products]
        tp_qty = [d['qty'] for d in top_products]

        fig4, ax4 = plt.subplots(figsize=(6, 4))
        if tp_names:
            bars = ax4.barh(tp_names[::-1], tp_qty[::-1], color='#f59e0b', edgecolor='white')
            ax4.bar_label(bars, fmt='%d шт.', padding=4, fontsize=9)
            ax4.yaxis.tick_left()
        else:
            ax4.text(0.5, 0.5, 'Нет данных', ha='center', va='center', transform=ax4.transAxes)
        ax4.set_title('Топ-8 товаров по заказам', fontsize=12, fontweight='bold')
        ax4.set_xlabel('Количество, шт.')
        ax4.grid(axis='x', alpha=0.3)
        fig4.tight_layout()
        chart4 = _make_chart(fig4)
    except Exception:
        chart4 = None

    # Summary stats
    try:
        total_revenue = Order.objects.filter(
            delete_date__isnull=True, status=Order.STATUS_DONE
        ).aggregate(t=Sum('total_price'))['t'] or 0
        orders_period = Order.objects.filter(delete_date__isnull=True, created_at__gte=since).count()
        new_clients = Client.objects.filter(delete_date__isnull=True, created_at__gte=since).count()
    except Exception:
        total_revenue = orders_period = new_clients = 0

    return render(request, 'catalog/statistics.html', {
        'chart1': chart1, 'chart2': chart2, 'chart3': chart3, 'chart4': chart4,
        'period': period, 'period_days': days,
        'total_revenue': total_revenue,
        'orders_period': orders_period,
        'new_clients': new_clients,
    })
