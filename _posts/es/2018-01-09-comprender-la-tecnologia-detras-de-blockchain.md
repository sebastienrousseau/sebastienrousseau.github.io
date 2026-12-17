---
title: "Comprender la tecnología detrás de blockchain"
subtitle: "Construir una criptomoneda sobre Ethereum, paso a paso"
description: "Construir una criptomoneda en la blockchain Ethereum: una guía completa de desarrollo blockchain, tokenización e implementación."
date: "January 9, 2018"
language: "es-ES"
locale: "es_ES"
banner: "https://cloudcdn.pro/stocks/images/adam-smigielski-K5mPtONmpHM.webp"
banner_alt: "Ordenador portátil apagado sobre una mesa de madera marrón"
keywords: "blockchain, Ethereum, smart contract, criptomoneda, Solidity, Geth, dApps, ERC-20, tokenización, testnet"
---


![Bloques abstractos de un libro mayor digital conectados por trazos de luz sobre un fondo oscuro](https://cloudcdn.pro/stocks/images/adam-smigielski-K5mPtONmpHM.webp).class=\"img-fluid clearfix\"

> **Resumen ejecutivo / Puntos clave**
>
> - **El problema.** El dinero digital requiere resolver el problema del doble gasto: evitar que una misma unidad se gaste dos veces sin necesidad de una entidad de compensación de confianza. El libro blanco de Bitcoin de 2008 resolvió este problema sustituyendo a los intermediarios de confianza por pruebas criptográficas y consenso distribuido ([Nakamoto, 2008](https://bitcoin.org/bitcoin.pdf "Bitcoin: A Peer-to-Peer Electronic Cash System")).
> - **La estructura de datos.** Una cadena de bloques es una lista enlazada de bloques en la que la cabecera de cada bloque contiene el hash SHA-256 de la cabecera anterior. La cadena de hashes hace que el historial sea de solo adición: la modificación de cualquier bloque anterior invalida todos los hashes posteriores, lo que obliga a un atacante a volver a realizar todas las pruebas de trabajo posteriores.
> - **Árboles de Merkle.** Las transacciones de un bloque se transforman mediante un algoritmo hash en un árbol de Merkle binario. El hash raíz, almacenado en la cabecera del bloque, permite verificar de forma eficiente cualquier transacción individual sin necesidad de descargar el bloque completo; esto constituye la base de los clientes SPV ligeros.
> - **La extensión de Ethereum.** El «Yellow Paper» de Ethereum (2014) presentó la EVM, una máquina de pila determinista que se ejecuta en cada nodo completo. Los contratos inteligentes son código byte desplegado en la cadena; se ejecutan de forma idéntica en todos los nodos y se liquidan de forma atómica, sustituyendo a los intermediarios de confianza por código que se ejecuta de forma autónoma ([Wood, 2014](https://ethereum.github.io/yellowpaper/paper.pdf "Ethereum Yellow Paper")).
> - **Importancia práctica.** Todos los activos tokenizados, las stablecoins y los protocolos DeFi implementados desde 2017 se basan en estos fundamentos. Comprender la cadena de hash, el árbol de Merkle y el modelo de ejecución de la EVM es un requisito previo para trabajar con cualquier sistema basado en Ethereum.

---

## El problema que ha resuelto la cadena de bloques

Antes de Bitcoin, los pagos digitales requerían un intermediario de confianza (un banco, un procesador de pagos o una cámara de compensación) para evitar el doble gasto. Si Alice enviaba a Bob un archivo digital que representaba 10 libras, nada en el propio archivo le impedía enviar una copia idéntica a Carol. La solución en todos los sistemas existentes era el registro centralizado: el libro mayor del banco indicaba que el dinero se había gastado, por lo que no podía volver a gastarse.

La aportación de Bitcoin consistió en sustituir ese libro mayor de confianza por uno distribuido, en el que el registro de todas las transacciones se replica en miles de nodos independientes. La desconfianza mutua entre los nodos se transformó en seguridad mediante dos mecanismos:

1. **Enlace criptográfico.** Cada bloque de transacciones contiene el hash del bloque anterior. Una función hash es una correspondencia determinista unidireccional: dada cualquier entrada, la función produce una salida de longitud fija, y el cambio de tan solo un bit de la entrada da lugar a una salida completamente diferente. Esto significa que cualquier alteración en un bloque anterior invalida todos los bloques posteriores a él.

2. **Consenso de prueba de trabajo.** Para añadir un nuevo bloque es necesario encontrar un valor nonce tal que el hash del bloque quede por debajo de un umbral objetivo (algo que resulta computacionalmente costoso de hallar, pero trivialmente sencillo de verificar). Esto hace que reescribir el historial resulte proporcionalmente costoso en función de la profundidad del bloque que se está alterando, ya que un atacante debe volver a realizar toda la prueba de trabajo desde ese bloque hasta el extremo de la cadena.

Esta combinación implica que la cadena más larga con mayor prueba de trabajo acumulada es, por su propia naturaleza, aquella que mantienen los participantes honestos que invierten recursos reales.

## Los componentes básicos de la criptografía

La tecnología blockchain integra tres primitivas criptográficas ya existentes en una nueva arquitectura:

### Funciones hash SHA-256

SHA-256 (Secure Hash Algorithm de 256 bits) forma parte de la familia SHA-2 normalizada por el NIST. Acepta una entrada de longitud arbitraria y genera una salida de 256 bits. Propiedades clave para su uso en cadenas de bloques:

- **Determinista.** Una misma entrada produce siempre la misma salida.
- **Resistencia a la preimagen.** Dada una salida de hash, resulta computacionalmente inviable reconstruir la entrada.
- **Efecto de avalancha.** Al modificar un bit de la entrada, se modifican aproximadamente la mitad de los bits de la salida, lo que hace que la búsqueda por fuerza bruta resulte ineficaz.
- **Resistencia a la colisión.** Es computacionalmente inviable encontrar dos entradas diferentes que produzcan el mismo hash.

Bitcoin aplica el algoritmo SHA-256 dos veces (SHA-256d) para reforzar la seguridad frente a los ataques de extensión de longitud. Ethereum utiliza Keccak-256, una variante finalista del SHA-3.

### Árboles de Merkle

Un árbol de Merkle es un árbol binario de hash. Cada nodo hoja corresponde al hash de una transacción. Cada nodo interno corresponde al hash de sus dos nodos hijos. La raíz, la raíz de Merkle, resume todas las transacciones del bloque en un único valor de 32 bytes almacenado en la cabecera del bloque.

La consecuencia práctica: para verificar que una transacción concreta está incluida en un bloque, solo se necesitan los hash`log₂(n)`, y no todos los de las transacciones `n`. En el caso de un bloque con 2.000 transacciones, la verificación requiere 11 hash en lugar de 2.000, lo que constituye la base de la Verificación Simplificada de Pagos (SPV) en los clientes ligeros.

### Firmas digitales (ECDSA)

La autorización de transacciones en Bitcoin y Ethereum utiliza el algoritmo de firma digital de curva elíptica (ECDSA) sobre la curva secp256k1. Una clave privada firma una transacción; cualquier nodo puede verificar la firma utilizando la clave pública correspondiente sin conocer la clave privada. Esto garantiza que solo el titular de la clave privada pueda autorizar un gasto desde una dirección.

Las direcciones de Ethereum corresponden a los últimos 20 bytes del hash Keccak-256 de la clave pública, una derivación que hace que las direcciones sean compactas y portátiles, al tiempo que permanecen vinculadas criptográficamente al par de claves.

## Cómo funciona la cadena de bloques de Bitcoin

Un bloque de Bitcoin contiene tres componentes lógicos:

**La cabecera del bloque**: 80 bytes que comprenden: la versión del protocolo, el hash de la cabecera del bloque anterior, la raíz de Merkle de las transacciones, una marca de tiempo Unix, el objetivo de dificultad actual y el nonce. Los mineros van variando el nonce (y, en ocasiones, la marca de tiempo o el «extra-nonce» de la transacción coinbase) hasta que el hash doble SHA-256 de la cabecera se sitúe por debajo del objetivo de dificultad.

**La lista de transacciones**: el conjunto ordenado de transacciones incluidas en el bloque. La transacción «coinbase» (la primera) asigna la recompensa del bloque y las comisiones de transacción a la dirección del minero.

**La cadena**: la sucesión de encabezados. La prueba de trabajo acumulada en la cadena (la suma de todo el trabajo realizado para generar cada bloque) determina qué bifurcación constituye la cadena canónica. Los nodos siempre siguen la cadena con mayor trabajo acumulado.

El tiempo de bloque está fijado en 10 minutos para Bitcoin. La dificultad se ajusta cada 2.016 bloques (aproximadamente dos semanas) para mantener ese objetivo a medida que varía la tasa de hash total de la red.

## La capa programable de Ethereum

Ethereum generalizó el modelo de transacciones de Bitcoin, pasando de la «transferencia de valor» a la «ejecución de código». Las novedades clave son las siguientes:

**La Máquina Virtual de Ethereum (EVM).** Una máquina virtual basada en pila, con palabras de 256 bits, que se ejecuta de forma determinista en todos los nodos completos. Cada código de operación tiene un coste de gas explícito. El cálculo está limitado por el límite de gas del bloque, lo que evita que los bucles infinitos paralicen la red. Todos los nodos que ejecuten el mismo código de bytes en el mismo estado deben producir el mismo resultado; este consenso en la ejecución es lo que hace que los contratos inteligentes no requieran confianza.

**Cuentas.** Ethereum cuenta con dos tipos de cuentas: las cuentas de propiedad externa (EOA), controladas mediante claves privadas, y las cuentas de contrato, cuyo código se almacena en la cadena de bloques. Una transacción enviada a la dirección de un contrato activa la ejecución del código de bytes del contrato.

**Estado.** El estado global de Ethereum consiste en una correspondencia entre direcciones y estados de cuentas (nonce, saldo, almacenamiento, hash del código). La raíz del estado, un árbol Merkle Patricia que recoge todos los estados de las cuentas, se incluye en la cabecera de cada bloque, lo que permite demostrar de forma eficiente el estado de cualquier cuenta en cualquier altura de bloque.

**Gas.** Los usuarios pagan gas (en ETH) por cada operación de la EVM. El gas cumple dos funciones: compensa a los mineros y validadores por el trabajo de cálculo, y limita los recursos que puede consumir una sola transacción, lo que evita los ataques de denegación de servicio mediante operaciones costosas.

## Cómo escribir contratos inteligentes en Solidity

Solidity es un lenguaje de tipado estático y orientado a contratos que se compila en bytecode de la EVM. Un contrato de token mínimo ilustra los conceptos fundamentales:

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

Observaciones clave: `mapping(address => uint256)` es una estructura de almacenamiento EVM, no una estructura de datos en memoria; las operaciones de lectura y escritura consumen gas. `require` revierte toda la transacción en caso de fallo, devolviendo el gas no utilizado. `event Transfer` genera un registro que los indexadores fuera de cadena utilizan para realizar un seguimiento de las transferencias sin necesidad de volver a leer el estado completo. `constructor` se ejecuta una vez durante la implementación; las llamadas posteriores se dirigen a las funciones especificadas.

El estándar ERC-20 estableció una interfaz común para los tokens fungibles (`transfer`, `transferFrom`, `approve`, `allowance`, `balanceOf`, `totalSupply`), lo que permite que cualquier token compatible con ERC-20 funcione con cualquier plataforma de intercambio o monedero compatible con ERC-20 sin necesidad de una integración personalizada.

## Del libro mayor a la infraestructura financiera

Los elementos básicos de la cadena de bloques que aquí se describen (cadenas de hash, árboles de Merkle, la EVM y el estándar ERC-20) se convirtieron en la base de un conjunto más amplio de aplicaciones financieras entre 2018 y 2026:

**Finanzas descentralizadas (DeFi).** Los protocolos de préstamo (Compound, Aave), los creadores de mercado automatizados (Uniswap) y los agregadores de rendimiento funcionan todos como contratos inteligentes EVM. Sustituyen las funciones de compensación, custodia y liquidación de los intermediarios financieros tradicionales por código que se ejecuta automáticamente y por fondos de liquidez en cadena.

**Activos tokenizados.** Los bancos centrales y los bancos comerciales están llevando a cabo proyectos piloto con depósitos tokenizados, bonos tokenizados y fondos del mercado monetario tokenizados en variantes autorizadas de cadenas compatibles con EVM. Los mecanismos subyacentes (transiciones de estado protegidas por hash, liquidación atómica y reglas de transferencia programables) son descendientes directos de la arquitectura de Ethereum de 2014.

**Monedas digitales de los bancos centrales.** Tanto la investigación sobre las CBDC mayoristas del Banco de Inglaterra como el programa del euro digital del BCE y el Proyecto Agorá exploran arquitecturas de tecnología de registro distribuido (DLT) derivadas de los diseños fundamentales de Bitcoin y Ethereum, o compatibles con ellos. Las estructuras de consenso y de cadena de hash siguen siendo relevantes incluso cuando el modelo de permisos y gobernanza difiere por completo del de las cadenas de bloques públicas.

El recorrido desde el libro blanco de Bitcoin de 2008 hasta las finanzas tokenizadas de 2026 abarca dos décadas, pero se inscribe en una línea técnica coherente. Comprender cómo una cadena de hash SHA-256 garantiza la inmutabilidad, cómo un árbol de Merkle permite una verificación eficiente y cómo la EVM ejecuta los contratos inteligentes de forma atómica es un requisito previo para evaluar cualquier afirmación sobre lo que la cadena de bloques puede y no puede hacer en los servicios financieros regulados.

## Preguntas frecuentes

**¿Cuál es la diferencia entre una cadena de bloques y una base de datos distribuida?**

Una base de datos distribuida tradicional replica los datos entre los distintos nodos para garantizar la disponibilidad y el rendimiento, pero la confianza está centralizada: un administrador puede modificar los registros. Una cadena de bloques hace que la manipulación resulte computacionalmente costosa mediante el encadenamiento de hash y el consenso: modificar cualquier registro histórico requiere volver a realizar todas las pruebas de trabajo o pruebas de participación posteriores, y convencer a la red de que acepte la bifurcación alterada. La propiedad distintiva es la protección contra la manipulación, garantizada mediante la criptografía y el diseño de incentivos, en lugar de mediante controles de acceso.

**¿Por qué utiliza Ethereum Keccak-256 en lugar de SHA-256?**

Ethereum adoptó Keccak-256 (el finalista de SHA-3 antes de los ajustes de normalización del NIST) en parte porque sus diseñadores deseaban independizarse de la línea de SHA-2 de la que ya dependía Bitcoin. Keccak también presenta propiedades algebraicas diferentes que lo hacían atractivo para determinadas operaciones de la EVM. El efecto práctico para los desarrolladores es que la derivación de direcciones de Ethereum y el hash de las ranuras de almacenamiento utilizan Keccak-256, y no SHA-256d como en Bitcoin.

**¿Qué es lo que evita el «gas» en la EVM?**

El gas previene dos tipos de ataques. En primer lugar, evita los ataques de denegación de servicio mediante operaciones que requieren un gran esfuerzo computacional: cada código de operación consume gas, por lo que un atacante no puede obligar a la red a ejecutar bucles infinitos sin coste alguno. En segundo lugar, el límite de gas por bloque restringe el cálculo total por bloque, lo que garantiza que el tiempo de validación de los bloques se mantenga dentro de unos límites y sea predecible para los nodos completos. Sin gas, una sola llamada a un contrato podría paralizar la red al ejecutar cálculos ilimitados.

**¿En qué medida cambia el modelo de seguridad de la prueba de participación en comparación con la prueba de trabajo?**

En el modelo de prueba de trabajo, la seguridad se garantiza mediante el gasto energético: para atacar la cadena es necesario controlar más del 50 % de la tasa de hash de la red, lo que implica controlar más del 50 % de su hardware físico y de su consumo energético. En el modelo de prueba de participación (utilizado por Ethereum desde la Fusión en 2022), la seguridad se garantiza mediante la participación económica: los validadores bloquean ETH como garantía, que se les retira si firman bloques conflictivos. Un ataque del 51 % requiere adquirir y arriesgar más del 50 % de todo el ETH apostado (un coste de capital, más que un coste de hardware y energía). El modelo de seguridad es diferente, pero matemáticamente comparable en términos económicos, partiendo de la hipótesis de que los validadores racionales prefieren los ingresos por comisiones a la destrucción de capital.

## Referencias

- Nakamoto, S., (2008). [Bitcoin: un sistema de dinero electrónico entre pares ⧉](https://bitcoin.org/bitcoin.pdf "Bitcoin Whitepaper").
- Buterin, V., (2014). [Ethereum: una plataforma de contratos inteligentes y aplicaciones descentralizadas de última generación ⧉](https://ethereum.org/whitepaper "Ethereum Whitepaper").
- Wood, G., (2014). [Ethereum: un libro mayor de transacciones generalizado, descentralizado y seguro ⧉](https://ethereum.github.io/yellowpaper/paper.pdf "Ethereum Yellow Paper").
- NIST, (2015). [Norma SHA-3: Funciones hash basadas en permutaciones y funciones de salida ampliables ⧉](https://www.nist.gov/publications/sha-3-standard-permutation-based-hash-and-extendable-output-functions "NIST FIPS 202").
