
import os
import pymupdf
import chromadb
from sentence_transformers import SentenceTransformer
import ollama
MODEL = "gemma4:e2b"
MODELE_EMBEDDING = SentenceTransformer(
    "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
)



def reformuler_question(question):
    prompt = f"""
Tu es un assistant spécialisé dans la recherche documentaire.

Transforme la question en une requête de recherche précise
pour retrouver la réponse dans un livre.

Règles :
- Garde le sens exact de la question.
- Identifie les personnages, les événements et les lieux importants.
- Recherche les causes et les origines si la question demande pourquoi.
- Recherche les motivations si elle demande pourquoi un personnage agit.
- Recherche les conséquences si elle demande ce qui se passe ensuite.
- Recherche les explications et les événements liés à la question.
- Conserve les informations importantes de la question.
- Ne transforme pas une question complète en quelques mots-clés.
- N'ajoute pas de thèmes qui ne sont pas nécessaires.
- Ne réponds pas à la question.
- Donne une requête de recherche complète et précise sous forme de phrase.

Question : {question}

Requête :
"""

    response = ollama.chat(
        model=MODEL,
        messages=[{"role": "user", "content": prompt}],
        think=False,
        options={"num_predict": 200}
    )

    return response["message"]["content"].strip()






def charger_pdfs():
    dossier = "textes_nettoyes/generaux"
    documents = []

    for fichier in os.listdir(dossier):
        if fichier.lower().endswith(".txt"):

            chemin = os.path.join(dossier, fichier)

            with open(chemin, "r", encoding="utf-8") as f:
                texte = f.read()

            if texte.strip():
                documents.append({
                    "livre": fichier[:-4] + ".pdf",
                    "texte": texte
                })

                print("Livre chargé :", fichier)

    print("\nTotal des livres :", len(documents))
    return documents

def decouper_texte(texte, taille=1000, chevauchement=150):#chunk_overlap=150

    chunks = []

    debut = 0

    while debut < len(texte):

        fin = debut + taille

        chunk = texte[debut:fin]

        if chunk.strip():
            chunks.append(chunk)

        debut += taille - chevauchement

    return chunks

def preparer_documents():

    livres = charger_pdfs()
    documents = []

    for livre in livres:

        chunks = decouper_texte(livre["texte"])

        for i, chunk in enumerate(chunks):

            documents.append({
                "livre": livre["livre"],
                "chunk_id": i,
                "texte": chunk
            })

        print(
            f"{livre['livre']} : {len(chunks)} chunks"
        )

    print("\nNombre total de chunks :", len(documents))

    return documents

def creer_embeddings(documents):
    textes = [doc["texte"] for doc in documents]

    embeddings = MODELE_EMBEDDING.encode(
        textes,
        show_progress_bar=True,
        normalize_embeddings=True
    )

    print("\nNombre d'embeddings :", len(embeddings))
    print("Dimension :", len(embeddings[0]))

    return embeddings


def sauvegarder_chromadb(documents, embeddings):

    client = chromadb.PersistentClient(
        path="./chroma_generaux"
    )

    try:
        client.delete_collection(name="livres_generaux")
    except Exception:
        pass

    collection = client.create_collection(
        name="livres_generaux",
        metadata={"hnsw:space": "cosine"}
    )
    print("Configuration indexation :", collection.metadata)

    taille_batch = 1000

    for debut in range(0, len(documents), taille_batch):

        fin = debut + taille_batch

        batch_documents = documents[debut:fin]
        batch_embeddings = embeddings[debut:fin]

        collection.upsert(
            ids=[
                f"{doc['livre']}_{doc['chunk_id']}"
                for doc in batch_documents
            ],

            documents=[
                doc["texte"]
                for doc in batch_documents
            ],

            embeddings=batch_embeddings.tolist(),

            metadatas=[
                {
                    "livre": doc["livre"],
                    "chunk_id": doc["chunk_id"]
                }
                for doc in batch_documents
            ]
        )

        print(
            f"Enregistrés : "
            f"{min(fin, len(documents))}/{len(documents)}"
        )

    print(
        "\nPassages enregistrés dans ChromaDB :",
        collection.count()
    )







def rechercher_passages(question, livre=None, nombre=5):#top_k=5

    print("\n===== RECHERCHE RAG GÉNÉRAL =====")
    print("Question :", question)
    print("Livre sélectionné :", livre)

    client = chromadb.PersistentClient(
        path="./chroma_generaux"
    )

    collection = client.get_collection(
        name="livres_generaux"
    )

    if collection.count() == 0:
        print("Aucun document indexé.")
        return {"documents": [[]], "metadatas": [[]]}

    # Créer l'embedding de la question
    embedding = MODELE_EMBEDDING.encode(
        [question],
        normalize_embeddings=True
    ).tolist()

    # Filtrer par livre si un titre est sélectionné
    filtres = {"livre": livre} if livre else None

    # Recherche des passages les plus pertinents
    resultats = collection.query(
        query_embeddings=embedding,
        n_results=min(nombre, collection.count()),
        where=filtres,
        include=["documents", "metadatas", "distances"]
    )

    passages = resultats["documents"][0]
    metadonnees = resultats["metadatas"][0]
    distances = resultats["distances"][0]

    print("\n===== PASSAGES RETROUVÉS =====")

    for i, (passage, metadata, distance) in enumerate(
        zip(passages, metadonnees, distances), 1
    ):
        print(f"\nPassage {i}")
        print("Livre :", metadata.get("livre"))
        print("Distance :", round(distance, 4))
        print("Texte :", passage[:500])

    print("\nNombre de passages :", len(passages))

    return {
        "documents": [passages],
        "metadatas": [metadonnees]
    }



def recuperer_tous_passages(livre):
    client = chromadb.PersistentClient(path="./chroma_generaux")
    collection = client.get_collection(name="livres_generaux")

    resultat = collection.get(
        where={"livre": livre},
        include=["documents", "metadatas"]
    )

    passages = []

    for texte, metadata in zip(
        resultat["documents"],
        resultat["metadatas"]
    ):
        passages.append({
            "texte": texte,
            "chunk_id": metadata["chunk_id"]
        })

    passages.sort(key=lambda x: x["chunk_id"])

    print("\nNombre total de passages :", len(passages))

    return passages



if __name__ == "__main__":

    documents = preparer_documents()

    embeddings = creer_embeddings(documents)

    sauvegarder_chromadb(
        documents,
        embeddings
    )


