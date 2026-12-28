---
title: "Comprendre la technologie derrière la blockchain"
seo_title: "Comprendre la technologie derrière la blockchain"
subtitle: "Construire une cryptomonnaie sur Ethereum, étape par étape"
description: "Construire une cryptomonnaie sur la blockchain Ethereum : un guide complet du développement blockchain, de la tokenisation et de l'implémentation."
date: "January 9, 2018"
language: "fr"
locale: "fr_FR"
banner: "https://cloudcdn.pro/stocks/images/adam-smigielski-K5mPtONmpHM.webp"
banner_alt: "Ordinateur portable éteint sur une table en bois marron"
keywords: "blockchain, Ethereum, smart contract, cryptomonnaie, Solidity, Geth, dApps, ERC-20, tokenisation, testnet"
---


![Blocs de registre numérique abstraits reliés par des traînées lumineuses sur fond sombre](https://cloudcdn.pro/stocks/images/adam-smigielski-K5mPtONmpHM.webp).class=\"img-fluid clearfix\"

> **Résumé / Points clés à retenir**
>
> - **Le problème.** La monnaie numérique nécessite de résoudre le problème de la double dépense : empêcher qu'une même unité ne soit dépensée deux fois sans recourir à une chambre de compensation de confiance. Le livre blanc du Bitcoin, publié en 2008, a résolu ce problème en remplaçant les intermédiaires de confiance par une preuve cryptographique et un consensus distribué ([Nakamoto, 2008](https://bitcoin.org/bitcoin.pdf "Bitcoin: A Peer-to-Peer Electronic Cash System")).
> - **La structure des données.** Une blockchain est une liste chaînée de blocs dont l'en-tête de chaque bloc contient le hachage SHA-256 de l'en-tête précédent. Cette chaîne de hachages rend l'historique « en ajout uniquement » : la modification d'un bloc antérieur invalide tous les hachages suivants, ce qui oblige un attaquant à refaire l'ensemble de la preuve de travail (proof-of-work) qui s'ensuit.
> - **Arbres de Merkle.** Les transactions contenues dans un bloc sont hachées pour former un arbre de Merkle binaire. Le hachage racine, stocké dans l'en-tête du bloc, permet de vérifier efficacement n'importe quelle transaction individuelle sans avoir à télécharger le bloc dans son intégralité : ce qui constitue le principe de base des clients SPV allégés.
> - **Extension d'Ethereum.** Le « Yellow Paper » d'Ethereum (2014) a présenté l'EVM : une machine à pile déterministe fonctionnant sur chaque nœud complet. Les contrats intelligents sont du bytecode déployé sur la chaîne ; ils s'exécutent de manière identique sur tous les nœuds et sont réglés de manière atomique, remplaçant ainsi les intermédiaires de confiance par un code s'exécutant de manière autonome ([Wood, 2014](https://ethereum.github.io/yellowpaper/paper.pdf "Ethereum Yellow Paper")).
> - **Importance pratique.** Tous les actifs tokenisés, stablecoins et protocoles DeFi déployés depuis 2017 reposent sur ces fondements. La compréhension de la chaîne de hachage, de l'arbre de Merkle et du modèle d'exécution EVM est une condition préalable à toute utilisation d'un système basé sur Ethereum.

---

## Le problème que la blockchain a résolu

Avant le Bitcoin, les paiements numériques nécessitaient un intermédiaire de confiance (une banque, un prestataire de services de paiement ou une chambre de compensation) afin d'empêcher la double dépense. Si Alice envoyait à Bob un fichier numérique représentant 10 £, rien dans ce fichier ne l'empêchait d'en envoyer une copie identique à Carol. La solution adoptée par tous les systèmes existants reposait sur une tenue centralisée des registres : le grand livre de la banque indiquait que l'argent avait été dépensé, ce qui empêchait qu'il ne soit dépensé une seconde fois.

La contribution du Bitcoin a consisté à remplacer ce registre de confiance par un registre distribué, dans lequel l'historique de toutes les transactions est répliqué sur des milliers de nœuds indépendants. La méfiance mutuelle entre les nœuds a été transformée en sécurité grâce à deux mécanismes :

1. **Lien cryptographique.** Chaque bloc de transactions contient le hachage du bloc précédent. Une fonction de hachage est une application déterministe à sens unique : pour une entrée donnée, la fonction produit une sortie de longueur fixe, et la modification d'un seul bit de l'entrée entraîne une sortie complètement différente. Cela signifie que toute modification apportée à un bloc antérieur invalide tous les blocs qui lui succèdent.

2. **Consensus par preuve de travail.** L'ajout d'un nouveau bloc nécessite de trouver une valeur de nonce telle que le hachage du bloc soit inférieur à un seuil cible : ce qui est coûteux en termes de calcul, mais très simple à vérifier. Cela rend la réécriture de l'historique proportionnellement coûteuse par rapport à la profondeur du bloc modifié, car un attaquant doit refaire toute la preuve de travail depuis ce bloc jusqu'à l'extrémité de la chaîne.

Cette combinaison signifie que la chaîne la plus longue, celle qui présente le plus grand nombre cumulé de preuves de travail, est, de par sa conception même, celle qui est maintenue par des participants honnêtes dépensant des ressources réelles.

## Les éléments constitutifs de la cryptographie

La technologie blockchain rassemble trois primitives cryptographiques préexistantes au sein d'une nouvelle architecture :

### Fonctions de hachage SHA-256

Le SHA-256 (Secure Hash Algorithm 256 bits) fait partie de la famille SHA-2 normalisée par le NIST. Il prend en entrée une chaîne de longueur arbitraire et produit une sortie de 256 bits. Propriétés clés pour une utilisation dans la blockchain :

- **Déterministe.** Une même entrée produit toujours la même sortie.
- **Résistance à la pré-image.** À partir d'une sortie de fonction de hachage, il est mathématiquement impossible de reconstituer l'entrée.
- **Effet d'avalanche.** La modification d'un bit en entrée entraîne la modification d'environ la moitié des bits en sortie, ce qui rend la recherche par force brute inefficace.
- **Résistance aux collisions.** Il est mathématiquement impossible de trouver deux données d'entrée différentes produisant le même hachage.

Le Bitcoin applique deux fois l'algorithme SHA-256 (SHA-256d) pour renforcer la sécurité contre les attaques par extension de longueur. Ethereum utilise Keccak-256, une variante finaliste du concours SHA-3.

### Arbres de Merkle

Un arbre de Merkle est un arbre binaire composé de hachages. Chaque nœud feuille correspond au hachage d'une transaction. Chaque nœud interne correspond au hachage de ses deux enfants. La racine, la racine de Merkle, résume toutes les transactions du bloc en une seule valeur de 32 octets stockée dans l'en-tête du bloc.

Conséquence pratique : pour vérifier qu'une transaction spécifique figure bien dans un bloc, il suffit de disposer des hachages `log₂(n)`, et non de l'ensemble des transactions `n`. Pour un bloc contenant 2 000 transactions, la vérification nécessite 11 hachages au lieu de 2 000 : c'est le principe sur lequel repose la vérification simplifiée des paiements (SPV) dans les clients allégés.

### Signatures numériques (ECDSA)

L'autorisation des transactions sur Bitcoin et Ethereum utilise l'algorithme de signature numérique à courbe elliptique (ECDSA) sur la courbe secp256k1. Une clé privée permet de signer une transaction ; n'importe quel nœud peut vérifier la signature à l'aide de la clé publique correspondante sans connaître la clé privée. Cela garantit que seul le détenteur de la clé privée peut autoriser un prélèvement à partir d'une adresse.

Les adresses Ethereum correspondent aux 20 derniers octets du hachage Keccak-256 de la clé publique : un procédé de dérivation qui rend les adresses compactes et portables tout en les maintenant cryptographiquement liées à la paire de clés.

## Comment fonctionne la blockchain Bitcoin ?

Un bloc Bitcoin contient trois composants logiques :

**L'en-tête de bloc** : 80 octets comprenant : la version du protocole, le hachage de l'en-tête du bloc précédent, la racine de Merkle des transactions, un horodatage Unix, la difficulté cible actuelle et le nonce. Les mineurs modifient le nonce (et parfois l'horodatage ou le « extra-nonce » dans la transaction coinbase) jusqu'à ce que le hachage double SHA-256 de l'en-tête soit inférieur à la cible de difficulté.

**La liste des transactions** : l'ensemble ordonné des transactions incluses dans le bloc. La transaction « coinbase » (la première) attribue la récompense du bloc et les frais de transaction à l'adresse du mineur.

**La chaîne** : l'enchaînement des en-têtes. La preuve de travail cumulée dans la chaîne (la somme de tout le travail effectué pour produire chaque bloc) détermine quelle bifurcation constitue la chaîne canonique. Les nœuds suivent toujours la chaîne présentant le plus grand volume de travail cumulé.

Le temps de bloc est fixé à 10 minutes pour le Bitcoin. La difficulté s'ajuste tous les 2 016 blocs (soit environ deux semaines) afin de maintenir cet objectif à mesure que le hashrate total du réseau évolue.

## La couche programmable d'Ethereum

Ethereum a généralisé le modèle de transaction du Bitcoin, le faisant passer du « transfert de valeur » à « l'exécution de code ». Les principales nouveautés sont les suivantes :

**La machine virtuelle Ethereum (EVM).** Il s'agit d'une machine virtuelle à mots de 256 bits, fonctionnant sur la base d'une pile, qui s'exécute de manière déterministe sur tous les nœuds complets. Chaque code d'opération (opcode) est associé à un coût en gaz explicite. Le calcul est limité par la limite de gaz du bloc, ce qui empêche les boucles infinies de bloquer le réseau. Tous les nœuds exécutant le même bytecode dans le même état doivent produire le même résultat : c'est ce consensus sur l'exécution qui rend les contrats intelligents « sans tiers de confiance ».

**Comptes.** Ethereum dispose de deux types de comptes : les comptes détenus en externe (EOA), contrôlés par des clés privées, et les comptes de contrat, dont le code est stocké sur la chaîne. Une transaction envoyée à l'adresse d'un contrat déclenche l'exécution du bytecode de ce contrat.

**État.** L'état global d'Ethereum correspond à une mise en correspondance entre les adresses et les états des comptes (nonce, solde, mémoire, hachage du code). La racine de l'état, un arbre de Merkle-Patricia regroupant tous les états des comptes, est incluse dans chaque en-tête de bloc, ce qui permet de prouver efficacement l'état de n'importe quel compte à n'importe quelle hauteur de bloc.

**Gas.** Les utilisateurs paient du gas (en ETH) pour chaque opération EVM. Le gas remplit deux fonctions : il rémunère les mineurs/validateurs pour leurs calculs, et il plafonne les ressources qu'une transaction donnée peut consommer, ce qui empêche les attaques par déni de service via des opérations coûteuses.

## Écrire des contrats intelligents en Solidity

Solidity est un langage à typage statique, axé sur les contrats, qui se compile en bytecode EVM. Un contrat de jeton minimal illustre les concepts fondamentaux :

```solidity
pragma solidity ^0.8.0;

contract MyToken {
    string public name;
    string public symbol;
    uint8 public decimals;
    uint256 public totalSupply;
    mapping(address => uint256) public balanceOf;

    event Transfer(address indexed from, address indexed to, uint256 value);

    constructor(
        string memory _name,
        string memory _symbol,
        uint8 _decimals,
        uint256 _totalSupply
    ) {
        name = _name;
        symbol = _symbol;
        decimals = _decimals;
        totalSupply = _totalSupply;
        balanceOf[msg.sender] = _totalSupply;
    }

    function transfer(address _to, uint256 _value) external returns (bool) {
        require(balanceOf[msg.sender] >= _value, "Insufficient balance");
        balanceOf[msg.sender] -= _value;
        balanceOf[_to] += _value;
        emit Transfer(msg.sender, _to, _value);
        return true;
    }
}
```

Observations clés : `mapping(address => uint256)` correspond à une structure de stockage EVM, et non à une structure de données en mémoire, les opérations de lecture et d'écriture entraînent des coûts de gaz. `require` annule l'intégralité de la transaction en cas d'échec, restituant ainsi le gaz non utilisé. `event Transfer` génère un journal que les indexeurs hors chaîne utilisent pour suivre les transferts sans avoir à relire l'état complet. La fonction `constructor` s'exécute une seule fois lors du déploiement ; les appels suivants sont redirigés vers les fonctions nommées.

La norme ERC-20 a officialisé une interface commune pour les jetons fongibles (`transfer`, `transferFrom`, `approve`, `allowance`, `balanceOf`, `totalSupply`) permettant à tout jeton conforme à la norme ERC-20 de fonctionner avec n'importe quelle plateforme d'échange ou n'importe quel portefeuille prenant en charge la norme ERC-20, sans nécessiter d'intégration spécifique.

## Du grand livre à l'infrastructure financière

Les éléments fondamentaux de la blockchain décrits ici (les chaînes de hachage, les arbres de Merkle, l'EVM et l'ERC-20) ont constitué le socle d'un ensemble plus large d'applications financières entre 2018 et 2026 :

**Finance décentralisée (DeFi).** Les protocoles de prêt (Compound, Aave), les créateurs de marché automatisés (Uniswap) et les agrégateurs de rendement fonctionnent tous sous forme de contrats intelligents EVM. Ils remplacent les fonctions de compensation, de conservation et de règlement des intermédiaires financiers traditionnels par du code s'exécutant automatiquement et des réserves de liquidités sur la chaîne.

**Actifs tokenisés.** Les banques centrales et les banques commerciales mènent actuellement des projets pilotes portant sur des dépôts tokenisés, des obligations tokenisées et des fonds monétaires tokenisés sur des variantes autorisées de chaînes compatibles avec l'EVM. Les mécanismes sous-jacents (transitions d'état sécurisées par hachage, règlement atomique, règles de transfert programmables) s'inspirent directement de l'architecture Ethereum de 2014.

**Monnaies numériques de banque centrale.** Les travaux de recherche de la Banque d'Angleterre sur les CBDC de gros, le programme de l'BCE sur l'euro numérique et le projet Agorá explorent tous des architectures de technologies de registres distribués (DLT) dérivées des conceptions fondamentales de Bitcoin et d'Ethereum, ou compatibles avec celles-ci. Les structures de consensus et de chaînes de hachage restent pertinentes, même lorsque le modèle d'autorisation et de gouvernance diffère totalement de celui des blockchains publiques.

Le parcours qui mène du livre blanc du Bitcoin de 2008 à la finance de la tokenisation de 2026 s'étend sur deux décennies, mais s'inscrit dans une lignée technique cohérente. Comprendre comment une chaîne de hachages SHA-256 garantit l'immuabilité, comment un arbre de Merkle permet une vérification efficace et comment l'EVM exécute les contrats intelligents de manière atomique est une condition préalable à l'évaluation de toute affirmation concernant ce que la blockchain peut ou ne peut pas faire dans le domaine des services financiers réglementés.

## Foire aux questions

**Quelle est la différence entre une blockchain et une base de données distribuée ?**

Une base de données distribuée traditionnelle réplique les données entre les nœuds pour garantir la disponibilité et les performances, mais la confiance reste centralisée : un administrateur peut modifier les enregistrements. Une blockchain rend toute altération très coûteuse en termes de calcul grâce au chaînage de hachages et au consensus : la modification d'un enregistrement historique nécessite de refaire toutes les preuves de travail (proof-of-work) ou de mise en jeu (proof-of-stake) ultérieures, et de convaincre le réseau d'accepter la branche altérée. Sa particularité réside dans l'inviolabilité garantie par la cryptographie et la conception des incitations, plutôt que par des contrôles d'accès.

**Pourquoi Ethereum utilise-t-il Keccak-256 plutôt que SHA-256 ?**

Ethereum a adopté Keccak-256 (finaliste du SHA-3 avant les ajustements de normalisation du NIST) en partie parce que ses concepteurs souhaitaient s'affranchir de la lignée SHA-2 dont dépendait déjà Bitcoin. Keccak présente également des propriétés algébriques différentes qui le rendaient particulièrement adapté à certaines opérations de l'EVM. Concrètement, pour les développeurs, cela signifie que la dérivation des adresses Ethereum et le hachage des emplacements de stockage utilisent Keccak-256, et non SHA-256d comme dans Bitcoin.

**À quoi sert le « gas » dans l'EVM ?**

Le « gas » empêche deux types d'attaques. Premièrement, il empêche les attaques par déni de service via des opérations coûteuses en ressources de calcul : chaque code d'opération coûte du « gas », de sorte qu'un attaquant ne peut pas forcer le réseau à exécuter des boucles infinies sans en payer le prix. D'autre part, la limite de gaz par bloc plafonne le volume total de calcul par bloc, garantissant ainsi que le temps de validation des blocs reste limité et prévisible pour les nœuds complets. Sans gaz, un simple appel de contrat pourrait paralyser le réseau en exécutant des calculs illimités.

**En quoi la « preuve d'enjeu » modifie-t-elle le modèle de sécurité par rapport à la « preuve de travail » ?**

Dans le modèle « proof-of-work », la sécurité repose sur la dépense d'énergie : pour attaquer la chaîne, il faut contrôler plus de 50 % du taux de hachage du réseau, ce qui implique de contrôler plus de 50 % de son matériel physique et de sa consommation électrique. Dans le modèle de preuve d'enjeu (utilisé par Ethereum depuis la fusion en 2022), la sécurité repose sur l'enjeu économique : les validateurs bloquent des ETH en garantie, qui sont confisqués s'ils signent des blocs contradictoires. Une attaque à 51 % nécessite d'acquérir et de mettre en jeu plus de 50 % de tous les ETH mis en jeu : ce qui représente un coût en capital plutôt qu'un coût lié au matériel et à l'énergie. Le modèle de sécurité est différent, mais mathématiquement comparable en termes économiques, en partant du principe que des validateurs rationnels préfèrent percevoir des revenus sous forme de frais plutôt que de subir une perte de capital.

## Références

- Nakamoto, S., (2008). [Bitcoin : un système de paiement électronique entre pairs ⧉](https://bitcoin.org/bitcoin.pdf "Bitcoin Whitepaper").
- Buterin, V., (2014). [Ethereum : une plateforme de nouvelle génération dédiée aux contrats intelligents et aux applications décentralisées ⧉](https://ethereum.org/whitepaper "Ethereum Whitepaper").
- Wood, G., (2014). [Ethereum : un registre de transactions sécurisé, décentralisé et généralisé ⧉](https://ethereum.github.io/yellowpaper/paper.pdf "Ethereum Yellow Paper").
- NIST, (2015). [Norme SHA-3 : fonctions de hachage basées sur des permutations et fonctions à sortie extensible ⧉](https://www.nist.gov/publications/sha-3-standard-permutation-based-hash-and-extendable-output-functions "NIST FIPS 202").
