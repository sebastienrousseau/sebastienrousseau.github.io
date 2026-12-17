---
title: "IA générative en 2023 : comment ça marche, où ça atterrit"
subtitle: "Intelligence artificielle appliquée à la banque et aux services financiers"
description: "Explorez l'IA générative en 2023 : comment elle fonctionne, où elle s'implante d'abord dans les services financiers, et les questions éthiques et architecturales à se poser."
date: "November 12, 2023"
language: "fr"
locale: "fr_FR"
banner: "https://cloudcdn.pro/stocks/images/getty-images-aTWKwJllPOA.webp"
banner_alt: "Concept IA, rendu 3D, image conceptuelle"
keywords: "IA générative, technologie, futur, impact, éthique, synergies, innovation, créativité, transformation, évolution"
---


![Visualisation abstraite d'un réseau neuronal dans des tons de bleu et de violet représentant le traitement par l'IA](https://cloudcdn.pro/stocks/images/getty-images-aTWKwJllPOA.webp).class=\"img-fluid clearfix\"

> **Résumé / Points clés à retenir**
>
> - **L'architecture qui a tout changé.** L'article de 2017 sur le Transformer a introduit l'« auto-attention » : un mécanisme qui calcule les poids de pertinence entre chaque paire de tokens de l'entrée, remplaçant ainsi le traitement séquentiel des RNN par des opérations matricielles parallélisables. Tous les grands modèles linguistiques de 2023 sont des variantes du Transformer ([Vaswani et al., 2017](https://arxiv.org/abs/1706.03762 "Attention Is All You Need")).
> - **GPT-4, la référence de 2023.** Lancé en mars 2023, GPT-4 a obtenu un score se situant dans le 90e centile à l'examen du barreau américain, dans le 99e centile à la partie verbale du GRE, et a démontré sa capacité à mener un raisonnement en plusieurs étapes à partir de documents volumineux. Il a ainsi établi la référence en matière de capacités que les modèles suivants se sont efforcés d'égaler ou de dépasser ([OpenAI, 2023](https://arxiv.org/abs/2303.08774 "GPT-4 Technical Report")).
> - **Les modèles à poids ouvert ont démocratisé l'accès.** Le modèle Llama 2 de Meta (juillet 2023) et le modèle Mistral 7B de Mistral AI (septembre 2023) ont démontré que des modèles dont les capacités rivalisaient avec celles de la classe GPT-3.5 pouvaient fonctionner sur une infrastructure privée, répondant ainsi aux exigences en matière de résidence des données des secteurs réglementés.
> - **Projets pilotes dans le secteur des services financiers en 2023.** Parmi les déploiements à grande échelle réalisés d'ici fin 2023 figuraient l'analyse des contrats juridiques (recherche « DocLLM » de JPMorgan), le suivi des évolutions réglementaires et les outils destinés à améliorer la productivité des développeurs. Goldman Sachs a indiqué que 10 000 développeurs utilisaient en interne des assistants de codage basés sur l'IA.
> - **Les hallucinations constituent un frein à la production.** Les modèles de langage de grande envergure (LLM) génèrent, à une fréquence non négligeable, des résultats qui semblent plausibles mais qui sont factuellement erronés. Dans les cas d'usage réglementés — décisions de crédit, avis de conformité, informations destinées aux clients —, l'hallucination n'est pas un simple défaut superficiel ; il s'agit d'un risque réglementaire et de responsabilité civile nécessitant des mesures d'atténuation au niveau de l'architecture, telles que la génération augmentée par la recherche (RAG).

---

## Fonctionnement de l'architecture Transformer

Tous les modèles linguistiques majeurs déployés en 2023 — GPT-4, Claude 2, Llama 2, Mistral, Falcon — reposent sur l'architecture « Transformer » présentée dans l'article de 2017 intitulé « Attention Is All You Need ». La compréhension de ce mécanisme fondamental permet d'expliquer à la fois pourquoi ces modèles fonctionnent et dans quels cas ils échouent.

**Tokens et représentations.** Le modèle commence par diviser le texte d'entrée en tokens de sous-mots (généralement à l'aide d'un codage par paires d'octets). Chaque token est associé à un vecteur de haute dimension (une représentation) qui code ses relations sémantiques avec d'autres tokens, apprises lors du pré-entraînement.

**Auto-attention.** Pour chaque token, le modèle calcule trois vecteurs : une requête (ce que ce token recherche), une clé (ce que ce token propose) et une valeur (ce que ce token apporte). Les scores d'attention sont calculés en effectuant le produit scalaire de chaque « Query » par rapport à toutes les « Keys », en appliquant la fonction softmax pour obtenir des poids, puis en additionnant les « Values » pondérées par ces scores. Cela signifie que chaque token prête attention simultanément à tous les autres tokens de la fenêtre de contexte — c'est ce mécanisme qui confère aux transformateurs leur capacité à gérer les dépendances à longue portée.

**Attention à têtes multiples.** Plusieurs têtes d'attention fonctionnent en parallèle, chacune apprenant différents types de relations (syntaxiques, sémantiques, positionnelles). Leurs sorties sont concaténées puis projetées de manière linéaire.

**Couches de propagation vers l'avant.** Après l'attention, chaque position subit deux transformations linéaires avec une activation non linéaire. Cette couche effectue des calculs indépendamment pour chaque token, capturant ainsi les transformations des caractéristiques locales.

**Échelle.** On estime que GPT-4 compte plus d'un billion de paramètres (chiffre non confirmé par OpenAI). Llama 2 70B en utilise 70 milliards. Mistral 7B en utilise 7 milliards, et recourt à l'attention par requêtes groupées et à l'attention par fenêtre glissante pour gagner en efficacité. Les modèles de plus grande taille font généralement preuve d'une meilleure capacité de raisonnement « zero-shot » et « few-shot » — ces capacités émergentes qui les rendent utiles pour des tâches pour lesquelles ils n'ont pas été explicitement entraînés.

## Le paysage des modèles pour 2023

L'année 2023 a donné lieu à davantage de lancements de modèles majeurs que n'importe quelle autre année auparavant :

**GPT-4 (OpenAI, mars 2023).** Multimodal (entrée texte + image), fenêtre contextuelle pouvant atteindre 128 000 tokens dans la variante ultérieure GPT-4 Turbo, fort raisonnement en plusieurs étapes. A établi la référence en matière de tâches dans les domaines professionnels.

**Claude 2 (Anthropic, juillet 2023).** Fenêtre de contexte de 100 000 tokens (la plus longue au moment de son lancement), excellentes performances sur des tâches impliquant des documents volumineux, telles que la révision de contrats et l'analyse réglementaire. Entraînement à l'IA constitutionnelle visant à réduire les résultats préjudiciables.

**Llama 2 (Meta, juillet 2023).** Version « open-weight » disponible dans des variantes de 7 milliards, 13 milliards, 34 milliards et 70 milliards de paramètres. Utilisation commerciale autorisée. Déploiement sur site pris en charge pour les secteurs réglementés. A donné naissance à des centaines de variantes optimisées (Code Llama, Vicuna, WizardLM).

**Mistral 7B (Mistral AI, septembre 2023). Avec ses** 7 milliards de paramètres, il surpasse Llama 2 13B dans la plupart des tests de performance. L'attention par requêtes groupées et l'attention par fenêtre glissante réduisent le coût de l'inférence. Il s'agit du premier modèle européen de pointe d'envergure, particulièrement pertinent dans le contexte du RGPD et de la loi européenne sur l'IA.

**Falcon 180B (TII, septembre 2023).** Modèle à poids ouverts de 180 milliards de paramètres, entraîné sur 3 500 milliards de tokens issus des données RefinedWeb. A démontré que les modèles à poids ouverts pouvaient atteindre une échelle comparable à celle du GPT-4.

## Les premiers domaines d'application de l'IA générative dans le secteur des services financiers

À la fin de l'année 2023, les établissements financiers étaient passés de la phase d'expérimentation interne à celle de programmes pilotes structurés dans plusieurs cas d'usage distincts :

**Productivité des développeurs.** Les outils de génération de code (GitHub Copilot, Amazon CodeWhisperer, modèles optimisés en interne) sont devenus la catégorie la plus largement déployée. Goldman Sachs a indiqué que 10 000 développeurs avaient accès à une assistance au codage basée sur l'IA. Morgan Stanley a déployé GPT-4 en interne pour aider ses conseillers financiers à extraire des informations d'une base de connaissances contenant 100 000 documents.

**Traitement des documents juridiques et réglementaires.** L'extraction de clauses contractuelles, le suivi des évolutions réglementaires et la cartographie de la conformité ont constitué les projets pilotes les plus fructueux. Les recherches menées par JPMorgan sur le DocLLM ont démontré que les modèles linguistiques tenant compte de la mise en page des documents obtenaient de meilleurs résultats que les modèles linguistiques génériques (LLM) dans les tâches de compréhension de documents financiers.

**Renforcement du service client.** Les banques ont déployé des assistants basés sur des modèles de langage de grande envergure (LLM) pour traiter les demandes des clients en première ligne, avec une intervention humaine pour les conseils soumis à réglementation. Principales contraintes : le modèle ne peut pas fournir de conseils soumis à réglementation, ne doit pas inventer de conditions relatives aux produits et doit pouvoir faire l'objet d'un audit.

**Génération de rapports KYC et AML.** La synthèse de schémas transactionnels complexes et de profils clients à l'intention des analystes — qui remplace ce qui était auparavant un travail de rédaction manuel — s'est imposée comme un cas d'usage fiable présentant un risque moindre d'« hallucination », car le modèle synthétise les données fournies plutôt que de générer des affirmations inédites.

## Les risques liés à la production

Le passage de l'environnement de démonstration à l'environnement de production dans le secteur des services financiers a mis en évidence une série de risques qui ont nécessité des solutions architecturales :

**Hallucination.** Les modèles de langage de grande envergure (LLM) génèrent des résultats erronés qui semblent pourtant fiables, à des fréquences qui varient selon le type de tâche et le modèle. Dans le cadre de tâches de rappel de faits, même GPT-4 produit des hallucinations à des fréquences inacceptables pour des avis de conformité ou des informations relatives au crédit. La principale mesure d'atténuation consiste à recourir à la génération augmentée par la recherche (RAG) : ancrer la sortie du modèle dans des documents récupérés et vérifiables plutôt que de se fier uniquement aux connaissances paramétriques.

**Injection de prompts.** Les entrées malveillantes intégrées dans des documents ou des messages d'utilisateurs peuvent modifier le comportement du modèle. Dans le secteur des services financiers, où les modèles de langage à grande échelle (LLM) traitent des documents non fiables (contrats, e-mails, demandes de clients), l'injection de prompts constitue un risque de sécurité concret, et non pas seulement théorique.

**Fuite de données.** Les modèles affinés ou entraînés à partir de données confidentielles peuvent reproduire ces données dans leurs résultats — ce qui constitue un risque important pour les informations personnelles identifiables, les positions de trading et les informations clients. Les contrôles architecturaux (déploiement privé, gestion des données en contexte, filtrage des résultats) sont obligatoires et non facultatifs.

**Provenance et vérifiabilité des modèles.** Les autorités de régulation attendent des établissements financiers qu'ils justifient leurs décisions automatisées. Un modèle de langage de grande capacité (LLM) qui génère une évaluation de crédit sans piste de raisonnement vérifiable ne satisfait pas aux exigences d'explicabilité prévues par l'article 22 du RGPD, par les dispositions relatives à l'IA à haut risque de la loi européenne sur l'IA, ni par les recommandations existantes de la FCA en matière de risque lié aux modèles.

**Des connaissances obsolètes.** Les grands modèles de langage (LLM) ont des limites en matière de formation. Un modèle formé sur des données allant jusqu'au début de l'année 2023 n'a pas connaissance des changements réglementaires, des décisions tarifaires ou des événements de marché survenus après cette date — ce qui constitue une limitation importante pour les cas d'usage liés à la conformité en temps réel ou à l'analyse du marché, en l'absence de RAG ou de recherche en temps réel.

## Exigences en matière de gouvernance avant le déploiement

Les professionnels des services financiers en activité en 2023 n'ont pas attendu que la situation réglementaire soit clarifiée pour passer à l'action ; toutefois, les principales institutions ont adopté des cadres de gestion des risques liés aux modèles (MRM) inspirés des directives SR 11-7 et SS3/18 :

**Inventaire et documentation des modèles.** Les modèles de langage à grande échelle (LLM) déployés pour des fonctions métier doivent faire l'objet d'une documentation précisant la provenance des données d'entraînement, la méthodologie de réglage fin, les modes de défaillance connus et les performances sur des ensembles de validation spécifiques au domaine.

**Contrôles impliquant une intervention humaine.** Pour les documents soumis à réglementation (décisions de crédit, avis de conformité, informations destinées aux clients), l'examen par un être humain est resté obligatoire en 2023. L'automatisation a été mise en œuvre pour la rédaction et la synthèse ; la validation finale restait toutefois du ressort d'un être humain.

**Risque lié au fournisseur.** L'utilisation d'une API de modèle tierce (OpenAI, Anthropic, Google) entraîne un risque de concentration des fournisseurs, un risque lié à la localisation des données et un risque lié à la modification des modèles (les fournisseurs peuvent mettre à jour les modèles sans préavis). Les contrats d'entreprise et les déploiements privés permettent d'atténuer partiellement ces risques.

**Engagement réglementaire.** La FCA, la PRA, la BCE et la FINRA ont toutes publié des documents ou prononcé des discours sur la gouvernance de l'IA en 2023. Le message est unanime : les cadres existants en matière de risque lié aux modèles s'appliquent à l'IA, et les entreprises devraient prendre les devants en documentant leur approche de gouvernance avant même la publication de directives officielles.

## Foire aux questions

**Quelle est la différence entre un grand modèle linguistique et un modèle de base ?**

Un modèle linguistique de grande envergure (LLM) est un modèle entraîné sur des données textuelles à grande échelle afin de prédire et de générer du langage. Un modèle de base est un terme plus général désignant tout grand modèle pré-entraîné pouvant être adapté (affiné ou alimenté par des invites) à de multiples tâches en aval — y compris les LLM, mais aussi les modèles de vision, les modèles de code et les modèles multimodaux. GPT-4 est à la fois un LLM et un modèle de base. DALL-E 3 est un modèle de base, mais pas un LLM. Dans la pratique, ces termes sont souvent utilisés de manière interchangeable lorsqu'il est question de systèmes de génération de texte.

**Qu'est-ce que la « génération augmentée par la recherche » et en quoi est-ce important pour les services financiers ?**

Le RAG associe un modèle linguistique à un système de recherche : plutôt que de s'appuyer uniquement sur les connaissances paramétriques du modèle (ce qu'il a appris pendant l'entraînement), le RAG récupère des documents pertinents au moment de l'inférence et les fournit comme contexte. Cela réduit considérablement les « hallucinations » lors de tâches factuelles, car le modèle synthétise le texte fourni plutôt que de se remémorer des faits appris. Dans le domaine des services financiers, RAG permet des cas d'usage tels que le suivi des évolutions réglementaires (qui permet de toujours récupérer les règles en vigueur) et l'examen des contrats (qui ancrent le modèle dans le texte réel du contrat), qui seraient trop sujets aux « hallucinations » avec une approche de génération pure.

**Comment les établissements financiers doivent-ils aborder la loi européenne sur l'IA en ce qui concerne les déploiements d'IA générative en 2023 ?**

En 2023, la loi européenne sur l'IA était encore en cours d'adoption (adoptée par le Parlement européen en mars 2024, entrée en vigueur en août 2024). Toutefois, les institutions exerçant des activités dans l'UE ou comptant des clients européens évaluaient déjà leurs projets en cours. Les systèmes d'IA à haut risque utilisés dans la notation de crédit, les décisions en matière d'emploi et les infrastructures critiques nécessitent des évaluations de conformité, des mécanismes de contrôle humain et la mise en place de journaux d'audit. Les modèles d'IA à usage général (GPAI) — qui incluent des modèles de base tels que le GPT-4 — sont soumis à un ensemble d'exigences spécifiques en matière de transparence et de risque systémique. Les entreprises qui ont entamé leurs travaux de documentation et de gouvernance dès 2023 étaient mieux préparées pour respecter les échéances de mise en œuvre.

**Quelle est la différence concrète entre le « fine-tuning » et le « prompt engineering » dans le cadre des déploiements de modèles de langage à grande échelle (LLM) en entreprise ?**

Le réglage fin modifie les poids du modèle en poursuivant l'entraînement sur des données spécifiques à un domaine — il permet au modèle d'acquérir de nouvelles connaissances et de nouveaux schémas comportementaux. Il nécessite des données d'entraînement étiquetées, une capacité de calcul et une maintenance continue à mesure que les modèles de base sont mis à jour. L'ingénierie des invites (notamment les exemples « few-shot » et les invites système) façonne le comportement au moment de l'inférence sans modifier les poids — elle est plus rapide à mettre en œuvre et à mettre à jour, mais limitée par ce que le modèle de base connaît déjà. Pour la plupart des déploiements dans le secteur des services financiers en 2023, la combinaison du RAG et de l'ingénierie des invites constituait le point de départ privilégié ; le réglage fin était réservé aux cas où le modèle devait apprendre une terminologie propriétaire ou adopter des formats de sortie stricts.

## Références

- Vaswani, A., et al., (2017). [Attention Is All You Need ⧉](https://arxiv.org/abs/1706.03762 "Attention Is All You Need").
- OpenAI, (2023). [Rapport technique sur GPT-4 ⧉](https://arxiv.org/abs/2303.08774 "GPT-4 Technical Report").
- Touvron, H., et al., Meta AI, (2023). [Llama 2 : modèles de base ouverts et modèles de chat affinés ⧉](https://arxiv.org/abs/2307.09288 "Llama 2").
- Jiang, A., et al., Mistral AI, (2023). [Mistral 7B ⧉](https://arxiv.org/abs/2310.06825 "Mistral 7B").
