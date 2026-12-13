
import fitz
import re
from pathlib import Path


def nettoyer_texte(texte):
    # Supprimer les caractères invisibles
    texte = texte.replace("\xa0", " ")

    # Supprimer les espaces multiples
    texte = re.sub(r"[ \t]+", " ", texte)

    # Supprimer les lignes vides répétitives
    lignes = [ligne.strip() for ligne in texte.splitlines()]
    lignes = [ligne for ligne in lignes if ligne]

    # Supprimer les numéros de page isolés
    lignes = [
        ligne for ligne in lignes
        if not re.fullmatch(r"(page\s*)?\d+", ligne, re.IGNORECASE)
    ]

    return "\n".join(lignes)


def extraire_et_nettoyer(pdf_path, dossier_sortie):
    pdf_path = Path(pdf_path)
    dossier_sortie = Path(dossier_sortie)
    dossier_sortie.mkdir(parents=True, exist_ok=True)

    document = fitz.open(pdf_path)
    pages_propres = []

    for numero, page in enumerate(document, start=1):
        texte = page.get_text("text")
        texte = nettoyer_texte(texte)

        if texte.strip():
            pages_propres.append(f"\n--- Page {numero} ---\n{texte}")

    document.close()

    fichier_sortie = dossier_sortie / f"{pdf_path.stem}.txt"
    fichier_sortie.write_text(
        "\n".join(pages_propres),
        encoding="utf-8"
    )

    print(f"Terminé : {pdf_path.name} -> {fichier_sortie}")


def traiter_dossier(dossier_pdf, dossier_sortie):
    dossier_pdf = Path(dossier_pdf)

    for pdf in dossier_pdf.glob("*.pdf"):
        extraire_et_nettoyer(pdf, dossier_sortie)


if __name__ == "__main__":
    traiter_dossier("livres_generaux", "textes_nettoyes/generaux")
    traiter_dossier("livres_enfants", "textes_nettoyes/enfants")

    print("\nExtraction et nettoyage terminés !")

