from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from .models import Commune, Reservation, Trajet


class TrajetForm(forms.ModelForm):
    date_depart = forms.DateTimeField(
        label="Date et heure de départ",
        input_formats=['%Y-%m-%dT%H:%M', '%Y-%m-%d %H:%M:%S', '%Y-%m-%d %H:%M'],
        widget=forms.DateTimeInput(
            format='%Y-%m-%dT%H:%M',
            attrs={'type': 'datetime-local', 'class': 'form-control'},
        ),
    )

    class Meta:
        model = Trajet
        fields = [
            'conducteur',
            'telephone',
            'depart',
            'arrivee',
            'date_depart',
            'places',
            'prix',
            'commentaire',
        ]
        widgets = {
            'conducteur': forms.TextInput(
                attrs={'class': 'form-control', 'placeholder': 'Ex : Koné Ibrahim'}
            ),
            'telephone': forms.TextInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': 'Ex : 0701020304 (10 chiffres sans espace)',
                }
            ),
            'depart': forms.Select(attrs={'class': 'form-select'}),
            'arrivee': forms.Select(attrs={'class': 'form-select'}),
            'places': forms.NumberInput(
                attrs={'class': 'form-control', 'min': 1, 'max': 6}
            ),
            'prix': forms.NumberInput(
                attrs={'class': 'form-control', 'min': 0, 'max': 5000, 'step': 50}
            ),
            'commentaire': forms.Textarea(
                attrs={
                    'class': 'form-control',
                    'rows': 3,
                    'placeholder': 'Point de rendez-vous, précisions utiles (facultatif)',
                }
            ),
        }


class ReservationForm(forms.ModelForm):
    class Meta:
        model = Reservation
        fields = ['passager', 'telephone', 'places']
        widgets = {
            'passager': forms.TextInput(
                attrs={'class': 'form-control', 'placeholder': 'Votre nom et prénom'}
            ),
            'telephone': forms.TextInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': 'Ex : 0711111111 (10 chiffres sans espace)',
                }
            ),
            'places': forms.NumberInput(attrs={'class': 'form-control', 'min': 1}),
        }

    def __init__(self, *args, trajet=None, utilisateur=None, **kwargs):
        super().__init__(*args, **kwargs)
        if trajet is not None:
            self.instance.trajet = trajet
        if utilisateur is not None:
            self.instance.utilisateur = utilisateur


class RechercheForm(forms.Form):
    depart = forms.ModelChoiceField(
        queryset=Commune.objects.all(),
        required=False,
        empty_label="Toutes les communes",
        label="Départ",
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    arrivee = forms.ModelChoiceField(
        queryset=Commune.objects.all(),
        required=False,
        empty_label="Toutes les communes",
        label="Arrivée",
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    date = forms.DateField(
        required=False,
        label="Date",
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
    )
    prix_max = forms.IntegerField(
        required=False,
        min_value=0,
        label="Prix maximum (FCFA)",
        widget=forms.NumberInput(
            attrs={'class': 'form-control', 'placeholder': 'Ex : 600', 'min': 0}
        ),
    )


class InscriptionForm(UserCreationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault('class', 'form-control')


class ConnexionForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault('class', 'form-control')
