# Discussion Claude Code : mise en place du hackathon Travel Swarm

## 👤 Utilisateur

j'ai maintenant un hackathon, nous choisissons le use case swarm agent. Nous allons faire un agent spécialiste dans la planification de vacances / voyages (un orchestrateur + 3 swars : un agent logistique (déplacements / imprévus à cause de l'actualité tout ca), un agent restauration, un agent hébergement et un agent visites.

Nous devons partir de ca : https://github.com/rosscrooke/specialist-swarm.git
fais un fork et clone le répo en local

<details><summary>🔧 Outils</summary>

- `Bash` : Check source repo, existing fork, and repos folder
- `ToolSearch` : charge github-pat fork repository
- `Skill` : skill anthropic-skills:built-in-browser
- `preview_start`
- `ToolSearch` : charge select:mcp__ccd_view__show_pane
- `show_pane`
- `tabs_context`

</details>

## 🤖 Claude

Je ne peux pas encore créer le fork : il faut d'abord que tu te connectes à GitHub. Le dépôt source existe bien et tu n'as pas encore de fork sur `louiscockenpot`.

Les trois façons de forker sont bloquées :
- **La CLI `gh`** n'est pas installée.
- **Le serveur MCP `github-pat`** refuse son token (erreur 401). Il faut mettre à jour ce token dans sa configuration si tu veux t'en servir plus tard.
- **Le navigateur intégré** (affiché à côté de la conversation) est sur la page de connexion GitHub, avec le formulaire de fork en attente. Je ne peux pas saisir ton mot de passe à ta place.

Une fois connecté sur github.com dans ce navigateur, je crée le fork. Ensuite je le clone en SSH avec ta clé perso dans `anthropic-partner-basecamp-2026\repos\specialist-swarm`, comme le prévoit le CLAUDE.md de l'atelier, et j'ajoute le dépôt de rosscrooke comme remote `upstream`.

Si tu préfères créer le fork toi-même sur GitHub, dis-le-moi et je m'occupe du clone.

## 👤 Utilisateur

c'est fait et j'ai forké

<details><summary>🔧 Outils</summary>

- `Bash` : Check that the fork exists on GitHub
- `tabs_context`
- `get_page_text`

</details>

## 🤖 Claude

The fork is named `louiscockenpot/anthropic-basecamp-hackathon`, so I'm cloning it under that name.

<details><summary>🔧 Outils</summary>

- `Bash` : Clone the fork over SSH into repos folder
- `Bash` : Add upstream remote and verify the clone

</details>

## 🤖 Claude

Ton fork est cloné en local. Je l'ai appelé comme sur GitHub : `anthropic-basecamp-hackathon`.

- **Dossier** : `anthropic-partner-basecamp-2026\repos\anthropic-basecamp-hackathon`
- **Remotes** : `origin` pointe vers ton fork (en SSH, avec ta clé perso) et `upstream` vers `rosscrooke/specialist-swarm`.
- **Contrôle** : ta branche `main` est au même commit que celle de rosscrooke (`ff4871a`), sans aucune modification locale.

Ce que contient le dépôt pour l'instant :
- **Le scénario actuel** est un « Deal Desk » : un coordinateur et des spécialistes Pricing, Legal, Technical Fit et Competitive répondent à un appel d'offres et produisent un document Word.
- **Les scripts** créent les spécialistes et le coordinateur, envoient les skills et lancent la session : `create_specialists.py`, `create_coordinator.py`, `upload_skills.py`, `run_deal_desk.py`.
- **À remplacer pour le voyage** : les skills (`skills/`), les données d'exemple (`synthetic-data/`) et les cartes de scénario (`scenario-cards.md`).

Deux points à prévoir :
- **Une clé API Console spéciale** : le README demande une clé de workspace avec l'accès multi-agent (Claude Managed Agents, en « research preview »). La connexion claude.ai ne suffit pas, il faudra la clé de l'atelier.
- **3 ou 4 spécialistes ?** Tu parles de 3 agents mais tu en nommes 4 (logistique, restauration, hébergement, visites). C'est à trancher au brainstorming.

Le clone est à côté de ce dossier de session, pas dedans : le panneau Fichiers ne peut pas l'ouvrir d'ici. Pour travailler dessus confortablement, ouvre une session Claude Code directement dans ce dossier.

## 👤 Utilisateur

