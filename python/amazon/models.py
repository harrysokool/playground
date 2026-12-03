from django.db import models


class Product(models.Model):
    sku = models.CharField(max_length=50, unique=True)
    stock = models.IntegerField(default=0)
