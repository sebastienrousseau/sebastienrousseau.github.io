---
title: "La création de la plateforme Express Transaction Credits"
seo_title: "La création de la plateforme Express Transaction Credits"
subtitle: "Un cadre complet pour la prochaine génération de tokens ERC-223"
description: "Développer un cadre complet pour la prochaine génération de tokens conformes Ethereum Request for Comment via la norme ERC-223."
date: "February 15, 2018"
language: "fr"
locale: "fr_FR"
banner: "https://cloudcdn.pro/stocks/images/tarik-haiga-3637943.webp"
banner_alt: "Grandes colonnes blanches"
keywords: "Ethereum, ERC-223, ERC-20, EXTC, Express Transaction Credits, blockchain, paiements, tokens, prêts, finance décentralisée"
---


![Des piliers blancs géants](https://cloudcdn.pro/stocks/images/tarik-haiga-3637943.webp).class=\"img-fluid clearfix\"

> **Résumé / Points clés à retenir**
>
> - **Le problème fondamental.** L'ERC-20, la norme dominante pour les jetons Ethereum en 2018, présentait une faille structurelle : les jetons transférés directement vers l'adresse d'un contrat intelligent étaient détruits sans avertissement si le contrat ne disposait pas de gestionnaire. Toute plateforme de paiement reposant sur l'ERC-20 héritait de ce risque ([EIP d'Ethereum](https://eips.ethereum.org/EIPS/eip-20 "EIP-20: Token Standard")).
> - **ERC-223 a apporté la solution.** La norme ERC-223 exigeait que les contrats destinataires implémentent une fonction `tokenFallback(address, uint, bytes)`. En l'absence de cette fonction, le transfert était annulé de manière atomique. Aucun jeton ne pouvait être perdu sans que l'utilisateur en soit informé ([EIP d'Ethereum sur GitHub](https://github.com/ethereum/EIPs/issues/223 "ERC-223 Token Standard Proposal")).
> - **Les cinq primitives contractuelles d'EXTC :** l'identité du jeton (nom, symbole, précision à 18 décimales), l'offre fixe, le transfert conforme à la norme ERC-223, le décaissement d'entreprise à signatures multiples et les ordres permanents à déclenchement en fonction de la hauteur du bloc.
> - **Le mécanisme de prêt garanti.** Les emprunteurs ont bloqué des jetons EXTC dans un contrat de dépôt fiduciaire ; ce contrat a débloqué les fonds du prêt de manière atomique dès la réception de la garantie, sans délai lié à l'évaluation du risque ni approbation d'un comité de crédit.
> - **Ce que l'expérience a révélé concernant les limites d'Ethereum.** Avec un débit du réseau principal d'environ 15 TPS et des coûts de gaz compris entre 0,10 et 1,00 dollar par transaction au pic de janvier 2018, un réseau de paiement traitant ne serait-ce qu'un volume de l'ordre des transferts de fonds était économiquement et techniquement irréalisable sur le réseau public Ethereum sans infrastructure de couche 2.

---

## Le problème de conception : pourquoi la norme ERC-20 s'est-elle révélée insuffisante ?

La norme ERC-20, proposée en 2015 et officialisée dans la proposition d'amélioration d'Ethereum n° 20, a défini l'interface canonique des jetons fongibles qui a alimenté le boom des ICO de 2017-2018. Ses six fonctions principales — `totalSupply`, `balanceOf`, `transfer`, `transferFrom`, `approve` et `allowance` — suffisaient pour l'émission et l'échange de jetons simples.

Pour une plateforme de paiement, cependant, le standard ERC-20 présentait une faille critique en production. La fonction `transfer(address _to, uint256 _value)` permettait de transférer des jetons vers n'importe quelle adresse, y compris des adresses de contrats, sans déclencher le moindre code dans le contrat destinataire. Un contrat qui n'était pas spécifiquement programmé pour suivre les transferts ERC-20 entrants n'avait aucun moyen de les détecter. Les jetons envoyés de cette manière étaient bloqués de manière définitive, sans aucun mécanisme de récupération.

La communauté Ethereum a estimé que, mi-2018, des dizaines de millions de dollars en jetons ERC-20 avaient été définitivement perdus par le biais de ce mécanisme. Il était inacceptable de mettre en place une plateforme de paiement sur laquelle les transferts pouvaient échouer sans que l'utilisateur s'en aperçoive et entraîner la perte de ses fonds.

## La solution ERC-223 : transfert atomique avec notification

La norme ERC-223, proposée sur le suivi des tickets GitHub des EIP d'Ethereum, a résolu le problème des pertes silencieuses en modifiant les conditions requises pour un transfert de jeton. Conformément à la norme ERC-223, `transfer(address _to, uint256 _value, bytes _data)` vérifiait si l'adresse du destinataire contenait du code de contrat. Si c'était le cas, le transfert appelait `_to.tokenFallback(address _from, uint256 _value, bytes _data)`.

La propriété essentielle : si le contrat destinataire n'implémentait pas `tokenFallback`, l'ensemble de la transaction de transfert était annulé. Aucun jeton ne quittait le solde de l'expéditeur. Aucun jeton n'était bloqué. Le transfert était atomique : soit il aboutissait avec l'exécution du code du destinataire, soit il échouait complètement sans modifier l'état.

Pour EXTC, cela signifiait :

- **Les paiements versés aux contrats intelligents étaient sécurisés de par leur conception.** Les contrats d'entiercement, les portefeuilles multi-signatures et les contrats de prêt pouvaient recevoir des jetons EXTC sans aucun risque de perte irréversible des fonds.
- **Le champ `_data` permettait d'inclure des métadonnées de paiement enrichies.** La charge utile en octets pouvait contenir des références de facture, des codes d'acheminement ou des attestations de conformité — des informations qu'un simple transfert ERC-20 ne pouvait pas transmettre.
- **Les coûts en gas ont légèrement augmenté.** L'appel de `tokenFallback` a entraîné une augmentation d'environ 2 000 à 5 000 gas par transfert, ce qui représentait une charge mineure compte tenu des prix du gas en 2018.

## L'architecture contractuelle EXTC

Le contrat du jeton EXTC était une implémentation en Solidity articulée autour de cinq modules :

### 1. Identité du jeton

```
string public name = "Express Transaction Credits";
string public symbol = "EXTC";
uint8 public decimals = 18;
```

Avec dix-huit décimales, l'EXTC offrait une précision au sous-cent près, ce qui correspondait au niveau de granularité requis pour les cas d'usage liés aux micropaiements et aux microcrédits. Le symbole `EXTC` était l'identifiant sur la chaîne enregistré dans le contrat du jeton.

### 2. Offre totale fixe

L'offre totale a été fixée lors du déploiement du contrat et ne pouvait pas être augmentée par des émissions ultérieures. Ce choix de conception a rendu l'EXTC déflationniste : tout jeton retiré définitivement de la circulation — par le biais d'opérations de destruction irréversibles — réduisait l'offre sans être remplacé. Ce modèle d'offre fixe était la norme dans la conception des jetons de paiement en 2018, reflétant l'hypothèse, influencée par le Bitcoin, selon laquelle la pression déflationniste constituait une caractéristique propre à un moyen d'échange.

### 3. Solde et virement conformes à la norme ERC-223

La fonction de transfert principale implémentait l'interface ERC-223 dans son intégralité. Des mappages de solde internes permettaient de suivre les avoirs de chaque adresse. L'aide `isContract(address)` distinguait les adresses EOA (comptes détenus par des tiers) des adresses de contrat afin de déterminer s'il fallait appeler `tokenFallback`.

### 4. Décaissements d'entreprise à signatures multiples

Les processus de paiement de l'entreprise exigeaient une double autorisation : aucun signataire ne pouvait, à lui seul, lancer unilatéralement un décaissement dépassant un seuil défini. Le contrat EXTC mettait en œuvre un schéma de signatures multiples « deux sur N » :

1. Un initiateur désigné a proposé un virement, en précisant le bénéficiaire, le montant et un nonce.
2. Un cosignataire a confirmé le nonce.
3. Ce n'est qu'une fois les deux signatures enregistrées sur la blockchain que le transfert a été effectué.

Cela a permis d'éliminer le risque de « point de défaillance unique » pour les comptes d'entreprise, tout en conservant l'intégralité du processus d'autorisation sur la chaîne de blocs et en garantissant sa vérifiabilité, sans passer par un intermédiaire tel qu'une chambre de compensation.

### 5. Ordres permanents indexés sur la hauteur de bloc et la date-heure

Les paiements récurrents — salaires, abonnements, remboursements de prêts programmés — nécessitaient une fonctionnalité de virement permanent. EXTC a mis cela en œuvre sous la forme d'un verrouillage temporel : un enregistrement de virement était stocké dans le contrat avec un paramètre `releaseBlock`. Le virement ne pouvait être exécuté tant que la hauteur du bloc Ethereum n'avait pas atteint `releaseBlock`.

L'utilisation de la hauteur de bloc comme indicateur de temps constituait un choix pragmatique en 2018. Ethereum visait un intervalle de 15 secondes entre chaque bloc, ce qui faisait de la hauteur de bloc un indicateur raisonnablement fiable du temps réel, à quelques minutes près. Des horodatages absolus (`block.timestamp`) étaient disponibles, mais susceptibles d'être manipulés par les mineurs dans une fourchette de ±900 secondes, ce qui faisait de la hauteur de bloc la référence la plus sûre pour les contrats financiers.

## Le mécanisme de prêt instantané garanti par des sûretés

La primitive de prêt EXTC constituait l'élément le plus complexe. Sa conception :

1. **L'emprunteur bloque ses garanties.** L'emprunteur a appelé la fonction `lockCollateral(uint256 _collateralAmount)`, transférant ainsi des jetons EXTC vers le compte séquestre du contrat de prêt via un appel de fonction ERC-223 `tokenFallback`.
2. **Vérification du ratio prêt/valeur.** Le contrat prenait en compte un ratio prêt/valeur prédéfini (par exemple 50 %) et calculait le montant maximal du prêt en fonction de la garantie bloquée.
3. **Versement instantané du prêt.** Si la garantie atteignait le seuil minimum, le contrat transférait immédiatement le montant du prêt vers l'adresse de l'emprunteur. Pas de file d'attente pour l'évaluation du dossier, pas de comité de crédit, pas de délai de règlement.
4. **Remboursement et libération.** En cas de remboursement — capital majoré d'un taux d'intérêt fixe —, le contrat prévoyait la restitution de la garantie à l'emprunteur. En cas de défaut de paiement de la part de `releaseBlock`, une liquidation automatique était déclenchée : le contrat prévoyait alors le transfert de la garantie à l'adresse désignée par le prêteur.

L'ensemble du processus était régi par un code contractuel. Aucune des deux parties n'avait besoin de faire confiance à l'autre ni de recourir à un intermédiaire pour faire respecter les clauses.

## Ce que l'expérience a révélé

L'architecture du contrat EXTC était techniquement cohérente. La norme ERC-223 a remédié à la faille de sécurité la plus grave de la norme ERC-20. Les primitives de multi-signature et de verrouillage temporel correspondaient directement aux flux de paiement réels des entreprises. Le mécanisme de prêt garanti a démontré que les prêts garantis pouvaient être entièrement automatisés et s'appliquer de manière autonome sur la chaîne.

Deux contraintes sont apparues dans la pratique :

**Coûts du gaz.** Au plus fort de la flambée de janvier 2018, les prix du gaz sur Ethereum ont atteint 50 à 100 gwei, ce qui faisait qu'un simple transfert de jeton ERC-223 coûtait entre 0,50 et 2,00 dollars. Pour les micropaiements ou les transferts de fonds d'un montant compris entre 10 et 50 dollars, ces frais étaient prohibitifs.

**Débit.** Début 2018, la limite de gaz par bloc sur le réseau principal d'Ethereum était d'environ 8 millions de gaz. Un transfert ERC-223 consommait entre 50 000 et 80 000 gaz environ. Le réseau pouvait donc traiter environ 100 à 160 transferts de jetons EXTC par bloc, soit environ 7 à 11 par seconde avec un intervalle de 15 secondes entre les blocs. L'échelle d'un réseau de paiement — des centaines, voire des milliers de transactions par seconde — n'était pas réalisable sur le réseau public Ethereum sans une infrastructure de couche 2, qui n'existait pas encore en version opérationnelle.

Il s'agissait de contraintes liées à l'infrastructure, et non de défauts de conception d'EXTC. La logique contractuelle était correcte. La blockchain sous-jacente n'était pas encore en mesure de prendre en charge un volume de paiements à l'échelle du secteur financier.

## Les idées qui ont abouti à la production

Plusieurs modèles de conception issus d'EXTC ont été validés par les phases de développement ultérieures :

**Le transfert de jetons atomique avec notification au destinataire** — la propriété fondamentale de la norme ERC-223 — est devenu le fondement de la norme ERC-777 (2019), qui a étendu le modèle de notification et a ensuite été intégrée aux protocoles de prêt DeFi. Le modèle `tokenFallback` est présent dans toute l'architecture DeFi moderne.

**L'autorisation par signatures multiples pour les décaissements d'entreprise** — ce modèle consistant à exiger plusieurs signatures sur la chaîne avant l'exécution — est devenu la norme en matière de gestion de trésorerie des DAO et de solutions de conservation institutionnelles. Gnosis Safe, lancé en 2018, a popularisé ce modèle à grande échelle.

**Les prêts instantanés garantis par des actifs, sans intermédiaires** — dont le mécanisme consiste à bloquer les garanties sur un compte séquestre et à débloquer le montant du prêt de manière atomique — constituent le principe fondamental des protocoles de prêt DeFi tels que Compound (2018) et Aave (2020).

**Les verrous temporels liés à la hauteur de bloc pour les paiements programmés** — cette technique consistant à encoder dans le contrat le moment de l'exécution future — apparaissent dans les contrats de déblocage de jetons, les propositions de gouvernance différées et les conceptions d'oracles de prix moyen pondéré dans le temps (TWAP) à travers l'écosystème DeFi.

L'expérience EXTC n'a pas atteint l'échelle industrielle. Il a fallu encore trois à cinq ans pour que l'infrastructure nécessaire à la viabilité de ce concept arrive à maturité. Les questions conceptuelles qu'elle soulevait étaient tout à fait pertinentes pour 2018.

## Foire aux questions

**Pourquoi la norme ERC-223 n'a-t-elle jamais été adoptée comme norme dominante pour les jetons, alors qu'elle corrigeait la faille de la norme ERC-20 ?**

La norme ERC-223 exigeait que les contrats destinataires implémentent `tokenFallback`, ce qui rompait la compatibilité ascendante avec les milliers de contrats déjà déployés pour les jetons ERC-20. L'écosystème ERC-20 existant était trop vaste pour être migré. Des propositions ultérieures — notamment les normes ERC-777 et ERC-1363 — ont abordé le même problème en proposant différents compromis en matière de compatibilité, mais la norme ERC-20 est restée dominante grâce à une combinaison d'effets de réseau et à l'introduction de modèles de jetons « wrapped » qui permettaient d'éviter le scénario de perte silencieuse.

**Qu'est-il advenu du token EXTC et de la plateforme ?**

EXTC était un projet de validation de principe et de recherche préliminaire lancé en 2018. Le marché global des ICO et des jetons de paiement a connu une forte contraction entre 2018 et 2019, à mesure que les limites de scalabilité d'Ethereum et les incertitudes réglementaires se précisaient. Les concepts intégrés à la conception d'EXTC ont refait surface dans des protocoles ultérieurs bénéficiant d'une infrastructure de couche 2, d'outils plus performants et de cadres réglementaires plus clairs.

**En quoi le modèle de prêt garanti d'EXTC se distingue-t-il des protocoles DeFi modernes tels qu'Aave ?**

Le mécanisme de base reste le même : bloquer des garanties, recevoir un prêt dont le montant est déterminé en fonction d'un ratio LTV, rembourser ou faire l'objet d'une liquidation. Les différences sont les suivantes : (1) les protocoles DeFi modernes utilisent des flux de prix provenant d'oracles pour calculer un LTV dynamique plutôt que des ratios fixes ; (2) ils utilisent des taux d'intérêt algorithmiques qui s'adaptent au taux d'utilisation du pool ; (3) ils fonctionnent sur des réseaux de couche 2 dont les coûts de gaz sont 10 à 100 fois inférieurs à ceux du réseau principal de 2018 ; (4) Aave et Compound ont fait l'objet d'audits de sécurité formels et détiennent des milliards de dollars de liquidités, ce qui confirme empiriquement la solidité du modèle de base.

**Quelles étaient les contraintes liées à la version de Solidity au début de l'année 2018 ?**

Le contrat EXTC a été écrit pour Solidity 0.4.x, la version dominante au début de l'année 2018. Solidity 0.4 ne disposait pas de nombreuses fonctionnalités de sécurité introduites dans les versions ultérieures : la vérification des débordements d'entiers (ajoutée automatiquement dans la version 0.8.0), les messages d'erreur `require`/`revert` (limités dans la version 0.4) et la visibilité explicite des fonctions (la valeur par défaut était « public » dans la version 0.4). Le contrat s'appuyait sur la bibliothèque SafeMath d'OpenZeppelin pour se prémunir contre les débordements, une pratique courante avant que le compilateur n'impose cette protection de manière native.

## Références

- Fondation Ethereum, (2015). [EIP-20 : Norme relative aux jetons ⧉](https://eips.ethereum.org/EIPS/eip-20 "EIP-20 Token Standard").
- Dexaran, GitHub d'Ethereum, (2017). [Proposition de norme de jeton ERC-223 ⧉](https://github.com/ethereum/EIPs/issues/223 "ERC-223 discussion").
- OpenZeppelin, (2018). [Contrats OpenZeppelin — SafeMath ⧉](https://github.com/OpenZeppelin/openzeppelin-contracts "OpenZeppelin Contracts").
- Fondation Ethereum, (2014). [Livre blanc Ethereum ⧉](https://ethereum.org/whitepaper "Ethereum Whitepaper").
