---
title: "Analyse audio, traduction et enseignements propulsés par l'IA"
seo_title: "Analyse audio et traduction assistées par l'IA"
subtitle: "Révolutionner le traitement des données audio avec Azure AI Platform"
description: "Audio Analyser, fondé sur Azure AI, transcrit les enregistrements, analyse le texte et le traduit pour en tirer des enseignements exploitables."
date: "January 29, 2024"
language: "fr"
locale: "fr_FR"
banner: "https://cloudcdn.pro/stocks/images/modern-corporate-office-with-technological-displays.webp"
banner_alt: "Bureau d'entreprise moderne et minimaliste"
keywords: "audio analyser, azure ai, speech-to-text, analyse de données audio, analyse de texte, traductions IA, analyses audio, transcription automatisée, traitement de données audio, apprentissage automatique"
---


> **Résumé / Points clés à retenir**
>
> - **L'API Azure Batch Transcription** accepte des fichiers audio d'une durée maximale de 2,5 heures (WAV/MP3/OGG/FLAC), les traite de manière asynchrone et renvoie un tableau JSON `recognizedPhrases` contenant, pour chaque phrase, des `nBest` candidats, des scores de confiance, une sortie normalisée par texte inverse (ITN) et une diarisation des locuteurs en option — aucune connexion en streaming n'est requise (Microsoft Azure, 2024).
> - **Les modèles acoustiques neuronaux de Microsoft** ont permis de réduire le taux d'erreur sur les mots (WER) d'environ 50 % par rapport aux modèles de référence antérieurs basés sur les modèles de Markov cachés (HMM) sur le benchmark conversationnel Switchboard, atteignant ainsi le niveau des transcripteurs humains professionnels sur cet ensemble de données, avec un WER d'environ 5,1 % (Xiong et al., Microsoft Research, mise à jour 2016/2021).
> - **Azure Text Analytics** (qui fait désormais partie d'Azure AI Language) traite le texte des transcriptions grâce à l'extraction d'expressions clés, à la reconnaissance d'entités nommées (NER), à l'analyse des sentiments avec extraction d'opinions et à la détection de la langue — le tout via un seul appel `analyze_sentiment` ou `begin_analyze_actions` à l'aide du SDK Python.
> - **CherryPy** fournit la couche web : routage d'URL, gestion des téléchargements en plusieurs parties, gestion des sessions et rendu des modèles Jinja2, le tout au sein d'un processus Python minimaliste pouvant s'exécuter sur une seule machine virtuelle à faible coût, sans surcoût lié à l'orchestration.
> - **Azure Translator NMT** détecte automatiquement la langue source et traduit les transcriptions dans l'une des 135 langues cibles, ce qui permet d'effectuer une analyse NLP en aval tant sur le texte original que sur le texte traduit au cours d'une même exécution du pipeline.

[**Audio Analyser ⧉**][00] est une application Python open source qui relie trois services Azure Cognitive Services au sein d'un même flux de travail : Batch Transcription pour la reconnaissance vocale, Azure AI Language (Text Analytics) pour le traitement du langage naturel (NLP) et Azure Translator pour la sortie multilingue. L'interface web est gérée par CherryPy, et les résultats peuvent être enregistrés au format JSON, en texte brut ou dans une base de données SQLite locale.

Cet article décrit l'architecture technique de chaque étape du pipeline, les contrats d'API Azure ainsi que les choix de conception opérés au niveau de la couche CherryPy.

## Fonctionnement d'Audio Analyser : présentation de l'architecture

Le processus comprend cinq étapes distinctes :

1. **Téléchargement** — l'utilisateur envoie un fichier audio via l'interface Web de CherryPy. CherryPy stocke le fichier dans un répertoire temporaire et renvoie un identifiant de tâche.
2. **Transcription** — Audio Analyser envoie le fichier à l'API REST de transcription par lots d'Azure. La transcription par lots étant asynchrone, l'application interroge régulièrement le point de terminaison de l'état de la tâche et attend que l'état `Succeeded` soit atteint avant de poursuivre.
3. **PNL** — le texte brut de la transcription est transmis à Azure AI Language pour l'extraction d'expressions clés, la reconnaissance des entités nommées (NER), l'analyse des sentiments et la détection de la langue.
4. **Traduction** (facultative) — si une langue cible est spécifiée, la transcription est envoyée à Azure Translator, et l'analyse NLP est réexécutée sur le texte traduit.
5. **Sortie** — les résultats sont enregistrés dans le format de sortie sélectionné (JSON, TXT ou SQLite) et affichés dans l'interface utilisateur Web de CherryPy.

Les seules dépendances d'exécution ne faisant pas partie de la bibliothèque standard de Python sont `azure-cognitiveservices-speech`, `azure-ai-textanalytics`, `azure-ai-translation-text` et `cherrypy`. Toutes les informations d'identification Azure sont lues à partir des variables d'environnement.

## Azure Cognitive Services : le moteur de transcription par lots

L'API de transcription par lots du service Azure Speech (`/speechtotext/v3.0/transcriptions`) accepte une référence à un fichier audio stocké dans Azure Blob Storage ainsi qu'un corps JSON de configuration. Audio Analyser télécharge le fichier local vers Blob Storage à l'aide d'une URL SAS pré-signée, puis soumet la tâche de transcription.

Une charge utile minimale pour la soumission d'une tâche :

```json
{
  "contentUrls": ["https://<account>.blob.core.windows.net/<container>/<file>.wav?<sas>"],
  "locale": "en-US",
  "displayName": "audio-analyser-job-001",
  "properties": {
    "diarizationEnabled": true,
    "wordLevelTimestampsEnabled": true,
    "punctuationMode": "DictatedAndAutomatic",
    "profanityFilterMode": "Masked"
  }
}
```

Le tableau de réponse `recognizedPhrases` contient un objet par énoncé reconnu. Chaque entrée comprend :

- `nBest[0].confidence` — nombre à virgule flottante compris entre 0 et 1
- `nBest[0].lexical` — les mots tels qu'ils ont été prononcés
- `nBest[0].itn` — forme normalisée avec texte inversé (nombres, dates et devises écrits en toutes lettres)
- `nBest[0].display` — mis en forme pour faciliter la lecture, avec ponctuation
- `speaker` — identifiant entier de l'intervenant lorsque la diarisation est activée

L'ajustement **personnalisé de la synthèse vocale** est disponible pour le vocabulaire spécifique à un domaine. Le téléchargement d'un lexique de prononciation ou d'un corpus d'adaptation (un ensemble de phrases représentatives du domaine) permet d'ajuster le modèle linguistique et peut réduire considérablement le taux d'erreur de reconnaissance (WER) sur des contenus spécialisés, tels que les termes financiers ou le jargon médical.

## Traitement du langage naturel avec Azure AI Language

Une fois la transcription effectuée, Audio Analyser envoie la transcription au format d'affichage à Azure AI Language via le SDK Python `azure-ai-textanalytics` :

```python
from azure.ai.textanalytics import TextAnalyticsClient
from azure.core.credentials import AzureKeyCredential

client = TextAnalyticsClient(
    endpoint=os.environ["AZURE_LANGUAGE_ENDPOINT"],
    credential=AzureKeyCredential(os.environ["AZURE_LANGUAGE_KEY"])
)

documents = [{"id": "1", "language": detected_lang, "text": transcript}]

sentiment_result = client.analyze_sentiment(documents, show_opinion_mining=True)
for doc in sentiment_result:
    print(f"Sentiment: {doc.sentiment}")
    print(f"Scores: pos={doc.confidence_scores.positive:.2f} "
          f"neg={doc.confidence_scores.negative:.2f} "
          f"neu={doc.confidence_scores.neutral:.2f}")
    for sentence in doc.sentences:
        for opinion in sentence.mined_opinions:
            print(f"  Target: {opinion.target.text}, "
                  f"Assessment: {[a.text for a in opinion.assessments]}")

keyphrases_result = client.extract_key_phrases(documents)
entities_result  = client.recognize_entities(documents)
```

`show_opinion_mining=True` permet d'analyser le sentiment au niveau des aspects : l'API renvoie non seulement la polarité au niveau du document, mais également des paires cibles-évaluations spécifiques (par exemple, target="qualité audio", assessment="médiocre"). Cela rend les résultats utiles pour identifier des problèmes concrets lors de l'analyse des appels du service client.

La reconnaissance d'entités nommées classe les segments dans l'une des catégories suivantes : `Person`, `Organization`, `Location`, `Event`, `Product`, `DateTime`, `Quantity`, `IP`, `URL`, `Email`, `PersonType`, `Skill`, `Address`, `PhoneNumber`.

## Prise en charge multilingue via Azure Translator

Azure Translator est appelé après la détection de la langue, lorsque l'utilisateur demande une langue cible. Le service prend en charge 135 langues et dialectes grâce à la traduction automatique neuronale (NMT). Audio Analyser utilise le point de terminaison REST `/translate` avec `autodetect` comme paramètre `from` ; il n'est donc pas nécessaire de spécifier la langue source :

```python
import requests, uuid

url = "https://api.cognitive.microsofttranslator.com/translate"
params = {"api-version": "3.0", "to": target_lang}
headers = {
    "Ocp-Apim-Subscription-Key": os.environ["AZURE_TRANSLATOR_KEY"],
    "Ocp-Apim-Subscription-Region": os.environ["AZURE_TRANSLATOR_REGION"],
    "Content-type": "application/json",
    "X-ClientTraceId": str(uuid.uuid4())
}
body = [{"text": transcript}]
response = requests.post(url, params=params, headers=headers, json=body)
translated_text = response.json()[0]["translations"][0]["text"]
detected_language = response.json()[0]["detectedLanguage"]["language"]
```

Une fois la traduction effectuée, Audio Analyser peut, s'il le souhaite, relancer le traitement NLP d'analyse de texte sur le texte traduit, afin que les résultats relatifs aux expressions clés et au sentiment soient disponibles à la fois dans la langue source et dans la langue cible.

Le choix du format de sortie (JSON, TXT, SQLite) est défini au démarrage. La sortie SQLite stocke chaque session d'analyse sous la forme d'une ligne comportant des colonnes pour l'identifiant de la tâche, l'horodatage, la langue source, la transcription, la transcription traduite, les scores de sentiment et les expressions clés sous forme de blob JSON, ce qui permet d'effectuer des requêtes SQL sur l'ensemble des sessions.

## CherryPy en tant que couche Web

CherryPy associe les routes URL à des méthodes Python à l'aide de contrôleurs basés sur des classes. Audio Analyser utilise trois routes :

| Itinéraire | Méthode | Description |
|---|---|---|
| `GET /` | `index()` | Affiche le formulaire de téléchargement |
| `POST /analyse` | `analyse()` | Accepte les téléchargements en plusieurs parties, déclenche le pipeline et renvoie l'identifiant de la tâche |
| `GET /results/<job_id>` | `results()` | Vérifie l'état de la tâche ; affiche la page de résultats une fois l'opération terminée |

La configuration minimale permet de réduire l'encombrement du serveur :

```python
import cherrypy

cherrypy.config.update({
    "server.socket_host": "0.0.0.0",
    "server.socket_port": 8080,
    "tools.sessions.on": True,
    "tools.sessions.timeout": 60
})
cherrypy.quickstart(AudioAnalyserApp(), "/", conf)
```

L'état de session contient l'identifiant de la tâche en cours, le format de sortie sélectionné et la langue de traduction cible. Le stockage de session intégré à CherryPy s'appuie par défaut sur des fichiers, ce qui ne nécessite aucune couche de cache externe.

## Foire aux questions

**Quels formats audio et quelles tailles de fichiers Audio Analyser accepte-t-il ?** L'API Azure Batch Transcription prend en charge les fichiers WAV, MP3, OGG et FLAC d'une durée maximale de 2,5 heures. Les fichiers dépassant cette limite doivent être fractionnés avant leur téléchargement. Les fichiers stéréo sont acceptés ; aucune conversion en mono n'est nécessaire.

**Comment fonctionne la diarisation des locuteurs ?** La définition de `diarizationEnabled: true` dans la requête de transcription par lots active le modèle de séparation des locuteurs d'Azure. Chaque `recognizedPhrase` de la réponse comprend un champ entier `speaker`. Le modèle identifie les locuteurs grâce à leurs caractéristiques acoustiques et leur attribue des identifiants cohérents au sein d'une même session, mais il ne permet pas d'identifier l'identité des locuteurs sans une étape distincte d'enregistrement de profil vocal.

**Les fichiers audio sont-ils conservés après la transcription ?** Les fichiers audio sont téléchargés vers Azure Blob Storage via une URL SAS à durée de vie limitée, puis supprimés du répertoire local temporaire une fois le téléchargement terminé. La conservation des blobs dans Azure Blob Storage dépend de la stratégie de cycle de vie du conteneur ; par défaut, Audio Analyser ne définit pas de stratégie de suppression explicite. Il est donc recommandé, pour les déploiements en production, de configurer une règle de durée de vie (TTL) courte (par exemple, supprimer les blobs datant de plus d'un jour) dans le portail Azure.

**L'analyse NLP peut-elle être exécutée sans traduction ?** Oui. La traduction est une étape facultative du pipeline, contrôlée par l'option de ligne de commande `--target-lang` ou par le menu déroulant de la langue cible dans l'interface utilisateur Web. Lorsqu'aucune langue cible n'est sélectionnée, le pipeline n'exécute que la reconnaissance vocale et l'analyse de texte.

## Références

1. Microsoft. *Présentation de la transcription par lots — Services Azure AI*. Microsoft Learn, 2024. <https://learn.microsoft.com/en-us/azure/ai-services/speech-service/batch-transcription>
2. Xiong, W. et al. « Achieving Human Parity in Conversational Speech Recognition ». *Rapport technique de Microsoft Research*, 2016 ; mis à jour en 2021. <https://arxiv.org/abs/1610.05256>
3. Microsoft. *Qu'est-ce qu'Azure AI Language ?* Microsoft Learn, 2024. <https://learn.microsoft.com/en-us/azure/ai-services/language-service/overview>
4. Microsoft. *Azure AI Translator — Langues prises en charge*. Microsoft Learn, 2024. <https://learn.microsoft.com/en-us/azure/ai-services/translator/language-support>

[00]: https://github.com/sebastienrousseau/audioanalyser.github.io "Audio Analyser — Azure-backed speech analytics tool"
