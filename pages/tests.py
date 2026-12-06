from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse

from menu.models import Category, Product
from orders.models import DeliverySettings, Order

from .models import Benefit, HeroBanner, SiteSettings


class HomeAdminContentTests(TestCase):
    def setUp(self):
        self.settings = SiteSettings.objects.create(
            site_name='Кафе у дома',
            tagline='Свежая еда каждый день',
            phone='+7 900 000-00-00',
            footer_text='Готовим после заказа',
            seo_default_title='Главная для проверки',
            seo_default_description='Описание главной страницы',
        )
        self.banner = HeroBanner.objects.create(
            title='Заголовок баннера',
            subtitle='Текст баннера',
            badge_text='Готовим свежим',
            image='banners/test.jpg',
            cta_text='Открыть каталог',
            cta_link='/menu/?source=banner',
        )
        Benefit.objects.create(
            icon='🌿',
            title='Свежие продукты',
            subtitle='Каждый день',
        )
        Category.objects.create(
            name='Донеры',
            slug='doners',
            icon='🌯',
            show_on_home=True,
        )
        category = Category.objects.get(slug='doners')
        Product.objects.create(
            category=category,
            name='Фирменный донер',
            slug='signature-doner',
            price='500.00',
            is_popular=True,
        )
        delivery = DeliverySettings.load()
        delivery.cafe_address = 'Тестовый адрес'
        delivery.work_hours = 'Ежедневно'
        delivery.save()

    def test_homepage_renders_admin_managed_brand_banner_and_sections(self):
        response = self.client.get(reverse('pages:home'))

        self.assertContains(response, 'Кафе у дома')
        self.assertContains(response, 'Свежая еда каждый день')
        self.assertContains(response, 'Заголовок баннера')
        self.assertContains(response, 'Готовим свежим')
        self.assertContains(response, 'Открыть каталог')
        self.assertContains(response, '/menu/?source=banner')
        self.assertContains(response, 'Свежие продукты')
        self.assertContains(response, 'Донеры')
        self.assertContains(response, 'Фирменный донер')
        self.assertContains(response, 'Тестовый адрес')
        self.assertContains(response, '+7 900 000-00-00')
        self.assertContains(response, '<title>Главная для проверки</title>', html=True)


class AdminSmokeTests(TestCase):
    def setUp(self):
        self.admin_user = get_user_model().objects.create_superuser(
            username='admin-smoke',
            email='admin@example.test',
            password='test-password',
        )
        self.client.force_login(self.admin_user)

    def test_admin_lists_and_singleton_settings_pages_are_available(self):
        list_urls = (
            'admin:pages_herobanner_changelist',
            'admin:pages_benefit_changelist',
            'admin:menu_category_changelist',
            'admin:menu_product_changelist',
            'admin:menu_addon_changelist',
            'admin:orders_order_changelist',
            'admin:auth_user_changelist',
        )
        for url_name in list_urls:
            with self.subTest(url=url_name):
                response = self.client.get(reverse(url_name))
                self.assertEqual(response.status_code, 200)

        for url_name in ('admin:pages_sitesettings_changelist', 'admin:orders_deliverysettings_changelist'):
            with self.subTest(url=url_name):
                response = self.client.get(reverse(url_name))
                self.assertEqual(response.status_code, 302)
                self.assertEqual(
                    self.client.get(response['Location']).status_code,
                    200,
                )

    def test_admin_can_save_site_settings_and_updates_public_page(self):
        settings_obj = SiteSettings.load()
        change_url = reverse('admin:pages_sitesettings_change', args=[settings_obj.pk])
        response = self.client.post(change_url, {
            'site_name': 'Новое название',
            'tagline': 'Новый слоган',
            'phone': '+7 911 111-11-11',
            'instagram_url': '',
            'telegram_url': '',
            'whatsapp_url': '',
            'footer_text': 'Новый текст подвала',
            'seo_default_title': 'Новый SEO заголовок',
            'seo_default_description': 'Новое описание SEO',
            '_save': 'Сохранить',
        }, follow=True)

        self.assertEqual(response.status_code, 200)
        settings_obj.refresh_from_db()
        self.assertEqual(settings_obj.site_name, 'Новое название')
        self.assertEqual(settings_obj.phone, '+7 911 111-11-11')
        home = self.client.get(reverse('pages:home'))
        self.assertContains(home, 'Новое название')
        self.assertContains(home, 'Новый слоган')
        self.assertContains(home, 'Новый текст подвала')

    def test_staff_can_record_received_offline_payment_but_not_override_online_payment(self):
        cash_order = Order.objects.create(
            customer_name='Покупатель наличными',
            phone='+7 900 000-00-01',
            payment_method=Order.PaymentMethod.CASH,
        )
        online_order = Order.objects.create(
            customer_name='Покупатель онлайн',
            phone='+7 900 000-00-02',
            payment_method=Order.PaymentMethod.ONLINE,
        )
        cash_url = reverse('admin:orders_order_change', args=[cash_order.pk])
        online_url = reverse('admin:orders_order_change', args=[online_order.pk])

        cash_form = self.client.get(cash_url)
        self.assertContains(cash_form, 'name="payment_status"')
        self.assertNotContains(self.client.get(online_url), 'name="payment_status"')

        formset_management = {}
        for inline in cash_form.context['inline_admin_formsets']:
            prefix = inline.formset.prefix
            initial = inline.formset.management_form.initial
            formset_management.update({
                f'{prefix}-TOTAL_FORMS': initial['TOTAL_FORMS'],
                f'{prefix}-INITIAL_FORMS': initial['INITIAL_FORMS'],
                f'{prefix}-MIN_NUM_FORMS': initial['MIN_NUM_FORMS'],
                f'{prefix}-MAX_NUM_FORMS': initial['MAX_NUM_FORMS'],
            })
        cash_response = self.client.post(cash_url, {
            'status': Order.Status.CONFIRMED,
            'payment_status': Order.PaymentStatus.PAID,
            '_save': 'Сохранить',
            **formset_management,
        })
        self.assertEqual(cash_response.status_code, 302)
        cash_order.refresh_from_db()
        self.assertEqual(cash_order.payment_status, Order.PaymentStatus.PAID)

        self.client.post(online_url, {
            'status': Order.Status.CONFIRMED,
            'payment_status': Order.PaymentStatus.PAID,
            '_save': 'Сохранить',
            **formset_management,
        })
        online_order.refresh_from_db()
        self.assertEqual(online_order.payment_status, Order.PaymentStatus.PENDING)
