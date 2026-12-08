from django import forms
from django.contrib import admin
from django.core.exceptions import ValidationError
from django.utils.html import format_html

from .models import DeliverySettings, Order, OrderItem, PaymentAttempt

STATUS_COLORS = {
    'new': '#2f6fed',
    'confirmed': '#9a6bd1',
    'cooking': '#d9531e',
    'on_the_way': '#c98a12',
    'completed': '#2e8b4f',
    'cancelled': '#999999',
}


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ('product', 'product_name', 'unit_price', 'quantity', 'addons_snapshot', 'line_total')
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


class PaymentAttemptInline(admin.TabularInline):
    model = PaymentAttempt
    extra = 0
    readonly_fields = (
        'provider', 'idempotency_key', 'provider_payment_id', 'payment_url',
        'amount', 'currency', 'status', 'creation_status', 'created_at', 'updated_at',
    )
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


class OrderAdminForm(forms.ModelForm):
    def clean_status(self):
        status = self.cleaned_data['status']
        if (
            self.instance.payment_method == Order.PaymentMethod.ONLINE
            and status in {Order.Status.COOKING, Order.Status.ON_THE_WAY, Order.Status.COMPLETED}
            and status != self.instance.status
            and self.instance.payment_status != Order.PaymentStatus.PAID
        ):
            raise ValidationError('Дождитесь подтверждения оплаты банком, прежде чем передавать заказ в готовку или выдачу.')
        return status

    def clean_payment_status(self):
        payment_status = self.cleaned_data['payment_status']
        if (
            self.instance.pk
            and self.instance.payment_method != Order.PaymentMethod.ONLINE
            and payment_status not in {
                Order.PaymentStatus.PENDING,
                Order.PaymentStatus.PAID,
            }
        ):
            raise ValidationError('Для оплаты при получении можно выбрать только «Ожидает оплаты» или «Оплачен».')
        return payment_status

    class Meta:
        model = Order
        fields = '__all__'


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    form = OrderAdminForm
    list_display = (
        'id', 'created_at', 'customer_name', 'phone', 'delivery_type_display',
        'total', 'status_badge', 'payment_status',
    )
    list_filter = ('status', 'delivery_type', 'payment_method', 'payment_status', 'created_at')
    search_fields = ('customer_name', 'phone', 'address', 'id')
    date_hierarchy = 'created_at'
    readonly_fields = (
        'user', 'customer_name', 'customer_email', 'phone', 'delivery_type', 'address', 'distance_km',
        'comment', 'preferred_time', 'items_total', 'delivery_cost', 'total',
        'payment_method', 'payment_status', 'created_at', 'updated_at',
    )
    fields = (
        'user',
        ('customer_name', 'customer_email', 'phone'),
        ('delivery_type', 'address', 'distance_km'),
        ('comment', 'preferred_time'),
        ('items_total', 'delivery_cost', 'total'),
        'status',
        ('payment_method', 'payment_status'),
        ('created_at', 'updated_at'),
    )
    inlines = [OrderItemInline, PaymentAttemptInline]
    list_per_page = 40

    def get_readonly_fields(self, request, obj=None):
        readonly_fields = super().get_readonly_fields(request, obj)
        if obj and obj.payment_method != Order.PaymentMethod.ONLINE:
            return tuple(field for field in readonly_fields if field != 'payment_status')
        return readonly_fields

    def get_queryset(self, request):
        queryset = super().get_queryset(request)
        if request.method == 'POST' and request.resolver_match.url_name == 'orders_order_change':
            return queryset.select_for_update()
        return queryset

    def save_model(self, request, obj, form, change):
        if form.changed_data:
            obj.save(update_fields=[*form.changed_data, 'updated_at'])

    @admin.display(description='Получение')
    def delivery_type_display(self, obj):
        return obj.get_delivery_type_display()

    @admin.display(description='Статус')
    def status_badge(self, obj):
        color = STATUS_COLORS.get(obj.status, '#555')
        return format_html(
            '<span style="background:{}22;color:{};padding:3px 10px;border-radius:999px;'
            'font-size:12px;font-weight:600;">{}</span>',
            color, color, obj.get_status_display(),
        )

    def has_add_permission(self, request):
        return False


@admin.register(DeliverySettings)
class DeliverySettingsAdmin(admin.ModelAdmin):
    fieldsets = (
        ('Адрес и геопозиция кафе', {
            'fields': ('cafe_address', ('cafe_lat', 'cafe_lon')),
        }),
        ('Условия доставки', {
            'fields': (
                'delivery_radius_km', 'min_order_amount',
                'free_delivery_threshold', 'paid_delivery_cost',
            ),
        }),
        ('Режим работы', {'fields': ('work_hours',)}),
        ('Оформление заказа', {
            'fields': ('preferred_time_enabled',),
        }),
    )

    def has_add_permission(self, request):
        return not DeliverySettings.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False

    def changelist_view(self, request, extra_context=None):
        obj = DeliverySettings.load()
        from django.shortcuts import redirect
        return redirect('admin:orders_deliverysettings_change', obj.pk)
