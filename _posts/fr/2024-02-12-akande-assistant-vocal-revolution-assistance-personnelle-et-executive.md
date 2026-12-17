---
title: "Àkàndé : assistant vocal propulsé par GPT pour dirigeants"
seo_title: "Àkàndé : un assistant vocal fondé sur GPT pour les dirigeants"
subtitle: "Permettre des interactions fluides avec une technologie IA de pointe"
description: "Àkàndé s'appuie sur la compréhension du langage de GPT, des synthèses PDF et un cache local pour repenser l'assistance personnelle et celle des dirigeants."
date: "February 12, 2024"
language: "fr"
locale: "fr_FR"
banner: "https://cloudcdn.pro/stocks/images/akande-voice-assistant.webp"
banner_alt: "Un appareil sphérique blanc, moderne"
keywords: "Àkàndé, assistant vocal, compréhension du langage naturel, résumés PDF, cache efficace, OpenAI GPT, assistance exécutive, assistance personnelle, assistants numériques, innovation technologique"
---


> **Résumé / Points clés à retenir**
>
> - **[Àkàndé ⧉][00]** est un assistant vocal open source en Python qui combine la reconnaissance vocale OpenAI Whisper, les suggestions de conversation GPT-4, un cache de réponses SQLite local et l'exportation au format PDF via fpdf2 au sein d'un flux de travail unique piloté par la voix, ne nécessitant ni stockage dans le cloud ni poids de modèles d'IA locaux.
> - **Le cache SQLite** stocke les hachages SHA-256 de chaînes de requête normalisées, associées au texte brut des réponses de l'API ; les accès au cache ne coûtent aucun jeton et sont traités en moins de 10 ms, ce qui rend les requêtes répétées (telles que la consultation d'une décision prise plus tôt au cours d'une réunion) pratiquement gratuites.
> - **La conversation à plusieurs tours** est maintenue grâce à la création en mémoire de la liste `messages`, qui est transmise à chaque appel de l'API « Chat Completions » : le modèle reçoit ainsi l'historique complet de la session, ce qui lui permet de se référer aux échanges précédents, au prix d'une augmentation progressive de la consommation de jetons par tour.
> - **La génération d'un résumé au format PDF** convertit la liste des sessions `messages` en un document fpdf2 mis en forme : les tours de parole des utilisateurs et des assistants sont identifiés, des horodatages sont insérés et la pagination automatique prend en charge les sessions de n'importe quelle durée ; le fichier est enregistré sur le système de fichiers local et n'est pas mis en ligne.
> - **Limites de confidentialité :** seule la requête en temps réel (ainsi que l'historique de la session jusqu'à la limite de la fenêtre de contexte) quitte l'appareil — aucun enregistrement audio, aucune transcription et aucune réponse mise en cache n'est envoyée à un service distant autre que l'API d'OpenAI.

[**Àkàndé ⧉**][00] est un assistant vocal open source en Python articulé autour de trois composants modulaires : OpenAI Whisper pour la reconnaissance vocale, l'API GPT-4 Chat Completions pour la compréhension et la génération du langage, ainsi qu'une base de données SQLite locale pour la mise en cache des réponses et la persistance des sessions. Il en résulte un workflow piloté par la voix pouvant être exécuté sur un ordinateur portable sans poids de modèle locaux, sans infrastructure de stockage hors ligne ni pile de conteneurs.

Cet article décrit l'architecture technique de chaque composant, les choix de conception relatifs à la mise en cache et au contexte multi-tours, ainsi que le processus d'exportation au format PDF.

## Présentation du pipeline

Une interaction Àkàndé type se déroule selon la séquence suivante :

1. **Capture audio** — l'utilisateur parle ; l'application enregistre le son dans un fichier WAV temporaire à l'aide de `sounddevice` ou d'une bibliothèque audio compatible.
2. **Reconnaissance vocale** — le fichier WAV est envoyé à `openai.audio.transcriptions.create()` (API Whisper) ; la transcription est renvoyée sous forme de chaîne de caractères simple.
3. **Recherche dans le cache** — la transcription est normalisée (mise en minuscules, espaces supprimés) puis soumise à un hachage SHA-256 ; le hachage est recherché dans la table SQLite locale `response_cache`.
4. **Appel d'API ou accès au cache** — en cas d'échec, la transcription est ajoutée à la liste de la session `messages` et envoyée à `openai.chat.completions.create()` ; le texte de la réponse est stocké dans le cache.
5. **Synthèse vocale** — le texte de la réponse est converti en fichier audio à l'aide du point de terminaison `openai.audio.speech.create()` (TTS) ou d'une bibliothèque TTS locale, puis lu.
6. **Exportation au format PDF** (à la demande) — la liste complète `messages` est sérialisée dans un document fpdf2 formaté, puis enregistrée sur le disque.

