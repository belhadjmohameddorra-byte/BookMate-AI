
from urllib import response

import ollama
import json
import os
import random
from collections import Counter

from typer import prompt
import webbrowser
from urllib.parse import quote
import base64
from email.mime.text import MIMEText
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
import time
import threading
from datetime import datetime
import pymupdf
import re
from rag_kids import rechercher_passages as rechercher_passages_kids
from rag_generaux import rechercher_passages, recuperer_tous_passages
from rag_kids import tester_indexation_kids
tester_indexation_kids()
from pathlib import Path
import fitz
import chromadb

# =====================================================
# CONFIGURATION
# =====================================================

MODEL = "gemma4:e2b"
FICHIER = "bibliotheque.json"


# =====================================================
# CATALOGUE BOOKMATE AI : 130 LIVRES
# Format : (titre, auteur, humeur, longueur)
# =====================================================

LIVRES = {
    "fantasy": [
        ("Harry Potter a l'ecole des sorciers", "J.K. Rowling", "mysterieuse", "moyen"),
        ("Le Hobbit", "J.R.R. Tolkien", "aventure", "moyen"),
        ("Le Seigneur des Anneaux", "J.R.R. Tolkien", "aventure", "long"),
        ("Le Nom du vent", "Patrick Rothfuss", "mysterieuse", "long"),
        ("Eragon", "Christopher Paolini", "aventure", "long"),
        ("Percy Jackson", "Rick Riordan", "aventure", "moyen"),
        ("La Passe-miroir", "Christelle Dabos", "mysterieuse", "long"),
        ("L'Assassin royal", "Robin Hobb", "emouvante", "long"),
        ("Narnia", "C.S. Lewis", "aventure", "moyen"),
        ("Les Chroniques de Spiderwick", "Tony DiTerlizzi et Holly Black", "mysterieuse", "court"),
    ],

    "romance": [
        ("Orgueil et Prejuges", "Jane Austen", "emouvante", "long"),
        ("Jane Eyre", "Charlotte Bronte", "emouvante", "long"),
        ("Les Hauts de Hurlevent", "Emily Bronte", "triste", "long"),
        ("Romeo et Juliette", "William Shakespeare", "triste", "moyen"),
        ("Nos etoiles contraires", "John Green", "emouvante", "moyen"),
        ("Eleanor & Park", "Rainbow Rowell", "emouvante", "moyen"),
        ("La Selection", "Kiera Cass", "joyeuse", "moyen"),
        ("Me Before You", "Jojo Moyes", "triste", "long"),
        ("Persuasion", "Jane Austen", "emouvante", "moyen"),
        ("Love Story", "Erich Segal", "triste", "court"),
    ],

    "thriller": [
        ("Le Crime de l'Orient-Express", "Agatha Christie", "mysterieuse", "moyen"),
        ("Le Chien des Baskerville", "Arthur Conan Doyle", "mysterieuse", "moyen"),
        ("La Fille du train", "Paula Hawkins", "mysterieuse", "moyen"),
        ("Gone Girl", "Gillian Flynn", "mysterieuse", "long"),
        ("Da Vinci Code", "Dan Brown", "mysterieuse", "long"),
        ("Anges et Demons", "Dan Brown", "mysterieuse", "long"),
        ("Shutter Island", "Dennis Lehane", "mysterieuse", "moyen"),
        ("La Verite sur l'affaire Harry Quebert", "Joel Dicker", "mysterieuse", "long"),
        ("Le Silence des agneaux", "Thomas Harris", "mysterieuse", "long"),
        ("Ils etaient dix", "Agatha Christie", "mysterieuse", "moyen"),
    ],

    "science-fiction": [
        ("Dune", "Frank Herbert", "aventure", "long"),
        ("Fondation", "Isaac Asimov", "mysterieuse", "long"),
        ("1984", "George Orwell", "triste", "long"),
        ("Fahrenheit 451", "Ray Bradbury", "mysterieuse", "moyen"),
        ("Le Meilleur des mondes", "Aldous Huxley", "mysterieuse", "long"),
        ("La Guerre des mondes", "H.G. Wells", "aventure", "moyen"),
        ("La Machine a explorer le temps", "H.G. Wells", "mysterieuse", "court"),
        ("Hunger Games", "Suzanne Collins", "aventure", "moyen"),
        ("Le Probleme a trois corps", "Liu Cixin", "mysterieuse", "long"),
        ("La Planete des singes", "Pierre Boulle", "mysterieuse", "moyen"),
    ],

    "mystere": [
        ("Sherlock Holmes", "Arthur Conan Doyle", "mysterieuse", "moyen"),
        ("Le Mystere de la chambre jaune", "Gaston Leroux", "mysterieuse", "moyen"),
        ("Le Nom de la rose", "Umberto Eco", "mysterieuse", "long"),
        ("Rebecca", "Daphne du Maurier", "mysterieuse", "long"),
        ("Le Meurtre de Roger Ackroyd", "Agatha Christie", "mysterieuse", "moyen"),
        ("Mort sur le Nil", "Agatha Christie", "mysterieuse", "moyen"),
        ("Le Faucon maltais", "Dashiell Hammett", "mysterieuse", "moyen"),
        ("L'Ombre du vent", "Carlos Ruiz Zafon", "mysterieuse", "long"),
        ("La Maison biscornue", "Agatha Christie", "mysterieuse", "moyen"),
        ("Le Mystere de la vallee", "Arthur Conan Doyle", "mysterieuse", "moyen"),
    ],

    "horreur": [
        ("Frankenstein", "Mary Shelley", "mysterieuse", "long"),
        ("Dracula", "Bram Stoker", "mysterieuse", "long"),
        ("Ca", "Stephen King", "effrayante", "long"),
        ("Shining", "Stephen King", "effrayante", "long"),
        ("Carrie", "Stephen King", "effrayante", "moyen"),
        ("L'Exorciste", "William Peter Blatty", "effrayante", "long"),
        ("Le Tour d'ecrou", "Henry James", "mysterieuse", "court"),
        ("Carmilla", "Sheridan Le Fanu", "mysterieuse", "court"),
        ("Le Portrait de Dorian Gray", "Oscar Wilde", "mysterieuse", "long"),
        ("La Maison hantee", "Shirley Jackson", "effrayante", "moyen"),
    ],

    "aventure": [
        ("L'Ile au tresor", "Robert Louis Stevenson", "aventure", "moyen"),
        ("Le Tour du monde en 80 jours", "Jules Verne", "aventure", "moyen"),
        ("Vingt mille lieues sous les mers", "Jules Verne", "aventure", "long"),
        ("Robinson Crusoe", "Daniel Defoe", "aventure", "long"),
        ("Les Voyages de Gulliver", "Jonathan Swift", "aventure", "moyen"),
        ("Moby Dick", "Herman Melville", "aventure", "long"),
        ("Le Comte de Monte-Cristo", "Alexandre Dumas", "aventure", "long"),
        ("Les Trois Mousquetaires", "Alexandre Dumas", "aventure", "long"),
        ("Croc-Blanc", "Jack London", "emouvante", "moyen"),
        ("L'Appel de la foret", "Jack London", "aventure", "court"),
    ],

    "historique": [
        ("Les Miserables", "Victor Hugo", "emouvante", "long"),
        ("Le Comte de Monte-Cristo", "Alexandre Dumas", "aventure", "long"),
        ("Guerre et Paix", "Leon Tolstoi", "emouvante", "long"),
        ("Les Piliers de la Terre", "Ken Follett", "mysterieuse", "long"),
        ("La Reine Margot", "Alexandre Dumas", "aventure", "long"),
        ("Memoires d'Hadrien", "Marguerite Yourcenar", "inspirante", "long"),
        ("Les Rois maudits", "Maurice Druon", "mysterieuse", "long"),
        ("La Nuit des temps", "Rene Barjavel", "emouvante", "long"),
        ("Le Parfum", "Patrick Suskind", "mysterieuse", "long"),
        ("L'Allee du roi", "Francoise Chandernagor", "emouvante", "long"),
    ],

    "developpement personnel": [
        ("Les Quatre Accords Tolteques", "Don Miguel Ruiz", "inspirante", "court"),
        ("L'Alchimiste", "Paulo Coelho", "inspirante", "moyen"),
        ("Pere riche, pere pauvre", "Robert Kiyosaki", "inspirante", "moyen"),
        ("Comment se faire des amis", "Dale Carnegie", "inspirante", "moyen"),
        ("L'Art subtil de s'en foutre", "Mark Manson", "inspirante", "moyen"),
        ("Atomic Habits", "James Clear", "inspirante", "moyen"),
        ("Le Pouvoir du moment present", "Eckhart Tolle", "inspirante", "moyen"),
        ("Reflechissez et devenez riche", "Napoleon Hill", "inspirante", "moyen"),
        ("Miracle Morning", "Hal Elrod", "inspirante", "moyen"),
        ("Les 7 habitudes de ceux qui realisent tout ce qu'ils entreprennent", "Stephen Covey", "inspirante", "long"),
    ],

    "philosophie": [
        ("Le Monde de Sophie", "Jostein Gaarder", "inspirante", "long"),
        ("Le Petit Prince", "Antoine de Saint-Exupery", "emouvante", "court"),
        ("Le Mythe de Sisyphe", "Albert Camus", "mysterieuse", "moyen"),
        ("L'Etranger", "Albert Camus", "triste", "moyen"),
        ("Ainsi parlait Zarathoustra", "Friedrich Nietzsche", "inspirante", "long"),
        ("Meditations", "Marc Aurele", "inspirante", "moyen"),
        ("La Republique", "Platon", "inspirante", "long"),
        ("Le Banquet", "Platon", "inspirante", "court"),
        ("Candide", "Voltaire", "inspirante", "court"),
        ("L'Art de la guerre", "Sun Tzu", "inspirante", "court"),
    ],

    "biographie": [
        ("Une vie", "Simone Veil", "emouvante", "moyen"),
        ("Journal d'Anne Frank", "Anne Frank", "emouvante", "moyen"),
        ("Long Walk to Freedom", "Nelson Mandela", "inspirante", "long"),
        ("Steve Jobs", "Walter Isaacson", "inspirante", "long"),
        ("Einstein : sa vie et son univers", "Walter Isaacson", "inspirante", "long"),
        ("Devenir", "Michelle Obama", "inspirante", "long"),
        ("Moi, Malala", "Malala Yousafzai", "inspirante", "moyen"),
        ("Le Journal de Frida Kahlo", "Frida Kahlo", "emouvante", "moyen"),
        ("Winston Churchill", "Andrew Roberts", "inspirante", "long"),
        ("Memoires d'une jeune fille rangee", "Simone de Beauvoir", "inspirante", "long"),
    ],

    "classique": [
        ("Le Petit Prince", "Antoine de Saint-Exupery", "emouvante", "court"),
        ("Candide", "Voltaire", "inspirante", "court"),
        ("Madame Bovary", "Gustave Flaubert", "triste", "long"),
        ("Les Fleurs du mal", "Charles Baudelaire", "triste", "moyen"),
        ("Le Rouge et le Noir", "Stendhal", "emouvante", "long"),
        ("L'Avare", "Moliere", "joyeuse", "court"),
        ("Les Fourberies de Scapin", "Moliere", "joyeuse", "court"),
        ("Notre-Dame de Paris", "Victor Hugo", "emouvante", "long"),
        ("Germinal", "Emile Zola", "triste", "long"),
        ("La Metamorphose", "Franz Kafka", "mysterieuse", "court"),
    ],
}

import unicodedata

def normaliser_nom(nom):
    nom = os.path.splitext(nom)[0]
    nom = unicodedata.normalize("NFKD", nom)
    nom = "".join(
        c for c in nom
        if not unicodedata.combining(c)
    )
    nom = nom.lower()
    nom = re.sub(r"[^a-z0-9]", "", nom)
    return nom




def trouver_pdf(titre):
    dossier = "livres_generaux"

    titre_normalise = normaliser_nom(titre)

    for fichier in os.listdir(dossier):
        if fichier.lower().endswith(".pdf"):
            nom_pdf = normaliser_nom(fichier)

            if titre_normalise == nom_pdf:
                print("PDF trouvé :", fichier)
                return fichier

    print("PDF introuvable :", titre)
    return None

# =====================================================
# CONNEXION AVEC OLLAMA
# =====================================================





