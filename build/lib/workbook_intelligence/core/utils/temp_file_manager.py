"""
temp_file_manager.py
----------------------------------------
Gestion des fichiers Excel temporaires
Excel Anomaly Detector

Responsabilite unique : isoler toute manipulation de fichiers
temporaires (ecriture, nommage, remplacement, suppression) hors de
main.py. Chaque fichier uploade est ecrit avec un nom unique (UUID)
afin d'eviter toute collision entre sessions ou analyses successives.
"""

import uuid
from pathlib import Path
from typing import Optional, Tuple


class TempFileManager:
    """
    Gere le cycle de vie d'un fichier Excel temporaire uploade via
    Streamlit : ecriture sur disque avec un nom unique, suivi du
    fichier actuellement actif pour cette instance, et suppression
    propre.

    Une instance est destinee a etre stockee dans st.session_state
    (une instance par session utilisateur), afin de ne suivre qu'un
    seul fichier actif a la fois pour cette session.
    """

    def __init__(self, base_dir: str = "data/temp") -> None:
        """
        Args:
            base_dir: Repertoire dans lequel les fichiers temporaires
                sont ecrits. Cree automatiquement s'il n'existe pas.
        """
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)

        self._current_path: Optional[Path] = None
        self._current_file_id: Optional[str] = None

    # -----------------------------------------

    @property
    def current_path(self) -> Optional[Path]:
        """Chemin du fichier temporaire actuellement actif, s'il existe."""
        return self._current_path

    # -----------------------------------------

    def register_upload(self, uploaded_file) -> Tuple[Path, bool]:
        """
        Enregistre l'upload Streamlit fourni et retourne son chemin
        sur disque.

        Si l'upload correspond au fichier deja suivi par cette
        instance (meme file_id), retourne le chemin existant sans
        reecriture. Sinon, supprime l'ancien fichier temporaire (le
        cas echeant) et ecrit le nouveau sous un nom unique (UUID).

        Args:
            uploaded_file: Objet UploadedFile retourne par
                st.file_uploader.

        Returns:
            Tuple (chemin_du_fichier, est_un_nouveau_fichier). Le
            booleen permet a l'appelant de savoir s'il doit
            reconstruire les objets dependants (ex: ExcelLoader).
        """
        is_new = uploaded_file.file_id != self._current_file_id

        if not is_new:
            return self._current_path, False

        # Nouveau fichier : on nettoie l'ancien avant de continuer.
        self.cleanup()

        extension = Path(uploaded_file.name).suffix or ".xlsx"
        unique_name = f"{uuid.uuid4()}{extension}"
        new_path = self.base_dir / unique_name

        with open(new_path, "wb") as f:
            f.write(uploaded_file.getbuffer())

        self._current_path = new_path
        self._current_file_id = uploaded_file.file_id

        return new_path, True

    # -----------------------------------------

    def cleanup(self) -> None:
        """
        Supprime le fichier temporaire actuellement suivi par cette
        instance, s'il existe, et reinitialise l'etat interne.

        Ne leve pas d'exception si le fichier a deja ete supprime
        (ex: nettoyage externe du dossier data/temp/).
        """
        if self._current_path is not None:
            self._current_path.unlink(missing_ok=True)

        self._current_path = None
        self._current_file_id = None
