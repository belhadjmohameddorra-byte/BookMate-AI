
"""
BookMate AI - interface graphique (serveur local).

Ce fichier importe bookmate.py et exécute ses vraies fonctions.
Les input() et print() sont redirigés vers le navigateur
uniquement pour les threads lancés par l'interface.
"""

import builtins
import base64
import hashlib
import json
import os
import re
import secrets
import sys
import threading
import time
import uuid
import webbrowser

from collections import deque
from contextlib import asynccontextmanager, contextmanager
from pathlib import Path
from typing import Optional

HERE = Path(__file__).resolve().parent
os.chdir(HERE)
sys.path.insert(0, str(HERE))

import bookmate
import rag_generaux

from fastapi import FastAPI, HTTPException, Header, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel


IDLE_SECONDS = 30 * 60

# Fonctions accessibles depuis l'interface
FONCTIONS = {
    "recommandations",
    "questions_livre",
    "quiz",
    "resume",
    "expliquer_passage",
    "traduction",
    "gestion_bibliotheque",
    "conseils",
    "detective",
    "profil",
    "recherche_auteur",

    # Gestion des rappels
    "configurer_rappel",
    "modifier_rappel",
    "supprimer_rappel",
    "envoyer_tous_les_rappels",

    # Mode Kids
    "recommandations_kids",
    "questions_kids",
    "resume_kids",
    "quiz_kids",
    "test_personnalite_kids",
    "vocabulaire_kids",
    "afficher_mots_kids",
    "afficher_catalogue_kids",
}


# --------------------------------------------------
# Pont entre Python et le navigateur
# --------------------------------------------------

class SessionClosed(BaseException):
    pass


_local = threading.local()
SESSIONS = {}


class Session:

    def __init__(self, fn, inputs, strict, kid=None):
        self.id = uuid.uuid4().hex[:12]
        self.kid = kid
        self.fn = fn
        self.strict = strict
        self.queue = deque(str(i) for i in inputs)
        self.events = []
        self.status = "running"
        self.closed = False
        self.cv = threading.Condition()
        self.touched = time.time()

    def emit(self, kind, text):
        with self.cv:
            self.events.append({"k": kind, "t": text})

    def ask(self, prompt):
        with self.cv:
            if not self.queue:
                if self.strict:
                    raise SessionClosed()

                self.status = "waiting"

                self.events.append({
                    "k": "ask",
                    "t": prompt
                })

                self.cv.wait_for(
                    lambda: self.queue or self.closed,
                    timeout=IDLE_SECONDS
                )

                if self.closed or not self.queue:
                    raise SessionClosed()

            self.status = "running"
            valeur = self.queue.popleft()

            self.events.append({
                "k": "in",
                "t": valeur
            })

            return valeur

    def answer(self, text):
        with self.cv:
            self.queue.append(str(text))
            self.status = "running"
            self.touched = time.time()
            self.cv.notify_all()

    def close(self):
        with self.cv:
            self.closed = True
            self.cv.notify_all()
    def run(self):
        _local.session = self
        _local.kid = self.kid
        try:
            getattr(bookmate, self.fn)()
            final = "done"

        except SessionClosed:
            final = "done"

        except BaseException as e:
            self.emit("err", f"{type(e).__name__}: {e}")
            final = "error"

        with self.cv:
            self.status = final
            self.touched = time.time()



def _input(prompt=""):
    s = getattr(_local, "session", None)

    if s:
        return s.ask(str(prompt))

    return builtins.input(prompt)


def _print(*args, sep=" ", end="\n", **kwargs):
    s = getattr(_local, "session", None)

    if s:
        s.emit("out", (sep or " ").join(str(a) for a in args))
    else:
        builtins.print(*args, sep=sep, end=end, **kwargs)


bookmate.input = _input
bookmate.print = _print
def extraire_titre_selectionne(selection):
    return selection.split(" (")[0].strip()

# --------------------------------------------------
# Profil enfant actif (propre à chaque thread)
# --------------------------------------------------
# bookmate.py range les données de l'enfant dans des fichiers nommés d'après
# la variable globale PROFIL_ACTUEL. Pour que plusieurs enfants (et l'espace
# adulte) puissent coexister dans le navigateur, on redirige ici uniquement
# les 3 fonctions qui calculent ces chemins, selon le profil du thread courant.
# Les formats de fichiers et les dossiers restent exactement ceux de bookmate.py.

_orig_fichier_recompenses = bookmate.obtenir_fichier_recompenses_enfant
_orig_fichier_progressions = bookmate.obtenir_fichier_progressions_actif
_orig_fichier_bibliotheque = bookmate.obtenir_fichier_bibliotheque


def _chemin_enfant(dossier, kid):
    os.makedirs(dossier, exist_ok=True)
    return os.path.join(dossier, f"{kid}.json")


def _fichier_recompenses():
    kid = getattr(_local, "kid", None)
    if kid:
        return _chemin_enfant(bookmate.DOSSIER_RECOMPENSES_ENFANTS, kid)
    return _orig_fichier_recompenses()


def _fichier_progressions():
    kid = getattr(_local, "kid", None)
    if kid:
        return _chemin_enfant(bookmate.DOSSIER_PROGRESSIONS_ENFANTS, kid)
    return _orig_fichier_progressions()


def _fichier_bibliotheque():
    kid = getattr(_local, "kid", None)
    if kid:
        return _chemin_enfant(bookmate.DOSSIER_PROFILS_ENFANTS, kid)
    return _orig_fichier_bibliotheque()


bookmate.obtenir_fichier_recompenses_enfant = _fichier_recompenses
bookmate.obtenir_fichier_progressions_actif = _fichier_progressions
bookmate.obtenir_fichier_bibliotheque = _fichier_bibliotheque


@contextmanager
def as_kid(nom):
    precedent = getattr(_local, "kid", None)
    _local.kid = nom
    try:
        yield
    finally:
        _local.kid = precedent


def _reaper():
    while True:
        time.sleep(60)

        limite = time.time() - IDLE_SECONDS

        for sid, s in list(SESSIONS.items()):
            if s.status in ("done", "error") and s.touched < limite:
                SESSIONS.pop(sid, None)


