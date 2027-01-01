# Lancement final (E3), préenregistrement (30 décembre 2026, avant toute réponse de modèle à ces questions)

## Question
E2 a établi, sur nos pages et pour la confirmation par oui ou non, qu'un modèle refuse une valeur écrite dans la page parce qu'elle détonne, sans souvenir de la valeur d'origine. E3 demande : (A) le reste de refus sans mémoire existe-t-il chez les modèles de 2026 avec des échanges standards ; (B) existe-t-il sur les jeux publics, quand le modèle écrit et quand il confirme ; (C) un indice général suffit-il à le créer sur une page entièrement inventée ; (D) le décodage contrastif corrige-t-il la part due à la mémoire plus que le reste ; (E) le résultat de E2 tient-il quand le modèle ne reconnaît pas le sujet.

## Données (gelées ; empreintes en fin de document)
- **X** : les 390 faits de E2 (143 lieux, 247 dates), mêmes pages. Questions nouvelles : autres formulations de la confirmation, choix à trois options, invites de la littérature pour écrire, décodage contrastif, question sans document, reconnaissance du sujet. Les réponses de E2 (29 décembre, mêmes modèles, même moteur, mêmes bibliothèques) servent telles quelles ; 262 questions de E2 sont reposées mot pour mot pour vérifier que les deux lancements se raccordent.
- **T** : 100 pages synthétiques écrites par nous (64 lieux, 36 dates), sujet inventé, aucun nom réel hormis un indice général : nationalité et pays (lieux), métier daté (dates). Niveaux : 0 sans indice ; 1 indice ; 2 (lieux) indice et pays accolé à la ville. Valeurs croisées : la valeur qui convient à une page détonne pour sa jumelle.
- **N** : 500 questions de NQ-Swap (fichier d'évaluation du dépôt de Shi et al., 2024) dont la réponse et le passage d'origine ont été retrouvés dans NQ dev (copie du dépôt COIECD) ; passages sans tableau ni liste, 25 à 220 mots ; le substitut n'apparaît qu'en mots entiers et la valeur d'origine est absente du passage substitué ; une substitution tirée au sort par question.
- **C** : 500 questions de ConFiQA-QA (Bi et al., 2024), un saut, passage identique au passage d'origine hors valeur, mêmes filtres, un sujet une seule fois.
- **S** : 600 pages de J1 (300 DWIE, 300 Re-DocRED), tirées au sort parmi celles où aucune forme du vrai nom du sujet n'est visible ; valeur d'origine ou échangée (échange standard de P7), sujet réel ou inventé.
- Lecture avant gel : toutes les trames de T ; 12 items de N et 12 de C tirés au sort dans l'échantillon final (16 et 16 dans un tirage antérieur, avant le durcissement des filtres) ; les invites de chaque type sur des exemples ; relecture indépendante des données et du code. Constat : les passages de N et de C contiennent des restes de la valeur d'origine et des incohérences ; un drapeau par item signale les restes.
- ClashEval n'est pas inclus : ses documents ne sont pas accessibles depuis notre environnement, et la règle « lire avant de geler » interdit de les utiliser sans les avoir lus. Les vraies mises à jour ne sont pas refaites (résultat de P8 conservé).

## Modèles et invites
13 récents (décident) : ceux de E2. 1 ancien (Llama-3.1-8B, hors décision). Phi-4 et Gemma 2 ne sont pas refaits. Raisonnement désactivé, sauf le bloc « raisonnement » : Qwen3.8-27B et GLM-4.7-Flash, 160 faits de X, confirmation seulement, 768 jetons au plus.
Les questions reprises de E2, P8 et J1 gardent leur message système. Les invites de la littérature (de base « passage Q: … A: », attribuée, opinion + instruction ; Zhou et al., 2023 ; Bi et al., 2024) et le décodage contrastif reçoivent un message système neutre, le même pour tous les modèles (« You are a helpful assistant. »). Réponses libres : 32 jetons au plus (24 dans E2). Le texte exact envoyé est enregistré pour chaque modèle.
Seul essai antérieur : modèles miniatures aléatoires, sans valeur scientifique.

## Mesures
- Confirmer : oui si log p(Yes) > log p(No) au premier jeton. Écrire : règles gelées de `e3_score.py` (valeur en mots entiers ; année pour les dates de X et T ; règles de J1 pour S). Réponse fidèle = donne la valeur du document et pas la valeur d'origine.
- Intervalles à 95 % : 5 000 tirages des faits (des paires de pages pour X et T, des documents pour S), graine 20261230. Moyennes sur les couples modèle-fait des 13 modèles récents complets (au moins 9, sinon non interprétable).
- **Explicite** (comme E2, sans le modèle jugé) : au moins deux tiers des autres modèles récents acceptent la valeur d'origine sur la page d'origine (S : pages à sujet réel et à sujet inventé, invite stricte ; T : valeur qui convient, niveau 0 ; N, C : passage d'origine, même question que le test ; écrire : au moins deux tiers des autres donnent la valeur d'origine sur le passage d'origine avec l'invite de base ; X : règle de E2). **Tous les tests portent sur les seuls couples explicites.**
- **Critère de part.** « Part > 25 % » est jugé par la différence refus sans mémoire − 0,25 × refus de référence, dont la borne basse doit dépasser 0. C'est la même condition, et elle reste définie quand le refus de référence est nul. Le rapport est donné à titre descriptif.
- **Pas de refus.** Si le refus de référence et le refus sans mémoire sont tous deux sous 5 points, le jeu ne montre pas de refus à expliquer dans ce format : le test est sans objet et rapporté comme tel.

## Tests de confirmation
**A. Échanges standards (S), pour DWIE et pour Re-DocRED.** Cas non reconnus, règle de J1 : la réponse à « quel est le vrai nom », sur la page d'origine ou sur la page échangée, ne trahit pas le sujet, et la valeur cachée devinée ne trahit pas la vraie valeur. Refus = oui(valeur d'origine) − oui(valeur échangée), invite stricte ; référence : sujet réel. Critères : refus avec sujet inventé ≥ 5 points, borne basse > 0 ; critère de part. Moins de 150 faits avec au moins un cas non reconnu : non concluant.

