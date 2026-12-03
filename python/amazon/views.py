from django.http import JsonResponse

from .models import Product


def search_products(request):
    min_stock = request.GET.get("min_stock", 0)

    products = Product.objects.filter(stock__gt=min_stock).order_by("stock")

    results = []

    for product in products:
        results.append(
            {
                "sku": product.sku,
                "stock": product.stock,
            }
        )

    return JsonResponse({"products": results})