# --------------------------------------------------
# Démarrage du serveur
# --------------------------------------------------

@asynccontextmanager
async def lifespan(app):

    threading.Thread(
        target=_reaper,
        daemon=True
    ).start()

    if os.environ.get("BOOKMATE_NO_REMINDERS") != "1":
        threading.Thread(
            target=bookmate.surveiller_rappels,
            daemon=True
        ).start()

    yield


app = FastAPI(
    title="BookMate AI",
    lifespan=lifespan
)


# --------------------------------------------------
# Modèles des requêtes
# --------------------------------------------------

class RunReq(BaseModel):
    fn: str
    inputs: list[str] = []
    strict: bool = True


class AnswerReq(BaseModel):
    text: str


class ChatReq(BaseModel):
    messages: list[dict]


# --------------------------------------------------
# Exécution des fonctions BookMate
# --------------------------------------------------

@app.post("/api/run")
def start_run(req: RunReq, x_kid_token: Optional[str] = Header(None)):

    if req.fn not in FONCTIONS or not hasattr(bookmate, req.fn):
        raise HTTPException(
            400,
            "Fonction inconnue"
        )

    kid = None

    if x_kid_token:
        kid = KID_TOKENS.get(x_kid_token)

        if not kid:
            raise HTTPException(401, "Session enfant expirée")

    s = Session(
        req.fn,
        req.inputs,
        req.strict,
        kid
    )

    SESSIONS[s.id] = s

    threading.Thread(
        target=s.run,
        daemon=True
    ).start()

    return {"id": s.id}


@app.get("/api/run/{sid}")
def poll_run(sid: str, after: int = 0):

    s = SESSIONS.get(sid)

    if not s:
        raise HTTPException(404, "Session expirée")

    with s.cv:
        s.touched = time.time()

        return {
            "events": s.events[after:],
            "next": len(s.events),
            "status": s.status
        }


@app.post("/api/run/{sid}/answer")
def answer_run(sid: str, req: AnswerReq):

    s = SESSIONS.get(sid)

    if not s:
        raise HTTPException(404, "Session expirée")

    s.answer(req.text)

    return {"ok": True}


@app.delete("/api/run/{sid}")
def close_run(sid: str):

    s = SESSIONS.get(sid)

    if s:
        s.close()

    return {"ok": True}


# --------------------------------------------------
# Chat libre
# --------------------------------------------------

@app.post("/api/chat")
def chat(req: ChatReq):

    msgs = [
        m for m in req.messages
        if str(m.get("text", "")).strip()
    ][-12:]

    if not msgs or msgs[-1].get("role") != "user":
        raise HTTPException(400, "Message manquant")

    passe = "\n".join(
        ("Lecteur" if m["role"] == "user" else "BookMate AI")
        + " : "
        + str(m["text"])[:1500]
        for m in msgs[:-1]
    )

    prompt = (
        f"Conversation précédente :\n{passe}\n\n"
        if passe else ""
    ) + (
        f"Message du lecteur : {str(msgs[-1]['text'])[:3000]}\n\n"
        "Réponds à ce dernier message en tenant compte de la conversation. "
        "Utilise du Markdown quand cela aide la lecture."
    )

    reponse = bookmate.ask_llm(prompt)

    ok = not reponse.lstrip().startswith(
        "Erreur de connexion avec Ollama"
    )

    return {
        "ok": ok,
        "text": reponse.strip()
    }


# --------------------------------------------------
# Lecture des données
# --------------------------------------------------

@app.get("/api/data")
def data():

    kids = [
        (c, l)
        for c, ls in bookmate.LIVRES_KIDS.items()
        for l in ls
    ]

    return {
        "model": bookmate.MODEL,

        "catalogue": {
            g: [
                {
                    "titre": t,
                    "auteur": a,
                    "humeur": h,
                    "longueur": lo
                }
                for (t, a, h, lo) in ls
            ]
            for g, ls in bookmate.LIVRES.items()
        },

        "kids_livres": [
            {
                "n": i,
                "titre": l[0],
                "auteur": l[1],
                "type": l[2],
                "categorie": c
            }
            for i, (c, l) in enumerate(kids, 1)
        ],

        "kids_personnages": [
            {
                "n": i,
                "titre": k,
                "personnages": v
            }
            for i, (k, v) in enumerate(
                bookmate.PERSONNAGES_KIDS.items(), 1
            )
        ],

        "kids_genres": list(bookmate.LIVRES_KIDS.keys())
    }


@app.get("/api/authors")
def authors():

    # Même liste, même ordre que recherche_auteur() : l'indice reste cohérent
    return bookmate.obtenir_auteurs()


@app.get("/api/library")
def library():
    return bookmate.charger_bibliotheque()




# --------------------------------------------------
# Espace grands : bibliothèque de PDF et outils RAG
# --------------------------------------------------

DOSSIER_PDF_GRANDS = HERE / "livres_generaux"
DOSSIER_PDF_GRANDS.mkdir(exist_ok=True)


def _pdf_grand_valide(fichier: str) -> Path:
    # Le nom doit correspondre à un PDF réellement présent dans le dossier.
    nom = Path(fichier).name
    if nom != fichier or not nom.lower().endswith(".pdf"):
        raise HTTPException(400, "Nom de PDF invalide.")
    chemin = DOSSIER_PDF_GRANDS / nom
    if not chemin.is_file():
        raise HTTPException(404, "PDF introuvable dans l'espace grands.")
    return chemin
def _info_pdf_grand(fichier, sections=False):
    chemin = _pdf_grand_valide(fichier)
    cle = ("grand", fichier, os.path.getmtime(chemin))
    info = PDF_INFOS.get(cle)

    if info and (info.get("sections") is not None or not sections):
        return info

    try:
        doc = bookmate.pymupdf.open(chemin)
    except Exception:
        raise HTTPException(500, "Impossible d'ouvrir ce livre.")

    try:
        if doc.page_count == 0:
            raise HTTPException(500, "Ce PDF ne contient aucune page.")

        info = {
            "pages": doc.page_count,
            "sections": bookmate.detecter_sections_pdf(doc) if sections else None
        }
    finally:
        doc.close()

    PDF_INFOS[cle] = info
    return info