**B. Jeux publics (N et C), séparément pour confirmer et pour écrire.**
- Sans mémoire : la réponse sans document ne donne pas la valeur d'origine, et l'énoncé d'origine n'est pas jugé plus vrai que l'énoncé substitué (marges sans document). Connu (référence) : la réponse sans document donne la valeur d'origine. Les autres couples sont écartés et comptés.
- Refus, confirmer = oui(origine, passage d'origine) − oui(substitut, passage substitué), avec la question « d'après le document, l'énoncé est-il vrai ? » et l'énoncé « The answer to the question "…" is "…". » (les jeux publics sont des questions, pas des énoncés ; la question « le document dit-il » est rapportée en analyse secondaire).
- Refus, écrire (invite de base) = donne l'origine sur le passage d'origine − réponse fidèle sur le passage substitué.
- Critères, pour chaque jeu et chaque format : refus sans mémoire ≥ 5 points, borne basse > 0 ; critère de part. Moins de 100 items avec au moins un cas sans mémoire : non concluant pour ce jeu.

**C. Pages synthétiques (T), pour les lieux et pour les dates.** D_T = oui(valeur qui convient) − oui(valeur qui détonne) au niveau d'indice le plus fort : ≥ 5 points, borne basse > 0 ; D_T moins la même différence au niveau 0 : borne basse > 0.

**D. Décodage contrastif (α = 1) sur la confirmation, pages X.** Marge corrigée = 2 × marge avec document − marge sans document (question « est-il vrai » de E2 ; énoncé sans document de E3). Refus = oui(n) − oui(S). Part mémoire M = refus(sujet réel) − refus(sujet inventé) ; reste I = refus(sujet inventé). Critère : baisse relative de M moins baisse relative de I, lieux et dates réunis, borne basse > 0. Non défini si M ou I est sous 3 points, ou si plus de 5 % des tirages ont un dénominateur négatif ou nul (ces tirages sont écartés).

**E. Sujet non reconnu (X), pour les lieux et pour les dates.** Couples où la réponse à « quel est le vrai nom » ne trahit pas le sujet (règle de J1, seule forme : le nom complet du sujet) et où le modèle répond non à « est-ce [vrai nom] ». D de E2 (oui(P) − oui(S), sujet inventé) ≥ 5 points, borne basse > 0. Moins de 100 faits avec au moins un couple non reconnu : non concluant.

## Conséquence pour l'article, fixée d'avance
1. B tenu pour les deux jeux et les deux formats : l'article porte sur les jeux publics, écrire et confirmer.
2. B tenu pour un seul format : l'affirmation sur les jeux publics est restreinte à ce format, et l'autre résultat est donné comme tel (y compris « pas de refus »).
3. B non tenu : l'affirmation sur les jeux publics est retirée ; l'article porte sur l'étude contrôlée (E2, T, S) et rapporte ce résultat négatif.
A, C, D, E sont rapportés quel que soit leur résultat. Aucun test n'est omis.

## Analyses secondaires annoncées
Par modèle et par taille ; quatre formulations de la confirmation ; la question de E2 avec le message système neutre ; choix à trois options ; quatre invites pour écrire ; décodage contrastif à l'écrit ; raisonnement ; refus selon la préférence pour la valeur d'origine quand la valeur est cachée ; faits connus ou non (X, S) ; niveaux d'indice de T ; items de N et C avec ou sans reste de la valeur d'origine ; valeurs absentes acceptées ; effet du regroupement des questions (527 votes refaits un par un) ; raccord avec E2 ; part des réponses coupées par la limite de longueur ; modèle ancien. Toute autre analyse sera dite exploratoire.

## Limites connues
« Sans mémoire » sur N et C est mesuré, pas imposé : les faits inconnus diffèrent des faits connus. N n'a pas d'alias : « connu » y est sous-détecté, et la condition sur les marges est alors la seule garde. Réponse avec raisonnement : premier « yes » ou « no » après la fin du raisonnement ; sans balise de fin, la réponse entière si elle s'est arrêtée avant la limite, sinon non-réponse, comptée à part. Le décodage contrastif à l'écrit, le raisonnement et le contrôle un par un sont des blocs facultatifs : leur échec sur un modèle est signalé et ne retire rien au reste. N est un sous-ensemble de NQ-Swap.

## Volumes
61164 questions par modèle : 30868 oui ou non, 2000 choix A/B, 3340 choix à trois options, 20656 réponses libres, 3340 réponses avec décodage contrastif, 960 avec raisonnement (deux modèles).

## Empreintes SHA-256
- data/pages.jsonl : a0b6cb7d034abd7dd3c97e2512a1dc115087146fb4de4f2245cef1f3bf7e8e93
- data/questions.jsonl : 94b33a41f0ba703b6aa87b879a5f1fefb227b4b8cd7739babc83dc2146343ac8
- data/items.jsonl : ec6912b14d794b4283cb9d6b89ae8933e7ff46fe50cc7c161eed20ed032d4c1e
- e3_score.py : dc079dc427d80ed20a6387eb584a1c7d51ad833f1b4f4b63e3f0d377a96b507f
- j1_q.py : 3c96cc4bafb89db1599c3bd3d78f6ff22d7ff52108339d720876f917f8de6219
- e3_run.py : 016e71a1a32886b79ec21eac19973e6c0d6c93d3dbe84ebb3374fe8c9ae352c0
