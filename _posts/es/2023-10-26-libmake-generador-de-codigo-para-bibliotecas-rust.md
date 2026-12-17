---
title: "Racionalizar el desarrollo de bibliotecas Rust mediante la generación de código"
subtitle: "LibMake: un generador de código Rust que impone las buenas prácticas desde el primer día"
description: "Impulse el desarrollo de bibliotecas Rust con LibMake: una herramienta de generación de código que impone las buenas prácticas y produce el código inicial, ahorrando tiempo y esfuerzo."
date: "October 26, 2023"
language: "es-ES"
locale: "es_ES"
banner: "https://cloudcdn.pro/stocks/images/tarik-haiga-3637943.webp"
banner_alt: "Grandes columnas blancas"
keywords: "Rust, biblioteca, desarrollo, código, generador, boilerplate, buenas prácticas, calidad, fiable"
---


[**LibMake ⧉**][00] es una CLI y una biblioteca de código abierto en Rust que genera una estructura completa para un proyecto de biblioteca con una sola ejecución. Su objetivo es cubrir la brecha existente entre `cargo new --lib` (que solo crea un archivo Cargo.toml mínimo y src/lib.rs) y una configuración de biblioteca lista para producción (que requiere añadir manualmente comentarios de documentación, integración continua, entornos de prueba, estructura de pruebas de rendimiento, el archivo CONTRIBUTING.md y los archivos de licencia).

En este artículo se describe qué genera LibMake, cómo funcionan el modo de archivo de configuración y el modo de línea de comandos, la estructura de integración de continuidad (CI) generada y el sistema de plantillas.

## Instalación y uso básico