*[image jointe : schéma de l'architecture]*

Voici notre idée. Nous sommes 2 et nous avons 45 minutes à partir de maintenant. Comment se diviser le travail ?

<details><summary>🔧 Outils</summary>

- `Bash` : Show file sizes and the main scripts
- `Skill` : skill claude-api
- `Bash` : Check current multiagent config shape in the docs

</details>

## 👤 Utilisateur

il manque des connexions dans le diagramme, mais c'est pour te partager l'idéer

## 🤖 Claude

Pas de souci pour les flèches qui manquent, l'idée est claire. Je vous propose de vous partager le travail par type de fichier : l'un s'occupe de faire tourner le pipeline (A), l'autre écrit le contenu métier (B). Comme ça, vous ne modifiez jamais les mêmes fichiers.

#### Deux décisions à prendre tout de suite (3 min)

Le code impose deux contraintes à votre schéma :

1. **Un seul niveau de délégation.** Un spécialiste ne peut pas avoir ses propres sous-agents : Adulte, Enfants et Expert local ne peuvent pas être appelés par Visites. Le plus simple en 45 min : ce sont trois sections du skill Visites (« si enfants… », « pièges à touristes… »). La vérification des pièges peut aussi aller dans Logistique.
2. **« Responsable global planning » = l'orchestrateur lui-même.** Il fait la synthèse finale, inutile d'en faire un agent de plus.

Ce qui donne 1 orchestrateur et 4 spécialistes : Logistique, Hébergement, Visites, Restauration. Si vous êtes en retard, abandonnez Restauration en premier.

Mettez-vous d'accord sur les noms dès maintenant :
- **Clés des spécialistes** : `logistics`, `lodging`, `activities`, `dining`.
- **Dossiers de skills** : `skills/logistics-playbook`, `skills/lodging-guide`, `skills/activities-guide`, `skills/dining-guide`.
- **Fichier d'entrée** : `synthetic-data/demande-voyage.md`.

#### Le partage

**Personne A : le pipeline (seule à lancer des scripts, avec la clé API)**
- Mettre la clé API Console de l'atelier dans `.env`, puis `pip install -r requirements.txt` et `python setup_environment.py`.
- `create_specialists.py` : remplacer les 4 spécialistes du Deal Desk par les vôtres, avec des prompts provisoires de deux lignes.
- `upload_skills.py` : adapter la correspondance skill → spécialiste.
- `create_coordinator.py` : réécrire la liste des spécialistes et le prompt de l'orchestrateur. Il lit la demande, briefe les 4 spécialistes en parallèle, puis produit un itinéraire jour par jour avec budget et alternatives en cas d'imprévu.
- `run_deal_desk.py` : lire `demande-voyage.md` à la place du RFP et adapter le message envoyé et le titre de la session.
- **Objectif : un premier passage complet vers la 20e minute**, même avec des prompts provisoires.

**Personne B : le contenu**
- `demande-voyage.md` (5 min) : par exemple une famille de 2 adultes et 2 enfants, Paris → Barcelone, 5 jours, avec budget, goûts et contraintes. Le questionnement du voyageur par l'orchestrateur est simulé par ce fichier : le script n'envoie qu'un message. Un vrai dialogue sur plusieurs tours, c'est un bonus si vous avez le temps.
- Les 4 `SKILL.md`, d'environ 40 lignes chacun, avec le bloc YAML d'en-tête `name` et `description` :
  - **Logistique** : comparer train, bus et taxi ; chercher grèves, météo et événements du moment ; prix.
  - **Hébergement** : critères, quartiers, budget.
  - **Visites** : sources à consulter (TripAdvisor, GetYourGuide, recherche web), puis les sections Adulte, Enfants et Pièges locaux.
  - **Restauration** : critères à appliquer.
- Les vrais prompts système des spécialistes, à donner à A.
- À partir de la 35e minute : le déroulé du pitch (schéma, fil d'événements en direct, itinéraire final).

**Pour travailler à deux sur le dépôt** : ajoute ton binôme comme collaborateur du fork (Settings → Collaborators sur GitHub). B pousse `skills/` et `synthetic-data/`, A pousse les fichiers `.py`.

#### Planning

| Minutes | A | B |
|---|---|---|
| 0–5 | Clé, installation, environnement | Décisions ci-dessus, clone du fork |
| 5–20 | Adapter les scripts, premier passage complet | Demande de voyage et les 4 skills |
| 20–35 | Relancer avec les vrais skills et prompts, corriger | Prompts définitifs, relecture de la sortie |
| 35–45 | Passage final, sortie sauvegardée en secours | Pitch |

#### Trois pièges dans le dépôt

- **Ordre des scripts.** Il faut lancer `create_specialists` → `upload_skills` → `create_coordinator`, et non l'ordre du README. Si le coordinateur est créé avant l'upload des skills, il fige la version des spécialistes qui n'ont pas encore leurs skills.
- **`upload_skills.py` réutilise un skill qui porte le même titre.** Si B modifie un `SKILL.md` après un premier upload, l'ancienne version reste en place. Changez le nom du dossier, par exemple avec un suffixe `-v2`.
- **Un passage dure plusieurs minutes.** Gardez la sortie d'un passage réussi comme secours pour la démo.

Les scripts utilisent encore l'ancien format multi-agent (`coordinator`). Il est toujours accepté, donc pas besoin de le migrer aujourd'hui.

## 👤 Utilisateur

génère un claude.md (qu'on aura tous les deux) qui permet de ne pas se marcher dessus et qui va coordonner ce que chaque personne doit faire. claude.md doit d'abord dire à l'agent de demander quel role le dev A, pour que son claude code s'adapte ensuite à ses taches respectives

<details><summary>🔧 Outils</summary>

- `Bash` : Check time, gitignore, dotenv use and skill format
- `Write` : écrit CLAUDE.md

</details>

## 🤖 Claude

Le fichier [CLAUDE.md](../CLAUDE.md) est écrit à la racine du fork. Il n'est ni commité ni poussé : ton binôme ne l'a pas encore.

Ce qu'il fait faire à chaque Claude Code :
- **Avant toute action**, demander « Tu es A (pipeline) ou B (contenu) ? », puis s'en tenir aux tâches de ce rôle pendant toute la session.
- **Ne jamais modifier un fichier de l'autre rôle.**
  - A possède les scripts `.py`, `.gitignore` et `.env.example`.
  - B possède `prompts.py`, `skills/`, `synthetic-data/` et `PITCH.md`.
  - Si un changement est nécessaire chez l'autre, Claude rédige un message à transmettre à ton binôme.
- **Respecter un contrat figé** entre A et B : les noms des spécialistes et des dossiers de skills, et la structure exacte de `prompts.py`. Les prompts sont dans un fichier séparé, que les scripts de A importent : c'est ce qui permet de travailler en parallèle sans conflit git.
- **Suivre les règles git** : `pull --rebase` avant chaque commit, `git add` fichier par fichier, et la liste des fichiers à ne jamais commiter.
- **Avancer selon des heures cibles** :
  - B pousse `prompts.py` avant 14:50.
  - A fait un premier passage complet vers 15:00.
  - Passage final et pitch vers 15:10.
  - Fin vers 15:20.

À vérifier avant de pousser :
- **L'heure de fin (15:20) est une estimation** à partir de ton message « 45 minutes à partir de maintenant ». Corrige-la si besoin, toutes les heures cibles en dépendent.
- **J'ai écrit « pas de brainstorming ni de plan formel »** pour que vos deux Claude aillent droit au but. Pour ce dépôt, cela contourne le flux superpowers de tes instructions globales. Retire la ligne si tu préfères le garder.
- **Le fork n'a pas encore de `.gitignore`.** C'est la toute première tâche de A, avant de créer `.env`, pour que la clé API ne puisse pas partir sur GitHub.

Ton binôme aura besoin d'un accès en écriture au fork : ajoute-le comme collaborateur sur GitHub (Settings → Collaborators).

## 👤 Utilisateur

Oui, pousse

<details><summary>🔧 Outils</summary>

- `Bash` : Commit CLAUDE.md alone and push it to the fork

</details>

## 🤖 Claude

Le CLAUDE.md est poussé sur `main` de ton fork (commit `005cbed`). C'est le seul fichier du commit, et ta copie locale est à jour.

Pour que ton binôme démarre :
1. Ajoute-le comme collaborateur du fork sur GitHub (Settings → Collaborators) pour qu'il puisse pousser.
2. Il clone `git@github.com:louiscockenpot/anthropic-basecamp-hackathon.git` et ouvre Claude Code dans le dossier. Son Claude lui demandera son rôle.

Ouvre aussi ta propre session Claude Code dans `repos\anthropic-basecamp-hackathon`. Celle-ci tourne depuis `Basecamp-Exercises`, donc elle ne charge pas ce CLAUDE.md.

## 👤 Utilisateur

exporte la discussion en markdown et pousse la dans le repo

<details><summary>🔧 Outils</summary>

- `ToolSearch` : charge select:mcp__ccd_session_mgmt__export_transcript

</details>