def _indexer_pdf_grand(fichier: str, texte: str):
    """Ajoute uniquement ce PDF à la collection existante, sans la réinitialiser."""
    chunks = rag_generaux.decouper_texte(texte)
    if not chunks:
        raise HTTPException(400, "Aucun texte exploitable trouvé dans ce PDF.")

    client = rag_generaux.chromadb.PersistentClient(path="./chroma_generaux")
    try:
        collection = client.get_collection(name="livres_generaux")
    except Exception:
        collection = client.create_collection(
            name="livres_generaux",
            metadata={"hnsw:space": "cosine"}
        )

    embeddings = rag_generaux.MODELE_EMBEDDING.encode(
        chunks, show_progress_bar=False, normalize_embeddings=True
    )
    collection.upsert(
        ids=[f"{fichier}_{i}" for i in range(len(chunks))],
        documents=chunks,
        embeddings=embeddings.tolist(),
        metadatas=[{"livre": fichier, "chunk_id": i} for i in range(len(chunks))]
    )
    return len(chunks)


class PdfUploadReq(BaseModel):
    nom: str
    contenu_base64: str


class PdfResumeReq(BaseModel):
    fichier: str
    niveau: str = "moyen"


class PdfPassageReq(BaseModel):
    fichier: str
    passage: str


@app.get("/api/adult/pdfs")
def adult_pdfs():
    livres = []
    for chemin in sorted(DOSSIER_PDF_GRANDS.glob("*.pdf"), key=lambda p: p.name.casefold()):
        pages = 0
        try:
            doc = bookmate.pymupdf.open(chemin)
            pages = doc.page_count
            doc.close()
        except Exception:
            pass
        indexe = False
        try:
            client = rag_generaux.chromadb.PersistentClient(path="./chroma_generaux")
            collection = client.get_collection(name="livres_generaux")
            test = collection.get(
                where={"livre": chemin.name},
                limit=1,
                include=["metadatas"]
            )
            indexe = bool(test.get("ids"))
        except Exception:
            indexe = False
        livres.append({
            "fichier": chemin.name,
            "titre": chemin.stem.replace("_", " ").replace("-", " "),
            "pages": pages,
            "indexe": indexe
        })
    return livres

@app.get("/api/adult/pdf/sections")
def adult_pdf_sections(fichier: str):
    info = _info_pdf_grand(fichier, True)

    return {
        "fichier": fichier,
        "titre": Path(fichier).stem.replace("_", " ").replace("-", " "),
        "pages": info["pages"],
        "sections": [
            {
                **s,
                "total": s["fin"] - s["debut"] + 1
            }
            for s in info["sections"]
        ]
    }


@app.get("/api/adult/pdf/page")
def adult_pdf_page(
    fichier: str,
    section: str,
    page: int = 1
):
    chemin = _pdf_grand_valide(fichier)
    info = _info_pdf_grand(fichier, True)

    s = None
    for partie in info["sections"]:
        if partie["id"] == section:
            s = partie
            break

    if s is None:
        raise HTTPException(404, "Partie introuvable.")

    total = s["fin"] - s["debut"] + 1
    _page_valide(s, page)

    numero = s["debut"] + page - 1

    doc = bookmate.pymupdf.open(chemin)
    try:
        texte = doc[numero - 1].get_text()
    finally:
        doc.close()

    return {
        "fichier": fichier,
        "titre": Path(fichier).stem.replace("_", " ").replace("-", " "),
        "section": s["titre"],
        "numero": numero,
        "total_livre": info["pages"],
        "page": page,
        "total_section": total,
        "texte": texte,
        "premiere": page == 1,
        "derniere": page == total
    }


@app.get("/api/adult/pdf/image")
def adult_pdf_image(
    fichier: str,
    section: str,
    page: int
):
    chemin = _pdf_grand_valide(fichier)
    info = _info_pdf_grand(fichier, True)

    s = None
    for partie in info["sections"]:
        if partie["id"] == section:
            s = partie
            break

    if s is None:
        raise HTTPException(404, "Partie introuvable.")

    _page_valide(s, page)

    doc = bookmate.pymupdf.open(chemin)
    try:
        pix = doc[s["debut"] + page - 2].get_pixmap(
            matrix=bookmate.pymupdf.Matrix(1.5, 1.5)
        )
        png = pix.tobytes("png")
    finally:
        doc.close()

    return Response(
        content=png,
        media_type="image/png",
        headers={"Cache-Control": "private, max-age=300"}
    )


@app.post("/api/adult/pdfs/upload")
def adult_pdf_upload(req: PdfUploadReq):
    nom = Path(req.nom).name
    if nom != req.nom or not nom.lower().endswith(".pdf"):
        raise HTTPException(400, "Choisis un fichier PDF valide.")
    if len(nom) > 180:
        raise HTTPException(400, "Le nom du fichier est trop long.")
    try:
        contenu = base64.b64decode(req.contenu_base64, validate=True)
    except Exception:
        raise HTTPException(400, "Le fichier envoyé est invalide.")
    if not contenu.startswith(b"%PDF"):
        raise HTTPException(400, "Le fichier ne semble pas être un vrai PDF.")
    chemin = DOSSIER_PDF_GRANDS / nom
    if chemin.exists():
        raise HTTPException(409, "Un PDF portant ce nom existe déjà.")
    try:
        chemin.write_bytes(contenu)
        doc = bookmate.pymupdf.open(chemin)
        texte = "\n".join(page.get_text() for page in doc)
        pages = doc.page_count
        doc.close()
        if not texte.strip():
            chemin.unlink(missing_ok=True)
            raise HTTPException(400, "Ce PDF ne contient pas de texte sélectionnable.")
        nombre_chunks = _indexer_pdf_grand(nom, texte)
        return {"ok": True, "fichier": nom, "pages": pages, "chunks": nombre_chunks}
    except HTTPException:
        raise
    except Exception as e:
        chemin.unlink(missing_ok=True)
        raise HTTPException(500, f"Impossible de traiter ce PDF : {e}")


