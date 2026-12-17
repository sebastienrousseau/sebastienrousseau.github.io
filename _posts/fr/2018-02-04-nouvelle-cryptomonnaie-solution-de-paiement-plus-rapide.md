---
title: "Dévoiler une nouvelle cryptomonnaie et une solution de paiement plus rapide"
seo_title: "Une nouvelle cryptomonnaie pour des paiements plus rapides"
subtitle: "EXTC Network : une vision pour des paiements instantanés sur blockchain"
description: "Début 2018, la plateforme EXTC explorait des paiements transfrontaliers plus rapides grâce aux contrats intelligents ERC-223 sur Ethereum."
date: "February 4, 2018"
language: "fr"
locale: "fr_FR"
banner: "https://cloudcdn.pro/stocks/images/laureen-missaire-DBbuhMbAIsQ.webp"
banner_alt: "Ordinateur portable éteint sur une table en bois marron"
keywords: "EXTC Network, cryptomonnaie, paiements plus rapides, Ethereum, EIP20, smart contracts, blockchain, paiements transfrontaliers, inclusion financière"
---


![Un immeuble très haut qui comporte de nombreux trous](https://cloudcdn.pro/stocks/images/laureen-missaire-DBbuhMbAIsQ.webp).class=\"img-fluid clearfix\"

> **Résumé / Points clés à retenir**
>
> - **L'hypothèse centrale.** Les contrats intelligents d'Ethereum pourraient remplacer le circuit de paiement transfrontalier passant par les banques correspondantes, permettant un règlement en quelques secondes plutôt qu'en plusieurs jours et éliminant les frais de 3 à 7 % ([Banque mondiale, 2018](https://www.worldbank.org/en/topic/migrationremittancesdiasporaissues/brief/migration-remittances-data "World Bank Remittance Prices")).
> - **La contribution spécifique de la norme ERC-223.** Cette norme a corrigé la faille de perte silencieuse de jetons présente dans la norme ERC-20 en exigeant que les contrats intelligents exposent une fonction `tokenFallback`, ce qui permet d'annuler les transferts ayant échoué plutôt que de détruire les jetons de manière irréversible ([EIP d'Ethereum](https://eips.ethereum.org/EIPS/eip-20 "EIP-20: Token Standard")).
> - **Les primitives de paiement d'EXTC.** La conception du token permettait des transferts atomiques uniques, des ordres permanents déclenchés à une date donnée, des versements d'entreprise à signatures multiples et des microcrédits instantanés garantis par des sûretés — le tout sans recourir à un organisme de compensation.
> - **Ce que l'expérience a révélé.** La conception technique était cohérente, mais le réseau principal d'Ethereum ne traitait, en 2018, qu'environ 15 transactions par seconde. Pour faire face à un volume de paiements à grande échelle, il fallait recourir à des solutions de couche 2 qui n'étaient pas encore prêtes à être mises en production.
> - **Héritage.** Les concepts architecturaux d'EXTC — monnaie programmable, règlement atomique, logique des jetons intégrant la conformité — ont refait surface dans des protocoles DeFi ultérieurs, des conceptions de CBDC et des cadres de dépôt en tokenisation.

---

## Le problème : les paiements transfrontaliers en 2018

Au début de l'année 2018, les paiements internationaux étaient, par nature, lents, coûteux et opaques. Un virement de particulier du Royaume-Uni vers l'Asie du Sud-Est impliquait généralement deux à quatre banques correspondantes, chacune prélevant des frais et allongeant d'un jour la chaîne de règlement. La base de données « Remittance Prices Worldwide » de la Banque mondiale a enregistré un coût moyen mondial de 6,9 % pour un virement de 200 dollars américains au premier trimestre 2018.

Les cryptomonnaies avaient déjà démontré que la monnaie numérique de pair à pair était techniquement réalisable. Le Bitcoin réglait les transactions à l'échelle mondiale en une dizaine de minutes environ, et la couche programmable d'Ethereum a introduit les contrats intelligents — un code à exécution automatique permettant d'intégrer directement les règles de paiement dans le transfert lui-même. C'est dans cet espace de conception, situé entre ce qui était techniquement possible sur la chaîne et ce qu'offrait le système bancaire de correspondance traditionnel, qu'EXTC s'est positionné.

## Les fondements techniques : la norme ERC-20 et ses failles

La norme ERC-20, officialisée dans la proposition d'amélioration d'Ethereum n° 20, a défini l'interface canonique des jetons fongibles : `balanceOf`, `transfer`, `transferFrom`, `approve` et `allowance`. Début 2018, l'ERC-20 était la norme dominante en matière de jetons, avec des centaines de jetons déployés sur le réseau principal.

Cependant, le standard ERC-20 présentait un problème structurel. Lorsque des jetons étaient envoyés directement à l'adresse d'un contrat intelligent à l'aide de la fonction standard `transfer`, le contrat n'avait aucun moyen de détecter le transfert entrant ni d'y donner suite. Les jetons envoyés de cette manière se retrouvaient définitivement bloqués. La communauté Ethereum a estimé que des millions de dollars de jetons ERC-20 avaient ainsi été perdus à la mi-2018.

La norme ERC-223, proposée par Dexaran sur le système de suivi des tickets GitHub d'Ethereum, a remédié à ce problème en imposant aux contrats destinataires l'obligation d'implémenter la fonction `tokenFallback(address _from, uint _value, bytes _data)`. Si le contrat destinataire n'implémentait pas `tokenFallback`, le transfert était annulé et les jetons étaient restitués à l'expéditeur. Cela rendait les transferts ERC-223 atomiques : soit le contrat acceptait les jetons et exécutait sa logique, soit la transaction échouait proprement.

## La conception du jeton EXTC

Le jeton « Express Transaction Credits » a été conçu autour de cinq caractéristiques fondamentales :

- **Nom, symbole et décimales.** Champs d'identité standard ERC-223, avec 18 décimales pour une précision au sous-cent près.
- **Offre totale.** Fixée au moment de la création, ce qui fait de l'EXTC un actif déflationniste, car les jetons perdus ou non réclamés ne peuvent pas être réémis.
- **Solde et transfert.** Fonctions standard de lecture et d'écriture, étendues pour répondre à l'exigence de la norme ERC-223 relative à `tokenFallback`.
- **Prise en charge des signatures multiples.** Les décaissements de l'entreprise nécessitaient la cosignature de plusieurs adresses autorisées avant leur exécution, ce qui permettait de disposer de pistes d'audit sans recourir à une chambre de compensation centralisée.
- **Virements programmés.** Une fonction de virement permanent permettait à EXTC de programmer des paiements futurs — une fonctionnalité qui, dans le cadre des virements bancaires traditionnels, nécessitait une instruction externe pour être mise en œuvre.

## Primitives de paiement : la plateforme ciblée

L'architecture d'EXTC a été conçue pour remplacer quatre processus de paiement spécifiques que les anciens systèmes géraient de manière inefficace :

**Paiements** **Single Atomic** : un virement ponctuel réglé en une seule transaction Ethereum, généralement en 15 à 30 secondes sur le réseau principal de 2018.

**Ordres permanents basés sur le temps** — virements récurrents codés sous forme d'appels de contrats intelligents à déclenchement temporel, ce qui évite à la banque de devoir recevoir et réexécuter des instructions périodiques.

**Paiements groupés d'entreprise** — paiements effectués en lot à plusieurs bénéficiaires au cours d'une même transaction, chaque virement individuel nécessitant une autorisation par signatures multiples, ce qui permet de réduire les coûts et le risque de contrepartie.

**Prêts instantanés garantis par des actifs** — les emprunteurs ont bloqué des jetons EXTC à titre de garantie dans un contrat intelligent ; le contrat a débloqué automatiquement le montant du prêt dès sa réception, sans intervention d'un comité de crédit ni délai de souscription.

## Ce que l'expérience a révélé

La conception de l'EXTC était techniquement cohérente. La fondation ERC-223 a remédié à la faille de sécurité la plus importante de la norme de jetons dominante, et les primitives de paiement correspondaient directement à des flux de travail réels que les relations bancaires de correspondance géraient de manière inefficace.

La contrainte pratique résidait dans le débit d'Ethereum. Au premier trimestre 2018, le réseau principal traitait en moyenne 15 transactions par seconde, avec une limite de gaz d'environ 8 millions par bloc. Un réseau de paiement traitant ne serait-ce qu'une infime partie du volume mondial des transferts de fonds — la Banque mondiale estimait à 270 millions le nombre de migrants envoyant de l'argent dans leur pays d'origine en 2017 — aurait saturé le réseau principal en quelques minutes.

Les solutions d'évolutivité de couche 2, en particulier les « state channels » et les premières versions de ce qui allait devenir la technologie « rollup », faisaient l'objet de recherches actives en 2018, mais n'étaient pas encore prêtes à être déployées en production. Le Lightning Network venait tout juste d'être lancé sur le réseau principal de Bitcoin en janvier 2018, avec des réserves importantes. Les conditions techniques préalables permettant à un réseau de paiement basé sur la blockchain de fonctionner à l'échelle des banques correspondantes n'existaient pas encore.

## Les idées qui ont survécu

Plusieurs concepts architecturaux issus d'EXTC et de projets contemporains liés à la tokenisation ont été validés par les développements ultérieurs :

**L'argent programmable** — qui consiste à intégrer directement les règles de paiement dans la logique des transferts — est devenu une caractéristique centrale des protocoles de prêt DeFi tels que Compound et Aave, lancés respectivement en 2018 et 2020.

**Le règlement atomique sans chambre de compensation** — c'est-à-dire le principe selon lequel un transfert aboutit intégralement ou est annulé — constitue désormais une exigence de conception dans les cadres de dépôt en tokenisation et les architectures de CBDC de gros étudiées par les banques centrales, notamment la Banque d'Angleterre et la Banque centrale européenne.

**Les jetons intégrant des exigences de conformité** — c'est-à-dire dont les restrictions de transfert et les obligations de déclaration sont codées dans le contrat du jeton lui-même — apparaissent dans les normes réglementées relatives aux jetons, telles que l'ERC-1400 (jetons de valeur), ainsi que dans les conceptions de la couche de conformité du projet Agorá et d'autres expériences similaires de tokenisation menées par plusieurs banques centrales.

L'expérience EXTC n'a pas atteint l'échelle de production, mais les questions qu'elle a soulevées — concernant le règlement programmable, les transferts atomiques et les règles de paiement auto-exécutoires — étaient les bonnes questions pour 2018. Il a fallu encore cinq ans pour que l'infrastructure nécessaire pour y répondre arrive à maturité.

## Foire aux questions

**Qu'était l'ERC-223 et pourquoi EXTC l'a-t-il utilisé à la place de l'ERC-20 ?**

Les jetons ERC-20 envoyés directement à des adresses de contrats intelligents étaient perdus sans que cela soit signalé, car les contrats n'avaient aucun moyen de détecter le transfert entrant. La norme ERC-223 a remédié à ce problème en exigeant que les contrats destinataires implémentent une fonction `tokenFallback` ; en l'absence de cette fonction, le transfert était annulé au lieu de brûler les jetons. EXTC a adopté la norme ERC-223 afin de rendre tous les transferts sur la chaîne atomiques et sécurisés.

**Pourquoi les premiers projets de jetons de paiement n'ont-ils pas réussi à se développer suffisamment pour remplacer le système de correspondance bancaire ?**

En 2018, le réseau principal d'Ethereum traitait environ 15 transactions par seconde. À lui seul, le volume mondial des transferts de fonds — sans compter le financement du commerce ni les paiements d'entreprise — nécessiterait des dizaines de milliers de transactions par seconde. L'infrastructure de scalabilité de couche 2 nécessaire pour atteindre ce débit n'était pas prête à être mise en production avant 2021–2023.

**Qu'est-il advenu des idées qui ont présidé à la création d'EXTC ?**

Les concepts fondamentaux — règles de paiement programmables, règlement atomique, logique des jetons intégrant la conformité — ont été adoptés par les protocoles DeFi, les normes réglementées relatives aux jetons de sécurité (ERC-1400) et les travaux de recherche sur la monnaie numérique de la banque centrale. Les cadres de dépôt tokenisés actuellement testés par les banques commerciales trouvent leur origine directe dans les questions de conception soulevées pour la première fois par les premières expériences de jetons de paiement telles que l'EXTC.

**En quoi le modèle EXTC de 2018 diffère-t-il des propositions de dépôts en tokenisation de 2026 ?**

Le modèle de règlement est similaire : des jetons représentant des créances monétaires, transférés de manière atomique sur un registre distribué. Les principales différences sont les suivantes : (1) les dépôts tokenisés 2026 constituent des passifs des banques commerciales plutôt que des jetons au porteur ; (2) ils fonctionnent sur des registres autorisés ou hybrides soumis à une surveillance réglementaire plutôt que sur un réseau principal public ; (3) la conformité et la vérification d'identité sont assurées au niveau de la couche protocolaire plutôt que laissées à la charge des participants.

## Références

- Fondation Ethereum, (2018). [EIP-20 : Norme relative aux jetons ⧉](https://eips.ethereum.org/EIPS/eip-20 "EIP-20 Token Standard").
- Dexaran, GitHub d'Ethereum, (2017). [Proposition de norme de jeton ERC-223 ⧉](https://github.com/ethereum/EIPs/issues/223 "ERC-223 discussion").
- Banque mondiale, (2018). [Coûts des transferts de fonds dans le monde — 1er trimestre 2018 ⧉](https://www.worldbank.org/en/topic/migrationremittancesdiasporaissues/brief/migration-remittances-data "World Bank Remittance Prices").
- Buterin, V., (2014). [Ethereum : une plateforme de nouvelle génération dédiée aux contrats intelligents et aux applications décentralisées ⧉](https://ethereum.org/whitepaper "Ethereum Whitepaper").