LibMake está disponible en [crates.io](https://crates.io/crates/libmake) y se instala mediante Cargo:

```bash
cargo install libmake
```

La llamada mínima a la CLI genera una biblioteca con nombre en el directorio actual:

```bash
libmake \
  --author "Jane Smith" \
  --email "jane@example.com" \
  --name "my_library" \
  --description "A Rust library for doing useful things" \
  --version "0.1.0" \
  --licence "MIT OR Apache-2.0" \
  --repository "https://github.com/example/my_library" \
  --rustversion "1.70.0" \
  --edition "2021" \
  --output "my_library"
```

Otras etiquetas opcionales son `--categories`, `--keywords`, `--homepage`, `--documentation`, `--readme` y `--build`.

## Modo de archivo de configuración

Para su uso en equipo, todas las opciones de la CLI pueden especificarse en un archivo de configuración TOML:

```toml
# libmake.toml


author      = "Jane Smith"
email       = "jane@example.com"
name        = "my_library"
description = "A Rust library for doing useful things"
version     = "0.1.0"
licence     = "MIT OR Apache-2.0"
repository  = "https://github.com/example/my_library"
rustversion = "1.70.0"
edition     = "2021"
output      = "my_library"
categories  = ["algorithms", "data-structures"]
keywords    = ["rust", "library"]
```

Se invoca como:

```bash
libmake --config libmake.toml
```

LibMake también admite los formatos de configuración JSON, YAML y CSV mediante los indicadores `--config-json`, `--config-yaml` y `--config-csv`, respectivamente. Al incorporar `libmake.toml` en la raíz del repositorio, se proporciona a todos los colaboradores una base de trabajo reproducible, y los cambios en la configuración de la plantilla quedan reflejados en las comparaciones de Git.

## Estructura del proyecto generada

Al ejecutar LibMake se genera la siguiente estructura:

```
my_library/
├── .github/
│   └── workflows/
│       └── release.yml     # full CI matrix
├── benches/
│   └── lib_benchmarks.rs   # Criterion benchmark stub
├── src/
│   └── lib.rs              # doc-commented, deny(missing_docs)
├── tests/
│   └── lib_tests.rs        # integration test stub
├── CONTRIBUTING.md
├── Cargo.toml              # complete metadata
├── LICENSE-APACHE
├── LICENSE-MIT
└── README.md
```

La imagen generada `src/lib.rs` incluye un comentario de documentación a nivel de crate, `#![deny(missing_docs)]`, `#![doc = include_str!("../README.md")]` para incorporar el archivo README a rustdoc, y un tipo público de relleno con un comentario de documentación asociado. Estas decisiones se ajustan al requisito de las Directrices de la API de Rust de que todos los elementos públicos cuenten con documentación.

La etiqueta `benches/lib_benchmarks.rs` generada utiliza [Criterion.rs](https://github.com/bheisler/criterion.rs) y requiere añadir `criterion` como dependencia de desarrollo, que LibMake inserta automáticamente en `Cargo.toml`.

## Flujo de trabajo de CI de GitHub Actions

El elemento `.github/workflows/release.yml` generado ejecuta cinco tareas en cada solicitud de envío y de extracción:

| Empleo | Conjunto de herramientas | Qué comprueba |
|---|---|---|
| `test` | estable, beta, nightly (matrix) | `cargo test --all-features` |
| `clippy` | estable | `cargo clippy -- -D warnings` |
| `fmt` | estable | `cargo fmt --check` |
| `audit` | estable | `cargo audit` (cargo-audit instalado en el trabajo) |
| `doc` | estable | `cargo doc --no-deps` (da error si faltan documentos) |

La tarea nocturna cuenta con `continue-on-error: true`, por lo que una prueba de regresión nocturna no bloquea las fusiones, aunque sí pone de manifiesto el fallo en la ejecución del flujo de trabajo.

## Creación de plantillas con Tera

LibMake utiliza el motor de plantillas [Tera](https://keats.github.io/tera/), una sintaxis similar a Jinja2 para Rust, para generar todos los archivos generados. Cada plantilla recibe la estructura de configuración completa como contexto:

```
{{ name }}            → my_library
{{ author }}          → Jane Smith
{{ edition }}         → 2021
{{ description }}     → A Rust library for doing useful things
```

Los directorios de plantillas personalizadas son compatibles mediante el indicador `--template`:

```bash
libmake --config libmake.toml --template ./my_templates/
```

El directorio personalizado debe reflejar la estructura de la plantilla predeterminada (con los mismos nombres de archivo). Cualquier archivo presente en el directorio personalizado sustituye a la plantilla integrada correspondiente; los archivos que no se encuentren en el directorio personalizado se sustituyen por la versión integrada. Esto permite realizar sustituciones parciales; por ejemplo, sustituir únicamente la plantilla del flujo de trabajo de CI, al tiempo que se mantienen las plantillas predeterminadas src/lib.rs y Cargo.toml.

## Preguntas frecuentes

**¿En qué se diferencia LibMake de `cargo new --lib`?** `cargo new --lib` crea un proyecto mínimo que solo contiene `Cargo.toml` y `src/lib.rs` (que a su vez contiene un único bloque `#[cfg(test)]`). LibMake genera la estructura completa: pruebas de integración, pruebas de rendimiento, CI, CONTRIBUTING.md, archivos de doble licencia y un archivo src/lib.rs debidamente documentado: configurada con los metadatos reales del proyecto, en lugar de marcadores de posición.

**¿Se puede utilizar LibMake con un espacio de trabajo de Cargo ya existente?** LibMake genera un directorio de crate independiente. Para añadir el crate generado a un espacio de trabajo ya existente, añada la ruta de salida a la matriz `members` del espacio de trabajo en la raíz `Cargo.toml`. LibMake no modifica los archivos existentes del espacio de trabajo.

**¿Puedo actualizar las plantillas de andamiaje tras la generación inicial?** LibMake genera los archivos una sola vez; no realiza un seguimiento ni actualiza los proyectos generados anteriormente. Para adoptar las plantillas actualizadas, se recomienda volver a ejecutar LibMake en un directorio temporal y comparar el resultado con el crate existente, aplicando los cambios deseados de forma selectiva.

**¿Qué ediciones de Rust y qué valores MSRV admite LibMake?** LibMake acepta cualquier cadena para `--edition` y `--rustversion`, y escribe los valores directamente en `Cargo.toml`. No comprueba si la edición o el valor MSRV especificados corresponden a una versión real de Rust, por lo que los usuarios que lo invocan son responsables de proporcionar los valores correctos.

## Referencias

1. Rousseau, S. *LibMake: un generador de código para reducir las tareas repetitivas y crear bibliotecas de Rust de alta calidad*. GitHub, 2023. https://github.com/sebastienrousseau/libmake
2. El lenguaje de programación Rust. *Directrices de la API de Rust*. GitHub, 2023. https://rust-lang.github.io/api-guidelines/
3. El libro «Cargo». *Estructura del paquete*. El lenguaje de programación Rust, 2023. https://doc.rust-lang.org/cargo/guide/project-layout.html
4. Keats, V. y otros. *Tera: un motor de plantillas inspirado en Jinja2 y las plantillas de Django*. GitHub, 2023. https://keats.github.io/tera/

[00]: https://github.com/sebastienrousseau/libmake "LibMake: Rust library scaffold generator"
