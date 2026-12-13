
import os
import pymupdf

from sentence_transformers import SentenceTransformer
import chromadb
import re
import unicodedata
DOSSIER_LIVRES_KIDS = "livres_enfants"

MODELE_EMBEDDING = SentenceTransformer(
    "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
)


def decouper_texte(texte, taille=1000, chevauchement=150):#chunk_overlap=150

    # Nettoyer le texte
    texte = texte.replace("\r", "\n")
    texte = re.sub(r"\n+", "\n", texte)

    paragraphes = [
        p.strip()
        for p in texte.split("\n")
        if p.strip()
    ]

    chunks = []
    morceau_actuel = ""

    for paragraphe in paragraphes:

        # Si le paragraphe est trop long, le découper
        if len(paragraphe) > taille:

            if morceau_actuel:
                chunks.append(morceau_actuel.strip())
                morceau_actuel = ""

            debut = 0

            while debut < len(paragraphe):
                fin = debut + taille

                # Essayer de couper à la fin d'une phrase
                if fin < len(paragraphe):
                    position = paragraphe.rfind(".", debut, fin)

                    if position > debut:
                        fin = position + 1

                chunks.append(paragraphe[debut:fin].strip())

                debut = max(fin - chevauchement, debut + 1)

            continue

        # Ajouter le paragraphe au chunk actuel
        if len(morceau_actuel) + len(paragraphe) + 1 <= taille:

            morceau_actuel += paragraphe + "\n"

        else:

            if morceau_actuel:
                chunks.append(morceau_actuel.strip())

            # Conserver une partie du contexte précédent
            morceaux = morceau_actuel.strip().split()

            contexte = ""
            if morceaux:
                contexte = " ".join(morceaux)[-chevauchement:]

            morceau_actuel = contexte + "\n" + paragraphe + "\n"

    if morceau_actuel.strip():
        chunks.append(morceau_actuel.strip())

    return chunks

def nettoyer_texte(texte):
    import re
    import unicodedata

    # Normaliser les caractères
    texte = unicodedata.normalize("NFKC", texte)

    # Supprimer les caractères invisibles et espaces spéciaux
    texte = texte.replace("\xa0", " ")
    texte = texte.replace("\u200b", "")

    # Supprimer les espaces inutiles
    texte = re.sub(r"[ \t]+", " ", texte)

    # Supprimer les lignes contenant uniquement un numéro de page
    lignes = texte.splitlines()
    lignes_propres = []

    for ligne in lignes:
        ligne = ligne.strip()

        if not ligne:
            continue

        if re.fullmatch(r"(page\s*)?\d+", ligne, re.IGNORECASE):
            continue

        lignes_propres.append(ligne)

    texte = "\n".join(lignes_propres)

    # Corriger les espaces avant la ponctuation
    texte = re.sub(r"\s+([,.;:!?])", r"\1", texte)

    return texte.strip()




def charger_pdfs():
    documents = []

    for fichier in os.listdir(DOSSIER_LIVRES_KIDS):

        if fichier.lower().endswith(".pdf"):
            chemin = os.path.join(DOSSIER_LIVRES_KIDS, fichier)

            document = pymupdf.open(chemin)
            texte = ""

            for page in document:
                texte += page.get_text("text") + "\n"

            document.close()

            # Nettoyage automatique
            texte = nettoyer_texte(texte)

            if not texte:
                print("PDF vide ou sans texte :", fichier)
                continue

            # Chunking après nettoyage
            chunks = decouper_texte(texte)

            for i, chunk in enumerate(chunks):
                documents.append({
                    "texte": chunk,
                    "livre": fichier,
                    "chunk_id": i
                })

            print(f"{fichier} : {len(chunks)} chunks créés")

    print("\nTotal des chunks :", len(documents))

    return documents

def creer_embeddings(documents):
    textes = [doc["texte"] for doc in documents]

    embeddings = MODELE_EMBEDDING.encode(textes)

    print("Nombre d'embeddings :", len(embeddings))
    print("Dimension d'un embedding :", len(embeddings[0]))

    return embeddings

def sauvegarder_chromadb(documents, embeddings):

    client = chromadb.PersistentClient(
        path="./chroma_kids"
    )
    try:
        client.delete_collection(name="livres_enfants")
    except Exception:
        pass
    collection = client.create_collection(
        name="livres_enfants"
    )

    # Enregistrer les nouveaux passages
    collection.upsert(
        ids=[f"{doc['livre']}_{doc['chunk_id']}" for doc in documents],
        documents=[doc["texte"] for doc in documents],
        embeddings=embeddings.tolist(),
        metadatas=[
            {
                "livre": doc["livre"],
                "chunk_id": doc["chunk_id"]
            }
            for doc in documents
        ]
    )

    print("Passages enregistrés dans ChromaDB :", collection.count())
def indexer_livres_kids():

    print("\n===== INDEXATION DES LIVRES KIDS =====")

    documents = charger_pdfs()

    if not documents:
        print("Aucun PDF trouvé.")
        return

    embeddings = creer_embeddings(documents)

    sauvegarder_chromadb(documents, embeddings)

    print("\nIndexation terminée avec succès !")

def normaliser_texte(texte):
    texte = texte.lower()

    texte = unicodedata.normalize("NFD", texte)
    texte = "".join(
        c for c in texte
        if unicodedata.category(c) != "Mn"
    )

    return re.findall(r"\b\w+\b", texte)






def rechercher_passages(question, livre=None, nombre=5):#top_k=5

    print("\n===== RECHERCHE RAG =====")

    client = chromadb.PersistentClient(path="./chroma_kids")
    collection = client.get_collection(name="livres_enfants")

    if collection.count() == 0:
        print("Aucun document dans ChromaDB.")
        return {"documents": [[]]}

    filtres = None

    if livre:
        # Utiliser uniquement le nom du fichier
        livre = os.path.basename(livre)
        filtres = {"livre": livre}

        print("Livre sélectionné :", livre)

        # Vérifier que ce livre existe dans la collection
        documents_livre = collection.get(
            where=filtres,
            include=["metadatas"]
        )

        nombre_documents = len(documents_livre["metadatas"])

        print("Documents trouvés pour ce livre :", nombre_documents)

        if nombre_documents == 0:
            print("ERREUR : Aucun document ne correspond à ce livre.")
            return {"documents": [[]]}

    else:
        nombre_documents = collection.count()

    nombre_recherche = min(nombre, nombre_documents)

    vecteur_question = MODELE_EMBEDDING.encode(
        [question]
    ).tolist()

    resultats = collection.query(
        query_embeddings=vecteur_question,
        n_results=nombre_recherche,
        where=filtres,
        include=["documents", "metadatas", "distances"]
    )

    passages = resultats["documents"][0] if resultats["documents"] else []

    print("\nNombre de passages récupérés :", len(passages))

    for i, passage in enumerate(passages, 1):
        print(f"\nPassage {i} :")
        print(passage)

    return {"documents": [passages]}



def tester_indexation_kids():

    client = chromadb.PersistentClient(path="./chroma_kids")
    collection = client.get_collection(name="livres_enfants")

    donnees = collection.get(
        include=["documents", "metadatas"]
    )

    print("\n===== TEST INDEXATION =====")
    print("Total des passages :", len(donnees["ids"]))

    livres = {}

    for metadata in donnees["metadatas"]:
        nom = metadata.get("livre", "Inconnu")
        livres[nom] = livres.get(nom, 0) + 1

    for nom, total in livres.items():
        print(f"{nom} : {total} passages")






if __name__ == "__main__":
    tester_indexation_kids()