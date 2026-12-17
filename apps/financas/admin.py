from django.contrib import admin

from .models import ConfiguracaoPreco, CustoExtraCatalogo, MaterialCatalogo, ServicoCatalogo


@admin.register(ConfiguracaoPreco)
class ConfiguracaoPrecoAdmin(admin.ModelAdmin):
    list_display = ("valor_placa", "valor_padrao", "valor_vistoria", "atualizado_em")

    def has_add_permission(self, request):
        return not ConfiguracaoPreco.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(MaterialCatalogo)
class MaterialCatalogoAdmin(admin.ModelAdmin):
    list_display = ("nome", "valor", "ativo")
    list_filter = ("ativo",)
    search_fields = ("nome",)


@admin.register(CustoExtraCatalogo)
class CustoExtraCatalogoAdmin(admin.ModelAdmin):
    list_display = (
        "nome", "valor", "area_por_placa", "tipo_campo", "aplicavel_em", "valor_definido_pelo_tecnico", "ativo",
    )
    list_filter = ("ativo", "tipo_campo", "aplicavel_em", "valor_definido_pelo_tecnico")
    search_fields = ("nome",)


@admin.register(ServicoCatalogo)
class ServicoCatalogoAdmin(admin.ModelAdmin):
    list_display = (
        "nome", "valor", "aplicavel_em", "cobranca_por_placa", "tipo_campo", "valor_definido_pelo_tecnico", "ativo",
    )
    list_filter = ("ativo", "aplicavel_em", "tipo_campo", "cobranca_por_placa", "valor_definido_pelo_tecnico")
    search_fields = ("nome",)
