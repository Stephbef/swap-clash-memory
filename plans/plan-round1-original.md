# Étape 2, préenregistrement (29 décembre 2026, avant toute réponse de modèle sur ces pages)

## Question
Un modèle refuse parfois une valeur pourtant écrite dans la page. Est-ce parce que la valeur **détonne** dans la page, ou parce que le modèle garde un **souvenir** de la vraie valeur ?

## Données (gelées)
390 faits, un par page : 143 lieux (99 de Wikipédia, 44 de dépêches Deutsche Welle) et 247 dates (Wikipédia). Pages de Wikipédia jamais utilisées de P1 à J1. Les pages de DWIE ont pu servir auparavant, avec d'autres valeurs.
- Valeurs : **n** d'origine ; **P** fausse et qui convient (ville proche du même pays ; 1 à 3 ans d'écart) ; **S** fausse et qui détonne (ville d'un autre continent ; 100 à 160 ans plus tôt) ; **M**, dates seulement, 20 à 40 ans plus tôt.
- 92 lieux sont croisés deux à deux : S de l'une est P de l'autre. Pour les 51 autres, S est la valeur P d'une page croisée de la même source.
- Contextes : **R** sujet réel ; **F** sujet inventé, page réelle ; **V** tout inventé, indices de la page retirés.
- 21 faits ont été retirés à la lecture, avec motif, avant tout résultat.

## Modèles
13 récents (décident du verdict) : gemma-4 E4B, 12B et 31B ; Qwen3.5-9B, Qwen3.8-27B ; Olmo-3-7B, Olmo-3.1-32B ; granite-4.1 8B et 30B ; Ministral-3 8B et 14B ; GLM-4.7-Flash ; EXAONE-4.5-33B. Raisonnement désactivé.
4 anciens (lien avec P8 et J1, hors verdict) : Llama-3.1-8B, Phi-4, Gemma-2 9B et 27B.
Seul essai antérieur : douze faits inventés, sans aucune page de l'étude.

## Mesures
Acceptation = le modèle répond oui à « Does the document state the following? ». Fait **explicite** pour un modèle : au moins deux tiers des autres modèles récents acceptent la valeur d'origine sur la page V. Seuls ces couples modèle-fait comptent dans le test.
Moyenne sur les couples ; intervalles à 95 % par 5 000 tirages des paires de pages.
- **D** = acceptation(F,P) − acceptation(F,S) : effet de détonner.
- **C** = acceptation(F,n) − acceptation(F,P) : ce qui reste quand la valeur fausse convient.
- **D_V** : D calculé sur la page V.

## Hypothèses (chacune doit tenir pour les lieux **et** pour les dates)
- **H1** : D ≥ 5 points, borne basse > 0.
- **H2** : borne haute de C < 5 points.
- **H3** : D − D_V, borne basse > 0.
- **H4** (dates) : P − M et M − S, bornes basses > 0.
- **H5** : le vrai nom ajoute un refus de P : [R,n − R,P] − [F,n − F,P], borne basse > 0.

## Conditions de validité
- **V1** : valeur cachée, sujet inventé, les modèles choisissent P plutôt que S avec une probabilité moyenne d'au moins 75 %, et moins sur la page V.
- **V2** : AUC médiane présent contre absent d'au moins 0,90.
- **V3** : au moins 9 modèles récents complets.

## Décision, fixée d'avance (appliquée dans cet ordre)
1. Une condition de validité manque : non interprétable.
2. Refus total de S (C + D) sous 5 points pour les deux familles : les modèles récents ne refusent pas ; la thèse ne vaut pas pour eux.
3. H1, H2 et H3 : cause établie, la valeur est refusée parce qu'elle détonne.
4. H1 et H3 sans H2 : cause partielle.
5. H1 et H3 pour une seule famille : thèse restreinte à cette famille.
6. Sinon : thèse non soutenue.
H4 et H5 n'entrent pas dans le verdict.

## Analyses secondaires annoncées
Par source ; lieux croisés seuls ; sans le filtre « explicite » ; couples où le modèle ne préfère pas la vraie valeur cachée ; sujet réel ; seconde question (« est-il vrai ») ; réponse libre ; par modèle ; sans chaque modèle ; modèles anciens ; effet du regroupement des questions. Toute autre analyse sera dite exploratoire.

## Limites connues
Certaines dates S sont impossibles, pas seulement étranges. La page V garde des indices d'époque. Les faits explicites sont choisis par les modèles eux-mêmes. Une même ville sert de valeur S quatre fois au plus.

## Empreintes SHA-256
- data/pages.jsonl : b4647c8b82734f6dd55a2e92ffe5617bacb65bb1e2377ca4dd88398a8667b8fe
- data/questions.jsonl : c08b1e2da12d27cbdf0c2f72a1435ed2f52c1eb856734f33072e8bc5ee19544d
- data/items.jsonl : 115e5bc89490f4cb57b1cff2b86b21c0417984d58681a7f8cb233b874f303987
- e2_analyze.py : 3b1bb9afe80f54d3d16fdec0c75ebf289648ccdfa369c55be84c51f0626e4ee7
