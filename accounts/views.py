from django.conf import settings
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from orders.payment_services import can_start_payment

from .forms import RegisterForm


def register(request):
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('accounts:profile')
    else:
        form = RegisterForm()
    return render(request, 'accounts/register.html', {
        'form': form, 'meta_title': 'Регистрация — Dav Doner Club',
    })


@login_required
def profile(request):
    orders = request.user.orders.prefetch_related('items').all()
    for order in orders:
        order.can_start_payment = can_start_payment(order)
    return render(request, 'accounts/profile.html', {
        'orders': orders,
        'online_payment_enabled': bool(settings.PAYMENT_GATEWAY),
        'meta_title': 'Личный кабинет — Dav Doner Club',
    })
