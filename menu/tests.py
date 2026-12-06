from django.test import TestCase

from django.urls import reverse

from .models import Addon, Category, Product


class ActiveAddonTests(TestCase):
    def setUp(self):
        category = Category.objects.create(name='Блюда', slug='dishes')
        self.product = Product.objects.create(
            category=category,
            name='Тестовый донер',
            slug='test-doner',
            price='300.00',
        )
        self.active_addon = Addon.objects.create(name='Активный соус', price='25.00')
        self.inactive_addon = Addon.objects.create(
            name='Отключённый соус',
            price='50.00',
            is_active=False,
        )
        self.other_addon = Addon.objects.create(name='Чужая добавка', price='75.00')
        self.product.addons.add(self.active_addon, self.inactive_addon)

    def test_inactive_addons_are_hidden_from_product_page(self):
        response = self.client.get(reverse('menu:product', args=[self.product.slug]))

        self.assertContains(response, self.active_addon.name)
        self.assertNotContains(response, self.inactive_addon.name)

    def test_cart_only_accepts_active_addons_assigned_to_the_product(self):
        self.client.post(
            reverse('orders:add', args=[self.product.pk]),
            {
                'quantity': '1',
                'addon_ids': [
                    str(self.active_addon.pk),
                    str(self.inactive_addon.pk),
                    str(self.other_addon.pk),
                    'not-an-id',
                ],
            },
        )
        response = self.client.get(reverse('orders:cart'))

        self.assertContains(response, self.active_addon.name)
        self.assertNotContains(response, self.inactive_addon.name)
        self.assertNotContains(response, self.other_addon.name)
        self.assertContains(response, '325')

    def test_deactivated_addon_is_removed_from_an_existing_cart_total(self):
        self.client.post(
            reverse('orders:add', args=[self.product.pk]),
            {'quantity': '1', 'addon_ids': str(self.active_addon.pk)},
        )
        self.active_addon.is_active = False
        self.active_addon.save(update_fields=['is_active'])

        response = self.client.get(reverse('orders:cart'))

        self.assertNotContains(response, self.active_addon.name)
        self.assertContains(response, '300')
