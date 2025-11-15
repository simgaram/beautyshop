from django.shortcuts import render, get_object_or_404, redirect
from django.db.models import Q
from django.http import JsonResponse
from .models import Product, Category


# Функции для работы с корзиной
def get_cart(request):
    return request.session.get('cart', {})


def save_cart(request, cart):
    request.session['cart'] = cart


def get_cart_count(request):
    cart = get_cart(request)
    return sum(cart.values())


def get_cart_items(request):
    cart = get_cart(request)
    cart_items = []

    for product_id, quantity in cart.items():
        try:
            product = Product.objects.get(id=int(product_id))
            total_price = product.price * quantity
            cart_items.append({
                'product': product,
                'quantity': quantity,
                'total_price': total_price
            })
        except (ValueError, Product.DoesNotExist):
            continue

    return cart_items


def get_cart_total(cart_items):
    return sum(item['total_price'] for item in cart_items)


# Основные views
def home(request):
    return render(request, 'home.html', {
        'cart_items_count': get_cart_count(request)
    })


def catalog(request):
    products = Product.objects.filter(in_stock=True)

    query = request.GET.get('q')
    if query:
        products = products.filter(
            Q(name__icontains=query) |
            Q(description__icontains=query)
        )

    category_id = request.GET.get('category')
    if category_id:
        products = products.filter(category_id=category_id)

    categories = Category.objects.all()

    context = {
        'products': products,
        'categories': categories,
        'cart_items_count': get_cart_count(request)
    }
    return render(request, 'catalog.html', context)


def add_to_cart(request, product_id):
    product = get_object_or_404(Product, id=product_id)

    # Добавляем товар в корзину
    cart = get_cart(request)
    product_id_str = str(product_id)

    if product_id_str in cart:
        cart[product_id_str] += 1
    else:
        cart[product_id_str] = 1

    save_cart(request, cart)

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({
            'success': True,
            'cart_count': get_cart_count(request),
            'message': f'{product.name} добавлен в корзину'
        })

    return redirect('catalog')


def cart(request):
    cart_items = get_cart_items(request)

    # Сортировка
    sort = request.GET.get('sort', 'default')
    if sort == 'price_asc':
        cart_items.sort(key=lambda x: x['product'].price)
    elif sort == 'price_desc':
        cart_items.sort(key=lambda x: x['product'].price, reverse=True)

    total = get_cart_total(cart_items)

    context = {
        'cart_items': cart_items,
        'total': total,
        'sort': sort,
        'cart_items_count': get_cart_count(request)
    }
    return render(request, 'cart.html', context)


def remove_from_cart(request, product_id):
    cart = get_cart(request)
    product_id_str = str(product_id)

    if product_id_str in cart:
        del cart[product_id_str]
        save_cart(request, cart)

    return redirect('cart')


def update_cart_quantity(request, product_id):
    if request.method == 'POST':
        quantity = int(request.POST.get('quantity', 1))
        cart = get_cart(request)
        product_id_str = str(product_id)

        if quantity <= 0:
            if product_id_str in cart:
                del cart[product_id_str]
        else:
            cart[product_id_str] = quantity

        save_cart(request, cart)

    return redirect('cart')