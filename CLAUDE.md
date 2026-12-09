# CLAUDE.md : hackathon « Travel Swarm »

Ce fichier est partagé par les deux développeurs, A et B. Chacun a son propre Claude Code ; ce fichier
répartit le travail pour que les deux ne touchent jamais aux mêmes fichiers.

## Première action : demander le rôle

Avant toute autre action (lecture de fichiers, commande, modification), pose cette question à l'utilisateur :

> Tu es **A** (pipeline : scripts Python, clé API, exécution des agents) ou **B** (contenu : prompts,
> skills, demande de voyage, pitch) ?

Ensuite, pour toute la session, ne travaille que sur les tâches et les fichiers de ce rôle (sections
ci-dessous). Si la réponse n'est pas claire, redemande. Si le rôle est déjà connu dans la conversation,
ne redemande pas.

## Contexte

- Hackathon Anthropic Partner Basecamp, use case « specialist swarm ». **Fin vers 15:20** (à corriger
  ici si besoin). Pas de brainstorming ni de plan formel : petits pas, faire tourner le plus tôt possible.
- **Tout ce qui est présenté est en anglais** : prompts, skills, demande de voyage, itinéraire produit,
  `PITCH.md`, captures. Seul ce CLAUDE.md reste en français.
- Base : fork de `rosscrooke/specialist-swarm` (scénario « Deal Desk » : réponse à un appel d'offres).
  On le transforme en agent de planification de voyage sur Claude Managed Agents (multi-agent).
- Pipeline : `setup_environment.py` → `create_specialists.py` → `upload_skills.py` →
  `create_coordinator.py` → `run_deal_desk.py` (affiche le fil d'événements, sortie dans `outputs/`).

## Architecture (figée : ne pas la changer sans l'accord des deux)

Un orchestrateur et 4 spécialistes. Un seul niveau de délégation : un spécialiste ne peut pas avoir ses
propres sous-agents.

| Clé | Agent | Rôle | Skill |
|---|---|---|---|
| (coordinateur) | Travel Planner | Lit la demande, briefe les 4 spécialistes en parallèle, garde la trace des décisions, produit l'itinéraire final | aucun |
| `logistics` | Logistics Specialist | Train, bus ou taxi : prix et durées ; imprévus liés à l'actualité (grèves, météo, événements) via recherche web | `skills/logistics-playbook/` |
| `lodging` | Lodging Specialist | Hébergement : quartier, budget, critères famille | `skills/lodging-guide/` |
| `activities` | Activities Specialist | Visites à partir de plusieurs sources (TripAdvisor, GetYourGuide, recherche web) | `skills/activities-guide/` |
| `dining` | Dining Specialist | Restauration. À abandonner en premier en cas de retard | `skills/dining-guide/` |

« Adulte », « Enfants » et « Expert local » du schéma sont des sections du skill `activities-guide`,
pas des agents. « Responsable global planning » est le coordinateur lui-même.

Sortie attendue : un itinéraire jour par jour (transports, hébergement, visites, repas, budget estimé,
plan B en cas d'imprévu), en Word si le skill docx est disponible, sinon en markdown.

## Contrat entre A et B

Les clés et les dossiers du tableau ci-dessus sont figés. En plus :

- `prompts.py` à la racine appartient à B. Structure exacte :

  ```python
  COORDINATOR_NAME = "Travel Planner"
  COORDINATOR_PROMPT = """..."""

  SPECIALISTS = {
      "logistics":  {"name": "Logistics Specialist",  "system": """..."""},
      "lodging":    {"name": "Lodging Specialist",    "system": """..."""},
      "activities": {"name": "Activities Specialist", "system": """..."""},
      "dining":     {"name": "Dining Specialist",     "system": """..."""},
  }
  ```

  A importe ces constantes et ne modifie jamais ce fichier.
- La demande de voyage est dans `synthetic-data/demande-voyage.md` (appartient à B).

## Qui possède quel fichier

| Fichiers | Propriétaire |
|---|---|
| Tous les `*.py` sauf `prompts.py`, plus `requirements.txt`, `.gitignore`, `.env.example` | A |
| `prompts.py`, `skills/**`, `synthetic-data/**`, `PITCH.md` | B |
| `CLAUDE.md` | les deux, seulement d'un commun accord |
| `README.md`, `scenario-cards.md`, `stretch-goals.md`, `stretch_critic_subagent.py` | personne : ne pas y toucher |

Règle absolue : ne modifie jamais un fichier de l'autre rôle. Si un changement y est nécessaire,
arrête-toi et rédige pour l'utilisateur un message court à transmettre à son binôme : quel fichier,
quel changement, pourquoi.

## Git

- Tout le monde travaille sur `main` : le partage des fichiers évite les conflits.
- `git pull --rebase` avant chaque commit. Commit et push dès qu'une étape marche (environ toutes les
  10 minutes).
- `git add` fichier par fichier, uniquement ses propres fichiers. Jamais `git add -A` ni `git add .`.
- Ne jamais commiter `.env`, `.specialist_ids.json`, `.coordinator_id`, `.environment_id`,
  `.skill_ids.json`, `.last_session_id`, `outputs/`.

## Rôle A : pipeline

Seul A a la clé API et lance les scripts (si B les lançait aussi, on créerait des agents en double).

Tâches, dans l'ordre :

1. `.gitignore` (les fichiers interdits de la section Git, plus `.venv/` et `__pycache__/`) et
   `.env.example` (`ANTHROPIC_API_KEY=`). Commit et push tout de suite, avant de créer `.env`.
2. Environnement virtuel local et `requirements.txt`. La clé va dans `.env` : ajouter
   `from dotenv import load_dotenv` et `load_dotenv()` en tête de chaque script, qui lisent
   `os.environ` sans charger `.env`. Ne jamais afficher ni recopier la valeur de la clé.
3. `python setup_environment.py`.
4. `create_specialists.py` : construire les spécialistes depuis `prompts.SPECIALISTS`. Garder
   `tools=[{"type": "agent_toolset_20260401"}]`, qui donne la recherche web. Modèles :
   `claude-sonnet-5-5` pour les spécialistes, `claude-opus-5-5` pour le coordinateur (ou garder ceux
   du dépôt).
5. `upload_skills.py` : `SKILL_TO_SPECIALIST` reprend les 4 couples du tableau. Un skill absent est
   déjà ignoré sans erreur.
6. `create_coordinator.py` : utiliser `prompts.COORDINATOR_NAME` et `prompts.COORDINATOR_PROMPT`, garder
   le bloc `multiagent` existant (type `coordinator`, toujours accepté).
7. `run_deal_desk.py` : lire `synthetic-data/demande-voyage.md` à la place du RFP, adapter le message
   envoyé (planifier le voyage, déléguer aux 4 spécialistes en parallèle, produire l'itinéraire) et le
   titre de la session.
8. **Premier passage complet vers 15:00**, même avec des prompts provisoires. Relancer ensuite à chaque
   push de B.
9. **Vers 15:10** : passage final. Garder le contenu de `outputs/` d'un passage réussi comme secours
   pour la démo.

Pièges :

- Ordre obligatoire : `create_specialists` → `upload_skills` → `create_coordinator` → `run_deal_desk`.
  Le coordinateur fige la version des spécialistes au moment de sa création : s'il est créé avant
  l'upload des skills, il appelle des spécialistes sans skill.
- `upload_skills.py` réutilise un skill existant qui porte le même titre : un `SKILL.md` modifié n'est
  pas renvoyé. Changer `display_title` (par exemple ajouter ` V2`) avant de relancer.
- Relancer `create_specialists.py` crée de nouveaux agents et écrase `.specialist_ids.json` : c'est
  normal. Relancer ensuite `upload_skills` puis `create_coordinator`.
- Un passage dure plusieurs minutes : le lancer en arrière-plan et continuer pendant ce temps.

## Rôle B : contenu

B ne lance aucun script qui appelle l'API.

Tâches, dans l'ordre :

1. **Avant 14:50** : `prompts.py` avec la structure exacte du contrat et des prompts provisoires d'une
   ligne. Commit et push tout de suite : A en dépend.
2. `synthetic-data/demande-voyage.md` : voyageurs (par exemple 2 adultes et 2 enfants de 6 et 9 ans),
   ville de départ, destination, dates (5 jours), budget, goûts, contraintes. Il remplace le
   questionnaire de l'orchestrateur, figé dans un fichier pour la démo.
3. Les 4 skills, environ 40 lignes chacun, dans `skills/<dossier>/SKILL.md`, avec cet en-tête :

   ```
   ---
   name: <nom-du-dossier>
   description: <quand l'utiliser et ce que ça couvre>
   ---
   ```

   Contenu : règles métier, sources à consulter, format de réponse attendu par le coordinateur (court,
   structuré, chiffré).
   - `logistics-playbook` : comparer train, bus et taxi (prix, durée, confort) ; vérifier l'actualité
     (grèves, météo, événements, travaux) ; proposer un plan B.
   - `lodging-guide` : quartiers, budget par nuit, critères famille ; 2 ou 3 options classées.
   - `activities-guide` : plusieurs sources ; sections Adultes (musées…), Enfants (parcs, Lego…),
     Pièges locaux (arnaques, attrape-touristes, files d'attente).
   - `dining-guide` : options par budget et par repas, contraintes alimentaires.

   Pousser chaque skill dès qu'il est prêt. Si un skill change après que A l'a envoyé, prévenir A (voir
   ses pièges).
4. Remplacer les prompts provisoires de `prompts.py` par les vrais. Celui du coordinateur dit : lire la
   demande ; briefer les 4 spécialistes en parallèle, avec pour chacun un brief court et complet (ils ne
   voient pas la conversation) ; garder la trace des décisions ; synthétiser en itinéraire jour par jour
   avec budget et plan B.
5. Relire la sortie des passages de A et ajuster prompts et skills.
6. **Vers 15:10** : `PITCH.md` (problème, architecture orchestrateur + 4 spécialistes + skills, démo du
   fil d'événements, itinéraire produit, suites possibles).