## Intégration d'OpenAI : complétions de conversation et Whisper

Àkàndé utilise le SDK Python `openai` tant pour la reconnaissance vocale que pour la génération de texte. L'appel de transcription Whisper :

```python
with open(audio_file_path, "rb") as f:
    transcript = openai.audio.transcriptions.create(
        model="whisper-1",
        file=f,
        language=None  # auto-detect
    )
user_text = transcript.text
```

L'appel « Chat Completions » gère une liste `messages` dont la portée est limitée à la session :

```python
messages.append({"role": "user", "content": user_text})

response = openai.chat.completions.create(
    model="gpt-4-turbo-preview",
    messages=messages,
    temperature=0.2,
    max_tokens=1024
)

assistant_text = response.choices[0].message.content
messages.append({"role": "assistant", "content": assistant_text})
```

L'invite du système est affichée une seule fois au début de la session et définit la personnalité d'Àkàndé, le format de sortie et toutes les contraintes spécifiques au domaine :

```python
messages = [
    {
        "role": "system",
        "content": (
            "You are Àkàndé, a concise executive assistant. "
            "Respond in plain prose. Do not use markdown. "
            "If asked to summarise, produce three bullet points maximum."
        )
    }
]
```

Le paramètre `temperature=0.2` privilégie le déterminisme au détriment de la variété créative — ce qui est important pour les requêtes factuelles, comme le rappel d'une décision prise plus tôt au cours de la session.

## Cache de réponses SQLite

Le schéma du cache est très simple :

```sql
CREATE TABLE IF NOT EXISTS response_cache (
    query_hash  TEXT PRIMARY KEY,
    response    TEXT NOT NULL,
    created_at  INTEGER NOT NULL  -- Unix timestamp
);
```

Le chemin de consultation et d'écriture :

```python
import hashlib, sqlite3, time

def _normalise(text: str) -> str:
    return " ".join(text.lower().split())

def cache_get(conn: sqlite3.Connection, query: str) -> str | None:
    h = hashlib.sha256(_normalise(query).encode()).hexdigest()
    row = conn.execute(
        "SELECT response FROM response_cache WHERE query_hash = ?", (h,)
    ).fetchone()
    return row[0] if row else None

def cache_set(conn: sqlite3.Connection, query: str, response: str) -> None:
    h = hashlib.sha256(_normalise(query).encode()).hexdigest()
    conn.execute(
        "INSERT OR REPLACE INTO response_cache VALUES (?, ?, ?)",
        (h, response, int(time.time()))
    )
    conn.commit()
```

L'`INSERT OR REPLACE` garantit la mise à jour d'une réponse mise en cache si la même requête est envoyée après une mise à niveau du modèle. Une requête d'éviction basée sur le TTL (`DELETE WHERE created_at < ?`) peut être planifiée au démarrage afin de limiter la taille du cache.

Performances en cas d'accès au cache : une requête SQLite sur un SSD local s'effectue en moins d'1 ms pour des tables comptant jusqu'à environ 100 000 lignes. La latence aller-retour pour un appel à l'API GPT-4 en temps réel est généralement comprise entre 600 et 900 ms pour les réponses courtes. Pour un briefing quotidien comportant quelques requêtes répétitives, le cache élimine la plupart des appels à l'API dès la première session.

## Génération d'un résumé au format PDF

L'exportation au format PDF utilise [fpdf2](https://py-pdf.github.io/fpdf2/), une bibliothèque Python dédiée au format PDF, régulièrement mise à jour et ne présentant aucune dépendance binaire :

```python
from fpdf import FPDF
from datetime import datetime

def export_session_pdf(messages: list[dict], output_path: str) -> None:
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", size=11)
    pdf.set_margins(20, 20, 20)

    pdf.set_font("Helvetica", "B", 14)
    pdf.cell(0, 10, f"Àkàndé Session — {datetime.now():%Y-%m-%d %H:%M}", ln=True)
    pdf.ln(4)

    for msg in messages:
        if msg["role"] == "system":
            continue
        label = "You" if msg["role"] == "user" else "Àkàndé"
        pdf.set_font("Helvetica", "B", 10)
        pdf.cell(0, 6, label, ln=True)
        pdf.set_font("Helvetica", size=10)
        pdf.multi_cell(0, 5, msg["content"])
        pdf.ln(3)

    pdf.output(output_path)
```