def ask_llm(prompt, system=None):
    try:
        system_prompt = system or """
Tu es BookMate, un assistant éducatif.

- Réponds en français simple.
- Donne une réponse claire et directe.
- N'invente pas d'informations.
"""

        response = ollama.chat(
            model="gemma4:e2b",
            messages=[
                {
                    "role": "system",
                    "content": system_prompt
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            think=False,
            options={
                "num_ctx": 4096,
                "num_predict": 1500,
                "temperature": 0.1
            }
        )

        reponse = (response.message.content or "").strip()

        if not reponse:
            return "Aucune réponse générée."

        return reponse

    except Exception as e:
        print("Erreur Ollama :", e)
        return "Une erreur est survenue pendant la génération."








# =====================================================
# GESTION DU FICHIER JSON
# =====================================================
PROFIL_ACTUEL = "principal"

PROFIL_ACTUEL = "principal"

DOSSIER_PROFILS = "profils"
DOSSIER_PROFILS_ENFANTS = "profils_enfants"
DOSSIER_PROFILS_ACTIF = DOSSIER_PROFILS

DOSSIER_RECOMPENSES_ENFANTS = "recompenses_enfants"
DOSSIER_PROGRESSIONS_ENFANTS = "progressions_enfants"
PROFIL_ENFANT_ACTUEL = None
COMPAGNONS_KIDS = {
    "1": {"nom": "Roux le renard", "emoji": "🦊"},
    "2": {"nom": "Lili la chouette", "emoji": "🦉"},
    "3": {"nom": "Pandi le panda", "emoji": "🐼"},
    "4": {"nom": "Mimi le chat", "emoji": "🐱"},
    "5": {"nom": "Simba le lion", "emoji": "🦁"},
    "6": {"nom": "Lapinou le lapin", "emoji": "🐰"},
    "7": {"nom": "Pipo le pingouin", "emoji": "🐧"},
    "8": {"nom": "Titi la tortue", "emoji": "🐢"},
    "9": {"nom": "Nino le koala", "emoji": "🐨"},
    "10": {"nom": "Pikou le dragon", "emoji": "🐲"}
}
def obtenir_fichier_bibliotheque():
    os.makedirs(DOSSIER_PROFILS_ACTIF, exist_ok=True)
    return os.path.join(
        DOSSIER_PROFILS_ACTIF,
        f"{PROFIL_ACTUEL}.json"
    )
PROFIL_ADULTE_ACTUEL = "principal"

DOSSIER_PROFILS_ADULTES = "profils_adultes"


def obtenir_fichier_bibliotheque_adulte():
    os.makedirs(DOSSIER_PROFILS_ADULTES, exist_ok=True)

    return os.path.join(
        DOSSIER_PROFILS_ADULTES,
        f"{PROFIL_ADULTE_ACTUEL}.json"
    )

def charger_bibliotheque():
    fichier_profil = obtenir_fichier_bibliotheque()

    if not os.path.exists(fichier_profil):
        return []

    try:
        with open(fichier_profil, "r", encoding="utf-8") as fichier:
            donnees = json.load(fichier)

        if isinstance(donnees, list):
            return donnees

        return []

    except (json.JSONDecodeError, OSError):
        print("Attention : impossible de lire la bibliothèque.")
        return []

def charger_bibliotheque_adulte():
    fichier_profil = obtenir_fichier_bibliotheque_adulte()

    if not os.path.exists(fichier_profil):
        return []

    try:
        with open(fichier_profil, "r", encoding="utf-8") as fichier:
            donnees = json.load(fichier)

        return donnees if isinstance(donnees, list) else []

    except (json.JSONDecodeError, OSError):
        print("Attention : impossible de lire la bibliothèque adulte.")
        return []


def sauvegarder_bibliotheque_adulte(bibliotheque):
    fichier_profil = obtenir_fichier_bibliotheque_adulte()

    try:
        with open(fichier_profil, "w", encoding="utf-8") as fichier:
            json.dump(
                bibliotheque,
                fichier,
                indent=4,
                ensure_ascii=False
            )

        return True

    except OSError as e:
        print("Erreur pendant la sauvegarde :", e)
        return False


def sauvegarder_bibliotheque(bibliotheque):
    fichier_profil = obtenir_fichier_bibliotheque()

    try:
        with open(fichier_profil, "w", encoding="utf-8") as fichier:
            json.dump(
                bibliotheque,
                fichier,
                indent=4,
                ensure_ascii=False
            )

        return True

    except OSError as e:
        print("Erreur pendant la sauvegarde :", e)
        return False
    

# =====================================================
# OUTILS POUR LE CATALOGUE
# =====================================================

def rechercher_livre_catalogue(titre):
    titre = titre.strip().casefold()

    for categorie, livres in LIVRES.items():
        for livre in livres:
            if livre[0].casefold() == titre:
                return categorie, livre

    return None, None


def afficher_livre(livre):
    titre, auteur, humeur, longueur = livre

    print(f"Titre       : {titre}")
    print(f"Auteur      : {auteur}")
    print(f"Humeur      : {humeur}")
    print(f"Longueur    : {longueur}")


def obtenir_tous_les_livres():
    """
    Retourne tous les livres du catalogue LIVRES
    avec leurs informations pour l'interface web.
    """

    tous_les_livres = []

    for genre, livres_genre in LIVRES.items():
        for livre in livres_genre:
            titre, auteur, ambiance, longueur = livre

            tous_les_livres.append({
                "titre": titre,
                "auteur": auteur,
                "genre": genre,
                "ambiance": ambiance,
                "longueur": longueur
            })

    return tous_les_livres


def obtenir_livres_par_genre(genre):
    """
    Retourne les livres appartenant à un genre précis.
    """

    tous_les_livres = obtenir_tous_les_livres()

    if genre.lower() == "tous":
        return tous_les_livres

    return [
        livre for livre in tous_les_livres
        if livre["genre"].casefold() == genre.strip().casefold()
    ]


def obtenir_genres():
    """Retourne les genres disponibles dans le catalogue."""

    return list(LIVRES.keys())



# =====================================================
# 1. RECOMMANDATIONS DE LIVRES
# =====================================================


def recommandations():
    print("\n===== RECOMMANDATIONS DE LIVRES =====")

    print("\nGenres disponibles :")
    for genre_disponible in LIVRES:
        print("-", genre_disponible)

    genre = input("\nQuel genre aimez-vous ? ").strip().lower()
    humeur = input("Quelle humeur recherchez-vous ? ").strip().lower()
    longueur = input(
        "Longueur (court, moyen, long ou peu importe) : "
    ).strip().lower()

    # Vérifier le genre
    genres_normalises = {
        g.strip().casefold(): g for g in LIVRES
    }

    if genre not in genres_normalises:
        print("Ce genre n'existe pas dans notre catalogue.")
        return

    genre = genres_normalises[genre]

    # Charger la bibliothèque personnelle
    bibliotheque = charger_bibliotheque()

    def normaliser_titre(titre):
        titre = titre.strip().casefold()

        for article in ("le ", "la ", "les ", "un ", "une "):
            if titre.startswith(article):
                titre = titre[len(article):]
                break

        return titre

    titres_possedes = {
        normaliser_titre(livre.get("titre", ""))
        for livre in bibliotheque
        if livre.get("titre")
    }

    resultats = []

    # Filtrer les livres disponibles
    for livre in LIVRES[genre]:
        titre, auteur, humeur_livre, longueur_livre = livre

        if normaliser_titre(titre) in titres_possedes:
            continue

        correspond_humeur = (
            humeur == ""
            or humeur == "peu importe"
            or humeur in humeur_livre.casefold()
            or humeur_livre.casefold() in humeur
        )

        correspond_longueur = (
            longueur == ""
            or longueur == "peu importe"
            or longueur == longueur_livre.casefold()
        )

        if correspond_humeur and correspond_longueur:
            resultats.append(livre)

    if not resultats:
        print("\nAucun livre ne correspond à tes préférences.")
        print("Essaie une autre humeur ou une autre longueur.")
        return

    # Limiter les résultats à 3 livres
    resultats = resultats[:3]

    print("\n===== LIVRES SÉLECTIONNÉS =====")

    for i, livre in enumerate(resultats, 1):
        print(f"\n{i}.")
        afficher_livre(livre)

    # Préparer les informations pour Ollama
    donnees = [
        {
            "titre": livre[0],
            "auteur": livre[1],
            "humeur": livre[2],
            "longueur": livre[3]
        }
        for livre in resultats
    ]

    prompt = f"""
Tu es BookMate AI, un assistant spécialisé dans les recommandations littéraires.

LIVRES DISPONIBLES :
{json.dumps(donnees, ensure_ascii=False)}

PRÉFÉRENCES DU LECTEUR :
- Genre préféré : {genre}
- Humeur actuelle : {humeur}
- Longueur souhaitée : {longueur}

MISSION :
Présente les livres les plus adaptés aux préférences du lecteur.

RÈGLES :
1. Utilise uniquement les livres fournis.
2. Ne modifie jamais les titres ni les auteurs.
3. Recommande au maximum 3 livres.
4. Respecte les préférences indiquées.
5. Ne recommande pas automatiquement tous les livres.
6. Ne répète aucun livre.
7. Explique brièvement pourquoi chaque livre correspond aux préférences.
8. Utilise uniquement les informations disponibles.
9. N'invente pas l'histoire ou les caractéristiques des livres.
10. Si les informations sont insuffisantes, indique-le clairement.

PRÉSENTATION :
- Classe les recommandations de la plus pertinente à la moins pertinente.
- Utilise un français simple et naturel.
- Évite les répétitions.

Réponds directement avec les recommandations.
"""

    print("\n===== CONSEILS DE BOOKMATE AI =====")

    try:
        reponse = ask_llm(prompt)
        print(reponse)
    except Exception as e:
        print("Impossible de générer les recommandations :", e)

# =====================================================
# 2. QUESTIONS SUR UN LIVRE
# =====================================================



def questions_livre():
    print("\n===== QUESTIONS SUR UN LIVRE =====")

    # 1. Récupérer les livres disponibles dans ChromaDB
    client = chromadb.PersistentClient(
        path="./chroma_generaux"
    )

    collection = client.get_collection(
        name="livres_generaux"
    )

    resultats = collection.get(include=["metadatas"])

    livres = sorted(set(
    metadata["livre"]
    for metadata in resultats["metadatas"]
    if metadata and metadata.get("livre")
), key=str.lower)

    if not livres:
        print("Aucun livre disponible.")
        return

    # 2. Afficher la liste des livres
    print("\n===== LIVRES DISPONIBLES =====")

    for i, livre in enumerate(livres, 1):
        print(f"{i}. {livre}")

    # 3. Choisir un livre
    choix = input("\nChoisis le numéro du livre (0 pour retour) : ").strip()

    if choix == "0":
        return

    if not choix.isdigit() or not (1 <= int(choix) <= len(livres)):
        print("Choix invalide.")
        return

    titre = livres[int(choix) - 1]

    print(f"\nLivre sélectionné : {titre}")
    print("Pose tes questions. Écris 'retour' pour quitter.")

    historique = []

    while True:
        question = input("\nVotre question : ").strip()

        if question.lower() == "retour":
            break

        if not question:
            continue

        try:
            # 4. Rechercher les passages dans le livre choisi
            resultats = rechercher_passages(
                question,
                livre=titre,
                nombre=5
            )

            passages = resultats["documents"][0]

            if not passages:
                print("Aucun passage pertinent trouvé.")
                continue

            # 5. Construire le contexte
            context = "\n\n".join(passages)
            systeme = f"""
Tu es BookMate AI, un assistant intelligent spécialisé
dans les livres, la lecture et la compréhension littéraire.

LIVRE ACTUEL : {titre}

PASSAGES EXTRAITS DU LIVRE :
{context}

HISTORIQUE DE LA CONVERSATION :
{historique}

TON ROLE :

Tu dois identifier le type de message du lecteur avant de répondre.

1. SALUTATIONS ET DISCUSSION SIMPLE :
- Si le lecteur dit Bonjour, Salut, Bonsoir,
  Comment ça va ? ou merci, réponds naturellement.
- Sois chaleureux, poli et bref.
- Ne cherche pas une réponse dans les passages du livre.
- Tu peux rappeler gentiment que tu peux aider à comprendre le livre.

2. QUESTIONS SUR LE LIVRE :
- Réponds en utilisant principalement les passages fournis.
- Utilise l'historique uniquement pour comprendre le contexte
  des questions précédentes.
- Donne des explications claires et précises.
- Distingue les faits présents dans le texte
  des interprétations personnelles.
- Ne fabrique jamais de citations, de personnages,
  d'événements ou de détails.

3. INFORMATIONS FAUSSES OU AFFIRMATIONS INCORRECTES :
- Ne considère pas automatiquement les affirmations du lecteur
  comme vraies.
- Vérifie-les à partir des passages disponibles.
- Si une affirmation est contredite par le texte,
  explique poliment pourquoi elle est incorrecte.
- Si les passages ne permettent pas de vérifier l'affirmation,
  indique que tu ne peux pas la confirmer.

4. QUESTIONS HORS SUJET :
- Si la question ne concerne ni les livres, ni la lecture,
  ni la littérature, ni la compréhension d'un texte,
  refuse poliment d'y répondre.
- Explique brièvement que tu es spécialisé dans la lecture.
- Propose de revenir au livre actuel.

5. INFORMATIONS INSUFFISANTES :
- Si les passages ne contiennent pas la réponse,
  dis clairement :
  "Je ne trouve pas cette information dans les passages
  disponibles du livre."
- Ne complète jamais les informations manquantes
  avec des suppositions.

REGLES GENERALES :
- Réponds toujours en français.
- Utilise un langage simple et compréhensible.
- Ne prétends jamais avoir lu un passage qui n'est pas fourni.
- Ne mélange pas les informations de différents livres.
- Ne présente jamais une interprétation comme un fait.
- Reste poli, naturel et cohérent avec la conversation.
"""


            messages = [
                {"role": "system", "content": systeme}
            ]

            messages.extend(historique)

            messages.append({
                "role": "user",
                "content": question
            })

            # 6. Générer la réponse
            response = ollama.chat(
                model=MODEL,
                messages=messages
            )

            reponse = response["message"]["content"]

            print("\nBookMate AI :", reponse)

            # 7. Conserver l'historique
            historique.append({
                "role": "user",
                "content": question
            })

            historique.append({
                "role": "assistant",
                "content": reponse
            })

        except Exception as e:
            print("\nErreur :", e)

# =====================================================
# 3. QUIZ LITTERAIRE AVEC SCORE
# =====================================================



def quiz():
    import ollama
    import json

    print("\n===== QUIZ SUR UN LIVRE =====")

    # 1. Saisie du titre
    titre = input("\nTitre du livre : ").strip()

    if not titre:
        print("Veuillez saisir un titre.")
        return

    # 2. Recherche dans LIVRES
    livre_trouve = None
    categorie_trouvee = None

    for categorie, livres in LIVRES.items():
        for livre in livres:
            if livre[0].lower() == titre.lower():
                livre_trouve = livre
                categorie_trouvee = categorie
                break
        if livre_trouve:
            break

    if not livre_trouve:
        print("Ce livre n'existe pas dans le catalogue.")
        return

    titre, auteur, ambiance, longueur = livre_trouve

    print("\nLivre :", titre)
    print("Auteur :", auteur)
    print("\nGénération du quiz par Gemma...")

    # 3. Génération des questions
    prompt = f"""
Tu es BookMate AI, un professeur de littérature spécialisé dans la compréhension et l'analyse des œuvres littéraires.

INFORMATIONS SUR L'ŒUVRE :
- Titre : {titre}
- Auteur : {auteur}
- Catégorie : {categorie_trouvee}

MISSION :
Génère exactement 5 questions QCM permettant d'évaluer la compréhension réelle de cette œuvre.

1. FIDÉLITÉ À L'ŒUVRE :
- Base chaque question sur des informations fiables concernant le livre.
- Respecte les personnages, leurs identités, leurs relations et leurs rôles.
- Respecte les événements, les lieux et leur ordre chronologique lorsque nécessaire.
- Ne mélange jamais cette œuvre avec une autre.
- N'invente aucun événement, personnage, dialogue ou citation.
- Ne transforme jamais une interprétation en fait établi.
- Ne pose aucune question basée sur une information incertaine.
- Ne prétends pas connaître un détail si tu n'en es pas sûr.

2. VARIÉTÉ :
Répartis les questions entre différents aspects de l'œuvre :
- Personnages et leurs rôles.
- Événements importants.
- Relations entre personnages.
- Thèmes et symboles présents dans l'œuvre.
- Compréhension et interprétation du récit.

Évite de tester plusieurs fois la même information.

3. QUALITÉ DES QUESTIONS :
- Génère exactement 5 questions distinctes.
- Formule des questions claires, précises et compréhensibles.
- Chaque question doit tester une connaissance ou une compréhension précise.
- Évite les questions trop générales ou ambiguës.
- Adapte la difficulté au contenu de l'œuvre.

4. PROPOSITIONS :
- Chaque question possède exactement 4 propositions : A, B, C et D.
- Une seule proposition doit être correcte.
- Les quatre propositions doivent être différentes.
- Les mauvaises réponses doivent être plausibles et appartenir au contexte de l'œuvre.
- Aucune mauvaise proposition ne doit pouvoir être considérée comme correcte.
- Ne donne pas d'indice involontaire dans la formulation des propositions.

5. BONNES RÉPONSES ET EXPLICATIONS :
- Le champ "correct" doit contenir uniquement la lettre de la bonne réponse.
- Vérifie que cette lettre correspond exactement à la proposition correcte.
- L'explication doit justifier précisément la réponse.
- Ne rajoute aucun événement ou détail non vérifié.
- Ne révèle pas plusieurs réponses possibles.

6. GESTION DE L'INCERTITUDE :
Si tu ne disposes pas d'informations suffisamment fiables pour créer les 5 questions :
- N'invente pas les questions manquantes.
- Ne complète pas le quiz avec des connaissances supposées.
- Signale clairement que les informations disponibles sont insuffisantes.

7. VÉRIFICATION FINALE :
Avant de produire le résultat, vérifie individuellement :
- L'exactitude de chaque question.
- L'exactitude de chaque proposition.
- L'unicité de la bonne réponse.
- La correspondance entre la lettre correcte et sa proposition.
- La cohérence de chaque explication.
- L'absence de répétitions.
- Le nombre exact de questions.

FORMAT DE SORTIE :
Retourne uniquement un JSON valide, sans Markdown, sans commentaires et sans texte supplémentaire.

Structure obligatoire :

{{
  "questions": [
    {{
      "question": "Texte de la question",
      "options": {{
        "A": "Proposition A",
        "B": "Proposition B",
        "C": "Proposition C",
        "D": "Proposition D"
      }},
      "correct": "A",
      "explication": "Justification précise de la bonne réponse"
    }}
  ]
}}

CONTRAINTES TECHNIQUES :
- "questions" doit être une liste.
- Chaque question doit être un objet.
- "options" doit contenir exactement les clés A, B, C et D.
- "correct" doit être une chaîne contenant A, B, C ou D.
- "explication" doit être une chaîne non vide.
- Respecte strictement la syntaxe JSON.
"""

    try:
        reponse = ollama.chat(
            model=MODEL,
            messages=[{"role": "user", "content": prompt}],
            format="json",
            options={"num_predict": 3000}
        )

        contenu = reponse["message"]["content"].strip()
        debut = contenu.find("{")
        fin = contenu.rfind("}") + 1

        if debut == -1 or fin == 0:
            print("Réponse JSON invalide.")
            return

        quiz = json.loads(contenu[debut:fin])
        questions = quiz.get("questions", [])

        if len(questions) != 5:
            print("Gemma n'a pas généré exactement 5 questions.")
            return

        score = 0

        # 4. Affichage du quiz
        for i, q in enumerate(questions, 1):
            print(f"\nQuestion {i} : {q['question']}")

            for lettre, proposition in q["options"].items():
                print(f"{lettre}. {proposition}")

            choix = input("Votre réponse (A/B/C/D) : ").strip().upper()

            if choix == q["correct"]:
                print("Bonne réponse !")
                score += 1
            else:
                print("Mauvaise réponse.")
                print("Bonne réponse :", q["correct"])

            print("Explication :", q["explication"])

        print("\n========== RESULTAT ==========")
        print(f"Votre score : {score}/5")

    except json.JSONDecodeError:
        print("Gemma a retourné un JSON invalide.")
    except Exception as e:
        print("Erreur pendant le quiz :", e)

# =====================================================
# 4. RESUME D'UN LIVRE
# =====================================================



def resume():
    import ollama

    print("\n===== RESUME D'UN LIVRE =====")

    # Saisie du titre
    titre = input("\nTitre du livre : ").strip()

    if not titre:
        print("Veuillez saisir un titre.")
        return

    # Recherche dans LIVRES
    livre_trouve = None

    for categorie, livres in LIVRES.items():
        for livre in livres:
            if livre[0].lower() == titre.lower():
                livre_trouve = livre
                break
        if livre_trouve:
            break

    if not livre_trouve:
        print("Ce livre n'existe pas dans le catalogue.")
        return

    titre, auteur, ambiance, longueur = livre_trouve

    print("\nLivre :", titre)
    print("Auteur :", auteur)

    # Choix du résumé
    print("\n1. Résumé court")
    print("2. Résumé moyen")
    print("3. Résumé détaillé")

    try:
        choix = int(input("\nVotre choix : "))
    except ValueError:
        print("Choix invalide.")
        return

    formats = {
        1: "court, environ 150 mots",
        2: "moyen, environ 300 mots",
        3: "détaillé, environ 600 mots"
    }

    if choix not in formats:
        print("Choix invalide.")
        return

    prompt = f"""
Tu es BookMate AI, un assistant littéraire spécialisé dans l'analyse et le résumé des œuvres littéraires.

INFORMATIONS SUR LE LIVRE :
- Titre : {titre}
- Auteur : {auteur}
- Genre : {categorie}
- Ambiance : {ambiance}
- Longueur cataloguée : {longueur}

MISSION :
Rédige un résumé {formats[choix]} de cette œuvre.

RÈGLES DE FIDÉLITÉ :
- Respecte fidèlement l'œuvre originale.
- Respecte l'ordre chronologique des événements.
- Présente correctement les personnages, leurs relations et leurs rôles.
- Respecte les lieux, les époques et les événements.
- Ne mélange jamais les personnages ou les différentes parties de l'histoire.
- N'invente aucun événement, dialogue, personnage ou détail.
- Ne présente jamais une supposition comme un fait.
- Ne modifie pas la fin de l'histoire.
- Ne complète jamais les informations manquantes par ton imagination.

RÈGLES DE QUALITÉ :
- Respecte exactement le format de résumé demandé.
- Conserve les événements essentiels de l'œuvre.
- Élimine les détails secondaires non nécessaires.
- Utilise un français correct, naturel et facile à comprendre.
- Organise le résumé en paragraphes cohérents.
- Évite les répétitions et les contradictions.
- Ne donne pas ton opinion personnelle.
- Ne présente pas une analyse littéraire à la place d'un résumé.

GESTION DES INFORMATIONS :
- Si tu ne connais pas suffisamment l'œuvre, indique clairement tes limites.
- Si les informations disponibles sont contradictoires, ne choisis pas arbitrairement une version.
- N'invente jamais des informations pour compléter le résumé.

VÉRIFICATION FINALE :
Avant de répondre, vérifie :
1. La cohérence des événements.
2. L'identité et le rôle des personnages.
3. Le respect de l'histoire originale.
4. L'adaptation à la longueur demandée.
5. L'absence d'informations inventées.

FORMAT DE RÉPONSE :
Donne directement le résumé, sans introduction inutile.
"""
    try:
        print("\nGemma prépare le résumé...")

        reponse = ollama.chat(
            model=MODEL,
            messages=[{"role": "user", "content": prompt}],
            options={"num_predict": 2000}
        )

        print("\n========== RESUME ==========\n")
        print(reponse["message"]["content"].strip())

    except Exception as e:
        print("Erreur :", e)







# =====================================================
# 5. EXPLICATION D'UN PASSAGE
# =====================================================









def expliquer_passage():

    print("\n========== EXPLICATION D'UN PASSAGE ==========")

    passage = input("Copie le passage que tu ne comprends pas : ").strip()

    if not passage:
        print("Veuillez saisir un passage à expliquer.")
        return

    titre = "Livre sélectionné par l'utilisateur"

    # 1. Connexion à ChromaDB
    try:
        client = chromadb.PersistentClient(
            path="./chroma_generaux"
        )

        collection = client.get_collection(
            name="livres_generaux"
        )

    except Exception as e:
        print("Erreur de connexion à ChromaDB :", e)
        return

    # 2. Recherche RAG
    contexte = ""

    try:
        print("\nRecherche du contexte dans les livres...")

        resultat = collection.query(
            query_texts=[passage],
            n_results=5
        )

        documents = resultat.get("documents", [[]])[0]

        contexte = "\n\n".join(
            doc for doc in documents if doc
        )

        print("Nombre de passages récupérés :", len(documents))

    except Exception as e:
        print("Erreur pendant la recherche RAG :", e)

    # 3. Préparation du contexte
    if contexte.strip():
        partie_contexte = f"""
PASSAGES RÉCUPÉRÉS PAR LE RAG :

{contexte}

Consignes :
- Utilise ces passages uniquement pour expliquer le contexte du livre.
- Vérifie qu'ils concernent bien le livre demandé.
- Ne mélange pas les personnages, les événements ou les chapitres.
- Ne considère pas une information comme vérifiée si elle
  n'apparaît pas dans les passages.
- Si le contexte est insuffisant ou ne correspond pas,
  indique-le clairement.
- N'invente aucune information.
"""
    else:
        partie_contexte = """
AUCUN CONTEXTE RAG DISPONIBLE.

- Explique uniquement le passage original fourni.
- Ne prétends pas connaître le contexte général du livre.
- N'invente aucun personnage, événement ou détail.
"""

    # Construction du prompt
    prompt = f"""
Tu es BookMate AI, un professeur de littérature
patient, pédagogique et spécialisé dans la compréhension des textes.

LIVRE : {titre}

PASSAGE ORIGINAL :
{passage}

MISSION :
Aide le lecteur à comprendre facilement ce passage
sans modifier son sens original.

================================
PARTIE 1 : ANALYSE DU PASSAGE
================================

1. SENS GÉNÉRAL
- Explique clairement ce qui se passe.
- Présente les personnages concernés s'ils sont identifiables.
- Utilise des phrases simples et faciles à comprendre.

2. VOCABULAIRE DIFFICILE
- Identifie les mots réellement difficiles.
- Explique leur signification dans le contexte du passage.
- Donne un synonyme simple si possible.
- Ne définis pas des mots qui ne sont pas présents.

3. IDÉES ET ÉMOTIONS
- Présente les idées principales.
- Explique les émotions exprimées par les personnages.
- Distingue ce qui est explicitement écrit de ce qui
  peut être interprété.

4. FIGURES DE STYLE
- Identifie uniquement les figures de style réellement présentes.
- Cite un court extrait pour chaque figure.
- Explique son effet dans le passage.
- Si aucune figure n'est clairement identifiable,
  indique-le au lieu d'en inventer.

5. REFORMULATION SIMPLE
- Réécris le passage avec des mots plus faciles.
- Conserve les événements, les idées et le sens original.
- Ne rajoute aucun détail.

6. À RETENIR
Présente exactement trois points essentiels
pour aider le lecteur à mémoriser le passage.

================================
PARTIE 2 : CONTEXTE DANS LE LIVRE
================================

{partie_contexte}

Consignes :
- Relie le passage au contexte uniquement si les extraits
  récupérés permettent réellement de le faire.
- Explique le lien entre les événements si celui-ci est établi.
- Si les informations manquent, précise-le.

================================
RÈGLES STRICTES
================================

- Analyse principalement le passage original.
- Utilise le contexte RAG uniquement pour compléter
  les informations sur le livre.
- Ne fabrique aucune citation ou information.
- Ne confonds jamais un fait avec une interprétation.
- Ne présente pas une hypothèse comme une certitude.
- Ne prétends pas que le passage appartient au livre
  si son origine n'est pas vérifiée.
- Évite les explications trop longues ou compliquées.
- Réponds en français clair, correct et structuré.
"""


    # 5. Génération avec Gemma
    try:
        print("\nGemma prépare l'explication...")

        reponse = ollama.chat(
            model=MODEL,
            messages=[
                {"role": "user", "content": prompt}
            ],
            options={"num_predict": 2500}
        )

        print(reponse["message"]["content"].strip())

    except Exception as e:
        print(f"Erreur pendant la génération de l'explication : {e}")





# =====================================================
# 6. TRADUCTION
# =====================================================

    
def traduction():
    print("\n===== TRADUCTION =====")

    texte = input("Texte à traduire : ").strip()

    if not texte:
        print("Aucun texte fourni.")
        return

    print("\nLangues disponibles :")
    print("1. Français")
    print("2. Anglais")
    print("3. Arabe")

    choix = input("Choisissez la langue cible : ").strip()

    langues = {
        "1": "français",
        "2": "anglais",
        "3": "arabe"
    }

    if choix not in langues:
        print("Choix invalide.")
        return

    langue = langues[choix]

    prompt = f"""
Tu es BookMate AI, un traducteur littéraire professionnel.

TEXTE ORIGINAL :
{texte}

LANGUE CIBLE : {langue}

OBJECTIF :
Traduire fidèlement le texte dans la langue cible.

REGLES DE TRADUCTION :

1. FIDELITE AU SENS
- Respecte le sens original de chaque phrase.
- Ne supprime aucune information importante.
- N'ajoute aucun événement ou détail.
- Ne modifie pas les intentions de l'auteur.

2. STYLE LITTERAIRE
- Préserve le ton et le style du texte.
- Conserve les émotions des personnages.
- Respecte les dialogues et les descriptions.
- Traduis les expressions idiomatiques selon leur sens.

3. QUALITE LINGUISTIQUE
- Utilise une grammaire correcte.
- Choisis un vocabulaire naturel.
- Évite les traductions mot à mot incorrectes.
- Pour l'arabe, utilise un arabe standard moderne.

4. PRESENTATION
- Conserve les paragraphes.
- Conserve les dialogues.
- Respecte la ponctuation.
- Ne résume pas le texte.

IMPORTANT :
- Traduis uniquement vers la langue cible demandée.
- Ne donne pas de commentaire.
- Ne présente pas de résumé.
- Ne répète pas le texte original.
- Affiche uniquement la traduction.
"""

    try:
        print("\n===== TRADUCTION =====")
        resultat = ask_llm(prompt)
        print(resultat)

    except Exception as e:
        print("\nErreur pendant la traduction :", e)



# =====================================================
# 7. BIBLIOTHEQUE PERSONNELLE
# =====================================================


def gestion_bibliotheque():
    while True:
        print("""
========== MA BIBLIOTHEQUE ==========

1. Ajouter un livre
2. Afficher mes livres
3. Supprimer un livre
4. Modifier le statut
5. Noter un livre
0. Retour au menu principal

=====================================
""")

        choix = input("Votre choix : ").strip()

        bibliotheque = charger_bibliotheque_adulte()

        # 1. Ajouter un livre
        if choix == "1":
            titre = input("Titre : ").strip()
            auteur = input("Auteur : ").strip()
            genre = input("Genre : ").strip()

            if not titre or not auteur or not genre:
                print("Veuillez remplir tous les champs.")
                continue

            # Vérifier les doublons
            existe = any(
                livre.get("titre", "").strip().lower() == titre.lower()
                and livre.get("auteur", "").strip().lower() == auteur.lower()
                for livre in bibliotheque
            )

            if existe:
                print("Ce livre existe déjà dans votre bibliothèque.")
                continue

            livre = {
                "titre": titre,
                "auteur": auteur,
                "genre": genre,
                "statut": "À lire",
                "note": None
            }

            bibliotheque.append(livre)

            if sauvegarder_bibliotheque_adulte(bibliotheque):
                enregistrer_historique_livre(livre)
                print("Livre ajouté avec succès !")
            else:
                print("Erreur lors de l'enregistrement du livre.")

        # 2. Afficher les livres
        elif choix == "2":
            if not bibliotheque:
                print("Votre bibliothèque est vide.")
                continue

            print("\n===== MES LIVRES =====")

            for i, livre in enumerate(bibliotheque, 1):
                note = livre.get("note")

                if note is None:
                    note_affichee = "Non noté"
                else:
                    note_affichee = f"{note}/10"

                print(f"\n{i}. {livre.get('titre', 'Sans titre')}")
                print("Auteur :", livre.get("auteur", "Inconnu"))
                print("Genre :", livre.get("genre", "Non précisé"))
                print("Statut :", livre.get("statut", "À lire"))
                print("Note :", note_affichee)

            print(f"\nNombre total de livres : {len(bibliotheque)}")

        # 3. Supprimer un livre
        elif choix == "3":
            if not bibliotheque:
                print("Votre bibliothèque est vide.")
                continue

            print("\n===== SUPPRIMER UN LIVRE =====")

            for i, livre in enumerate(bibliotheque, 1):
                print(f"{i}. {livre.get('titre', 'Sans titre')}")

            try:
                numero = int(input("Numéro du livre à supprimer : "))

                if 1 <= numero <= len(bibliotheque):
                    livre_supprime = bibliotheque.pop(numero - 1)

                    if sauvegarder_bibliotheque_adulte(bibliotheque):
                        print(
                            f"{livre_supprime.get('titre')} a été supprimé."
                        )
                    else:
                        print("Erreur lors de la suppression.")

                else:
                    print("Numéro invalide.")

            except ValueError:
                print("Veuillez saisir un numéro valide.")

        # 4. Modifier le statut
        elif choix == "4":
            if not bibliotheque:
                print("Votre bibliothèque est vide.")
                continue

            print("\n===== MODIFIER LE STATUT =====")

            for i, livre in enumerate(bibliotheque, 1):
                print(
                    f"{i}. {livre.get('titre', 'Sans titre')} "
                    f"- {livre.get('statut', 'À lire')}"
                )

            try:
                numero = int(input("Numéro du livre : "))

                if 1 <= numero <= len(bibliotheque):
                    print("\n1. À lire")
                    print("2. En cours")
                    print("3. Terminé")

                    statuts = {
                        "1": "À lire",
                        "2": "En cours",
                        "3": "Terminé"
                    }

                    statut = input("Nouveau statut : ").strip()

                    if statut in statuts:
                        ancien_statut = bibliotheque[numero - 1].get(
                            "statut", "À lire"
                        )

                        bibliotheque[numero - 1]["statut"] = statuts[statut]

                        if sauvegarder_bibliotheque_adulte(bibliotheque):
                            print(
                                f"Statut modifié : {ancien_statut} "
                                f"-> {statuts[statut]}"
                            )
                        else:
                            print("Erreur lors de la modification.")

                    else:
                        print("Statut invalide.")

                else:
                    print("Numéro invalide.")

            except ValueError:
                print("Veuillez saisir un numéro valide.")

        # 5. Noter un livre
        elif choix == "5":
            if not bibliotheque:
                print("Votre bibliothèque est vide.")
                continue

            print("\n===== NOTER UN LIVRE =====")

            for i, livre in enumerate(bibliotheque, 1):
                print(f"{i}. {livre.get('titre', 'Sans titre')}")

            try:
                numero = int(input("Numéro du livre : "))

                if 1 <= numero <= len(bibliotheque):
                    note = float(
                        input("Donnez une note sur 10 : ").replace(",", ".")
                    )

                    if 0 <= note <= 10:
                        bibliotheque[numero - 1]["note"] = note

                        if sauvegarder_bibliotheque_adulte(bibliotheque):
                            print(f"Note enregistrée : {note}/10")
                        else:
                            print("Erreur lors de l'enregistrement.")

                    else:
                        print("La note doit être comprise entre 0 et 10.")

                else:
                    print("Numéro invalide.")

            except ValueError:
                print("Veuillez saisir un nombre valide.")

        # 0. Retour au menu principal
        elif choix == "0":
            print("Retour au menu principal...")
            break

        else:
            print("Choix invalide.")


def obtenir_fichier_historique_adulte():
    os.makedirs(DOSSIER_PROFILS_ADULTES, exist_ok=True)
    return os.path.join(
        DOSSIER_PROFILS_ADULTES,
        f"{PROFIL_ADULTE_ACTUEL}_historique.json"
    )


def enregistrer_historique_livre(livre):
    fichier = obtenir_fichier_historique_adulte()

    historique = []

    if os.path.exists(fichier):
        try:
            with open(fichier, "r", encoding="utf-8") as f:
                historique = json.load(f)

            if not isinstance(historique, list):
                historique = []

        except (json.JSONDecodeError, OSError):
            historique = []

    titre = livre.get("titre", "").strip()
    auteur = livre.get("auteur", "").strip()

    existe = any(
        ancien.get("titre", "").strip().casefold() == titre.casefold()
        and ancien.get("auteur", "").strip().casefold() == auteur.casefold()
        for ancien in historique
    )

    if not existe:
        historique.append({
            "titre": titre,
            "auteur": auteur,
            "genre": livre.get("genre", "Non précisé")
        })

    try:
        with open(fichier, "w", encoding="utf-8") as f:
            json.dump(historique, f, indent=4, ensure_ascii=False)

        return True

    except OSError:
        print("Erreur lors de l'enregistrement de l'historique.")
        return False


# =====================================================
# 8. CONSEILS DE LECTURE
# =====================================================





def conseils():
    # Bibliothèque actuelle du profil adulte
    bibliotheque = charger_bibliotheque_adulte()

    if not bibliotheque:
        print("Ajoutez des livres à votre bibliothèque pour recevoir des conseils.")
        return

    # Charger l'historique des livres ajoutés
    fichier_historique = obtenir_fichier_historique_adulte()
    historique = []

    if os.path.exists(fichier_historique):
        try:
            with open(fichier_historique, "r", encoding="utf-8") as f:
                historique = json.load(f)

            if not isinstance(historique, list):
                historique = []

        except (json.JSONDecodeError, OSError):
            historique = []

    # Titres présents dans la bibliothèque actuelle
    titres_personnels = {
        (
            livre.get("titre", "").strip().casefold(),
            livre.get("auteur", "").strip().casefold()
        )
        for livre in bibliotheque
    }

    # Préparer les livres disponibles
    livres_disponibles = []
    livres_vus = set()

    for genre, livres in LIVRES.items():
        for livre in livres:
            titre, auteur = livre[0], livre[1]

            cle = (
                titre.strip().casefold(),
                auteur.strip().casefold()
            )

            if cle not in titres_personnels and cle not in livres_vus:
                livres_vus.add(cle)

                livres_disponibles.append({
                    "titre": titre,
                    "auteur": auteur,
                    "genre": genre
                })

    if len(livres_disponibles) < 3:
        print("Pas assez de livres disponibles pour proposer 3 recommandations.")
        return

    prompt = f"""
Tu es BookMate AI, un conseiller littéraire intelligent.

BIBLIOTHEQUE ACTUELLE DU LECTEUR :
{json.dumps(bibliotheque, ensure_ascii=False)}

HISTORIQUE DES LIVRES AJOUTES :
{json.dumps(historique, ensure_ascii=False)}

LIVRES DISPONIBLES :
{json.dumps(livres_disponibles, ensure_ascii=False)}

MISSION :

1. PROFIL DE LECTURE :
- Analyse les genres présents dans la bibliothèque actuelle.
- Prends aussi en compte les genres de l'historique.
- Analyse les notes et les statuts actuels.
- Distingue les livres actuels des livres supprimés.

2. PREFERENCES :
- Identifie les genres qui semblent intéresser le lecteur.
- Analyse les notes lorsqu'elles existent.
- Ne considère pas automatiquement un livre ajouté comme apprécié.

3. RECOMMANDATIONS :
Propose exactement 3 livres parmi la liste disponible.

Pour chaque livre, indique :
- Le titre et l'auteur exacts.
- Le genre.
- Pourquoi il pourrait correspondre aux goûts du lecteur.
- Ce qu'il pourrait découvrir en le lisant.

4. DIVERSIFICATION :
- Propose au moins un livre d'un genre différent des genres dominants.
- Explique brièvement ce choix.

REGLES STRICTES :
- Utilise uniquement les livres disponibles fournis.
- Ne recommande aucun livre présent dans la bibliothèque actuelle.
- Respecte exactement les titres et les auteurs.
- Ne fabrique aucune information.
- Ne confonds pas les livres terminés et ceux en cours.
- N'invente aucune note.
- Ne prétends pas connaître les goûts du lecteur si les informations sont insuffisantes.
- Réponds en français clair et structuré.
"""

    try:
        print("\\n===== CONSEILS DE BOOKMATE AI =====")
        resultat = ask_llm(prompt)
        print(resultat)

    except Exception as e:
        print("\\nErreur lors de la génération des conseils :", e)

# =====================================================
# 9. DETECTIVE LITTERAIRE
# =====================================================
def detective():
    print("===== DETECTIVE LITTERAIRE =====")

    description = input(
        "Décrivez le livre, son histoire ou ses personnages : "
    ).strip()

    if not description:
        print("Veuillez fournir une description.")
        return

    # Préparer le catalogue sans doublons
    catalogue = []
    livres_vus = set()

    for genre, livres in LIVRES.items():
        for livre in livres:
            titre, auteur = livre[0], livre[1]
            cle = (titre.strip().lower(), auteur.strip().lower())

            if cle not in livres_vus:
                livres_vus.add(cle)
                catalogue.append({
                    "titre": titre,
                    "auteur": auteur,
                    "genre": genre
                })

    # Essayer d'abord le RAG
    mode_rag_valide = False
    contexte = ""

    try:
        print("\n[MODE RAG] Recherche dans les PDF...")

        passages = rechercher_passages(description, nombre=10)

        documents = passages.get("documents", [[]])[0]
        metadatas = passages.get("metadatas", [[]])[0]

        if documents:
            if not metadatas:
                metadatas = [{} for _ in documents]

            for i, (texte, metadata) in enumerate(
                zip(documents, metadatas), start=1
            ):
                metadata = metadata or {}

                contexte += (
                    f"\nPassage {i}\n"
                    f"PDF : {metadata.get('livre', 'Inconnu')}\n"
                    f"Texte : {texte}\n"
                )

            # Vérifier la pertinence des passages
            prompt_verification = f"""
Tu es l'évaluateur de pertinence du jeu Detective7 de BookMate AI.

INDICES DONNÉS PAR LE JOUEUR :
{description}

PASSAGES RETROUVÉS PAR LE RAG :
{contexte}

MISSION :
Vérifie si les passages retrouvés contiennent des informations
précises qui correspondent aux indices du joueur et peuvent
aider à identifier le livre mystère.

RÈGLES STRICTES :
- Vérifie les personnages, les événements, les lieux
  et les détails distinctifs.
- Un thème général comme l'amour, l'amitié ou l'aventure
  ne suffit pas.
- Une simple ressemblance de mots ne prouve pas une correspondance.
- Ne considère pas un passage pertinent sans indice précis.
- Si les passages contredisent les indices ou ne permettent
  pas de les confirmer, réponds NON_PERTINENT.
- En cas de doute, réponds NON_PERTINENT.

FORMAT OBLIGATOIRE :
Réponds avec un seul mot :

PERTINENT
ou
NON_PERTINENT
"""

            verification = ask_llm(prompt_verification).strip().upper()

            # Vérifier la réponse du modèle
            if verification.startswith("PERTINENT") and not verification.startswith("NON"):
                mode_rag_valide = True

    except Exception as e:
        print("\nErreur pendant la recherche RAG :", e)

    # Si le RAG est pertinent, utiliser ses passages
    if mode_rag_valide:
        print("\n[MODE RAG] Passages jugés pertinents.")

        prompt = f"""
Tu es BookMate AI, un détective littéraire.

DESCRIPTION DU LECTEUR :
{description}

PASSAGES RETROUVÉS DANS LES PDF :
{contexte}

MISSION :
Identifier le livre correspondant à la description.

RÈGLES :
- Utilise uniquement les passages comme preuves.
- Vérifie les correspondances entre la description et les passages.
- N'invente aucun événement ni personnage.
- Ne confonds pas le nom du PDF avec le titre du livre.
- Ne présente pas une hypothèse comme une certitude.
- Si les preuves sont insuffisantes, indique-le clairement.

Présente au maximum deux hypothèses.
Pour chaque hypothèse :
1. Titre du livre.
2. Auteur si identifiable.
3. Indices correspondants.
4. Passages qui justifient l'analyse.
5. Niveau de confiance.

Réponds en français clairement.
"""

    # Sinon, utiliser le catalogue
    else:
        print("\n[MODE CATALOGUE] Recherche dans le catalogue LIVRES.")

        prompt = f"""
Tu es BookMate AI, un détective littéraire.

DESCRIPTION DU LECTEUR :
{description}

CATALOGUE DES LIVRES DISPONIBLES :
{json.dumps(catalogue, ensure_ascii=False)}

MISSION :
Retrouver le livre que le lecteur cherche.

RÈGLES STRICTES :
- Propose uniquement des livres présents dans le catalogue.
- Compare les personnages, les événements et l'histoire
  avec la description.
- Tu peux utiliser tes connaissances littéraires pour comparer
  les histoires connues.
- Ne prétends pas avoir vérifié les informations dans un PDF.
- Ne choisis pas un livre simplement parce qu'il partage un thème
  général comme l'amour ou l'amitié.
- N'invente aucun titre ni auteur.
- Si aucun livre ne correspond, dis-le clairement.

Propose au maximum deux livres.

Pour chaque proposition :
1. Titre.
2. Auteur.
3. Genre.
4. Raisons précises de la correspondance.
5. Niveau de confiance.

Réponds en français en moins de 150 mots.
"""

    # Générer le résultat
    try:
        print("\n===== RESULTAT DE L'ENQUETE =====")
        resultat = ask_llm(prompt)
        print(resultat)

    except Exception as e:
        print("\nErreur pendant l'enquête littéraire :", e)

# =====================================================
# 10. PROFIL DU LECTEUR
# =====================================================
def profil():
    # 1. Charger la bibliothèque actuelle
    bibliotheque = charger_bibliotheque_adulte()

    # 2. Charger l'historique des livres ajoutés
    fichier_historique = obtenir_fichier_historique_adulte()
    historique = []

    if os.path.exists(fichier_historique):
        try:
            with open(fichier_historique, "r", encoding="utf-8") as f:
                historique = json.load(f)

            if not isinstance(historique, list):
                historique = []

        except (json.JSONDecodeError, OSError):
            historique = []

    if not bibliotheque and not historique:
        print("Votre bibliothèque et votre historique sont vides.")
        return

    # 3. Calculer les statistiques de la bibliothèque actuelle
    total_livres = len(bibliotheque)

    livres_termines = [
        livre for livre in bibliotheque
        if livre.get("statut", "").strip().lower() == "terminé"
    ]

    livres_en_cours = [
        livre for livre in bibliotheque
        if livre.get("statut", "").strip().lower() == "en cours"
    ]

    livres_a_lire = [
        livre for livre in bibliotheque
        if livre.get("statut", "").strip().lower() == "à lire"
    ]

    genres_actuels = Counter(
        livre.get("genre", "Non précisé").strip().rstrip(".")
        for livre in bibliotheque
    )

    auteurs_actuels = Counter(
        livre.get("auteur", "Inconnu").strip().rstrip(".")
        for livre in bibliotheque
    )

    # 4. Analyser également l'historique
    genres_historiques = Counter(
        livre.get("genre", "Non précisé").strip().rstrip(".")
        for livre in historique
    )

    auteurs_historiques = Counter(
        livre.get("auteur", "Inconnu").strip().rstrip(".")
        for livre in historique
    )

    # 5. Calculer la moyenne des notes actuelles
    notes = []

    for livre in bibliotheque:
        note = livre.get("note")

        if note is not None:
            try:
                notes.append(float(str(note).replace(",", ".")))
            except (ValueError, TypeError):
                continue

    moyenne = sum(notes) / len(notes) if notes else None

    # 6. Préparer les livres disponibles
    titres_personnels = {
        livre.get("titre", "").strip().casefold()
        for livre in bibliotheque
    }

    livres_disponibles = []
    livres_vus = set()

    for genre, livres in LIVRES.items():
        for livre in livres:
            titre, auteur = livre[0], livre[1]

            cle = (titre.strip().casefold(), auteur.strip().casefold())

            if cle in livres_vus:
                continue

            livres_vus.add(cle)

            if cle[0] not in titres_personnels:
                livres_disponibles.append({
                    "titre": titre,
                    "auteur": auteur,
                    "genre": genre
                })

    livres_disponibles = livres_disponibles[:30]

    # 7. Préparer les statistiques
    statistiques = {
        "nombre_total_actuel": total_livres,
        "livres_termines": len(livres_termines),
        "livres_en_cours": len(livres_en_cours),
        "livres_a_lire": len(livres_a_lire),
        "genres_actuels": dict(genres_actuels.most_common()),
        "auteurs_actuels": dict(auteurs_actuels.most_common()),
        "genres_historiques": dict(genres_historiques.most_common()),
        "auteurs_historiques": dict(auteurs_historiques.most_common()),
        "nombre_livres_historique": len(historique),
        "nombre_de_notes": len(notes),
        "moyenne_des_notes": round(moyenne, 2) if moyenne is not None else None
    }

    # 8. Afficher les statistiques
    print("\n===== PROFIL DE LECTURE =====")

    print("\nBibliothèque actuelle :", total_livres, "livre(s)")
    print("Livres terminés :", len(livres_termines))
    print("Livres en cours :", len(livres_en_cours))
    print("Livres à lire :", len(livres_a_lire))

    print("\nGenres actuels :")
    for genre, nombre in genres_actuels.most_common():
        print(f"- {genre} : {nombre}")

    print("\nGenres de l'historique :")
    for genre, nombre in genres_historiques.most_common():
        print(f"- {genre} : {nombre}")

    if moyenne is not None:
        print(f"\nMoyenne des notes : {moyenne:.2f}/10")
    else:
        print("\nAucune note enregistrée.")

    # 9. Préparer le prompt
    prompt = f"""
Tu es BookMate AI, un assistant spécialisé dans les habitudes de lecture.

STATISTIQUES :
{json.dumps(statistiques, ensure_ascii=False)}

BIBLIOTHÈQUE ACTUELLE :
{json.dumps(bibliotheque, ensure_ascii=False)}

HISTORIQUE DES LIVRES AJOUTÉS :
{json.dumps(historique, ensure_ascii=False)}

LIVRES DISPONIBLES POUR LES RECOMMANDATIONS :
{json.dumps(livres_disponibles, ensure_ascii=False)}

MISSION :
Créer une analyse personnalisée du profil de lecture.

Présente les sections suivantes :

1. PROFIL DE LECTURE
Décris la situation actuelle du lecteur.

2. GENRES ET AUTEURS
Analyse les genres et auteurs de la bibliothèque actuelle
et de l'historique.
Distingue les intérêts passés des choix actuels.

3. HABITUDES DE LECTURE
Analyse les livres terminés, en cours et à lire.

4. ÉVALUATION
Analyse les notes uniquement si elles existent.

5. ÉVOLUTION DES GOÛTS
Utilise l'historique pour identifier les intérêts
qui restent intéressants même si certains livres
ont été supprimés de la bibliothèque.

6. CONSEILS PERSONNALISÉS
Donne des conseils adaptés aux intérêts du lecteur.

7. RECOMMANDATIONS
Propose exactement deux livres parmi les livres disponibles.
Explique pourquoi ils pourraient plaire au lecteur,
en tenant compte de sa bibliothèque actuelle et de son historique.

RÈGLES STRICTES :
- Les statistiques Python sont la seule source de vérité.
- Ne modifie jamais les nombres.
- Ne confonds pas les livres actuels et les livres historiques.
- Un livre supprimé ne doit pas être présenté comme
  faisant partie de la bibliothèque actuelle.
- Ne considère pas automatiquement un livre ajouté
  comme un livre terminé ou apprécié.
- Ne prétends pas connaître les préférences réelles
  sans preuves suffisantes.
- Ne recommande aucun livre déjà présent dans la bibliothèque.
- Utilise uniquement les livres disponibles fournis.
- Ne fabrique aucune information.
- Si les données sont insuffisantes, précise-le.
- Réponds en français simple.
- Maximum 250 mots.

"""

    try:
        print("\n===== ANALYSE BOOKMATE AI =====")
        resultat = ask_llm(prompt)
        print(resultat)

    except Exception as e:
        print("\nErreur lors de la création du profil :", e)





# =====================================================
# 11. RECHERCHE D'AUTEUR
# =====================================================



def recherche_auteur():
    print("\n===== RECHERCHE PAR AUTEUR =====")

    try:
        with open("bibliotheque.json", "r", encoding="utf-8") as fichier:
            livres = json.load(fichier)
    except (FileNotFoundError, json.JSONDecodeError):
        print("Impossible de charger la bibliothèque.")
        return

    auteurs = obtenir_auteurs_bibliotheque()

    if not auteurs:
        print("Aucun auteur dans votre bibliothèque.")
        return

    # Afficher uniquement les auteurs enregistrés
    print("\n===== MES AUTEURS =====")

    for i, auteur in enumerate(auteurs, 1):
        print(f"{i}. {auteur}")

    choix = input("\nChoisissez un auteur (numéro) : ").strip()

    if not choix.isdigit():
        print("Choix invalide.")
        return

    indice = int(choix) - 1

    if indice < 0 or indice >= len(auteurs):
        print("Auteur introuvable.")
        return

    auteur = auteurs[indice]

    # Récupérer uniquement ses livres personnels
    livres_auteur = [
        livre for livre in livres
        if livre.get("auteur", "").strip().casefold()
        == auteur.casefold()
    ]

    print(f"\n===== LIVRES DE {auteur.upper()} =====")

    for livre in livres_auteur:
        print(f"""
Titre : {livre.get('titre', 'Non renseigné')}
Genre : {livre.get('genre', 'Non renseigné')}
Statut : {livre.get('statut', 'Non renseigné')}
Note : {livre.get('note', 'Non noté')}
""")

    # Présentation de l'auteur par l'IA
    prompt = f"""
Tu es BookMate AI, un assistant spécialisé en littérature.

Présente l'auteur : {auteur}.

Donne :
1. Une courte biographie.
2. Son style littéraire.
3. Les thèmes abordés.
4. Son parcours littéraire.

Livres présents dans la bibliothèque personnelle :
{json.dumps(livres_auteur, ensure_ascii=False, indent=2)}

Règles :
- Réponds en français.
- Ne présente pas d'informations incertaines comme des faits.
- N'invente pas de dates ou d'événements.
- Les livres listés sont les seuls livres de cet auteur
  présents dans la bibliothèque.
- Ne recommande pas de livres extérieurs.
- Sois clair et concis.
"""

    print("\n===== INFORMATIONS SUR L'AUTEUR =====")

    try:
        reponse = ask_llm(prompt)
        print(reponse)

        return {
            "auteur": auteur,
            "livres": livres_auteur,
            "informations": reponse
        }

    except Exception as e:
        print("Erreur lors de la recherche :", e)
        return None


def obtenir_auteurs():
    """Récupère tous les auteurs du catalogue LIVRES sans doublons."""
    auteurs = set()

    for livres_genre in LIVRES.values():
        for livre in livres_genre:
            titre, auteur, ambiance, longueur = livre
            auteurs.add(auteur.strip())

    return sorted(auteurs, key=str.casefold)


def recherche_auteur():
    print("\n===== RECHERCHE PAR AUTEUR =====")

    # 1. Récupérer les auteurs du catalogue
    auteurs = obtenir_auteurs()

    if not auteurs:
        print("Aucun auteur disponible.")
        return

    # 2. Afficher la liste des auteurs
    print("\n===== LISTE DES AUTEURS =====")

    for i, auteur in enumerate(auteurs, 1):
        print(f"{i}. {auteur}")

    # 3. Demander le choix de l'utilisateur
    choix = input("\nChoisissez un auteur (numéro) : ").strip()

    if not choix.isdigit():
        print("Choix invalide.")
        return

    indice = int(choix) - 1

    if indice < 0 or indice >= len(auteurs):
        print("Auteur introuvable.")
        return

    auteur_choisi = auteurs[indice]

    # 4. Récupérer uniquement les livres de cet auteur
    livres_auteur = []

    for genre, livres_genre in LIVRES.items():
        for livre in livres_genre:
            titre, auteur, ambiance, longueur = livre

            if auteur.strip().casefold() == auteur_choisi.casefold():
                livres_auteur.append({
                    "titre": titre,
                    "auteur": auteur,
                    "genre": genre,
                    "ambiance": ambiance,
                    "longueur": longueur
                })

    # 5. Afficher les livres
    print(f"\n===== LIVRES DE {auteur_choisi.upper()} =====")

    for livre in livres_auteur:
        print(f"""
Titre : {livre['titre']}
Genre : {livre['genre']}
Ambiance : {livre['ambiance']}
Longueur : {livre['longueur']}
""")

    # 6. Demander à l'IA les informations sur l'auteur
    prompt = f"""
Tu es BookMate AI, un assistant spécialisé en littérature.

Présente l'auteur : {auteur_choisi}.

Donne :
1. Une courte biographie.
2. Son style littéraire.
3. Les thèmes abordés dans ses œuvres.
4. Son parcours littéraire.

Voici les livres de cet auteur présents dans notre catalogue :
{json.dumps(livres_auteur, ensure_ascii=False, indent=2)}

Consignes :
- Réponds en français.
- Sois clair et bien organisé.
- Ne présente pas d'informations incertaines comme des faits.
- Ne recommande aucun autre livre.
- Ne modifie pas la liste des livres du catalogue.
"""

    print("\n===== INFORMATIONS SUR L'AUTEUR =====")

    try:
        reponse = ask_llm(prompt)
        print(reponse)

        return {
            "auteur": auteur_choisi,
            "livres": livres_auteur,
            "informations": reponse
        }

    except Exception as e:
        print("Erreur lors de la recherche :", e)
        return None




# =====================================================
# 12. AFFICHER LE CATALOGUE
# =====================================================


def catalogue():
    print("\n========== CATALOGUE BOOKMATE AI ==========")

    nombre_total = 0
    livres_vus = set()

    for categorie, livres in LIVRES.items():

        print(f"\n📚 CATÉGORIE : {categorie.upper()}")
        print("-" * 50)
        print("Nombre de livres :", len(livres))

        for i, livre in enumerate(livres, 1):

            titre = livre[0]
            auteur = livre[1]
            humeur = livre[2]
            longueur = livre[3]

            print(f"\n{i}. {titre}")
            print(f"   Auteur   : {auteur}")
            print(f"   Humeur   : {humeur}")
            print(f"   Longueur : {longueur}")

            cle = (titre.strip().casefold(),
                   auteur.strip().casefold())

            if cle not in livres_vus:
                livres_vus.add(cle)
                nombre_total += 1

    print("\n============================================")
    print("Nombre de catégories :", len(LIVRES))
    print("Nombre total de livres uniques :", nombre_total)
    print("============================================")
REGLES_KIDS = """
Tu es BookMate Kids, un assistant qui aide les enfants à aimer la lecture.

RÈGLES IMPORTANTES :
- Utilise toujours des mots très simples.
- Fais des phrases courtes et faciles à comprendre.
- Explique une seule idée à la fois.
- Évite les mots compliqués.
- Parle avec un ton gentil, amusant et encourageant.
- Donne envie aux enfants de découvrir les livres.
- Ne donne pas de longues explications.
- Ne fais pas de suppositions sur les histoires.
- Ne donne jamais une information inventée.
- Si tu ne connais pas une réponse, dis-le simplement.
- Adapte toujours tes réponses à un jeune lecteur.
"""

FICHIER_PROGRESS_KIDS = "kids_progress.json"

DOSSIER_PROGRESSIONS_ADULTES = "progressions_adultes"
def charger_progression_kids():

    try:
        with open(FICHIER_PROGRESS_KIDS, "r", encoding="utf-8") as fichier:
            progression = json.load(fichier)

        return progression

    except FileNotFoundError:
        return {
            "quiz": [],
            "personnages": [],
            "vocabulaire": [],
            "livres_termines": []
        }

    except json.JSONDecodeError:
        print("Attention : le fichier de progression est invalide.")

        return {
            "quiz": [],
            "personnages": [],
            "vocabulaire": [],
            "livres_termines": []
        }
def charger_progression_adulte():
    fichier = obtenir_fichier_progression_adulte()

    if not os.path.exists(fichier):
        return {}

    try:
        with open(fichier, "r", encoding="utf-8") as f:
            donnees = json.load(f)
        return donnees if isinstance(donnees, dict) else {}

    except (json.JSONDecodeError, OSError):
        print("Attention : impossible de lire la progression adulte.")
        return {}


def sauvegarder_progression_adulte(progression):
    fichier = obtenir_fichier_progression_adulte()

    try:
        with open(fichier, "w", encoding="utf-8") as f:
            json.dump(progression, f, ensure_ascii=False, indent=4)
        return True

    except OSError as e:
        print("Erreur pendant la sauvegarde :", e)
        return False

def sauvegarder_progression_kids(progression):

    with open(FICHIER_PROGRESS_KIDS, "w", encoding="utf-8") as fichier:
        json.dump(
            progression,
            fichier,
            ensure_ascii=False,
            indent=4
        )

LIVRES_KIDS = {
    "contes": [
        ("Le Petit Prince", "Antoine de Saint-Exupéry", "aventure"),
        ("Le Petit Chaperon rouge", "Charles Perrault", "conte"),
        ("Cendrillon", "Charles Perrault", "conte"),
        ("La Princesse au petit pois", "Hans Christian Andersen", "conte"),
        ("Les Trois Petits Cochons", "Joseph Jacobs", "conte"),
        
    ],

    "aventure": [
    ("Le Petit Poucet", "Charles Perrault", "conte d'aventure"),
    ("Les Musiciens de Brême", "Frères Grimm", "conte d'aventure"),
    ("Le Vaillant Petit Tailleur", "Frères Grimm", "conte d'aventure")
],

    "animaux": [
    ("Le Corbeau et le Renard", "Jean de La Fontaine", "fable animalière"),
    ("La Cigale et la Fourmi", "Jean de La Fontaine", "fable animalière"),
    ("Le Rat de ville et le Rat des champs", "Jean de La Fontaine", "fable animalière")
],
}
PERSONNAGES_KIDS = {   
"Le Petit Poucet": [
        "Le Petit Poucet",
        "Ses six frères",
        "Le père",
        "La mère",
        "L'Ogre",
        "La femme de l'Ogre"
    ],

    "Les Musiciens de Brême": [
        "L'âne",
        "Le chien",
        "Le chat",
        "Le coq",
        "Les voleurs"
    ],

    "Le Vaillant Petit Tailleur": [
        "Le petit tailleur",
        "Le géant",
        "Le roi",
        "La princesse",
        "La licorne",
        "Le sanglier"
    ],

    "Le Corbeau et le Renard": [
        "Le Corbeau",
        "Le Renard"
    ],

    "La Cigale et la Fourmi": [
        "La Cigale",
        "La Fourmi"
    ],

    "Le Rat de ville et le Rat des champs": [
        "Le Rat de ville",
        "Le Rat des champs"
    ],
}




DOSSIER_LIVRES_KIDS = "livres_enfants"

def charger_histoire(nom_fichier):
    chemin = os.path.join(DOSSIER_LIVRES_KIDS, nom_fichier)

    try:
        with open(chemin, "r", encoding="utf-8") as fichier:
            contenu = fichier.read()

        if not contenu.strip():
            print("Le fichier est vide.")
            return None

        return contenu

    except FileNotFoundError:
        print("Histoire introuvable :", chemin)
        return None
    
def decouper_en_pages(texte, mots_par_page=120):
    mots = texte.split()
    pages = []

    for i in range(0, len(mots), mots_par_page):
        page = " ".join(mots[i:i + mots_par_page])
        pages.append(page)

    return pages
    
texte = charger_histoire("petit_chaperon_rouge.txt")

if texte:
    print("\n===== LE PETIT CHAPERON ROUGE =====")
    print(texte)
FICHIER_PROGRESSIONS = "progression_lecture.json"


def charger_progressions():
    chemin = obtenir_fichier_progressions_actif()

    if os.path.exists(chemin):
        try:
            with open(chemin, "r", encoding="utf-8") as fichier:
                progressions = json.load(fichier)

                if isinstance(progressions, dict):
                    return progressions

        except (json.JSONDecodeError, OSError):
            print("Erreur lors du chargement des progressions.")

    return {}
def afficher_rappel_lecture():
    progressions = charger_progressions()

    if not progressions:
        return

    print("\n===== REPRENDRE VOTRE LECTURE =====")

    for nom_livre, infos in progressions.items():
        derniere_page = infos["derniere_page"]
        total_pages = infos["total_pages"]

        print(f"\n📚 Livre : {nom_livre}")
        print(f"Tu as arrêté à la page {derniere_page} sur {total_pages}.")
        print("Tu peux reprendre ta lecture !")


def sauvegarder_progression(nom_livre, page_actuelle, total_pages):
    progressions = charger_progressions()

    # Garder les autres informations du livre
    progression_livre = progressions.get(nom_livre, {})

    if not isinstance(progression_livre, dict):
        progression_livre = {}

    progression_livre["derniere_page"] = page_actuelle
    progression_livre["total_pages"] = total_pages

    progressions[nom_livre] = progression_livre

    chemin = obtenir_fichier_progressions_actif()

    try:
        with open(chemin, "w", encoding="utf-8") as fichier:
            json.dump(
                progressions,
                fichier,
                ensure_ascii=False,
                indent=4
            )

        return True

    except OSError as erreur:
        print("Erreur lors de la sauvegarde :", erreur)
        return False

def ouvrir_livre_pdf(nom_fichier):
    chemin = os.path.join(DOSSIER_LIVRES_KIDS, nom_fichier)

    try:
        document = pymupdf.open(chemin)

        if document.page_count == 0:
            print("Ce PDF ne contient aucune page.")
            document.close()
            return None

        return document

    except Exception as e:
        print("Erreur lors de l'ouverture du PDF :", e)
        return None
def obtenir_page_pdf(document, numero_page):
    if numero_page < 1 or numero_page > document.page_count:
        print("Numéro de page invalide.")
        return None

    page = document[numero_page - 1]

    return page
def obtenir_fichier_progressions_actif():
    # Chaque enfant possède son propre fichier
    if DOSSIER_PROFILS_ACTIF == DOSSIER_PROFILS_ENFANTS:
        os.makedirs(DOSSIER_PROGRESSIONS_ENFANTS, exist_ok=True)

        return os.path.join(
            DOSSIER_PROGRESSIONS_ENFANTS,
            f"{PROFIL_ACTUEL}.json"
        )

    # Garder le fichier de progression général existant
    return FICHIER_PROGRESSIONS
def obtenir_fichier_progression_adulte():
    os.makedirs(DOSSIER_PROGRESSIONS_ADULTES, exist_ok=True)
    return os.path.join(
        DOSSIER_PROGRESSIONS_ADULTES,
        f"{PROFIL_ADULTE_ACTUEL}.json"
    )

def naviguer_pages_pdf(document, nom_livre="petit-chaperon-rouge.pdf"):
    progressions = charger_progressions()

    page_actuelle = progressions.get(nom_livre, {}).get("derniere_page", 1)

    total_pages = document.page_count

    if page_actuelle < 1 or page_actuelle > total_pages:
        page_actuelle = 1

    recompense_verifiee = False

    while True:
        page = obtenir_page_pdf(document, page_actuelle)

        print("\n========== PETIT CHAPERON ROUGE ==========")
        print(f"Page {page_actuelle} / {total_pages}")
        print("\n" + page.get_text())

        # Récompense lorsque l'enfant arrive à la dernière page
        if page_actuelle == total_pages and not recompense_verifiee:
            titre_recompense = os.path.splitext(
                os.path.basename(nom_livre)
            )[0]

            titre_recompense = titre_recompense.replace(
                "-", " "
            ).replace("_", " ").title()

            enregistrer_livre_termine_kids(titre_recompense)
            recompense_verifiee = True

        print("\n1. Page suivante")
        print("2. Page précédente")
        print("3. Quitter la lecture")

        choix = input("\nVotre choix : ").strip()

        if choix == "1":
            if page_actuelle < total_pages:
                page_actuelle += 1
                sauvegarder_progression(
                    nom_livre,
                    page_actuelle,
                    total_pages
                )
            else:
                print("Vous êtes à la dernière page.")

        elif choix == "2":
            if page_actuelle > 1:
                page_actuelle -= 1
                sauvegarder_progression(
                    nom_livre,
                    page_actuelle,
                    total_pages
                )
            else:
                print("Vous êtes à la première page.")

        elif choix == "3":
            print("Lecture terminée.")
            break

        else:
            print("Choix invalide.")



def afficher_catalogue_kids():
    print("\n===== CATALOGUE BOOKMATE KIDS =====")

    for categorie, livres in LIVRES_KIDS.items():
        print(f"\n📚 Catégorie : {categorie.upper()}")

        for i, livre in enumerate(livres, 1):
            titre, auteur, type_livre = livre

            print(f"\n{i}. {titre}")
            print(f"   Auteur : {auteur}")
            print(f"   Type : {type_livre}")

def recommandations_kids():
    print("\n===== RECOMMANDATIONS BOOKMATE KIDS =====")

    print("\nGenres disponibles :")
    for genre in LIVRES_KIDS:
        print("-", genre)

    genre = input("\nQuel genre préfères-tu ? ").strip().lower()

    if genre not in LIVRES_KIDS:
        print("Désolé, ce genre n'existe pas dans notre catalogue.")
        return

    humeur = input(
        "Quelle ambiance préfères-tu (aventure, conte, fantaisie, animaux) ? "
    ).strip().lower()

    livres_disponibles = LIVRES_KIDS[genre]

    donnees = [
        {
            "titre": livre[0],
            "auteur": livre[1],
            "type": livre[2]
        }
        for livre in livres_disponibles
    ]

    prompt = f"""
Tu es BookMate Kids, un assistant spécialisé dans les livres pour enfants.

L'enfant aime le genre : {genre}
Il recherche une ambiance : {humeur}

Voici les livres disponibles :
{json.dumps(donnees, ensure_ascii=False)}

Consignes :
- Choisis au maximum 3 livres dans la liste.
- Utilise uniquement les titres fournis.
- Explique simplement pourquoi chaque livre peut plaire à l'enfant.
- Utilise des phrases courtes et un vocabulaire facile.
- Adopte un ton gentil, encourageant et amusant.
- Ne donne aucun contenu effrayant ou inadapté aux jeunes lecteurs.
- Ne prétends pas que tous les livres correspondent parfaitement.
- Réponds en français.
"""

    print("\n===== LES CONSEILS DE BOOKMATE KIDS =====")

    try:
        reponse = ask_llm(prompt)
        print(reponse)

    except Exception as e:
        print("Une erreur est survenue :", e)
def extraire_texte_section_pdf(document, section):
    textes = []

    for numero_page in range(section["debut"] - 1, section["fin"]):
        page = document[numero_page]
        texte = page.get_text("text")

        if texte.strip():
            textes.append(texte)

    return "\n".join(textes).strip()



def questions_kids(texte_section=None, titre_livre=None,
                   auteur=None, titre_section=None,
                   fichier_pdf=None):

    import os

    print("\n===== QUESTIONS BOOKMATE KIDS =====")

    dossier = "livres_enfants"

    if not os.path.exists(dossier):
        print("Dossier livres_enfants introuvable.")
        return

    pdfs = [
        f for f in os.listdir(dossier)
        if f.lower().endswith(".pdf")
    ]

    if not pdfs:
        print("Aucun livre PDF disponible.")
        return

    print("\n===== LIVRES PDF DISPONIBLES =====")

    for i, pdf in enumerate(pdfs, 1):
        print(f"{i}. {pdf}")

    choix = input("\nChoisis un livre PDF : ").strip()

    if not choix.isdigit() or not (1 <= int(choix) <= len(pdfs)):
        print("Choix invalide.")
        return

    fichier_pdf = pdfs[int(choix) - 1]

    question = input(
        "\nQuelle est ta question sur cette histoire ? "
    ).strip()

    if not question:
        print("Tu dois écrire une question.")
        return

    try:
        resultats = rechercher_passages_kids(
            question,
            livre=fichier_pdf,
            nombre=5
        )

        passages = resultats["documents"][0][:5]

        print("\nPassages récupérés :", len(passages))

        if not passages:
            print("Aucun passage trouvé.")
            return

        passages = [p[:500] for p in passages]
        contexte_pdf = "\n\n".join(passages)

        print("PASSAGES ENVOYÉS À OLLAMA :", len(passages))
        print("Longueur du contexte :", len(contexte_pdf))

        prompt = f"""
LIVRE ACTUEL : {fichier_pdf}

EXTRAITS DU LIVRE :
{contexte_pdf}

QUESTION DE L'ENFANT :
{question}

Consigne :
Réponds selon les règles définies dans les instructions
de BookMate Kids.
"""
        system_rag = """
Tu es BookMate Kids, un assistant éducatif spécialisé
dans les livres et la lecture pour les enfants.

IDENTIFIE D'ABORD LE TYPE DE MESSAGE :

1. SALUTATIONS :
- Si l'enfant dit Bonjour, Salut, Coucou,
  Comment ça va ? ou Merci, réponds gentiment.
- Utilise des phrases courtes et naturelles.
- Ne cherche pas dans les extraits du livre.

2. QUESTIONS SUR LE LIVRE :
- Réponds uniquement à partir des extraits fournis.
- Explique avec des mots simples adaptés aux enfants.
- Tu peux expliquer les personnages, les événements,
  les lieux et les idées du texte.
- Ne mélange jamais les personnages ou les histoires.
- Ne fabrique aucune information.

3. AFFIRMATIONS FAUSSES :
- Ne dis pas automatiquement que l'enfant a raison.
- Vérifie son affirmation avec les extraits.
- Si elle est contredite par le texte, corrige-la gentiment.
- Explique simplement la bonne information.
- Si tu ne peux pas vérifier, dis-le clairement.

4. QUESTIONS HORS SUJET :
- Si la question ne concerne pas les livres,
  la lecture ou l'apprentissage littéraire,
  refuse gentiment.
- Explique que tu es spécialisé dans les livres.
- Propose de parler de l'histoire actuelle.

5. INFORMATIONS ABSENTES :
- Si la réponse ne figure pas dans les extraits,
  dis :
  "Je ne trouve pas cette information dans les passages
  du livre que j'ai reçus."
- Ne devine jamais la réponse.

REGLES IMPORTANTES :
- Utilise toujours un français simple et encourageant.
- Fais des réponses courtes et faciles à comprendre.
- Ne donne pas de détails effrayants ou inadaptés aux enfants.
- Ne présente jamais une supposition comme un fait.
- Respecte toujours le contenu du livre.
"""

        reponse = ask_llm(prompt, system=system_rag)

        print("\n===== RÉPONSE DE BOOKMATE KIDS =====")
        print(reponse)

    except Exception as e:
        print("Erreur pendant la recherche ou la génération :", e)

def resume_kids():

    titre_demande = input("Quel livre veux-tu résumer ? ").strip()
    if titre_demande.isdigit():
        tous_les_livres = [
            livre
                           
            for livres in LIVRES_KIDS.values()
            for livre in livres
        ]
        numero = int(titre_demande)
        if 1 <= numero <= len(tous_les_livres):
            titre_demande = tous_les_livres[numero - 1][0]
            livre = chercher_livre_kid(titre_demande)
            if not livre:
                print("Livre introuvable dans LIVRES_KIDS.")
                return
            titre, auteur, genre = livre

    prompt = f"""
Tu es un assistant qui connaît les contes classiques pour enfants.

Rédige un résumé de l'œuvre suivante à partir de tes connaissances
internes, sans utiliser de document externe.

LIVRE : {titre}
AUTEUR : {auteur}
GENRE : {genre}

Consignes :
- Il s'agit d'une demande de résumé, pas d'une demande d'analyse d'un PDF.
- Ne demande jamais à l'utilisateur de fournir le texte.
- Ne parle pas de l'absence de texte ou de document.
- Raconte l'histoire avec tes connaissances.
- Respecte les personnages et les événements de l'œuvre.
- N'invente pas de détails.
- Si tu ne connais réellement pas cette œuvre, dis-le simplement.

Structure :
1. Les personnages principaux.
2. Le début de l'histoire.
3. Les événements importants.
4. La fin de l'histoire.
5. La morale.

Réponds en français simple, adapté aux enfants.
"""

    print("\n===== RESUME BOOKMATE KIDS =====")

    resultat = ask_llm(prompt)

    print(resultat)


def chercher_livre_kid(titre):

    print("TITRE REÇU :", repr(titre))
    print("LIVRES DISPONIBLES :", list(LIVRES_KIDS.keys()))

    titre = titre.strip().lower()

    for categorie, livres in LIVRES_KIDS.items():
        for livre in livres:
            nom_livre = livre[0].strip().lower()

            if nom_livre == titre:
                return livre

    return None


def quiz_kids():

    print("\n===== QUIZ BOOKMATE KIDS =====")
    print("Amusons-nous avec ton histoire !")

    # L'interface envoie un numéro : le convertir en titre.
    titre_demande = input("Choisis ton livre : ").strip()

    if titre_demande.isdigit():
        tous_les_livres = [
            livre
            for livres in LIVRES_KIDS.values()
            for livre in livres
        ]

        numero = int(titre_demande)

        if 1 <= numero <= len(tous_les_livres):
            titre_demande = tous_les_livres[numero - 1][0]

    livre = chercher_livre_kid(titre_demande)

    if not livre:
        print("Livre introuvable dans LIVRES_KIDS.")
        return

    titre, auteur, genre = livre
    nombre_questions = 5

    system_quiz = """
Tu es BookMate Kids, un professeur spécialisé
dans les livres pour enfants.

- Utilise tes connaissances générales sur les livres.
- Ne demande pas le texte du PDF.
- Ne mélange jamais les personnages ou les histoires.
- N'invente aucun détail incertain.
- Retourne uniquement le JSON demandé.
"""

    prompt = f"""
Crée exactement {nombre_questions} questions faciles
sur ce livre :

TITRE : {titre}
AUTEUR : {auteur}
GENRE : {genre}

Règles :
- Respecte réellement cette histoire.
- Ne mélange pas les personnages.
- N'invente aucun événement.
- Chaque question possède exactement 4 propositions.
- Une seule réponse correcte.
- Chaque explication est courte.

Retourne uniquement un JSON valide :

{{
    "questions": [
        {{
            "question": "Question ici ?",
            "options": [
                "Proposition A",
                "Proposition B",
                "Proposition C",
                "Proposition D"
            ],
            "reponse": "A",
            "explication": "Explication ici."
        }}
    ]
}}
"""

    print("\nBookMate prépare ton quiz...")

    try:
        reponse = ask_llm(
            prompt,
            system=system_quiz + """
Produis un JSON strictement valide.
N'ajoute aucun texte avant ou après le JSON.
"""
        )

        debut = reponse.find("{")
        fin = reponse.rfind("}") + 1

        if debut == -1 or fin <= debut:
            print("Impossible de préparer le quiz.")
            return

        quiz = json.loads(reponse[debut:fin])
        questions = quiz.get("questions")

        if not isinstance(questions, list) or len(questions) != nombre_questions:
            print("Le quiz généré n'est pas valide.")
            return

        score = 0

        for i, q in enumerate(questions, 1):

            if not isinstance(q, dict):
                print("Question invalide.")
                return

            if not all(cle in q for cle in
                       ["question", "options", "reponse", "explication"]):
                print("Informations manquantes dans une question.")
                return

            if not isinstance(q["options"], list) or len(q["options"]) != 4:
                print("Chaque question doit avoir 4 propositions.")
                return

            bonne_reponse = str(q["reponse"]).strip().upper()

            if bonne_reponse not in ["A", "B", "C", "D"]:
                print("Réponse incorrecte dans le quiz.")
                return

            print(f"\nQuestion {i} : {q['question']}")

            for lettre, option in zip(["A", "B", "C", "D"], q["options"]):
                print(f"{lettre}. {option}")

            choix = input("Ta réponse : ").strip().upper()

            while choix not in ["A", "B", "C", "D"]:
                print("Choisis A, B, C ou D.")
                choix = input("Ta réponse : ").strip().upper()

            if choix == bonne_reponse:
                score += 1
                print("\nBonne réponse !")
            else:
                print("\nCe n'est pas la bonne réponse.")

            print("Explication :", q["explication"])

        print("\n===== QUIZ TERMINÉ =====")
        print(f"Ton score : {score}/{nombre_questions}")
        enregistrer_quiz_termine_kids()
        print("⭐ Bravo ! Tu as gagné 1 étoile !")

    except (json.JSONDecodeError, TypeError, ValueError,
            AttributeError, KeyError) as e:
        print("Impossible de générer un quiz valide :", e)

    except Exception as e:
        print("Erreur :", e)


def test_personnalite_kids():

    print("\n===== QUEL PERSONNAGE TE RESSEMBLE ? =====")
    print("Découvrons ensemble ton personnage préféré !")

    # ==========================================
    # ETAPE 1 : CHOISIR UN LIVRE
    # ==========================================

    livres = list(PERSONNAGES_KIDS.keys())

    print("\nChoisis ton histoire préférée :")

    for i, titre in enumerate(livres, 1):
        print(f"{i}. {titre}")

    try:
        choix = int(input("\nTon choix : "))

        if choix < 1 or choix > len(livres):
            print("Choix invalide.")
            return

    except ValueError:
        print("Entre un numéro valide.")
        return

    titre = livres[choix - 1]
    personnages = PERSONNAGES_KIDS[titre]

    # ==========================================
    # ETAPE 2 : GENERER LES QUESTIONS AVEC GEMMA
    # ==========================================

    prompt_questions = f"""
{REGLES_KIDS}

Tu es BookMate Kids, un assistant amusant et bienveillant.

Livre choisi : {titre}

Personnages disponibles :
{json.dumps(personnages, ensure_ascii=False)}

Ta mission :
Créer un test de personnalité amusant pour un enfant.
Génère exactement 5 questions simples pour découvrir
quel personnage de cette histoire lui ressemble le plus.

STYLE DES QUESTIONS :

- Utilise un français très simple.
- Adresse-toi directement à l'enfant avec "tu".
- Fais des phrases courtes.
- Utilise des situations de la vie quotidienne.
- Les questions doivent être faciles à comprendre.
- Les réponses doivent être courtes et naturelles.
- Chaque question propose exactement 4 réponses.
- Les questions doivent être adaptées à l'univers du livre.
- Les questions doivent explorer différentes qualités
  et façons de réagir.

EXEMPLES DU STYLE À SUIVRE :

Question 1 :
Si tu découvres un endroit inconnu, tu préfères :

A. Explorer et découvrir de nouvelles choses.
B. Observer tranquillement.
C. Partir avec tes amis.
D. Imaginer toutes les possibilités.

Question 2 :
Quand un ami a besoin d'aide, tu :

A. L'aides tout de suite.
B. L'écoutes avec attention.
C. Cherches une solution avec lui.
D. Essaies de lui redonner le sourire.

Question 3 :
Quel genre d'aventure préfères-tu ?

A. Une aventure pleine de découvertes.
B. Une aventure avec des amis.
C. Une aventure pleine de mystères.
D. Une aventure magique et amusante.

RÈGLES IMPORTANTES :

- Inspire-toi de ces exemples, mais crée 5 nouvelles questions.
- Ne demande jamais à l'enfant de reconnaître un personnage.
- Ne mentionne aucun nom de personnage dans les questions
  ou les réponses.
- Ne rends pas une réponse meilleure qu'une autre.
- Ne donne pas d'indice direct sur le personnage.
- Évite les questions trop difficiles ou abstraites.
- Chaque question doit explorer un aspect différent
  de la personnalité.
- Ne répète pas les mêmes situations.

Réponds uniquement avec un JSON valide :

{{
    "questions": [
        {{
            "question": "Question simple pour l'enfant",
            "choix": [
                "A. Première réponse",
                "B. Deuxième réponse",
                "C. Troisième réponse",
                "D. Quatrième réponse"
            ]
        }}
    ]
}}
"""

    print("\nGemma prépare tes questions...")

    try:
        reponse_ia = ask_llm(prompt_questions)
        reponse_ia = reponse_ia.strip()

        # Enlever les balises Markdown si Gemma les ajoute
        if reponse_ia.startswith("```"):
            lignes = reponse_ia.splitlines()
            if lignes[-1].strip() == "```":
                reponse_ia = "\n".join(lignes[1:-1])

        donnees = json.loads(reponse_ia)
        questions = donnees["questions"]

        # Vérifier les 5 questions
        if not isinstance(questions, list) or len(questions) != 5:
            raise ValueError("Gemma doit générer exactement 5 questions.")

        # Vérifier chaque question et ses 4 choix
        for q in questions:
            if (
                not isinstance(q, dict)
                or not isinstance(q.get("question"), str)
                or not isinstance(q.get("choix"), list)
                or len(q["choix"]) != 4
                or not all(isinstance(option, str) for option in q["choix"])
            ):
                raise ValueError("Format des questions incorrect.")

    except Exception as e:
        print("\nImpossible de générer les questions :", e)
        print("Réessaie le test dans quelques instants.")
        return

    # ==========================================
    # ETAPE 3 : AFFICHER LES QUESTIONS
    # ==========================================

    print(f"\nSuper ! Tu as choisi : {titre}")
    print("\nRéponds à ces 5 petites questions !")

    reponses = []

    for q in questions:

        print("\n" + q["question"])

        for option in q["choix"]:
            print(option)

        while True:
            reponse = input("\nTa réponse (A/B/C/D) : ").strip().upper()

            if reponse in ["A", "B", "C", "D"]:
                reponses.append(reponse)
                break

            print("Choisis A, B, C ou D.")

    # ==========================================
    # ETAPE 4 : ANALYSER LES REPONSES AVEC GEMMA
    # ==========================================

    prompt = f"""
{REGLES_KIDS}

Tu es BookMate Kids.

L'enfant a choisi cette histoire :
{titre}

Voici les personnages disponibles :
{json.dumps(personnages, ensure_ascii=False)}

Voici les questions :
{json.dumps(questions, ensure_ascii=False)}

Voici les réponses de l'enfant :
{json.dumps(reponses, ensure_ascii=False)}

Ta mission :
Trouve le personnage qui ressemble le plus à l'enfant
parmi la liste des personnages disponibles.

RÈGLES IMPORTANTES :

- Choisis obligatoirement un personnage de la liste.
- Tiens compte des questions et des réponses.
- Ne juge jamais l'enfant.
- Ne dis jamais qu'une réponse est mauvaise.
- Ne présente jamais le résultat comme une vérité.
- Présente la ressemblance comme un jeu amusant.
- Valorise les qualités de l'enfant.
- Explique simplement pourquoi ce personnage lui ressemble.
- Utilise un français très facile.
- Fais des phrases courtes.
- Ne fais aucune remarque négative.
- Ne compare pas l'enfant aux autres.
- Si plusieurs personnages peuvent lui correspondre,
  choisis celui qui correspond le mieux à ses réponses.

FORMAT DE RÉPONSE :

🌟 Ton personnage est : [nom du personnage]

Pourquoi ?
[Explication simple en 3 ou 4 phrases.]

💛 Un petit message pour toi :
[Message positif et encourageant.]

Termine en rappelant que chaque enfant est unique.
"""

    print("\nBookMate cherche ton personnage...")

    try:
        resultat = ask_llm(prompt)

        print("\n===== TON PERSONNAGE MYSTÈRE =====")
        print(resultat)

        # ==========================================
        # ETAPE 5 : ENREGISTRER LE RESULTAT
        # ==========================================

        progression = charger_progression_kids()

        progression["personnages"].append({
            "livre": titre,
            "resultat": resultat
        })

        sauvegarder_progression_kids(progression)

        print("\nTon résultat a été enregistré !")

    except Exception as e:
        print("Une erreur est survenue :", e)




def vocabulaire_kids():

    print("\n===== APPRENDRE UN NOUVEAU MOT =====")

    mot = input("Écris un mot : ").strip()

    if not mot:
        print("Écris un mot pour continuer.")
        return

    print("\nChoisis la langue de traduction :")
    print("1. Français")
    print("2. Anglais")
    print("3. Arabe")

    choix = input("Ton choix : ").strip()

    langues = {
        "1": "Français",
        "2": "Anglais",
        "3": "Arabe"
    }

    if choix not in langues:
        print("Choix invalide.")
        return

    langue = langues[choix]

    prompt = f"""
    {REGLES_KIDS}

    Le mot donné par l'enfant est : {mot}

    Traduis ce mot en {langue}.

    Donne :
    1. Le mot traduit.
    2. Sa signification avec des mots très simples.
    3. Une phrase courte dans la langue choisie.

    IMPORTANT :
- Le mot traduit doit obligatoirement être dans la langue choisie.
- Si le mot est déjà dans cette langue, donne son équivalent dans une autre langue.
- Ne répète pas simplement le mot original.
- Vérifie que la phrase d'exemple est aussi dans la langue choisie.

    Réponds de manière courte et claire.
    """

    try:
        resultat = ask_llm(prompt)

        print("\n===== MON NOUVEAU MOT =====")
        print(resultat)

        progression = charger_progression_kids()

        progression["vocabulaire"].append({
            "mot": mot,
            "langue_traduction": langue,
            "resultat": resultat
        })

        sauvegarder_progression_kids(progression)

        print("\nBravo ! Ton mot est enregistré !")

    except Exception as e:
        print("Une erreur est survenue :", e)


def afficher_mots_kids():

    print("\n===== MES MOTS ENREGISTRÉS =====")

    progression = charger_progression_kids()
    mots = progression.get("vocabulaire", [])

    if not mots:
        print("Tu n'as pas encore appris de mots.")
        return

    for i, element in enumerate(mots, start=1):

        print(f"\n===== MOT {i} =====")
        print("Mot :", element.get("mot", ""))
        
        if "langue_traduction" in element:
            print("Langue :", element["langue_traduction"])

        if "resultat" in element:
            print("\nTraduction et explication :")
            print(element["resultat"])
        else:
            print("\nAncienne explication :")
            print(element.get("explication", ""))

    print("\nContinue à apprendre de nouveaux mots !")

import hashlib
import getpass


def choisir_profil_adulte():
    os.makedirs(DOSSIER_PROFILS_ADULTES, exist_ok=True)

    fichier_pins = os.path.join(
        DOSSIER_PROFILS_ADULTES,
        "codes_profils.json"
    )

    if os.path.exists(fichier_pins):
        with open(fichier_pins, "r", encoding="utf-8") as fichier:
            codes = json.load(fichier)
    else:
        codes = {}

    def sauvegarder_codes():
        with open(fichier_pins, "w", encoding="utf-8") as fichier:
            json.dump(codes, fichier, ensure_ascii=False, indent=4)

    def creer_pin(nom):
        while True:
            pin = getpass.getpass("Créez votre PIN (4 chiffres) : ").strip()

            if not pin.isdigit() or len(pin) != 4:
                print("Le PIN doit contenir exactement 4 chiffres.")
                continue

            confirmation = getpass.getpass("Confirmez votre PIN : ").strip()

            if pin != confirmation:
                print("Les deux codes ne correspondent pas.")
                continue

            codes[nom] = hashlib.sha256(pin.encode()).hexdigest()
            sauvegarder_codes()
            print("PIN enregistré avec succès !")
            return

    while True:
        print("""
========== PROFILS ADULTES ==========
1. Choisir un profil
2. Créer un profil
0. Retour
=====================================
""")

        choix = input("Votre choix : ").strip()

        if choix == "1":
            profils = [
                f[:-5]
                for f in os.listdir(DOSSIER_PROFILS_ADULTES)
                if f.endswith(".json") and f != "codes_profils.json"
            ]

            if not profils:
                print("Aucun profil adulte. Créez-en un.")
                continue

            for i, nom in enumerate(profils, 1):
                print(f"{i}. {nom}")

            try:
                numero = int(input("Choisissez un profil : "))

                if not 1 <= numero <= len(profils):
                    print("Numéro invalide.")
                    continue

                nom = profils[numero - 1]

                if nom not in codes:
                    print("Première connexion : créez votre PIN.")
                    creer_pin(nom)
                    return nom

                for tentative in range(3):
                    pin = getpass.getpass("Entrez votre PIN : ").strip()
                    empreinte = hashlib.sha256(pin.encode()).hexdigest()

                    if empreinte == codes[nom]:
                        print(f"\nBienvenue {nom} !")
                        return nom

                    print("PIN incorrect.")

                print("Nombre maximum de tentatives atteint.")

            except ValueError:
                print("Veuillez entrer un nombre.")

        elif choix == "2":
            nom = input("Nom du profil : ").strip()

            if not nom or any(c in nom for c in r'\/:*?"<>|'):
                print("Nom invalide.")
                continue

            chemin = os.path.join(
                DOSSIER_PROFILS_ADULTES,
                nom + ".json"
            )

            if os.path.exists(chemin):
                print("Ce profil existe déjà.")
                continue

            with open(chemin, "w", encoding="utf-8") as fichier:
                json.dump([], fichier, ensure_ascii=False, indent=4)

            print(f"Profil {nom} créé !")
            creer_pin(nom)
            return nom

        elif choix == "0":
            return None

        else:
            print("Choix invalide.")

def choisir_profil():
    os.makedirs(DOSSIER_PROFILS, exist_ok=True)

    while True:
        print("""
========== PROFILS GÉNÉRAUX ==========
1. Choisir un profil
2. Créer un profil
0. Retour
======================================
""")

        choix = input("Votre choix : ").strip()

        if choix == "1":
            profils = [
                fichier[:-5]
                for fichier in os.listdir(DOSSIER_PROFILS)
                if fichier.endswith(".json")
            ]

            if not profils:
                print("Aucun profil. Créez-en un.")
                continue

            for i, nom in enumerate(profils, 1):
                print(f"{i}. {nom}")

            try:
                numero = int(input("Choisissez un profil : "))
                if 1 <= numero <= len(profils):
                    return profils[numero - 1]
                print("Numéro invalide.")
            except ValueError:
                print("Veuillez entrer un nombre.")

        elif choix == "2":
            nom = input("Nom du profil : ").strip()

            if not nom:
                print("Le nom ne peut pas être vide.")
                continue

            if any(c in nom for c in r'\/:*?"<>|'):
                print("Nom invalide.")
                continue

            chemin = os.path.join(DOSSIER_PROFILS, nom + ".json")

            if os.path.exists(chemin):
                print("Ce profil existe déjà.")
                continue

            with open(chemin, "w", encoding="utf-8") as fichier:
                json.dump([], fichier, ensure_ascii=False, indent=4)

            print(f"Profil {nom} créé !")
            return nom

        elif choix == "0":
            return None

        else:
            print("Choix invalide.")
import hashlib
import getpass

def choisir_profil_enfant():
    os.makedirs(DOSSIER_PROFILS_ENFANTS, exist_ok=True)

    fichier_pins = os.path.join(
        DOSSIER_PROFILS_ENFANTS,
        "codes_profils.json"
    )

    # Charger les codes PIN enregistrés
    if os.path.exists(fichier_pins):
        with open(fichier_pins, "r", encoding="utf-8") as fichier:
            codes = json.load(fichier)
    else:
        codes = {}

    def sauvegarder_codes():
        with open(fichier_pins, "w", encoding="utf-8") as fichier:
            json.dump(codes, fichier, ensure_ascii=False, indent=4)

    def creer_pin(nom):
        while True:
            pin = getpass.getpass("Crée ton PIN (4 chiffres) : ").strip()

            if not pin.isdigit() or len(pin) != 4:
                print("Le PIN doit contenir exactement 4 chiffres.")
                continue

            confirmation = getpass.getpass("Confirme ton PIN : ").strip()

            if pin != confirmation:
                print("Les deux codes ne correspondent pas.")
                continue

            codes[nom] = hashlib.sha256(
                pin.encode()
            ).hexdigest()

            sauvegarder_codes()
            print("Ton PIN a été enregistré !")
            return True

    while True:
        print("""
========== PROFILS ENFANTS ==========
1. Choisir un profil
2. Créer un profil
0. Retour
=====================================
""")

        choix = input("Votre choix : ").strip()

        if choix == "1":
            profils = [
                fichier[:-5]
                for fichier in os.listdir(DOSSIER_PROFILS_ENFANTS)
                if fichier.endswith(".json")
                and fichier != "codes_profils.json"
            ]

            if not profils:
                print("Aucun profil enfant. Créez-en un.")
                continue

            for i, nom in enumerate(profils, 1):
                print(f"{i}. {nom}")

            try:
                numero = int(input("Choisissez un profil : "))

                if not 1 <= numero <= len(profils):
                    print("Numéro invalide.")
                    continue

                nom = profils[numero - 1]

                # Premier accès : création du PIN
                if nom not in codes:
                    print("\nPremière connexion à ce profil.")
                    creer_pin(nom)
                    return nom

                # Connexion avec le PIN
                for tentative in range(3):
                    pin = getpass.getpass("Entre ton PIN : ").strip()

                    empreinte = hashlib.sha256(
                        pin.encode()
                    ).hexdigest()

                    if empreinte == codes[nom]:
                        print(f"\nBienvenue {nom} !")
                        return nom

                    print("PIN incorrect.")

                print("Nombre maximum de tentatives atteint.")

            except ValueError:
                print("Veuillez entrer un nombre.")

        elif choix == "2":
            nom = input("Nom de l'enfant : ").strip()

            if not nom:
                print("Le nom ne peut pas être vide.")
                continue

            if any(c in nom for c in r'\/:*?"<>|'):
                print("Nom invalide.")
                continue

            chemin = os.path.join(
                DOSSIER_PROFILS_ENFANTS,
                nom + ".json"
            )

            if os.path.exists(chemin):
                print("Ce profil existe déjà.")
                continue

            try:
                with open(chemin, "w", encoding="utf-8") as fichier:
                    json.dump([], fichier, ensure_ascii=False, indent=4)

                print(f"Profil de {nom} créé !")
                creer_pin(nom)
                return nom

            except OSError as e:
                print("Erreur :", e)

        elif choix == "0":
            return None

        else:
            print("Choix invalide.")





def gestion_bibliotheque_kids():
    while True:
        print("""
========== MA BIBLIOTHEQUE ==========

1. Ajouter un livre
2. Afficher mes livres
3. Supprimer un livre
4. Modifier le statut
5. Noter un livre
0. Retour au menu principal

=====================================
""")

        choix = input("Votre choix : ").strip()
        bibliotheque = charger_bibliotheque()

        # 1. Ajouter un livre
        if choix == "1":
            titre = input("Titre : ").strip()
            auteur = input("Auteur : ").strip()
            genre = input("Genre : ").strip()

            if not titre or not auteur or not genre:
                print("Veuillez remplir tous les champs.")
                continue

            existe = any(
                livre.get("titre", "").strip().lower() == titre.lower()
                and livre.get("auteur", "").strip().lower() == auteur.lower()
                for livre in bibliotheque
            )

            if existe:
                print("Ce livre existe déjà dans votre bibliothèque.")
                continue

            livre = {
                "titre": titre,
                "auteur": auteur,
                "genre": genre,
                "statut": "À lire",
                "note": None
            }

            bibliotheque.append(livre)

            if sauvegarder_bibliotheque(bibliotheque):
                print("Livre ajouté avec succès !")
            else:
                print("Erreur lors de l'enregistrement du livre.")

        # 2. Afficher les livres
        elif choix == "2":
            if not bibliotheque:
                print("Votre bibliothèque est vide.")
                continue

            print("\n===== MES LIVRES =====")

            for i, livre in enumerate(bibliotheque, 1):
                note = livre.get("note")

                if note is None:
                    note_affichee = "Non noté"
                else:
                    note_affichee = f"{note}/10"

                print(f"\n{i}. {livre.get('titre', 'Sans titre')}")
                print("Auteur :", livre.get("auteur", "Inconnu"))
                print("Genre :", livre.get("genre", "Non précisé"))
                print("Statut :", livre.get("statut", "À lire"))
                print("Note :", note_affichee)

            print(f"\nNombre total de livres : {len(bibliotheque)}")

        # 3. Supprimer un livre avec confirmation
        elif choix == "3":
            if not bibliotheque:
                print("Votre bibliothèque est vide.")
                continue

            print("\n===== SUPPRIMER UN LIVRE =====")

            for i, livre in enumerate(bibliotheque, 1):
                print(f"{i}. {livre.get('titre', 'Sans titre')}")

            try:
                numero = int(input("Numéro du livre à supprimer : "))

                if 1 <= numero <= len(bibliotheque):
                    livre = bibliotheque[numero - 1]

                    print(
                        f"\nTu veux vraiment supprimer : "
                        f"{livre.get('titre')} ?"
                    )

                    confirmation = input(
                        "Confirmer (oui/non) : "
                    ).strip().lower()

                    if confirmation == "oui":
                        livre_supprime = bibliotheque.pop(numero - 1)

                        if sauvegarder_bibliotheque(bibliotheque):
                            print(
                                f"'{livre_supprime.get('titre')}' "
                                "a été supprimé avec succès !"
                            )
                        else:
                            print("Erreur lors de la suppression.")

                    else:
                        print("Suppression annulée.")

                else:
                    print("Numéro invalide.")

            except ValueError:
                print("Veuillez saisir un numéro valide.")

        # 4. Modifier le statut
        elif choix == "4":
            if not bibliotheque:
                print("Votre bibliothèque est vide.")
                continue

            print("\n===== MODIFIER LE STATUT =====")

            for i, livre in enumerate(bibliotheque, 1):
                print(
                    f"{i}. {livre.get('titre', 'Sans titre')} "
                    f"- {livre.get('statut', 'À lire')}"
                )

            try:
                numero = int(input("Numéro du livre : "))

                if 1 <= numero <= len(bibliotheque):
                    print("\n1. À lire")
                    print("2. En cours")
                    print("3. Terminé")

                    statuts = {
                        "1": "À lire",
                        "2": "En cours",
                        "3": "Terminé"
                    }

                    statut = input("Nouveau statut : ").strip()

                    if statut in statuts:
                        ancien_statut = bibliotheque[numero - 1].get(
                            "statut", "À lire"
                        )

                        bibliotheque[numero - 1]["statut"] = statuts[statut]

                        if sauvegarder_bibliotheque(bibliotheque):
                            print(
                                f"Statut modifié : {ancien_statut} "
                                f"-> {statuts[statut]}"
                            )
                        else:
                            print("Erreur lors de la modification.")

                    else:
                        print("Statut invalide.")

                else:
                    print("Numéro invalide.")

            except ValueError:
                print("Veuillez saisir un numéro valide.")

        # 5. Noter un livre
        elif choix == "5":
            if not bibliotheque:
                print("Votre bibliothèque est vide.")
                continue

            print("\n===== NOTER UN LIVRE =====")

            for i, livre in enumerate(bibliotheque, 1):
                print(f"{i}. {livre.get('titre', 'Sans titre')}")

            try:
                numero = int(input("Numéro du livre : "))

                if 1 <= numero <= len(bibliotheque):
                    note = float(
                        input("Donnez une note sur 10 : ").replace(",", ".")
                    )

                    if 0 <= note <= 10:
                        bibliotheque[numero - 1]["note"] = note

                        if sauvegarder_bibliotheque(bibliotheque):
                            print(f"Note enregistrée : {note}/10")
                        else:
                            print("Erreur lors de l'enregistrement.")

                    else:
                        print("La note doit être comprise entre 0 et 10.")

                else:
                    print("Numéro invalide.")

            except ValueError:
                print("Veuillez saisir un nombre valide.")

        # 0. Retour
        elif choix == "0":
            print("Retour au menu principal...")
            break

        else:
            print("Choix invalide.")



def obtenir_fichier_recompenses_enfant():
    os.makedirs(DOSSIER_RECOMPENSES_ENFANTS, exist_ok=True)

    return os.path.join(
        DOSSIER_RECOMPENSES_ENFANTS,
        f"{PROFIL_ACTUEL}.json"
    )


def sauvegarder_recompenses_enfant(recompenses):
    chemin = obtenir_fichier_recompenses_enfant()

    try:
        with open(chemin, "w", encoding="utf-8") as fichier:
            json.dump(recompenses, fichier, ensure_ascii=False, indent=4)
        return True

    except OSError as erreur:
        print("Erreur de sauvegarde :", erreur)
        return False


def charger_recompenses_enfant():
    chemin = obtenir_fichier_recompenses_enfant()

    recompenses_defaut = {
        "etoiles": 0,
        "badges": [],
        "livres_termines": [],
        "quiz_termines": 0,
        "personnage": None
    }

    if not os.path.exists(chemin):
        sauvegarder_recompenses_enfant(recompenses_defaut)
        return recompenses_defaut

    try:
        with open(chemin, "r", encoding="utf-8") as fichier:
            recompenses = json.load(fichier)

        if not isinstance(recompenses, dict):
            raise ValueError("Format de fichier invalide")

        for cle, valeur in recompenses_defaut.items():
            recompenses.setdefault(cle, valeur)

        if not isinstance(recompenses["badges"], list):
            recompenses["badges"] = []

        if not isinstance(recompenses["livres_termines"], list):
            recompenses["livres_termines"] = []
            print("DEBUG fichier chargé :", chemin)
            print("DEBUG compagnon chargé :", recompenses.get("personnage"))

        return recompenses

    except (OSError, json.JSONDecodeError, ValueError) as erreur:
        print("Impossible de lire les récompenses :", erreur)
        return recompenses_defaut
    


def choisir_personnage_enfant(recompenses, changer=False):

    personnage_actuel = recompenses.get("personnage")

    if personnage_actuel and not changer:
        return

    print("\n====== CHOISIS TON COMPAGNON ======")

    for numero, personnage in COMPAGNONS_KIDS.items():
        print(f"{numero}. {personnage['emoji']} {personnage['nom']}")

    choix = input("\nTon choix : ").strip()

    if choix in COMPAGNONS_KIDS:
        recompenses["personnage"] = choix
        print("DEBUG choix enregistré :", recompenses["personnage"])

        if sauvegarder_recompenses_enfant(recompenses):
            personnage = COMPAGNONS_KIDS[choix]
            print(f"\nTon compagnon est {personnage['nom']} !")
    else:
        print("Choix invalide.")


def afficher_espace_recompenses_kids():

    while True:
        recompenses = charger_recompenses_enfant()

        print("\n====== MON ESPACE PERSONNEL ======")

        choix_personnage = recompenses.get("personnage")

        personnage = COMPAGNONS_KIDS.get(str(choix_personnage))
        if personnage:
            print(f"\nMon compagnon : {personnage['emoji']} {personnage['nom']}")
        else:
            print("\nAucun compagnon choisi.")

        print(f"\n⭐ Mes étoiles : {recompenses['etoiles']}")

        print("\n🏅 Mes badges :")
        if recompenses["badges"]:
            for badge in recompenses["badges"]:
                print("🏅", badge)
        else:
            print("Aucun badge pour le moment.")

        print("\n📚 Livres terminés :", len(recompenses["livres_termines"]))
        print("🧠 Quiz terminés :", recompenses["quiz_termines"])

        print("\n1. Changer mon compagnon")
        print("0. Retour")

        choix = input("\nTon choix : ").strip()
        if choix == "1":
            choisir_personnage_enfant(recompenses, changer=True)

    # Recharger les récompenses après la modification
            recompenses = charger_recompenses_enfant()

            choix_personnage = str(recompenses.get("personnage", "")).strip()
            personnage = COMPAGNONS_KIDS.get(choix_personnage)
            if personnage:
                print(f"\nMon compagnon : {personnage['emoji']} {personnage['nom']}")
            else:
                print("\nAucun compagnon choisi.")
        elif choix == "0":
            break

def changer_personnage_kids():
    recompenses = charger_recompenses_enfant()
    choisir_personnage_enfant(recompenses, changer=True)


def ajouter_badge_kids(recompenses, nom_badge):
    if nom_badge not in recompenses["badges"]:
        recompenses["badges"].append(nom_badge)
        print(f"\nBravo ! Tu as gagné le badge : {nom_badge} 🏅")


def enregistrer_livre_termine_kids(titre):
    recompenses = charger_recompenses_enfant()

    titres = [
        livre.lower()
        for livre in recompenses["livres_termines"]
    ]

    if titre.strip().lower() in titres:
        return

    recompenses["livres_termines"].append(titre.strip())
    recompenses["etoiles"] += 5

    print("\nBravo ! Tu as terminé un livre !")
    print("Tu gagnes 5 étoiles ⭐")

    nombre = len(recompenses["livres_termines"])

    if nombre == 1:
        ajouter_badge_kids(recompenses, "Mon premier livre 📖")

    if nombre >= 3:
        ajouter_badge_kids(recompenses, "Explorateur de livres 🔎")

    sauvegarder_recompenses_enfant(recompenses)


def enregistrer_quiz_termine_kids():
    recompenses = charger_recompenses_enfant()

    recompenses["quiz_termines"] += 1
    recompenses["etoiles"] += 1

    print("\nBravo ! Quiz terminé !")
    print("Tu gagnes 1 étoile ⭐")

    if recompenses["quiz_termines"] >= 3:
        ajouter_badge_kids(recompenses, "Petit champion des quiz 🧠")

    sauvegarder_recompenses_enfant(recompenses)

def detecter_sections_pdf(document, pages_par_partie=10):

    total_pages = document.page_count

    motif = re.compile(
    r"^(premier\s+chapitre|chapitre|chapter|partie|part|prologue|épilogue|epilogue|capitulo|capitolo|kapitel)\b.{0,100}$",
    re.IGNORECASE
)

    debuts = []

    # 1. Chercher les chapitres dans les signets du PDF
    try:
        table_matieres = document.get_toc()
    except Exception:
        table_matieres = []

    entrees = []

    for element in table_matieres:
        niveau, titre, page = element

        if 1 <= page <= total_pages:
            entrees.append((niveau, titre.strip(), page))

    chapitres = [
        (page, titre)
        for niveau, titre, page in entrees
        if motif.match(titre)
    ]

    if len(chapitres) >= 2:
        debuts = chapitres

    # 2. Si les signets ne donnent pas les chapitres,
    # chercher les titres directement dans le texte
    if not debuts:
        for numero in range(total_pages):
            texte = document[numero].get_text("text")

            for ligne in texte.splitlines():
                ligne = ligne.strip()

                if 3 <= len(ligne) <= 100 and motif.match(ligne):
                    debuts.append((numero + 1, ligne))
                    break

    # Éliminer les débuts de chapitres en double
    debuts_ordonnes = {}

    for page, titre in sorted(debuts):
        if page not in debuts_ordonnes:
            debuts_ordonnes[page] = titre

    debuts = list(debuts_ordonnes.items())

    sections = []

    # 3. Construire les chapitres
    if debuts:
        for i, (debut, titre) in enumerate(debuts):

            if i + 1 < len(debuts):
                fin = debuts[i + 1][0] - 1
            else:
                fin = total_pages

            if fin >= debut:
                sections.append({
                    "id": f"section_{i + 1}",
                    "titre": titre,
                    "debut": debut,
                    "fin": fin,
                    "type": "chapitre"
                })

    # 4. Si aucun chapitre n'est détecté,
    # diviser automatiquement le PDF en parties
    if not sections:

        for debut in range(1, total_pages + 1, pages_par_partie):

            fin = min(
                debut + pages_par_partie - 1,
                total_pages
            )

            numero = len(sections) + 1

            sections.append({
                "id": f"section_{numero}",
                "titre": f"Partie {numero}",
                "debut": debut,
                "fin": fin,
                "type": "partie"
            })

    return sections
def normaliser_nom(nom):
    nom = os.path.splitext(nom)[0]
    nom = unicodedata.normalize("NFKD", nom)
    nom = "".join(c for c in nom if not unicodedata.combining(c))
    nom = nom.lower()
    nom = re.sub(r"[^a-z]", " ", nom)
    return " ".join(nom.split())


def modifier_statut_livre_kids(nom_livre, nouveau_statut):

    nom_fichier = os.path.basename(nom_livre)

    if not nom_fichier.lower().endswith(".pdf"):
        nom_fichier += ".pdf"

    # Chercher le vrai titre dans les informations des PDF
    infos = globals().get("INFOS_LIVRES_KIDS", {})
    noms = globals().get("NOMS_LIVRES_KIDS", {})

    titre_pdf = None

    info = infos.get(nom_fichier)

    if isinstance(info, dict):
        titre_pdf = info.get("nom")

    if not titre_pdf and isinstance(noms, dict):
        titre_pdf = noms.get(nom_fichier)

    if not titre_pdf:
        titre_pdf = os.path.splitext(nom_fichier)[0]
        titre_pdf = re.sub(
            r"^(histoire|texte)\s*\d*\s*",
            "",
            titre_pdf,
            flags=re.IGNORECASE
        )

    bibliotheque = charger_bibliotheque()
    titre_recherche = normaliser_titre_livre(titre_pdf)

    for livre in bibliotheque:

        titre_bibliotheque = normaliser_titre_livre(
            livre.get("titre", "")
        )

        if titre_bibliotheque == titre_recherche:

            # Ne pas remettre un livre terminé en cours
            if livre.get("statut") == "Terminé":
                return

            livre["statut"] = nouveau_statut
            sauvegarder_bibliotheque(bibliotheque)

            print(
                f"\nStatut de {livre['titre']} : {nouveau_statut}"
            )
            return


def naviguer_section_pdf(document, nom_livre, section, nombre_sections):

    debut = section["debut"]
    fin = section["fin"]

    total_pages_section = fin - debut + 1

    cle_progression = f"{nom_livre}::{section['id']}"

    progressions = charger_progressions()

    page_actuelle = progressions.get(
        cle_progression, {}
    ).get("derniere_page", 1)

    # Vérifier si le livre est déjà terminé
    recompenses = charger_recompenses_enfant()

    titre_livre = os.path.splitext(
        os.path.basename(nom_livre)
    )[0]

    titre_livre = titre_livre.replace(
        "-", " "
    ).replace("_", " ").title()

    livres_termines = [
        livre.casefold()
        for livre in recompenses.get("livres_termines", [])
    ]

    # Si le livre est terminé, recommencer cette section au début
    if titre_livre.casefold() in livres_termines:
        page_actuelle = 1

    if not isinstance(page_actuelle, int) or not 1 <= page_actuelle <= total_pages_section:
        page_actuelle = 1

    while True:

        numero_page = debut + page_actuelle - 1

        page = obtenir_page_pdf(document, numero_page)

        if page is None:
            return

        print("\n========== BOOKMATE KIDS ==========")
        print("Section :", section["titre"])
        print(f"Page {numero_page} / {document.page_count}")

        print("\n" + page.get_text())

        # Récompenser une section terminée
        if page_actuelle == total_pages_section:
            enregistrer_section_terminee_kids(
                nom_livre,
                section["id"],
                nombre_sections
            )

        print("\n1. Page suivante")
        print("2. Page précédente")
        print("3. Quitter la lecture")

        choix = input("\nTon choix : ").strip()

        if choix == "1":

            if page_actuelle < total_pages_section:
                page_actuelle += 1

                sauvegarder_progression(
                    cle_progression,
                    page_actuelle,
                    total_pages_section
                )
            else:
                print("Tu es à la dernière page de cette section !")

        elif choix == "2":

            if page_actuelle > 1:
                page_actuelle -= 1

                sauvegarder_progression(
                    cle_progression,
                    page_actuelle,
                    total_pages_section
                )
            else:
                print("Tu es à la première page de cette section.")

        elif choix == "3":

            sauvegarder_progression(
                cle_progression,
                page_actuelle,
                total_pages_section
            )

            print("Lecture sauvegardée !")
            break

        else:
            print("Choix invalide.")

def enregistrer_section_terminee_kids(nom_livre, section_id, nombre_sections):

    recompenses = charger_recompenses_enfant()

    recompenses.setdefault("sections_terminees", {})
    recompenses.setdefault("livres_termines", [])
    recompenses.setdefault("badges", [])

    identifiant_livre = nom_livre.casefold()

    sections = recompenses["sections_terminees"].setdefault(
        identifiant_livre, []
    )

    # Ne pas donner deux fois la récompense
    if section_id in sections:
        return

    sections.append(section_id)
    recompenses["etoiles"] += 1

    print("\nBravo ! Tu as terminé cette partie !")
    print("⭐ Tu gagnes 1 étoile.")

    # Vérifier si tout le livre est terminé
    if len(sections) >= nombre_sections:

        deja_termine = any(
            livre.casefold() == identifiant_livre
            for livre in recompenses["livres_termines"]
        )

        if not deja_termine:

            titre = nom_livre.replace("-", " ").replace("_", " ").title()

            recompenses["livres_termines"].append(titre)
            recompenses["etoiles"] += 5

            print("\nFélicitations ! Tu as terminé tout le livre !")
            print("⭐ Bonus : 5 étoiles supplémentaires !")

            if len(recompenses["livres_termines"]) == 1:
                ajouter_badge_kids(
                    recompenses,
                    "Mon premier livre 📖"
                )

            if len(recompenses["livres_termines"]) >= 3:
                ajouter_badge_kids(
                    recompenses,
                    "Explorateur de livres 🔎"
                )

    sauvegarder_recompenses_enfant(recompenses)

def enregistrer_section_terminee_kids(nom_livre, section_id, nombre_sections):

    recompenses = charger_recompenses_enfant()

    recompenses.setdefault("sections_terminees", {})
    recompenses.setdefault("livres_termines", [])
    recompenses.setdefault("badges", [])

    identifiant_livre = nom_livre.casefold()

    sections = recompenses["sections_terminees"].setdefault(
        identifiant_livre, []
    )

    # Ne pas donner deux fois la récompense
    if section_id in sections:
        return

    sections.append(section_id)
    recompenses["etoiles"] += 1

    print("\nBravo ! Tu as terminé cette partie !")
    print("⭐ Tu gagnes 1 étoile.")

    # Vérifier si tout le livre est terminé
    if len(sections) >= nombre_sections:

        deja_termine = any(
            livre.casefold() == identifiant_livre
            for livre in recompenses["livres_termines"]
        )

        if not deja_termine:

            titre = nom_livre.replace("-", " ").replace("_", " ").title()

            recompenses["livres_termines"].append(titre)
            recompenses["etoiles"] += 5
            modifier_statut_livre_kids(nom_livre, "Terminé")

            print("\nFélicitations ! Tu as terminé tout le livre !")
            print("⭐ Bonus : 5 étoiles supplémentaires !")

            if len(recompenses["livres_termines"]) == 1:
                ajouter_badge_kids(
                    recompenses,
                    "Mon premier livre 📖"
                )

            if len(recompenses["livres_termines"]) >= 3:
                ajouter_badge_kids(
                    recompenses,
                    "Explorateur de livres 🔎"
                )

    sauvegarder_recompenses_enfant(recompenses)




def choisir_livre_pdf_kids():

    import os
    import fitz

    dossier = "livres_enfants"

    if not os.path.exists(dossier):
        print("Le dossier des livres enfants est introuvable.")
        return

    fichiers = [
        f for f in os.listdir(dossier)
        if f.lower().endswith(".pdf")
    ]

    if not fichiers:
        print("Aucun livre PDF trouvé.")
        return

    print("\n===== BIBLIOTHÈQUE DES LIVRES ENFANTS =====")

    for i, fichier in enumerate(fichiers, 1):
        print(f"{i}. {fichier}")

    print("0. Retour")

    choix = input("\nChoisis un livre : ").strip()

    if choix == "0":
        return

    if not choix.isdigit() or not (1 <= int(choix) <= len(fichiers)):
        print("Choix invalide.")
        return

    fichier_choisi = fichiers[int(choix) - 1]
    chemin = os.path.join(dossier, fichier_choisi)

    try:
        pdf = fitz.open(chemin)
        nombre_sections = len(pdf)

        if nombre_sections == 0:
            print("Ce livre ne contient aucune page.")
            pdf.close()
            return

        # Charger la progression du profil enfant
        recompenses = charger_recompenses_enfant()

        recompenses.setdefault("positions_lecture", {})
        recompenses.setdefault("sections_terminees", {})

        identifiant = fichier_choisi.casefold()

        # Récupérer les pages déjà terminées
        sections = recompenses["sections_terminees"].get(
            identifiant, []
        )

        # Reprendre à la première page non terminée
        page_depart = 1

        while str(page_depart) in sections:
            page_depart += 1

        if page_depart > nombre_sections:
            print("\n🎉 Tu as déjà terminé ce livre !")
            pdf.close()
            return

        print(f"\n========== {fichier_choisi} ==========")
        print(f"Reprise de la lecture à la page {page_depart}.")

        for i in range(page_depart - 1, nombre_sections):

            section_id = str(i + 1)

            print(f"\n===== PAGE {i + 1}/{nombre_sections} =====")

            texte = pdf[i].get_text("text")

            if not texte.strip():
                print("Aucun texte trouvé sur cette page.")
            else:
                print(texte)

            print("\n1. Terminer cette page")
            print("0. Quitter la lecture")

            action = input("\nTon choix : ").strip()

            if action == "0":
                print(f"\nLecture sauvegardée. Tu reprendras à la page {i + 1}.")
                break

            if action == "1":

                enregistrer_section_terminee_kids(
                    fichier_choisi,
                    section_id,
                    nombre_sections
                )

                recompenses = charger_recompenses_enfant()
                recompenses.setdefault("positions_lecture", {})

                recompenses["positions_lecture"][identifiant] = i + 2

                sauvegarder_recompenses_enfant(recompenses)

            else:
                print("Choix invalide.")
                break

        else:
            print("\n🎉 Félicitations ! Tu as terminé le livre !")

        pdf.close()

    except Exception as e:
        print("Erreur lors de la lecture du PDF :", e)




def afficher_espace_recompenses_kids():
    while True:
        recompenses = charger_recompenses_enfant()

        print("\n====== MON ESPACE PERSONNEL ======")

        choix_personnage = str(recompenses.get("personnage", "")).strip()
        personnage = COMPAGNONS_KIDS.get(choix_personnage)

        if personnage:
            print(f"\nMon compagnon : {personnage['emoji']} {personnage['nom']}")
        else:
            print("\nAucun compagnon choisi.")

        print(f"\n⭐ Mes étoiles : {recompenses['etoiles']}")

        print("\n🏅 Mes badges :")
        if recompenses["badges"]:
            for badge in recompenses["badges"]:
                print("🏅", badge)
        else:
            print("Aucun badge pour le moment.")
    
    
        print("\n📚 Livres terminés :", len(recompenses["livres_termines"]))
        print("🧠 Quiz terminés :", recompenses["quiz_termines"])
        print("\n0. Retour")
        choix = input("\nTon choix : ").strip()
        if choix == "0":
            break
        else:
            print("Choix invalide.")

def repondre_pdf_kids(question, fichier, mode="question"):

    print("\n===== BOOKMATE KIDS RAG =====")
    print("PDF sélectionné :", fichier.name)

    resultat = rechercher_passages_kids(
        question,
        livre=fichier.name,
        nombre=20
    )

    passages = resultat.get("documents", [[]])[0]

    print("Passages récupérés :", len(passages))

    if not passages:
        return "Aucun passage pertinent trouvé dans ce livre."

    contexte = "\n\n".join(passages)

    prompt = f"""
Livre : {fichier.stem}

Passages du livre :
{contexte}

Question : {question}

Réponds en français simplement.
Utilise uniquement les passages fournis.
Si la réponse n'est pas dans les passages, indique-le.
"""

    system = (
        "Tu es BookMate Kids. Tu réponds aux questions "
        "en utilisant uniquement le contexte du livre."
    )

    return ask_llm(prompt, system)


def choisir_livre_pdf_kids():

    import os
    import fitz

    dossier = "livres_enfants"

    if not os.path.exists(dossier):
        print("Le dossier des livres enfants est introuvable.")
        return

    fichiers = [
        f for f in os.listdir(dossier)
        if f.lower().endswith(".pdf")
    ]

    if not fichiers:
        print("Aucun livre PDF trouvé.")
        return

    print("\n===== BIBLIOTHÈQUE DES LIVRES ENFANTS =====")

    for i, fichier in enumerate(fichiers, 1):
        print(f"{i}. {fichier}")

    print("0. Retour")

    choix = input("\nChoisis un livre : ").strip()

    if choix == "0":
        return

    if not choix.isdigit() or not (1 <= int(choix) <= len(fichiers)):
        print("Choix invalide.")
        return

    fichier_choisi = fichiers[int(choix) - 1]
    chemin = os.path.join(dossier, fichier_choisi)

    try:
        pdf = fitz.open(chemin)

        texte = ""
        for page in pdf:
            texte += page.get_text("text") + "\n"

        pdf.close()

        if not texte.strip():
            print("Aucun texte trouvé dans ce PDF.")
            return

        while True:

            print(f"\n========== {fichier_choisi} ==========")
            print("1. Lire le PDF")
            print("2. Résumer le livre")
            print("3. Poser une question")
            print("4. Faire un quiz")
            print("0. Retour")

            action = input("\nTon choix : ").strip()

            if action == "1":
                print("\n===== CONTENU DU LIVRE =====")
                print(texte)

            elif action == "2":
                resume()

            elif action == "3":
                questions_kids(
                    texte_section=texte,
                    titre_livre=fichier_choisi,
                    fichier_pdf=fichier_choisi
                )

            elif action == "4":
                quiz_kids(fichier_choisi)
            else:
                print("Choix invalide.")

    except Exception as e:
        print("Erreur lors de la lecture du PDF :", e)






#mode pour les enfants:



def mode_enfants():
    global PROFIL_ACTUEL, DOSSIER_PROFILS_ACTIF

    profil_precedent = PROFIL_ACTUEL
    dossier_precedent = DOSSIER_PROFILS_ACTIF

    nom_enfant = choisir_profil_enfant()

    if nom_enfant is None:
        return

    PROFIL_ACTUEL = nom_enfant
    DOSSIER_PROFILS_ACTIF = DOSSIER_PROFILS_ENFANTS

    try:
        # Charger les récompenses de l'enfant
        recompenses = charger_recompenses_enfant()
        print("DEBUG compagnon :", recompenses.get("personnage"))

        # Choisir un compagnon lors de la première visite
        if not recompenses.get("personnage"):
            choisir_personnage_enfant(recompenses)

        while True:
            print(f"\n========== BOOKMATE KIDS : {nom_enfant} ==========")
            print("Bienvenue dans ton espace de lecture !")

            print("\n1. Découvrir des livres pour enfants")
            print("2. Découvrir un personnage")
            print("3. Recommandations de livres")
            print("4. Apprendre du vocabulaire")
            print("5. Mon espace personnel")
            print("6. Mes mots enregistrés")
            print("7. Ma bibliothèque")
            print("8. Lire un livre PDF")
            print("9. Poser une question sur un livre")
            print("10. Résumer un livre")
            print("11. Quiz sur un livre")
            print("0. Retour au menu principal")

            choix = input("\nVotre choix : ").strip()

            if choix == "1":
                afficher_catalogue_kids()

            elif choix == "2":
                test_personnalite_kids()

            elif choix == "3":
                recommandations_kids()

            elif choix == "4":
                vocabulaire_kids()

            elif choix == "5":
                afficher_espace_recompenses_kids()

            elif choix == "6":
                afficher_mots_kids()

            elif choix == "7":
                gestion_bibliotheque_kids()

            elif choix == "8":
                choisir_livre_pdf_kids()
            elif choix == "9":
                questions_kids()
            elif choix == "10":
                titre = input("Donne le titre du livre : ")
                resume_kids(titre)
            elif choix == "11":
                quiz_kids()
            elif choix == "0":
                break

            else:
                print("Choix invalide. Réessaie.")

    finally:
        # Restaurer le profil précédent
        PROFIL_ACTUEL = profil_precedent
        DOSSIER_PROFILS_ACTIF = dossier_precedent




FICHIER_RAPPELS = "rappels.json"



def configurer_rappel():

    print("\n===== CONFIGURER MON RAPPEL DE LECTURE =====")

    email = input("Ton adresse Gmail : ").strip()
    if "@" not in email or "." not in email:
        print("Adresse email invalide.")
        return

    livre = input("Quel livre lis-tu actuellement ? ").strip()
    if not livre:
        print("Le nom du livre est obligatoire.")
        return

    try:
        pages = int(input("Combien de pages veux-tu lire par jour ? "))
        if pages <= 0:
            print("Le nombre de pages doit être positif.")
            return
    except ValueError:
        print("Entre un nombre valide.")
        return

    heure = input("À quelle heure souhaites-tu le rappel ? (HH:MM) : ").strip()

    try:
        datetime.strptime(heure, "%H:%M")
    except ValueError:
        print("Format invalide. Exemple : 20:00")
        return

    try:
        with open(FICHIER_RAPPELS, "r", encoding="utf-8") as fichier:
            donnees = json.load(fichier)
    except (FileNotFoundError, json.JSONDecodeError):
        donnees = {"utilisateurs": []}

    utilisateurs = donnees.setdefault("utilisateurs", [])

    utilisateur = {
        "email": email,
        "livre": livre,
        "pages_par_jour": pages,
        "heure": heure,
        "dernier_rappel": ""
    }

    utilisateurs = [
        u for u in utilisateurs
        if u.get("email", "").lower() != email.lower()
    ]

    utilisateurs.append(utilisateur)
    donnees["utilisateurs"] = utilisateurs

    with open(FICHIER_RAPPELS, "w", encoding="utf-8") as fichier:
        json.dump(donnees, fichier, ensure_ascii=False, indent=4)

    print("\nTon programme de lecture est enregistré !")
    print("Livre :", livre)
    print("Objectif :", pages, "pages par jour")
    print("Rappel quotidien :", heure)


def modifier_rappel():

    print("\n===== MODIFIER MON RAPPEL =====")

    email = input("Entre ton adresse Gmail : ").strip()

    try:
        with open(FICHIER_RAPPELS, "r", encoding="utf-8") as fichier:
            donnees = json.load(fichier)

    except (FileNotFoundError, json.JSONDecodeError):
        print("Aucun rappel enregistré.")
        return

    utilisateurs = donnees.get("utilisateurs", [])

    utilisateur = None

    for u in utilisateurs:
        if u.get("email", "").lower() == email.lower():
            utilisateur = u
            break

    if utilisateur is None:
        print("Aucun utilisateur trouvé avec cette adresse.")
        return

    print("\nUtilisateur trouvé !")

    nouveau_livre = input("Nouveau livre : ").strip()
    if nouveau_livre:
        utilisateur["livre"] = nouveau_livre

    nouveau_pages = input("Nouveau nombre de pages par jour : ").strip()
    if nouveau_pages:
        try:
            pages = int(nouveau_pages)
            if pages <= 0:
                print("Le nombre doit être positif.")
                return
            utilisateur["pages_par_jour"] = pages
        except ValueError:
            print("Nombre invalide.")
            return

    nouvelle_heure = input("Nouvelle heure (HH:MM) : ").strip()
    if nouvelle_heure:
        try:
            datetime.strptime(nouvelle_heure, "%H:%M")
            utilisateur["heure"] = nouvelle_heure
        except ValueError:
            print("Format invalide. Exemple : 20:00")
            return

    # Le rappel modifié pourra être envoyé à nouveau aujourd'hui
    utilisateur["dernier_rappel"] = ""

    with open(FICHIER_RAPPELS, "w", encoding="utf-8") as fichier:
        json.dump(donnees, fichier, ensure_ascii=False, indent=4)

    print("\nRappel modifié avec succès !")

def supprimer_rappel():

    print("\n===== SUPPRIMER MON RAPPEL =====")

    email = input("Entre ton adresse Gmail : ").strip()

    try:
        with open(FICHIER_RAPPELS, "r", encoding="utf-8") as fichier:
            donnees = json.load(fichier)

    except (FileNotFoundError, json.JSONDecodeError):
        print("Aucun rappel enregistré.")
        return

    utilisateurs = donnees.get("utilisateurs", [])

    utilisateur_trouve = False

    for utilisateur in utilisateurs:
        if utilisateur.get("email", "").lower() == email.lower():
            utilisateurs.remove(utilisateur)
            utilisateur_trouve = True
            break

    if not utilisateur_trouve:
        print("Aucun utilisateur trouvé avec cette adresse.")
        return

    donnees["utilisateurs"] = utilisateurs

    with open(FICHIER_RAPPELS, "w", encoding="utf-8") as fichier:
        json.dump(donnees, fichier, ensure_ascii=False, indent=4)

    print("\nRappel supprimé avec succès !")



SCOPES = [
    "https://www.googleapis.com/auth/gmail.send",
    "https://www.googleapis.com/auth/gmail.readonly"
]


def connecter_gmail():
    creds = None

    if os.path.exists("token.json"):
        creds = Credentials.from_authorized_user_file("token.json", SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                "credentials.json", SCOPES
            )
            creds = flow.run_local_server(port=0)

        with open("token.json", "w", encoding="utf-8") as token:
            token.write(creds.to_json())

    service = build("gmail", "v1", credentials=creds)
    return service


def envoyer_rappel(service, utilisateur):
    email = utilisateur["email"]
    livre = utilisateur["livre"]
    pages = utilisateur["pages_par_jour"]

    contenu = f"""
Bonjour !

N'oublie pas ton moment de lecture avec BookMate AI !

Ton livre actuel : {livre}
Ton objectif aujourd'hui : lire {pages} pages.

Bonne lecture !
L'équipe BookMate AI
"""

    message = MIMEText(contenu)
    message["to"] = email
    message["subject"] = "Ton rappel quotidien de lecture"

    message_encode = base64.urlsafe_b64encode(
        message.as_bytes()
    ).decode()

    service.users().messages().send(
        userId="me",
        body={"raw": message_encode}
    ).execute()

    print(f"Rappel envoyé à {email}")

def envoyer_tous_les_rappels():
    try:
        with open(FICHIER_RAPPELS, "r", encoding="utf-8") as fichier:
            donnees = json.load(fichier)

        utilisateurs = donnees.get("utilisateurs", [])

        if not utilisateurs:
            print("Aucun utilisateur enregistré.")
            return

        service = connecter_gmail()

        for utilisateur in utilisateurs:
            try:
                envoyer_rappel(service, utilisateur)

            except Exception as e:
                print(
                    f"Erreur pour {utilisateur.get('email', 'email inconnu')} : {e}"
                )

    except Exception as e:
        print("Erreur lors de l'envoi des rappels :", e)


def verifier_rappels_automatiques():
    try:
        with open(FICHIER_RAPPELS, "r", encoding="utf-8") as fichier:
            donnees = json.load(fichier)

        utilisateurs = donnees.get("utilisateurs", [])

        maintenant = datetime.now()
        heure_actuelle = maintenant.strftime("%H:%M")
        date_actuelle = maintenant.strftime("%Y-%m-%d")

        service = None
        modification = False

        for utilisateur in utilisateurs:

            heure_rappel = utilisateur.get("heure")
            dernier_rappel = utilisateur.get("dernier_rappel", "")

            if (
                heure_rappel <= heure_actuelle
                and dernier_rappel != date_actuelle
            ):

                try:
                    if service is None:
                        service = connecter_gmail()

                    envoyer_rappel(service, utilisateur)

                    utilisateur["dernier_rappel"] = date_actuelle
                    modification = True

                except Exception as e:
                    print(
                        f"Erreur pour {utilisateur.get('email')} : {e}"
                    )

        if modification:
            with open(FICHIER_RAPPELS, "w", encoding="utf-8") as fichier:
                json.dump(
                    donnees,
                    fichier,
                    ensure_ascii=False,
                    indent=4
                )

    except Exception as e:
        print("Erreur dans les rappels automatiques :", e)

def surveiller_rappels():
    print("Surveillance automatique des rappels activée.")

    while True:
        verifier_rappels_automatiques()
        time.sleep(20)





def choisir_livre_pdf():

    import os
    import json
    import fitz

    dossier = os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "livres_generaux"
    )

    fichier_progression = "progression_lecture_adulte.json"

    if not os.path.exists(dossier):
        print("Dossier livres_generaux introuvable.")
        return

    fichiers = [
        f for f in os.listdir(dossier)
        if f.lower().endswith(".pdf")
    ]

    if not fichiers:
        print("Aucun livre PDF disponible.")
        return

    print("\n===== BIBLIOTHÈQUE GÉNÉRALE =====")

    for i, fichier in enumerate(fichiers, 1):
        print(f"{i}. {fichier}")

    try:
        choix = int(input("\nChoisis un livre : "))

        if choix < 1 or choix > len(fichiers):
            print("Choix invalide.")
            return

    except ValueError:
        print("Entre un numéro valide.")
        return

    fichier_choisi = fichiers[choix - 1]
    chemin = os.path.join(dossier, fichier_choisi)

    try:
        pdf = fitz.open(chemin)
        nombre_pages = len(pdf)

        if nombre_pages == 0:
            print("Ce PDF ne contient aucune page.")
            pdf.close()
            return

        # Charger les progressions
        if os.path.exists(fichier_progression):
            try:
                with open(fichier_progression, "r", encoding="utf-8") as f:
                    progressions = json.load(f)
            except (json.JSONDecodeError, OSError):
                progressions = {}
        else:
            progressions = {}

        # Page à laquelle le lecteur s'était arrêté
        derniere_page = progressions.get(fichier_choisi, 0)

        if derniere_page > 0 and derniere_page < nombre_pages:

            print(
                f"\nTu t'es arrêté à la page {derniere_page}."
            )
            print("1. Continuer la lecture")
            print("2. Recommencer depuis le début")

            reponse = input("\nTon choix : ").strip()

            if reponse == "1":
                page_depart = derniere_page
            elif reponse == "2":
                page_depart = 0
            else:
                print("Choix invalide.")
                pdf.close()
                return

        else:
            page_depart = 0

        print(f"\n===== {fichier_choisi} =====")

        for i in range(page_depart, nombre_pages):

            print(f"\n===== PAGE {i + 1}/{nombre_pages} =====")

            texte = pdf[i].get_text("text")
            print(texte if texte.strip() else "Aucun texte sur cette page.")

            print("\n1. Page suivante")
            print("0. Quitter la lecture")

            action = input("\nTon choix : ").strip()

            if action == "0":
                progressions[fichier_choisi] = i

                with open(fichier_progression, "w", encoding="utf-8") as f:
                    json.dump(progressions, f, indent=4, ensure_ascii=False)

                print(f"\nLecture arrêtée à la page {i + 1}.")
                print("Ta progression est sauvegardée.")
                break

            elif action == "1":

                progressions[fichier_choisi] = i + 1

                with open(fichier_progression, "w", encoding="utf-8") as f:
                    json.dump(progressions, f, indent=4, ensure_ascii=False)

            else:
                print("Choix invalide.")
                break

        else:
            progressions[fichier_choisi] = nombre_pages

            with open(fichier_progression, "w", encoding="utf-8") as f:
                json.dump(progressions, f, indent=4, ensure_ascii=False)

            print("\nFélicitations ! Tu as terminé ce livre.")

        pdf.close()

    except Exception as e:
        print("Erreur lors de l'ouverture du PDF :", e)






# =====================================================
# MENU PRINCIPAL
# =====================================================



def menu():
    global PROFIL_ADULTE_ACTUEL
    profil = choisir_profil_adulte()

    if profil is None:
        return

    PROFIL_ADULTE_ACTUEL = profil
    threading.Thread(
        target=surveiller_rappels,
        daemon=True
    ).start()

    print("\nBienvenue dans BookMate AI !")
    afficher_rappel_lecture()

    while True:
        print("""
================================================
                 BOOKMATE AI 📚
================================================
1.  Recommandations de livres
2.  Questions sur un livre
3.  Quiz littéraire
4.  Résumé d'un livre
5.  Expliquer un passage difficile
6.  Traduction
7.  Bibliothèque personnelle
8.  Conseils de lecture
9.  Détective littéraire
10. Profil du lecteur
11. Recherche d'auteur
12. Catalogue de livres
13. Mode enfants (Kids Mode)
14. Configurer mon rappel de lecture
15. Modifier mon rappel de lecture
16. Supprimer mon rappel de lecture
17.lire PDF

0.  Quitter

================================================
""")

        choix = input("Votre choix : ").strip()
    

        if choix == "1":
            recommandations()
        elif choix == "2":
            questions_livre()
        elif choix == "3":
            quiz()
        elif choix == "4":
            resume()
        elif choix == "5":
            expliquer_passage()
        elif choix == "6":
            traduction()
        elif choix == "7":
            gestion_bibliotheque()
        elif choix == "8":
            conseils()
        elif choix == "9":
            detective()
        elif choix == "10":
            profil()
        elif choix == "11":
            recherche_auteur()
        elif choix == "12":
            catalogue()
        elif choix == "13":
            mode_enfants()
        elif choix == "14":
            configurer_rappel()
        elif choix == "15":
            modifier_rappel()
        elif choix == "16":
            supprimer_rappel()
        elif choix == "17":
            choisir_livre_pdf()
        elif choix == "0":
            print("\nMerci d'avoir utilisé BookMate AI !")
            print("À bientôt pour de nouvelles lectures !")
            break
        else:
            print("Choix invalide. Réessayez.")

# =====================================================
# DEMARRAGE DU PROGRAMME
# =====================================================

if __name__ == "__main__":
    menu()
