# CovoitIIT - Covoiturage étudiant à Abidjan

**CovoitIIT** est une application web développée avec **Django 6** permettant aux étudiants de l'Institut Ivoirien de Technologie (IIT) de partager leurs trajets entre les communes d'Abidjan.

## Fonctionnalités

- **Consultation et recherche de trajets** : affichage des trajets à venir triés par date, avec indication des places restantes ou du statut *Complet*. Recherche multicritère par commune de départ, commune d'arrivée, date et prix maximum.
- **Publication et modification de trajets** : formulaire de création et d'édition réservé aux utilisateurs connectés. Seul le propriétaire d'un trajet peut le modifier (protection HTTP 403 pour les autres utilisateurs).
- **Réservation et annulation** : consultation du détail d'un trajet et de la liste des passagers inscrits, réservation d'une ou plusieurs places, et annulation après confirmation (POST). Le formulaire de réservation est masqué dès qu'un trajet est complet, et un conducteur ne peut pas réserver sur son propre trajet.
- **Validation des données** :
  - Commune d'arrivée obligatoirement différente de la commune de départ.
  - Date et heure de départ strictement dans le futur.
  - Numéro de téléphone ivoirien à 10 chiffres sans espace commençant par `01`, `05`, `07`, `21`, `25` ou `27`.
  - Nombre de places par trajet compris entre 1 et 6, prix plafonné à 5 000 FCFA par place.
  - Vérification en temps réel des places disponibles lors d'une réservation.
- **Statistiques** : tableau de bord présentant le nombre total de trajets, le prix moyen par place, le total des places réservées, le montant global des réservations et la répartition des trajets par commune de départ.
- **Comptes utilisateurs et espace personnel** : inscription avec validation de mot de passe, connexion, déconnexion sécurisée en POST, et page *Mon espace* regroupant les trajets publiés et les réservations de l'utilisateur.
- **Administration Django** : gestion des communes, des trajets (avec réservations affichées en ligne sous chaque trajet) et des réservations.

## Architecture du projet

```text
projet_CovoitIIT/
├── covoitiit/           # Configuration du projet Django (settings, urls)
├── trajets/             # Application principale (modèles, vues, formulaires, tests, commandes)
│   └── management/commands/seed_data.py
├── templates/           # Gabarit base.html, pages trajets et authentification
├── static/              # Feuilles de style CSS, scripts JS et logo SVG
├── manage.py
└── requirements.txt
```

## Prérequis et installation

- Python 3.12+
- Django 6 (voir `requirements.txt`)

```bash
# 1. Créer et activer un environnement virtuel (recommandé)
python -m venv .venv
# Windows PowerShell :
.venv\Scripts\Activate.ps1
# Linux / macOS :
# source .venv/bin/activate

# 2. Installer les dépendances
pip install -r requirements.txt

# 3. Initialiser la base de données SQLite
python manage.py migrate

# 4. Charger les données d'exemple (10 communes, 8 trajets, 8 réservations)
python manage.py seed_data --reset

# 5. Démarrer le serveur de développement
python manage.py runserver
```

L'application est ensuite accessible sur `http://127.0.0.1:8000/` (ou sur un autre port si besoin, par exemple `python manage.py runserver 127.0.0.1:8080`).

## Comptes d'exemple

La commande `seed_data` crée les comptes suivants pour tester rapidement l'application :

| Rôle | Identifiant | Mot de passe |
| --- | --- | --- |
| Administrateur (`/admin/`) | `admin` | `AdminIIT2026!` |
| Utilisateur 1 | `etudiant1` | `CovoitIIT2026!` |
| Utilisateur 2 | `etudiant2` | `CovoitIIT2026!` |

## Principales URL

| Adresse | Description |
| --- | --- |
| `/` | Liste des trajets à venir et barre de recherche |
| `/trajet/<pk>/` | Détail d'un trajet, passagers inscrits et formulaire de réservation |
| `/trajet/nouveau/` | Proposer un nouveau trajet (connexion requise) |
| `/trajet/<pk>/modifier/` | Modifier un trajet (propriétaire uniquement) |
| `/reservation/<pk>/annuler/` | Confirmer et annuler une réservation |
| `/statistiques/` | Indicateurs globaux et classement des communes de départ |
| `/mon-espace/` | Mes trajets publiés et mes réservations |
| `/connexion/` | Connexion au compte |
| `/inscription/` | Création d'un compte |
| `/deconnexion/` | Déconnexion (POST) |
| `/admin/` | Interface d'administration Django |

## Tests automatisés

Pour exécuter la suite de tests :

```bash
python manage.py test trajets -v 2
```
