# catalog/urls.py
from django.urls import path

from catalog import views
from catalog.views import (
    ProductListView, ProductDetailView, ProductCreateView,
    ProductUpdateView, ProductDeleteView, ContactsView, AllProductsView,
    ProductUnpublishView,
)

app_name = "catalog"

urlpatterns = [
    path("", ProductListView.as_view(), name="product_list"),
    path("catalog/", views.catalog_view, name="catalog"),
    path("category/<str:identifier>/", views.category_detail_view, name="category_detail"),
    path("all/", AllProductsView.as_view(), name="all_products"),
    path("create/", ProductCreateView.as_view(), name="product_create"),
    path("contacts/", ContactsView.as_view(), name="contacts"),
    path("<int:pk>/", ProductDetailView.as_view(), name="product_detail"),
    path("<int:pk>/update/", ProductUpdateView.as_view(), name="product_update"),
    path("<int:pk>/delete/", ProductDeleteView.as_view(), name="product_delete"),
    path("<int:pk>/unpublish/", ProductUnpublishView.as_view(), name="product_unpublish"),
]
