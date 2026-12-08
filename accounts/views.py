from django.contrib import messages
from django.conf import settings
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LogoutView
from django.core.paginator import Paginator
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods

from orders.payment_services import can_start_payment

from .forms import ProfileForm, RegisterForm


@require_http_methods(['GET', 'POST'])
def register(request):
    checkout_url = reverse('orders:checkout')
    return_to_checkout = request.POST.get('next', request.GET.get('next')) == checkout_url
    next_url = checkout_url if return_to_checkout else ''
    if request.user.is_authenticated:
        return redirect(next_url or 'accounts:profile')
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect(next_url or 'accounts:profile')
    else:
        form = RegisterForm()
    return render(request, 'accounts/register.html', {
        'form': form, 'next': next_url, 'meta_title': 'Регистрация — Dav Doner Club',
    })


class CustomerLogoutView(LogoutView):
    def post(self, request, *args, **kwargs):
        cart = request.session.get(settings.CART_SESSION_KEY)
        response = super().post(request, *args, **kwargs)
        if cart:
            request.session[settings.CART_SESSION_KEY] = cart
        return response


@never_cache
@login_required
@require_http_methods(['GET', 'POST'])
def profile(request):
    user = request.user
    if request.method == 'POST':
        form = ProfileForm(request.POST)
        if form.is_valid():
            form.save(user)
            messages.success(request, 'Контактные данные сохранены.')
            return redirect('accounts:profile')
    else:
        profile_data = getattr(user, 'profile', None)
        form = ProfileForm(initial={
            'first_name': user.first_name,
            'email': user.email,
            'phone': profile_data.phone if profile_data else '',
            'default_address': profile_data.default_address if profile_data else '',
        })

    orders = user.orders.prefetch_related('items').order_by('-created_at', '-pk')
    order_page = Paginator(orders, 8).get_page(request.GET.get('page'))
    for order in order_page:
        order.can_start_payment = can_start_payment(order)
    return render(request, 'accounts/profile.html', {
        'form': form,
        'order_page': order_page,
        'meta_title': 'Личный кабинет — Dav Doner Club',
    })