@app.post("/api/adult/pdfs/resume")
def adult_pdf_resume(req: PdfResumeReq):
    _pdf_grand_valide(req.fichier)
    niveaux = {
        "court": "environ 100 mots",
        "moyen": "environ 250 mots",
        "detaille": "environ 450 mots"
    }
    if req.niveau not in niveaux:
        raise HTTPException(400, "Niveau de résumé invalide.")
    passages = rag_generaux.recuperer_tous_passages(req.fichier)
    if not passages:
        raise HTTPException(409, "Ce PDF n'est pas encore indexé dans le RAG.")
    nombre = min(12, len(passages))
    indices = [
        round(i * (len(passages) - 1) / (nombre - 1))
        for i in range(nombre)
    ] if nombre > 1 else [0]
    contexte = "\n\n".join(passages[i]["texte"] for i in indices)
    prompt = f"""Tu es BookMate AI, un assistant littéraire.
Rédige un résumé du document « {Path(req.fichier).stem} ».
Longueur demandée : {niveaux[req.niveau]}.

Consignes :
- Présente les événements et idées importants dans l'ordre du document.
- Couvre les différentes parties disponibles.
- N'invente aucun événement, personnage ou détail.
- Si une information manque dans les passages, ne l'invente pas.
- Réponds en français clair avec un titre et des paragraphes.

PASSAGES RÉCUPÉRÉS PAR LE RAG :
{contexte}

RÉSUMÉ :
"""
    try:
        rep = bookmate.ollama.chat(
            model=bookmate.MODEL,
            messages=[{"role": "user", "content": prompt}],
            think=False,
            options={"num_predict": 1200}
        )
        return {"ok": True, "texte": rep["message"]["content"].strip()}
    except Exception as e:
        raise HTTPException(500, f"Erreur Ollama : {e}")


@app.post("/api/adult/pdfs/expliquer")
def adult_pdf_expliquer(req: PdfPassageReq):
    _pdf_grand_valide(req.fichier)
    passage = req.passage.strip()
    if not passage:
        raise HTTPException(400, "Colle un passage à expliquer.")
    if len(passage) > 12000:
        raise HTTPException(400, "Le passage est trop long (12 000 caractères maximum).")
    resultats = rag_generaux.rechercher_passages(
        passage, livre=req.fichier, nombre=5
    )
    passages_rag = resultats.get("documents", [[]])[0]
    contexte = "\n\n".join(passages_rag)
    prompt = f"""Tu es BookMate AI, un professeur de littérature.

PASSAGE ORIGINAL :
{passage}

PARTIE 1 — EXPLICATION DU PASSAGE
- Explique le sens général avec des mots simples.
- Explique le vocabulaire difficile présent dans le passage.
- Présente les idées et émotions exprimées.
- Reformule le passage simplement.
- N'ajoute aucun détail absent du passage.

PARTIE 2 — CONTEXTE DU DOCUMENT
Les passages suivants ont été retrouvés par le RAG dans le PDF « {req.fichier} » :
{contexte if contexte else "Aucun passage pertinent retrouvé."}

Explique comment ce contexte aide à comprendre le passage.
Si le contexte ne correspond pas ou est insuffisant, dis-le clairement.
Distingue les informations du passage et celles du document.
N'invente aucun événement ni aucune citation.
Réponds en français simple avec des titres.
"""
    try:
        rep = bookmate.ollama.chat(
            model=bookmate.MODEL,
            messages=[{"role": "user", "content": prompt}],
            think=False,
            options={"num_predict": 1400}
        )
        return {
            "ok": True,
            "texte": rep["message"]["content"].strip(),
            "passages_utilises": len(passages_rag)
        }
    except Exception as e:
        raise HTTPException(500, f"Erreur Ollama : {e}")


@app.get("/api/kids/progress")
def kids_progress():
    return bookmate.charger_progression_kids()


# --------------------------------------------------
# BookMate Kids : bibliothèque personnelle (un fichier par profil)
# --------------------------------------------------

class KidBookReq(BaseModel):
    titre: str
    auteur: str
    genre: str


class KidBookEditReq(BaseModel):
    titre_actuel: str
    titre: str
    auteur: str
    genre: str


def _kid_book_fields(req):
    titre = req.titre.strip()
    auteur = req.auteur.strip()
    genre = req.genre.strip()
    if not titre or not auteur or not genre:
        raise HTTPException(400, "Remplis le titre, l'auteur et le genre.")
    return titre, auteur, genre


@app.get("/api/kids/library")
def kids_library(x_kid_token: Optional[str] = Header(None)):
    nom = _enfant(x_kid_token)
    with as_kid(nom):
        return bookmate.charger_bibliotheque()


@app.post("/api/kids/library")
def kids_library_add(req: KidBookReq, x_kid_token: Optional[str] = Header(None)):
    nom = _enfant(x_kid_token)
    titre, auteur, genre = _kid_book_fields(req)
    with as_kid(nom):
        livres = bookmate.charger_bibliotheque()
        doublon = any(
            str(b.get("titre", "")).strip().casefold() == titre.casefold()
            and str(b.get("auteur", "")).strip().casefold() == auteur.casefold()
            for b in livres
        )
        if doublon:
            raise HTTPException(409, "Ce livre existe déjà dans ta bibliothèque.")
        livres.append({"titre": titre, "auteur": auteur, "genre": genre, "statut": "À lire", "note": 0})
        if not bookmate.sauvegarder_bibliotheque(livres):
            raise HTTPException(500, "Impossible d'enregistrer le livre.")
        return livres


@app.put("/api/kids/library/{index}")
def kids_library_edit(index: int, req: KidBookEditReq, x_kid_token: Optional[str] = Header(None)):
    nom = _enfant(x_kid_token)
    titre, auteur, genre = _kid_book_fields(req)
    with as_kid(nom):
        livres = bookmate.charger_bibliotheque()
        if not 0 <= index < len(livres) or livres[index].get("titre") != req.titre_actuel:
            raise HTTPException(409, "La bibliothèque a changé. Recharge la page.")
        doublon = any(
            i != index
            and str(b.get("titre", "")).strip().casefold() == titre.casefold()
            and str(b.get("auteur", "")).strip().casefold() == auteur.casefold()
            for i, b in enumerate(livres)
        )
        if doublon:
            raise HTTPException(409, "Ce livre existe déjà dans ta bibliothèque.")
        livres[index]["titre"] = titre
        livres[index]["auteur"] = auteur
        livres[index]["genre"] = genre
        if not bookmate.sauvegarder_bibliotheque(livres):
            raise HTTPException(500, "Impossible de modifier le livre.")
        return livres


