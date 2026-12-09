# Pitch : Travel Swarm (3 minutes)

## 1. Le problème (30 s)

Organiser 5 jours en famille, c'est 4 métiers à la fois : le transport, l'hébergement, les visites et
les repas. Chacun dépend des autres (le quartier de l'hôtel change les trajets, une grève change le
planning, une allergie change les restaurants). Aujourd'hui, les parents font ce travail seuls sur
dix onglets, et un seul imprévu de l'actualité casse tout.

## 2. L'architecture (45 s)

Un orchestrateur et 4 spécialistes sur Claude Managed Agents, chacun avec son propre skill métier et
la recherche web.

```
                     Demande de voyage (famille Martin)
                                   │
                      ┌────────────▼────────────┐
                      │  Travel Planner (Opus)  │  arbitre, budget, journal des décisions
                      └──┬──────┬──────┬──────┬─┘
           briefs en     │      │      │      │     parallèle
       ┌─────────────────┘      │      │      └──────────────────┐
┌──────▼──────┐  ┌──────────────▼┐  ┌──▼─────────────┐  ┌───────▼──────┐
│ Logistics   │  │ Lodging       │  │ Activities     │  │ Dining       │
│ train, bus, │  │ quartier,     │  │ adultes,       │  │ allergies,   │
│ grèves,     │  │ budget/nuit,  │  │ enfants,       │  │ horaires     │
│ météo       │  │ licence       │  │ pièges locaux  │  │ enfants      │
└─────────────┘  └───────────────┘  └────────────────┘  └──────────────┘
 logistics-       lodging-guide      activities-guide    dining-guide
 playbook
```

Trois choix de conception :

- **Les spécialistes ne voient pas la conversation.** L'orchestrateur écrit un brief complet pour
  chacun : c'est ce qui rend le travail parallèle fiable.
- **Les règles métier sont dans des skills**, pas dans les prompts : un expert voyage peut les modifier
  sans toucher au code.
- **L'orchestrateur décide avant de déléguer** (enveloppes budgétaires, quartier cible), puis tient un
  journal des décisions : le résultat est traçable.

## 3. La démo (60 s)

Montrer le fil d'événements en direct (`run_deal_desk.py`) :

1. L'orchestrateur lit la demande : 2 adultes, 2 enfants de 6 et 9 ans, Paris → Barcelone,
   19 au 23 décembre 2026, 3 500 €, allergie aux arachides.
2. **4 threads s'ouvrent en même temps** : c'est le moment à montrer.
3. La logistique cherche l'actualité réelle : grèves, météo, événements aux dates du voyage.
4. Les réponses reviennent, l'orchestrateur arbitre et produit l'itinéraire.

Secours : si le passage en direct est trop long, montrer la sortie sauvegardée dans `outputs/`.

## 4. Le résultat (30 s)

À compléter après le passage de A :

- Itinéraire jour par jour : [nombre] jours, budget estimé [X] € pour 3 500 € prévus.
- Alerte actualité trouvée : [exemple réel de la logistique].
- Plan B le plus utile : [exemple].
- Décision de l'orchestrateur à citer : [exemple du journal des décisions].

## 5. Les suites (15 s)

- Un vrai dialogue avec le voyageur au lieu d'une demande figée dans un fichier.
- Réservation réelle via des API partenaires (train, hôtel, restaurants), avec validation humaine.
- Surveillance de l'actualité jusqu'au départ, avec une alerte et un plan B si une grève est annoncée.
- Le même modèle pour d'autres métiers : déplacements professionnels, séminaires, événements.