`multi_cell()` gère les retours à la ligne et les sauts de page automatiques ; ainsi, quelle que soit la longueur des sessions, vous obtenez un document bien mis en page sans avoir à recourir à une logique de pagination manuelle. Le fichier de sortie est compatible PDF/A et ne contient aucune police intégrée autre que les métriques standard de Helvetica.

## Modèle de confidentialité

Àkàndé, la limite de la vie privée est définie par trois éléments :

1. Les données audio sont transmises à l'API Whisper via HTTPS et ne sont pas conservées par OpenAI au-delà de l'appel de l'API (conformément à la politique d'utilisation des données de l'API d'OpenAI en vigueur en février 2024).
2. Les appels à l'API « Chat Completions » transmettent la liste des sessions `messages`, qui peut contenir l'historique complet des conversations pour les sessions à échanges multiples.
3. La base de données SQLite et les fichiers PDF sont entièrement stockés sur le système de fichiers local ; aucune synchronisation en arrière-plan vers un service cloud n'a lieu.

Pour les cas d'usage par les cadres supérieurs portant sur des sujets sensibles — négociations de fusions-acquisitions, questions relatives au personnel, stratégie réglementaire —, l'historique des sessions transmis à l'API doit être examiné à la lumière de la politique d'utilisation de l'IA de l'organisation avant tout déploiement. La limite `max_tokens` imposée à la ligne de commande du système peut être utilisée pour empêcher la transmission involontaire d'un contexte dépassant le champ de divulgation prévu.

## Foire aux questions

**Àkàndé conserve-t-il l'historique des conversations une fois la session terminée ?** La liste en mémoire `messages` est supprimée à la fermeture du processus. L'historique des conversations n'est conservé que si l'utilisateur lance une exportation au format PDF ou si une couche de persistance personnalisée est ajoutée. Le cache SQLite stocke les hachages des requêtes et le texte des réponses, mais pas le contexte complet de la conversation.

**Comment le cache gère-t-il les requêtes similaires mais non identiques ?** Le cache utilise un hachage par correspondance exacte sur la chaîne de requête normalisée. Deux requêtes qui ne diffèrent que par un seul mot produiront des hachages différents et donneront lieu à des appels d'API distincts. La mise en cache sémantique (qui utilise la similarité des représentations vectorielles pour faire correspondre des requêtes quasi-dupliquées) nécessiterait une étape supplémentaire de recherche vectorielle et ne fait pas partie de l'implémentation de base.

**Quel modèle GPT Àkàndé utilise-t-il par défaut ?** Par défaut, il s'agit de `gpt-4-turbo-preview` depuis février 2024. Le nom du modèle étant un paramètre de configuration, il est possible de le remplacer par n'importe quel modèle de génération de texte d'OpenAI. Le passage à `gpt-3.5-turbo` réduit le coût de l'API d'environ 20 fois par token, mais diminue la qualité du raisonnement pour les requêtes complexes en plusieurs étapes.

**Le format d'exportation PDF peut-il être personnalisé ?** Oui. La fonction d'exportation fpdf2 accepte la liste `messages` comme seule entrée obligatoire ; ainsi, la police, les marges, le format de page, le contenu de l'en-tête et l'étiquetage peuvent tous être modifiés en éditant la fonction d'exportation. fpdf2 prend également en charge l'ajout d'images, de tableaux et de polices Unicode, ce qui permet des mises en page de documents plus riches pour les organisations ayant des exigences spécifiques en matière d'identité visuelle.

## Références

1. OpenAI. *Transcriptions audio — API Whisper*. Documentation de la plateforme OpenAI, 2024. https://platform.openai.com/docs/api-reference/audio/createTranscription
2. OpenAI. *API* *Chat Completions*. Documentation de la plateforme OpenAI, 2024. https://platform.openai.com/docs/api-reference/chat/create
3. Voss, J. et al. *fpdf2 : génération moderne de fichiers PDF pour Python*. GitHub, 2024. https://github.com/py-pdf/fpdf2
4. Consortium SQLite. *Documentation SQLite*. sqlite.org, 2024. https://www.sqlite.org/docs.html

[00]: https://akande.co "Àkàndé Voice Assistant"
