from django.contrib import admin

from .models import Commune, Reservation, Trajet


class ReservationInline(admin.TabularInline):
    model = Reservation
    extra = 0
    fields = ('passager', 'telephone', 'places', 'utilisateur', 'cree_le')
    readonly_fields = ('cree_le',)


@admin.register(Commune)
class CommuneAdmin(admin.ModelAdmin):
    list_display = ('nom',)
    search_fields = ('nom',)


@admin.register(Trajet)
class TrajetAdmin(admin.ModelAdmin):
    list_display = (
        'conducteur',
        'depart',
        'arrivee',
        'date_depart',
        'places',
        'places_restantes',
        'prix',
        'complet',
        'proprietaire',
    )
    list_filter = ('depart', 'arrivee', 'date_depart')
    search_fields = ('conducteur', 'telephone', 'depart__nom', 'arrivee__nom')
    inlines = [ReservationInline]


@admin.register(Reservation)
class ReservationAdmin(admin.ModelAdmin):
    list_display = ('passager', 'telephone', 'trajet', 'places', 'utilisateur', 'cree_le')
    list_filter = ('trajet__depart', 'trajet__arrivee', 'cree_le')
    search_fields = ('passager', 'telephone', 'trajet__conducteur')