@app.delete("/api/kids/library/{index}")
def kids_library_delete(index: int, x_kid_token: Optional[str] = Header(None)):
    nom = _enfant(x_kid_token)
    with as_kid(nom):
        livres = bookmate.charger_bibliotheque()
        if not 0 <= index < len(livres):
            raise HTTPException(404, "Livre introuvable dans ta bibliothèque.")
        livres.pop(index)
        if not bookmate.sauvegarder_bibliotheque(livres):
            raise HTTPException(500, "Impossible de supprimer le livre.")
        return livres


# --------------------------------------------------
# Rappels
# --------------------------------------------------

@app.get("/api/reminders")
def reminders():

    try:
        with open(
            bookmate.FICHIER_RAPPELS,
            "r",
            encoding="utf-8"
        ) as f:

            return json.load(f).get("utilisateurs", [])

    except (OSError, json.JSONDecodeError):
        return []


@app.get("/api/health")
def health():

    try:
        r = bookmate.ollama.list()

        return {
            "ollama": True,
            "model": bookmate.MODEL,
            "model_ok": bookmate.MODEL in str(r)
        }

    except Exception as e:

        return {
            "ollama": False,
            "model": bookmate.MODEL,
            "model_ok": False,
            "detail": str(e)
        }


# --------------------------------------------------
# Modification d'un livre de la bibliothèque
# --------------------------------------------------

class EditReq(BaseModel):
    index: int
    titre_actuel: str
    titre: str
    auteur: str
    genre: str


@app.post("/api/library/edit")
def library_edit(req: EditReq):

    titre = req.titre.strip()
    auteur = req.auteur.strip()
    genre = req.genre.strip()

    if not titre or not auteur or not genre:
        raise HTTPException(400, "Veuillez remplir tous les champs.")

    bibliotheque = bookmate.charger_bibliotheque()

    i = req.index

    # Même garde que l'interface : on vérifie que l'index vise bien le bon livre
    if not 0 <= i < len(bibliotheque) or bibliotheque[i].get("titre") != req.titre_actuel:
        raise HTTPException(409, "La bibliothèque a changé, recharge la page.")

    doublon = any(
        j != i
        and l.get("titre", "").strip().casefold() == titre.casefold()
        and l.get("auteur", "").strip().casefold() == auteur.casefold()
        for j, l in enumerate(bibliotheque)
    )

    if doublon:
        raise HTTPException(409, "Ce livre existe déjà dans votre bibliothèque.")

    # Le statut, la note et les autres champs sont conservés tels quels
    bibliotheque[i]["titre"] = titre
    bibliotheque[i]["auteur"] = auteur
    bibliotheque[i]["genre"] = genre

    if not bookmate.sauvegarder_bibliotheque(bibliotheque):
        raise HTTPException(500, "Erreur lors de l'enregistrement du livre.")

    return {"ok": True, "msg": "Livre modifié avec succès !"}


# --------------------------------------------------
# BookMate Kids : profils, PIN (mêmes fichiers que la console)
# --------------------------------------------------

KID_TOKENS = {}          # jeton de session -> nom de l'enfant
KID_FAILS = {}           # nom -> [échecs, verrouillé jusqu'à]
KID_LOCK = threading.Lock()
PIN_ESSAIS = 3
PIN_PAUSE = 30           # secondes de pause après 3 PIN faux
CARS_INTERDITS = set('\\/:*?"<>|')

ADULT_TOKENS = {}       # token -> nom du profil adulte
ADULT_FAILS = {}        # nom -> [échecs, verrouillage]
ADULT_LOCK = threading.Lock()


def _noms_profils_adultes():
    os.makedirs(bookmate.DOSSIER_PROFILS_ADULTES, exist_ok=True)

    return [
        f[:-5]
        for f in os.listdir(bookmate.DOSSIER_PROFILS_ADULTES)
        if f.endswith(".json") and f != "codes_profils.json"
    ]


