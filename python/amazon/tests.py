from django.test import TestCase
from django.urls import reverse

from .models import Product


class SearchProductsTests(TestCase):

    def setUp(self):
        Product.objects.create(sku="A", stock=20)
        Product.objects.create(sku="B", stock=50)
        Product.objects.create(sku="C", stock=5)

    def test_filter_products(self):
        response = self.client.get(reverse("search_products"), {"min_stock": 10})

        self.assertEqual(response.status_code, 200)

        products = response.json()["products"]

        self.assertEqual(len(products), 2)

    def test_sorted_highest_first(self):
        response = self.client.get(reverse("search_products"), {"min_stock": 0})

        products = response.json()["products"]

        self.assertEqual(products[0]["sku"], "B")

    def test_default_min_stock(self):
        response = self.client.get(reverse("search_products"))

        self.assertEqual(len(response.json()["products"]), 3)
