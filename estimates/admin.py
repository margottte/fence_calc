from django.contrib import admin

from .models import Estimate, EstimateLine, PriceItem


@admin.register(PriceItem)
class PriceItemAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "category", "unit", "price")
    list_editable = ("price",)
    list_filter = ("category",)
    search_fields = ("name", "code")


class LineInline(admin.TabularInline):
    model = EstimateLine
    extra = 0
    can_delete = False
    readonly_fields = ("name", "unit", "category", "quantity", "price")

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Estimate)
class EstimateAdmin(admin.ModelAdmin):
    list_display = ("__str__", "customer", "total", "created_at")
    search_fields = ("customer",)
    date_hierarchy = "created_at"
    readonly_fields = ("spec", "delivery", "discount", "total", "created_at")
    inlines = [LineInline]

    def has_add_permission(self, request):
        return False  # сметы создаются только через расчёт