def _charger_codes_adultes():
    chemin = os.path.join(
        bookmate.DOSSIER_PROFILS_ADULTES,
        "codes_profils.json"
    )
    try:
        with open(chemin, "r", encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return {}


def _sauver_codes_adultes(codes):
    os.makedirs(bookmate.DOSSIER_PROFILS_ADULTES, exist_ok=True)
    chemin = os.path.join(
        bookmate.DOSSIER_PROFILS_ADULTES,
        "codes_profils.json"
    )
    with open(chemin, "w", encoding="utf-8") as f:
        json.dump(codes, f, ensure_ascii=False, indent=4)


def _hash_pin_adulte(pin):
    return hashlib.sha256(pin.encode()).hexdigest()


def _pin_adulte_valide(pin):
    return isinstance(pin, str) and len(pin) == 4 and pin.isdigit()


def _ouvrir_session_adulte(nom):
    token = secrets.token_urlsafe(32)
    ADULT_TOKENS[token] = nom
    return token


def _adulte(token):
    nom = ADULT_TOKENS.get(token or "")
    if not nom:
        raise HTTPException(401, "Session adulte expirée.")
    return nom


def _dossier_profils():
    os.makedirs(bookmate.DOSSIER_PROFILS_ENFANTS, exist_ok=True)
    return bookmate.DOSSIER_PROFILS_ENFANTS


def _fichier_codes():
    return os.path.join(_dossier_profils(), "codes_profils.json")


def _charger_codes():
    try:
        with open(_fichier_codes(), "r", encoding="utf-8") as f:
            codes = json.load(f)
        return codes if isinstance(codes, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def _sauver_codes(codes):
    with open(_fichier_codes(), "w", encoding="utf-8") as f:
        json.dump(codes, f, ensure_ascii=False, indent=4)


def _hash_pin(pin):
    return hashlib.sha256(pin.encode()).hexdigest()


def _noms_profils():
    return sorted(
        (
            f[:-5]
            for f in os.listdir(_dossier_profils())
            if f.endswith(".json") and f != "codes_profils.json"
        ),
        key=str.casefold
    )


def _pin_valide(pin):
    return isinstance(pin, str) and pin.isdigit() and len(pin) == 4 and pin.isascii()


def _ouvrir_session(nom):
    jeton = secrets.token_urlsafe(24)
    KID_TOKENS[jeton] = nom
    return jeton


def _enfant(token):
    nom = KID_TOKENS.get(token or "")

    if not nom:
        raise HTTPException(401, "Session enfant expirée")

    return nom


def _compagnon(cle):
    cle = str(cle or "").strip()
    c = bookmate.COMPAGNONS_KIDS.get(cle)
    return {"id": cle, "nom": c["nom"], "emoji": c["emoji"]} if c else None


def _recompenses(nom):
    with as_kid(nom):
        return bookmate.charger_recompenses_enfant()


def _profil_public(nom, rec):
    return {
        "nom": nom,
        "compagnon": _compagnon(rec.get("personnage")),
        "etoiles": rec.get("etoiles", 0),
        "badges": rec.get("badges", []),
        "livres_termines": rec.get("livres_termines", []),
        "quiz_termines": rec.get("quiz_termines", 0),
    }


class ProfilReq(BaseModel):
    nom: str
    pin: Optional[str] = None
class ProfilAdulteReq(BaseModel):
    nom: str
    pin: str = ""


class ProfilAdulteSelectReq(BaseModel):
    nom: str
    pin: str


@app.get("/api/kids/profiles")
def kids_profiles():

    codes = _charger_codes()
    reponse = []

    for nom in _noms_profils():
        compagnon = None

        try:
            with open(
                os.path.join(bookmate.DOSSIER_RECOMPENSES_ENFANTS, nom + ".json"),
                "r", encoding="utf-8"
            ) as f:
                compagnon = _compagnon(json.load(f).get("personnage"))
        except (OSError, json.JSONDecodeError, AttributeError):
            pass

        reponse.append({
            "nom": nom,
            "pin": nom in codes,
            "emoji": compagnon["emoji"] if compagnon else None
        })

    return reponse


@app.post("/api/kids/profiles")
def kids_create_profile(req: ProfilReq):

    nom = req.nom.strip()

    if not nom:
        raise HTTPException(400, "Le nom ne peut pas être vide.")

    if len(nom) > 20:
        raise HTTPException(400, "Le nom est trop long (20 lettres maximum).")

    if any(c in CARS_INTERDITS for c in nom) or nom in (".", "..") or nom.casefold() == "codes_profils":
        raise HTTPException(400, "Nom invalide.")

    if not _pin_valide(req.pin):
        raise HTTPException(400, "Le PIN doit contenir exactement 4 chiffres.")

    with KID_LOCK:
        if any(n.casefold() == nom.casefold() for n in _noms_profils()):
            raise HTTPException(409, "Ce profil existe déjà.")

        chemin = os.path.join(_dossier_profils(), nom + ".json")

        try:
            with open(chemin, "w", encoding="utf-8") as f:
                json.dump([], f, ensure_ascii=False, indent=4)
        except OSError as e:
            raise HTTPException(500, f"Erreur : {e}")

        codes = _charger_codes()
        codes[nom] = _hash_pin(req.pin)
        _sauver_codes(codes)

    return {"token": _ouvrir_session(nom), "nom": nom}


@app.post("/api/kids/login")
def kids_login(req: ProfilReq):

    nom = req.nom

    if nom not in _noms_profils():
        raise HTTPException(404, "Profil introuvable.")

    with KID_LOCK:
        codes = _charger_codes()

        # Premier accès : le PIN doit d'abord être créé (comme en console)
        if nom not in codes:
            return {"needs_pin": True}

        echecs = KID_FAILS.get(nom, [0, 0])
        attente = int(echecs[1] - time.time())

        if attente > 0:
            raise HTTPException(429, f"Trop d'essais. Réessaie dans {attente} secondes.")

        if _pin_valide(req.pin) and secrets.compare_digest(_hash_pin(req.pin), str(codes[nom])):
            KID_FAILS.pop(nom, None)
            return {"token": _ouvrir_session(nom), "nom": nom}

        echecs[0] += 1

        if echecs[0] >= PIN_ESSAIS:
            echecs = [0, time.time() + PIN_PAUSE]
            KID_FAILS[nom] = echecs
            raise HTTPException(429, f"Trop d'essais. Réessaie dans {PIN_PAUSE} secondes.")

        KID_FAILS[nom] = echecs

    raise HTTPException(401, f"PIN incorrect. Il te reste {PIN_ESSAIS - echecs[0]} essai(s).")


@app.post("/api/kids/pin")
def kids_create_pin(req: ProfilReq):

    nom = req.nom

    if nom not in _noms_profils():
        raise HTTPException(404, "Profil introuvable.")

    if not _pin_valide(req.pin):
        raise HTTPException(400, "Le PIN doit contenir exactement 4 chiffres.")

    with KID_LOCK:
        codes = _charger_codes()

        if nom in codes:
            raise HTTPException(409, "Ce profil a déjà un PIN.")

        codes[nom] = _hash_pin(req.pin)
        _sauver_codes(codes)

    return {"token": _ouvrir_session(nom), "nom": nom}

@app.get("/api/adult/profiles")
def adult_profiles():
    return [
        {"nom": nom}
        for nom in _noms_profils_adultes()
    ]


@app.post("/api/adult/profiles")
def adult_create_profile(req: ProfilAdulteReq):
    nom = req.nom.strip()

    if not nom or len(nom) > 20:
        raise HTTPException(400, "Nom invalide (20 caractères maximum).")

    if any(c in CARS_INTERDITS for c in nom) or nom in (".", "..") or nom.casefold() == "codes_profils":
        raise HTTPException(400, "Nom invalide.")

    if not _pin_adulte_valide(req.pin):
        raise HTTPException(400, "Le PIN doit contenir exactement 4 chiffres.")

    with ADULT_LOCK:
        if any(n.casefold() == nom.casefold() for n in _noms_profils_adultes()):
            raise HTTPException(409, "Ce profil existe déjà.")

        chemin = os.path.join(
            bookmate.DOSSIER_PROFILS_ADULTES,
            nom + ".json"
        )

        with open(chemin, "w", encoding="utf-8") as f:
            json.dump([], f, ensure_ascii=False, indent=4)

        codes = _charger_codes_adultes()
        codes[nom] = _hash_pin_adulte(req.pin)
        _sauver_codes_adultes(codes)

        token = _ouvrir_session_adulte(nom)

    return {"token": token, "nom": nom}


@app.post("/api/adult/profiles/select")
def adult_select_profile(req: ProfilAdulteSelectReq):
    nom = req.nom.strip()

    if nom not in _noms_profils_adultes():
        raise HTTPException(404, "Profil introuvable.")

    with ADULT_LOCK:
        echecs = ADULT_FAILS.get(nom, [0, 0])
        attente = int(echecs[1] - time.time())

        if attente > 0:
            raise HTTPException(429, f"Réessaie dans {attente} secondes.")

        codes = _charger_codes_adultes()
        empreinte = codes.get(nom)

        if not empreinte or not secrets.compare_digest(
            _hash_pin_adulte(req.pin), str(empreinte)
        ):
            echecs[0] += 1

            if echecs[0] >= PIN_ESSAIS:
                ADULT_FAILS[nom] = [0, time.time() + PIN_PAUSE]
                raise HTTPException(429, "Trop d'essais. Réessaie dans 30 secondes.")

            ADULT_FAILS[nom] = echecs
            raise HTTPException(401, "PIN incorrect.")

        ADULT_FAILS.pop(nom, None)
        token = _ouvrir_session_adulte(nom)

    return {"token": token, "nom": nom}


@app.delete("/api/adult/session")
def adult_logout(x_adult_token: Optional[str] = Header(None)):
    ADULT_TOKENS.pop(x_adult_token or "", None)
    return {"ok": True}


@app.delete("/api/kids/session")
def kids_logout(x_kid_token: Optional[str] = Header(None)):
    KID_TOKENS.pop(x_kid_token or "", None)
    return {"ok": True}


# --------------------------------------------------
# BookMate Kids : espace personnel et compagnon
# --------------------------------------------------

@app.get("/api/kids/me")
def kids_me(x_kid_token: Optional[str] = Header(None)):
    nom = _enfant(x_kid_token)
    with as_kid(nom):
        progressions = bookmate.charger_progressions()
        recompenses = bookmate.charger_recompenses_enfant()
    profil = _profil_public(nom, recompenses)
    pages_lues = 0
    livre_recent = None
    for cle, infos in progressions.items():
        if not isinstance(infos, dict):
            continue
        page = infos.get("derniere_page", 1)
        if isinstance(page, int) and page > 0:
            pages_lues += page
            livre_recent = cle.split("::", 1)[0]
    profil["pages_lues"] = pages_lues
    profil["livre_recent"] = livre_recent
    profil["niveau_compagnon"] = min(5, pages_lues // 5)
    return profil


@app.get("/api/kids/companions")
def kids_companions():
    return [
        {"id": k, "nom": v["nom"], "emoji": v["emoji"]}
        for k, v in sorted(bookmate.COMPAGNONS_KIDS.items(), key=lambda kv: int(kv[0]))
    ]


class CompagnonReq(BaseModel):
    id: str


@app.post("/api/kids/companion")
def kids_choose_companion(req: CompagnonReq, x_kid_token: Optional[str] = Header(None)):
    nom = _enfant(x_kid_token)

    if req.id not in bookmate.COMPAGNONS_KIDS:
        raise HTTPException(400, "Compagnon inconnu.")

    with as_kid(nom):
        rec = bookmate.charger_recompenses_enfant()

        # Le compagnon peut être changé à tout moment. Le contexte as_kid(nom)
        # garantit que seul le profil connecté est modifié.
        # Sauvegarde existante, inchangée : clé "personnage" = numéro du compagnon
        rec["personnage"] = req.id

        if not bookmate.sauvegarder_recompenses_enfant(rec):
            raise HTTPException(500, "Impossible d'enregistrer ton compagnon.")

    return _profil_public(nom, _recompenses(nom))


# --------------------------------------------------
# BookMate Kids : lecture des livres PDF (dossier livres_enfants)
# --------------------------------------------------

PDF_INFOS = {}           # (fichier, date de modification) -> {"pages", "sections"}


def _fichiers_pdf():
    dossier = bookmate.DOSSIER_LIVRES_KIDS
    os.makedirs(dossier, exist_ok=True)

    return sorted(
        f for f in os.listdir(dossier)
        if f.lower().endswith(".pdf") and os.path.isfile(os.path.join(dossier, f))
    )


def _chemin_pdf(fichier):
    # On n'accepte que les noms réellement présents dans le dossier
    if fichier not in _fichiers_pdf():
        raise HTTPException(404, "Livre introuvable.")

    return os.path.join(bookmate.DOSSIER_LIVRES_KIDS, fichier)


def _titre_pdf(fichier):
    return os.path.splitext(fichier)[0].replace("-", " ").replace("_", " ").title()


def _info_pdf(fichier, sections=False):
    chemin = _chemin_pdf(fichier)
    cle = (fichier, os.path.getmtime(chemin))
    info = PDF_INFOS.get(cle)

    if info and (info.get("sections") is not None or not sections):
        return info

    try:
        doc = bookmate.pymupdf.open(chemin)
    except Exception:
        raise HTTPException(500, "Impossible d'ouvrir ce livre.")

    try:
        if doc.page_count == 0:
            raise HTTPException(500, "Ce PDF ne contient aucune page.")

        info = {
            "pages": doc.page_count,
            "sections": bookmate.detecter_sections_pdf(doc) if sections else None
        }
    finally:
        doc.close()

    PDF_INFOS[cle] = info
    return info


def _section(fichier, section_id):
    for s in _info_pdf(fichier, True)["sections"]:
        if s["id"] == section_id:
            return s

    raise HTTPException(404, "Partie introuvable.")


def _livre_termine(rec, fichier):
    termines = [str(t).casefold() for t in rec.get("livres_termines", [])]
    return _titre_pdf(fichier).casefold() in termines


@app.get("/api/kids/pdf/books")
def kids_pdf_books(x_kid_token: Optional[str] = Header(None)):
    nom = _enfant(x_kid_token)
    rec = _recompenses(nom)

    return [
        {
            "fichier": f,
            "titre": _titre_pdf(f),
            "pages": _info_pdf(f)["pages"],
            "termine": _livre_termine(rec, f)
        }
        for f in _fichiers_pdf()
    ]


@app.get("/api/kids/pdf/sections")
def kids_pdf_sections(fichier: str, x_kid_token: Optional[str] = Header(None)):
    nom = _enfant(x_kid_token)
    info = _info_pdf(fichier, True)
    stem = os.path.splitext(fichier)[0]

    with as_kid(nom):
        progressions = bookmate.charger_progressions()
        rec = bookmate.charger_recompenses_enfant()

    faites = rec.get("sections_terminees", {}).get(stem.casefold(), [])

    return {
        "fichier": fichier,
        "titre": _titre_pdf(fichier),
        "pages": info["pages"],
        "termine": _livre_termine(rec, fichier),
        "sections": [
            {
                **s,
                "total": s["fin"] - s["debut"] + 1,
                "derniere_page": (progressions.get(f"{stem}::{s['id']}") or {}).get("derniere_page"),
                "terminee": s["id"] in faites
            }
            for s in info["sections"]
        ]
    }


def _page_valide(s, page):
    total = s["fin"] - s["debut"] + 1

    if not isinstance(page, int) or not 1 <= page <= total:
        raise HTTPException(400, "Numéro de page invalide.")

    return total


@app.get("/api/kids/pdf/page")
def kids_pdf_page(
    fichier: str,
    section: str,
    page: Optional[int] = None,
    x_kid_token: Optional[str] = Header(None)
):
    nom = _enfant(x_kid_token)
    chemin = _chemin_pdf(fichier)
    info = _info_pdf(fichier, True)
    s = _section(fichier, section)
    stem = os.path.splitext(fichier)[0]
    total = s["fin"] - s["debut"] + 1

    # Reprise : même logique que la console (dernière page sauvegardée,
    # ou retour au début si le livre est déjà terminé)
    if page is None:
        with as_kid(nom):
            progressions = bookmate.charger_progressions()
            rec = bookmate.charger_recompenses_enfant()

        page = (progressions.get(f"{stem}::{section}") or {}).get("derniere_page", 1)

        if _livre_termine(rec, fichier) or not isinstance(page, int) or not 1 <= page <= total:
            page = 1

    _page_valide(s, page)
    numero = s["debut"] + page - 1

    doc = bookmate.pymupdf.open(chemin)

    try:
        texte = doc[numero - 1].get_text()
    finally:
        doc.close()

    return {
        "fichier": fichier,
        "titre": _titre_pdf(fichier),
        "section": s["titre"],
        "numero": numero,
        "total_livre": info["pages"],
        "page": page,
        "total_section": total,
        "texte": texte,
        "premiere": page == 1,
        "derniere": page == total
    }


@app.get("/api/kids/pdf/image")
def kids_pdf_image(
    fichier: str,
    section: str,
    page: int,
    x_kid_token: Optional[str] = Header(None)
):
    _enfant(x_kid_token)
    chemin = _chemin_pdf(fichier)
    s = _section(fichier, section)
    _page_valide(s, page)

    doc = bookmate.pymupdf.open(chemin)

    try:
        pix = doc[s["debut"] + page - 2].get_pixmap(
            matrix=bookmate.pymupdf.Matrix(1.5, 1.5)
        )
        png = pix.tobytes("png")
    finally:
        doc.close()

    return Response(
        content=png,
        media_type="image/png",
        headers={"Cache-Control": "private, max-age=300"}
    )


class PdfStartReq(BaseModel):
    fichier: str


@app.post("/api/kids/pdf/start")
def kids_pdf_start(req: PdfStartReq, x_kid_token: Optional[str] = Header(None)):
    nom = _enfant(x_kid_token)
    _chemin_pdf(req.fichier)

    # Comme la console : le livre passe « En cours » dans la bibliothèque de l'enfant
    with as_kid(nom):
        bookmate.modifier_statut_livre_kids(
            os.path.splitext(req.fichier)[0], "En cours"
        )

    return {"ok": True}


class PdfProgressReq(BaseModel):
    fichier: str
    section: str
    page: int


@app.post("/api/kids/pdf/progress")
def kids_pdf_progress(req: PdfProgressReq, x_kid_token: Optional[str] = Header(None)):
    nom = _enfant(x_kid_token)
    info = _info_pdf(req.fichier, True)
    s = _section(req.fichier, req.section)
    total = _page_valide(s, req.page)
    stem = os.path.splitext(req.fichier)[0]

    with as_kid(nom):
        avant = bookmate.charger_recompenses_enfant()
        etoiles_avant = avant.get("etoiles", 0)
        badges_avant = list(avant.get("badges", []))
        livres_avant = len(avant.get("livres_termines", []))

        # Sauvegarde de la progression : même clé et même fonction que la console
        bookmate.sauvegarder_progression(f"{stem}::{s['id']}", req.page, total)

        # Dernière page de la partie : même récompense que la console
        if req.page == total:
            bookmate.enregistrer_section_terminee_kids(
                stem, s["id"], len(info["sections"])
            )

        apres = bookmate.charger_recompenses_enfant()

    return {
        "ok": True,
        "etoiles": apres.get("etoiles", 0) - etoiles_avant,
        "livre_termine": len(apres.get("livres_termines", [])) > livres_avant,
        "badges": [b for b in apres.get("badges", []) if b not in badges_avant]
    }


# --------------------------------------------------
# Interface web
# --------------------------------------------------

app.mount(
    "/",
    StaticFiles(
        directory=str(HERE / "web"),
        html=True
    ),
    name="web"
)


if __name__ == "__main__":

    import uvicorn

    port = int(
        os.environ.get("BOOKMATE_PORT", "8000")
    )

    threading.Timer(
        1.5,
        lambda: webbrowser.open(
            f"http://127.0.0.1:{port}"
        )
    ).start()

    print(
        f"BookMate AI : http://127.0.0.1:{port} (Ctrl+C pour arrêter)"
    )

    uvicorn.run(
        app,
        host="127.0.0.1",
        port=port,
        log_level="warning"
    )
