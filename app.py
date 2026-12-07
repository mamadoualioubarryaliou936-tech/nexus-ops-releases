import webbrowser
import random
import math
import customtkinter as ctk
from tkinter import filedialog
from PIL import Image, ImageDraw, ImageEnhance
from cryptography.fernet import Fernet
import urllib.request
import secrets
import string
import hashlib
import json
import os
import sys
import io
import time
import base64
import threading
import subprocess
import requests
from datetime import datetime

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("green")

VERSION_ACTUELLE = "1.2"
CODE_GROUPE_HASH = "e330b6cf924556c630631d335e1da1df651b213d3da7a97d8ef45cc443281f9d"
DOMAINE_FB = "nexus-ops-annuaire-default-rtdb" + "." + "firebaseio" + "." + "com"
FIREBASE_URL = f"https://{DOMAINE_FB}"

# Clé de chiffrement AES-128 (Fernet) dérivée du secret du groupe
CLE_CHIFFREMENT = base64.urlsafe_b64encode(hashlib.sha256(b"NEXUS-KEVIN-624-MEDIA-KEY").digest())
cipher = Fernet(CLE_CHIFFREMENT)

DOSSIER_DATA = os.path.expanduser("~/.nexus_ops")
DOSSIER_MEDIAS = os.path.join(DOSSIER_DATA, "medias_recus")
FICHIER_PROFIL = os.path.join(DOSSIER_DATA, "profil_actif.json")
FICHIER_AVATAR = os.path.join(DOSSIER_DATA, "avatar.png")

def chemin_ressource(nom_fichier):
    base_path = getattr(sys, '_MEIPASS', os.path.abspath("."))
    return os.path.join(base_path, nom_fichier)

class CyberToolApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("NEXUS-OPS // Accès Restreint")
        self.geometry("920x640")
        self.resizable(False, False)
        self.tentatives = 0
        self.chemin_photo_choisie = None
        self.session_active = False
        self.membres_cache = {}
        self.msgs_groupe_vus = set()
        self.msgs_prives_vus = set()
        self.destinataire_prive_id = None
        self.labels_coches = {}
        self.dernier_typing = 0
        self.fenetre_maj_ouverte = False
        self.messages_masques_locaux = set()
        self.widgets_messages = {}
        self.prochain_rappel_maj = 0

        os.makedirs(DOSSIER_DATA, exist_ok=True)
        os.makedirs(DOSSIER_MEDIAS, exist_ok=True)
        self.profil = self.charger_profil()
        self.bg_image = self.charger_fond_ecran()

        self.protocol("WM_DELETE_WINDOW", self.quitter_proprement)
        if self.profil and isinstance(self.profil, dict) and self.profil.get("id"):
            self.ouvrir_interface_principale()
        else:
            self.afficher_verrouillage_groupe()

    def quitter_proprement(self):
        self.session_active = False
        self.signaler_hors_ligne()
        self.destroy()

    def charger_fond_ecran(self):
        chemin_fond = chemin_ressource("fond.png")
        try:
            img = Image.open(chemin_fond).convert("RGBA").resize((920, 640), Image.Resampling.LANCZOS)
            img = ImageEnhance.Brightness(img).enhance(0.65)
            return ctk.CTkImage(light_image=img, dark_image=img, size=(920, 640))
        except Exception:
            return None

    def placer_fond(self):
        if self.bg_image:
            bg_label = ctk.CTkLabel(self, text="", image=self.bg_image)
            bg_label.place(x=0, y=0, relwidth=1, relheight=1)

    def charger_profil(self):
        if os.path.exists(FICHIER_PROFIL):
            try:
                with open(FICHIER_PROFIL, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                return None
        return None

    def preparer_avatar(self, source_image, taille=(90, 90), est_base64=False):
        try:
            if est_base64 and source_image:
                donnees_img = base64.b64decode(source_image)
                img = Image.open(io.BytesIO(donnees_img)).convert("RGBA").resize(taille, Image.Resampling.LANCZOS)
            else:
                img = Image.open(source_image).convert("RGBA").resize(taille, Image.Resampling.LANCZOS)
        except Exception:
            img = Image.new("RGBA", taille, (30, 40, 35, 255))

        masque = Image.new("L", taille, 0)
        draw = ImageDraw.Draw(masque)
        draw.ellipse((0, 0) + taille, fill=255)
        img.putalpha(masque)
        return ctk.CTkImage(light_image=img, dark_image=img, size=taille)

    def encoder_avatar_miniature(self, chemin_image):
        try:
            img = Image.open(chemin_image).convert("RGB").resize((80, 80), Image.Resampling.LANCZOS)
            tampon = io.BytesIO()
            img.save(tampon, format="JPEG", quality=75)
            return base64.b64encode(tampon.getvalue()).decode("utf-8")
        except Exception:
            return ""

    def afficher_verrouillage_groupe(self):
        if getattr(self, "profil", None):
            self.ouvrir_interface_principale()
            return
        if getattr(self, "profil", None):
            self.ouvrir_interface_principale()
            return
        self.session_active = False
        threading.Thread(target=self.signaler_hors_ligne, daemon=True).start()
        self.nettoyer_ecran()
        self.placer_fond()

        self.frame = ctk.CTkFrame(self, fg_color="#121417", border_width=1, border_color="#00ff88")
        self.frame.pack(expand=True, padx=120, pady=90)

        if self.profil:
            avatar_img = self.preparer_avatar(FICHIER_AVATAR, (95, 95))
            ctk.CTkLabel(self.frame, text="", image=avatar_img).pack(pady=(25, 10), padx=60)
            ctk.CTkLabel(self.frame, text=f"AGENT : {self.profil['pseudo'].upper()}", font=("Courier", 18, "bold"), text_color="#00ff88").pack(pady=5, padx=60)
        else:
            ctk.CTkLabel(self.frame, text="🔒 SYSTÈME VERROUILLÉ", font=("Courier", 20, "bold"), text_color="#ff4444").pack(pady=(35, 10), padx=60)

        ctk.CTkLabel(self.frame, text="Entrez le code d'accès du groupe (saisie furtive)", font=("Courier", 12)).pack(pady=(5, 15), padx=40)

        self.entry_code_groupe = ctk.CTkEntry(
            self.frame, width=280, show=" ", fg_color="#1a1a1a", text_color="#1a1a1a", justify="center"
        )
        self.entry_code_groupe.pack(pady=10, padx=60)
        self.entry_code_groupe.focus()
        self.entry_code_groupe.bind("<Return>", lambda event: self.verifier_code_groupe())

        ctk.CTkButton(self.frame, text="DÉVERROUILLER", width=220, command=self.verifier_code_groupe).pack(pady=15, padx=60)

        self.lbl_erreur = ctk.CTkLabel(self.frame, text="", text_color="#ff4444", font=("Courier", 12))
        self.lbl_erreur.pack(pady=(0, 20), padx=60)

    def verifier_code_groupe(self):
        saisie = self.entry_code_groupe.get().encode("utf-8")
        if hashlib.sha256(saisie).hexdigest() == CODE_GROUPE_HASH:
            if not self.profil:
                self.afficher_formulaire_profil(mode_edition=False)
            else:
                self.ouvrir_interface_principale()
        else:
            self.tentatives += 1
            self.entry_code_groupe.delete(0, "end")
            if self.tentatives >= 3:
                self.destroy()
            else:
                self.lbl_erreur.configure(text=f"Code du groupe invalide. Essai {self.tentatives}/3")

    def afficher_formulaire_profil(self, mode_edition=False):
        self.session_active = False
        self.nettoyer_ecran()
        self.placer_fond()
        self.mode_edition = mode_edition
        self.chemin_photo_choisie = FICHIER_AVATAR if (mode_edition and os.path.exists(FICHIER_AVATAR)) else None

        self.frame = ctk.CTkFrame(self, fg_color="#121417", border_width=1, border_color="#00ff88")
        self.frame.pack(expand=True, padx=90, pady=45)

        titre = "⚙️ MODIFIER MON PROFIL" if mode_edition else "⚠️ CRÉATION DE PROFIL OBLIGATOIRE"
        sous_titre = "Mettez à jour votre photo, nom de code ou mot de passe" if mode_edition else "Code groupe validé. Configurez maintenant votre profil"

        ctk.CTkLabel(self.frame, text=titre, font=("Courier", 17, "bold"), text_color="#00ff88").pack(pady=(15, 5), padx=40)
        ctk.CTkLabel(self.frame, text=sous_titre, font=("Courier", 11)).pack(pady=(0, 10), padx=40)

        apercu_init = self.preparer_avatar(self.chemin_photo_choisie, (80, 80))
        self.avatar_preview_label = ctk.CTkLabel(self.frame, text="", image=apercu_init)
        self.avatar_preview_label.pack(pady=5)

        ctk.CTkButton(self.frame, text="📷 Choisir / Changer la photo", width=220, fg_color="#2b2b2b", hover_color="#3a3a3a", command=self.choisir_photo).pack(pady=(5, 10))

        ctk.CTkLabel(self.frame, text="Votre Nom de Code :", font=("Courier", 12)).pack()
        self.entry_pseudo = ctk.CTkEntry(self.frame, width=280, placeholder_text="Ex: Kevin624", justify="center")
        self.entry_pseudo.pack(pady=(2, 10), padx=50)
        if mode_edition and self.profil:
            self.entry_pseudo.insert(0, self.profil["pseudo"])
        self.entry_pseudo.focus()

        label_mdp = "Nouveau Mot de Passe (laisser vide pour garder l'actuel) :" if mode_edition else "Votre Mot de Passe personnel :"
        ctk.CTkLabel(self.frame, text=label_mdp, font=("Courier", 11)).pack()
        self.entry_pass_perso = ctk.CTkEntry(
            self.frame, width=280, show="*", placeholder_text="Entrez votre mot de passe...", justify="center"
        )
        self.entry_pass_perso.pack(pady=(2, 12), padx=50)
        self.entry_pass_perso.bind("<Return>", lambda event: self.enregistrer_profil())

        btn_texte = "ENREGISTRER LES MODIFICATIONS" if mode_edition else "VALIDER ET OUVRIR MA SESSION"
        ctk.CTkButton(self.frame, text=btn_texte, width=260, height=36, command=self.enregistrer_profil).pack(pady=5)

        if mode_edition:
            ctk.CTkButton(self.frame, text="Annuler", width=140, fg_color="transparent", border_width=1, command=self.ouvrir_interface_principale).pack(pady=5)
            ctk.CTkButton(self.frame, text="🗑️ Supprimer mon compte", width=220, height=32, fg_color="#aa2222", hover_color="#881111", font=("Courier", 12, "bold"), command=self.confirmer_suppression_compte).pack(pady=(8, 5))

        self.lbl_erreur = ctk.CTkLabel(self.frame, text="", text_color="#ff4444", font=("Courier", 12))
        self.lbl_erreur.pack(pady=(2, 12))

    def choisir_photo(self):
        fichier = filedialog.askopenfilename(
            title="Sélectionner votre photo de profil",
            filetypes=[("Images", "*.png *.jpg *.jpeg *.webp")]
        )
        if fichier:
            self.chemin_photo_choisie = fichier
            nouvel_apercu = self.preparer_avatar(fichier, (80, 80))
            self.avatar_preview_label.configure(image=nouvel_apercu)

    def enregistrer_profil(self):
        pseudo = self.entry_pseudo.get().strip()
        mdp = self.entry_pass_perso.get().encode("utf-8")

        if len(pseudo) < 2:
            self.lbl_erreur.configure(text="Veuillez entrer un nom de code valide.")
            return

        if not self.mode_edition and len(mdp) < 4:
            self.lbl_erreur.configure(text="Mot de passe trop court (4 caractères min).")
            return

        if self.mode_edition and 0 < len(mdp) < 4:
            self.lbl_erreur.configure(text="Nouveau mot de passe trop court (4 min).")
            return

        if not self.chemin_photo_choisie:
            self.lbl_erreur.configure(text="Veuillez choisir une photo de profil.")
            return

        if self.chemin_photo_choisie != FICHIER_AVATAR:
            try:
                img = Image.open(self.chemin_photo_choisie).convert("RGBA")
                img.save(FICHIER_AVATAR, "PNG")
            except Exception as e:
                self.lbl_erreur.configure(text=f"Erreur avec l'image : {e}")
                return

        if self.mode_edition and len(mdp) == 0:
            hash_final = self.profil["password_hash"]
        else:
            hash_final = hashlib.sha256(mdp).hexdigest()

        member_id = self.profil.get("id") if (self.profil and "id" in self.profil) else secrets.token_hex(8)
        date_insc = self.profil.get("date") if (self.profil and "date" in self.profil) else datetime.now().strftime("%d/%m/%Y")

        donnees = {
            "id": member_id,
            "pseudo": pseudo,
            "password_hash": hash_final,
            "date": date_insc
        }
        with open(FICHIER_PROFIL, "w", encoding="utf-8") as f:
            json.dump(donnees, f, indent=4)

        self.profil = donnees
        threading.Thread(target=self.publier_profil_annuaire, daemon=True).start()
        self.ouvrir_interface_principale()

    def publier_profil_annuaire(self):
        if not self.profil:
            return
        try:
            avatar_b64 = self.encoder_avatar_miniature(FICHIER_AVATAR)
            payload = {
                "pseudo": self.profil["pseudo"],
                "date": self.profil.get("date", ""),
                "avatar": avatar_b64,
                "last_seen": time.time()
            }
            requests.put(f"{FIREBASE_URL}/membres/{self.profil['id']}.json", json=payload, timeout=6)
        except Exception:
            pass

    def signaler_hors_ligne(self):
        if not self.profil or "id" not in self.profil:
            return
        try:
            requests.patch(f"{FIREBASE_URL}/membres/{self.profil['id']}.json", json={"last_seen": 0}, timeout=3)
        except Exception:
            pass

    def afficher_alerte_mise_a_jour(self, nouvelle_version, lien_telechargement, notes):
        if self.fenetre_maj_ouverte or not self.session_active:
            return
        self.fenetre_maj_ouverte = True

        pop = ctk.CTkToplevel(self)
        pop.title("Mise à jour système")
        pop.geometry("440x250")
        pop.resizable(False, False)
        pop.attributes("-topmost", True)
        pop.configure(fg_color="#121417")

        # Empêcher de contourner par la croix sans déclencher le rappel de 5 min
        def refuser_temporairement():
            self.fenetre_maj_ouverte = False
            self.messages_masques_locaux = set()
            self.widgets_messages = {}
            self.prochain_rappel_maj = time.time() + 300  # 300 secondes = 5 minutes exactes
            pop.destroy()
            
        def accepter_mise_a_jour():
            if not lien_telechargement:
                pop.destroy()
                return
            btn_oui.configure(state="disabled", text="⏳ Installation...")
            btn_non.configure(state="disabled")
            lbl_statut_maj.configure(text="Téléchargement de la mise à jour en cours...", text_color="#00ff88")
            threading.Thread(target=self.executer_auto_installation, args=(lien_telechargement, pop, lbl_statut_maj), daemon=True).start()

        pop.protocol("WM_DELETE_WINDOW", refuser_temporairement)

        ctk.CTkLabel(pop, text="🚀 MISE À JOUR DISPONIBLE", font=("Courier", 18, "bold"), text_color="#00ff88").pack(pady=(20, 5))
        ctk.CTkLabel(pop, text=f"Version {nouvelle_version} prête (votre version : {VERSION_ACTUELLE})", font=("Courier", 12, "bold"), text_color="#ffffff").pack(pady=2)
        ctk.CTkLabel(pop, text=notes, font=("Arial", 12), text_color="#bbbbbb", wraplength=380).pack(pady=10, padx=20)
        ctk.CTkLabel(pop, text="Voulez-vous installer la mise à jour maintenant ?", font=("Courier", 11), text_color="#ffaa00").pack(pady=(0, 12))

        lbl_statut_maj = ctk.CTkLabel(pop, text="", font=("Courier", 11))
        lbl_statut_maj.pack(pady=(0, 5))

        btn_frame = ctk.CTkFrame(pop, fg_color="transparent")
        btn_frame.pack(pady=5)

        btn_oui = ctk.CTkButton(btn_frame, text="OUI", width=130, height=36, fg_color="#00aa55", hover_color="#008844", font=("Courier", 13, "bold"), command=accepter_mise_a_jour)
        btn_oui.pack(side="left", padx=12)
        btn_non = ctk.CTkButton(btn_frame, text="NON", width=130, height=36, fg_color="#aa3333", hover_color="#882222", font=("Courier", 13, "bold"), command=refuser_temporairement)
        btn_non.pack(side="right", padx=12)

    def executer_auto_installation(self, url_directe, fenetre_pop, lbl_statut):
        try:
            if sys.platform.startswith("linux"):
                chemin_deb = "/tmp/nexus-ops_update.deb"
                urllib.request.urlretrieve(url_directe, chemin_deb)
                self.after(0, lambda: lbl_statut.configure(text="Installation système (entrez votre mot de passe PC)..."))
                # Installe le .deb via l'interface graphique pkexec puis relance le logiciel
                cmd = f"pkexec apt install -y {chemin_deb} && nohup /usr/local/bin/nexus-ops >/dev/null 2>&1 &"
                res = subprocess.run(cmd, shell=True)
                if res.returncode == 0:
                    self.after(0, self.quitter_proprement)
                else:
                    self.fenetre_maj_ouverte = False
                    self.after(0, lambda: lbl_statut.configure(text="❌ Installation annulée.", text_color="#ff4444"))
            elif sys.platform == "win32":
                chemin_exe = os.path.join(os.environ.get("TEMP", "."), "nexus-ops_update.exe")
                urllib.request.urlretrieve(url_directe, chemin_exe)
                os.startfile(chemin_exe)
                self.after(0, self.quitter_proprement)
        except Exception:
            self.fenetre_maj_ouverte = False
            self.after(0, lambda: lbl_statut.configure(text="❌ Erreur de téléchargement (vérifiez le lien).", text_color="#ff4444"))

    def ecrire_dans_terminal(self, texte):
        if not self.session_active:
            return
        self.zone_terminal.configure(state="normal")
        self.zone_terminal.insert("end", texte)
        self.zone_terminal.see("end")
        self.zone_terminal.configure(state="disabled")

    def effacer_terminal(self):
        self.zone_terminal.configure(state="normal")
        self.zone_terminal.delete("1.0", "end")
        self.zone_terminal.configure(state="disabled")

    def stopper_commande_terminal(self):
        if self.proc_terminal and self.proc_terminal.poll() is None:
            try:
                self.proc_terminal.terminate()
                self.ecrire_dans_terminal("\n[!] Processus arrêté (Ctrl+C).\n")
            except Exception:
                pass

    def executer_cmd_rapide(self, cmd):
        self.entry_cmd_term.delete(0, "end")
        self.entry_cmd_term.insert(0, cmd)
        self.lancer_commande_terminal()

    def rappel_cmd_haut(self, event):
        if not self.historique_cmds:
            return
        if self.index_hist > 0:
            self.index_hist -= 1
        self.entry_cmd_term.delete(0, "end")
        self.entry_cmd_term.insert(0, self.historique_cmds[self.index_hist])

    def rappel_cmd_bas(self, event):
        if not self.historique_cmds:
            return
        if self.index_hist < len(self.historique_cmds) - 1:
            self.index_hist += 1
            self.entry_cmd_term.delete(0, "end")
            self.entry_cmd_term.insert(0, self.historique_cmds[self.index_hist])
        else:
            self.index_hist = len(self.historique_cmds)
            self.entry_cmd_term.delete(0, "end")

    def lancer_commande_terminal(self):
        cmd = self.entry_cmd_term.get().strip()
        if not cmd:
            return
        self.entry_cmd_term.delete(0, "end")
        self.historique_cmds.append(cmd)
        self.index_hist = len(self.historique_cmds)

        if cmd.lower() in ["clear", "cls"]:
            self.effacer_terminal()
            return

        dossier_court = os.path.basename(self.cwd_terminal) or self.cwd_terminal
        self.ecrire_dans_terminal(f"\nnexus@shell:{dossier_court}$ {cmd}\n")

        # Gestion persistante de la commande 'cd' pour naviguer dans les dossiers comme un vrai terminal
        if cmd == "cd" or cmd.startswith("cd "):
            cible = cmd[2:].strip()
            if not cible or cible == "~":
                nouveau_dir = os.path.expanduser("~")
            else:
                nouveau_dir = os.path.abspath(os.path.join(self.cwd_terminal, os.path.expanduser(cible)))
            if os.path.isdir(nouveau_dir):
                self.cwd_terminal = nouveau_dir
                nom_court = os.path.basename(self.cwd_terminal) or self.cwd_terminal
                self.lbl_prompt_term.configure(text=f"nexus@shell:{nom_court}$")
            else:
                self.ecrire_dans_terminal(f"bash: cd: {cible}: Aucun fichier ou dossier de ce nom\n")
            return

        threading.Thread(target=self._executer_subprocess_stream, args=(cmd,), daemon=True).start()

    def _executer_subprocess_stream(self, cmd):
        try:
            env_vars = os.environ.copy()
            env_vars["PYTHONUNBUFFERED"] = "1"

            if sys.platform == "win32":
                # PowerShell permet d'utiliser aussi bien les commandes Linux (ls, cat, pwd, curl) que Windows (dir, ipconfig, netstat)
                full_cmd = ["powershell", "-NoProfile", "-Command", cmd]
                creation_flags = subprocess.CREATE_NO_WINDOW
            else:
                full_cmd = ["/bin/bash", "-c", cmd]
                creation_flags = 0

            self.proc_terminal = subprocess.Popen(
                full_cmd,
                cwd=self.cwd_terminal,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
                errors="replace",
                env=env_vars,
                creationflags=creation_flags
            )
            for ligne in iter(self.proc_terminal.stdout.readline, ""):
                if not ligne:
                    break
                self.after(0, self.ecrire_dans_terminal, ligne)
            self.proc_terminal.stdout.close()
            self.proc_terminal.wait()
        except Exception as e:
            self.after(0, self.ecrire_dans_terminal, f"[Erreur] {e}\n")

    def ouvrir_menu_suppression(self, bulle_widget, data, msg_id, fb_key, canal_path):
        est_mon_message = (data.get("auteur_id") == self.profil["id"])

        menu = ctk.CTkToplevel(self)
        menu.title("Options du message")
        menu.geometry("320x170" if est_mon_message else "320x130")
        menu.resizable(False, False)
        menu.attributes("-topmost", True)
        menu.configure(fg_color="#16191e")

        ctk.CTkLabel(menu, text="Supprimer ce message ?", font=("Courier", 13, "bold"), text_color="#ffffff").pack(pady=(15, 10))

        def supprimer_pour_moi():
            self.messages_masques_locaux.add(msg_id)
            try:
                bulle_widget.destroy()
            except Exception:
                pass
            menu.destroy()

        def supprimer_pour_tout_le_monde():
            self.messages_masques_locaux.add(msg_id)
            try:
                bulle_widget.destroy()
            except Exception:
                pass
            menu.destroy()
            threading.Thread(target=self._effacer_message_firebase, args=(msg_id, fb_key, canal_path), daemon=True).start()

        ctk.CTkButton(
            menu,
            text="🗑️ Supprimer pour moi",
            width=260,
            height=34,
            fg_color="#2b303a",
            hover_color="#3a404d",
            command=supprimer_pour_moi
        ).pack(pady=4)

        if est_mon_message:
            ctk.CTkButton(
                menu,
                text="🚫 Supprimer pour tout le monde",
                width=260,
                height=34,
                fg_color="#aa2222",
                hover_color="#881111",
                command=supprimer_pour_tout_le_monde
            ).pack(pady=4)

    def _effacer_message_firebase(self, msg_id, fb_key, canal_path):
        try:
            if msg_id:
                requests.delete(f"{FIREBASE_URL}/chat_groupe/{msg_id}.json", timeout=5)
                canal = self.get_canal_prive()
                if canal:
                    requests.delete(f"{FIREBASE_URL}/chat_prive/{canal}/{msg_id}.json", timeout=5)
        except Exception:
            pass

    def confirmer_suppression_compte(self):
        fen = ctk.CTkToplevel(self)
        fen.title("Suppression définitive du compte")
        fen.geometry("380x190")
        fen.resizable(False, False)
        fen.attributes("-topmost", True)
        fen.configure(fg_color="#16191e")

        ctk.CTkLabel(fen, text="⚠️ SUPPRIMER VOTRE COMPTE ?", font=("Courier", 14, "bold"), text_color="#ff5555").pack(pady=(18, 8))
        ctk.CTkLabel(fen, text="Votre profil sera retiré de la liste des membres\net effacé de cet ordinateur.", font=("Arial", 12), text_color="#cccccc").pack(pady=(0, 15))

        frame_btns = ctk.CTkFrame(fen, fg_color="transparent")
        frame_btns.pack(pady=5)

        def executer_suppression():
            fen.destroy()
            threading.Thread(target=self._supprimer_compte_complet, daemon=True).start()

        ctk.CTkButton(frame_btns, text="Oui, supprimer", width=140, fg_color="#aa2222", hover_color="#881111", font=("Courier", 12, "bold"), command=executer_suppression).pack(side="left", padx=8)
        ctk.CTkButton(frame_btns, text="Annuler", width=110, fg_color="#2b303a", command=fen.destroy).pack(side="left", padx=8)

    def _supprimer_compte_complet(self):
        try:
            if self.profil and "id" in self.profil:
                uid = self.profil["id"]
                requests.delete(f"{FIREBASE_URL}/membres/{uid}.json", timeout=6)
                requests.delete(f"{FIREBASE_URL}/typing/groupe/{uid}.json", timeout=4)
        except Exception:
            pass

        for nom_f in os.listdir(DOSSIER_DATA):
            if nom_f.endswith(".json"):
                try:
                    os.remove(os.path.join(DOSSIER_DATA, nom_f))
                except Exception:
                    pass

        self.profil = None
        self.session_active = False
        self.after(0, self._retour_ecran_verrouillage)

    def _retour_ecran_verrouillage(self):
        for w in self.winfo_children():
            w.destroy()
        self.afficher_verrouillage_groupe()

    def construire_onglet_nexus_radar(self, parent):
        top_w = ctk.CTkFrame(parent, fg_color="#12151a", height=40)
        top_w.pack(fill="x", padx=6, pady=(6, 4))
        ctk.CTkLabel(top_w, text="🌐 NEXUS RADAR // GLOBE CYBER 3D", font=("Courier", 12, "bold"), text_color="#00ff88").pack(side="left", padx=10, pady=6)
        self.radar_rot = True
        self.btn_rot = ctk.CTkButton(top_w, text="⏸ Pause", width=80, height=26, fg_color="#1f6aa5", command=self.toggle_radar)
        self.btn_rot.pack(side="left", padx=5)
        for nom, url in [("Fortinet", "https://fortiguard.com"), ("CheckPoint", "https://checkpoint.com"), ("Kaspersky", "https://kaspersky.com")]:
            ctk.CTkButton(top_w, text=nom, width=85, height=26, fg_color="#1f2937", command=lambda u=url: webbrowser.open(u)).pack(side="right", padx=3)
        corps = ctk.CTkFrame(parent, fg_color="transparent")
        corps.pack(fill="both", expand=True, padx=6, pady=4)
        gauche = ctk.CTkFrame(corps, fg_color="#070a10", corner_radius=8)
        gauche.pack(side="left", fill="both", expand=True, padx=(0, 5))
        self.canvas_radar = ctk.CTkCanvas(gauche, bg="#06090f", highlightthickness=0)
        self.canvas_radar.pack(fill="both", expand=True, padx=6, pady=6)
        self.ang_y, self.ang_x, self.last_m = 0.0, 0.25, None
        self.canvas_radar.bind("<ButtonPress-1>", lambda e: setattr(self, "last_m", (e.x, e.y)))
        self.canvas_radar.bind("<B1-Motion>", self._drag_radar)
        self.lbl_radar = ctk.CTkLabel(gauche, text="🛰 GLOBE 3D ACTIF (Glissez pour pivoter)", font=("Courier", 11, "bold"), text_color="#38bdf8")
        self.lbl_radar.pack(pady=(0, 5))
        droite = ctk.CTkFrame(corps, fg_color="#12151a", width=300, corner_radius=8)
        droite.pack(side="right", fill="y")
        droite.pack_propagate(False)
        ctk.CTkLabel(droite, text="🚨 MENACES & CVE LIVE", font=("Courier", 12, "bold"), text_color="#ff5555").pack(pady=6)
        self.scroll_radar = ctk.CTkScrollableFrame(droite, fg_color="#0d1015")
        self.scroll_radar.pack(fill="both", expand=True, padx=6, pady=(0, 6))
        self.cpt_atk, self.tirs_3d = 0, []
        self.villes_3d = [("USA", 40.7, -74.0), ("Brésil", -23.5, -46.6), ("UK", 51.5, -0.1), ("France", 48.8, 2.3), ("Russie", 55.7, 37.6), ("Guinée", 9.6, -13.6), ("Chine", 39.9, 116.4), ("Japon", 35.6, 139.7), ("Inde", 19.0, 72.8), ("Australie", -33.8, 151.2)]
        self.types_atk = [("DDoS UDP", "#ff4444"), ("Ransomware", "#ff8800"), ("Bruteforce SSH", "#eab308"), ("Zero-Day RCE", "#ec4899"), ("Botnet C2", "#38bdf8")]
        self.after(400, self.animer_globe_3d)
        threading.Thread(target=self.charger_cve_radar, daemon=True).start()

    def toggle_radar(self):
        self.radar_rot = not self.radar_rot
        self.btn_rot.configure(text="⏸ Pause" if self.radar_rot else "▶ Rotation")

    def _drag_radar(self, e):
        if self.last_m:
            self.ang_y += (e.x - self.last_m[0]) * 0.012
            self.ang_x = max(-1.2, min(1.2, self.ang_x + (e.y - self.last_m[1]) * 0.012))
            self.last_m = (e.x, e.y)

    def _proj3d(self, lat_d, lon_d, r, cx, cy):
        lat, lon = math.radians(lat_d), math.radians(lon_d) + self.ang_y
        x = r * math.cos(lat) * math.sin(lon)
        y0, z0 = -r * math.sin(lat), r * math.cos(lat) * math.cos(lon)
        ca, sa = math.cos(self.ang_x), math.sin(self.ang_x)
        return cx + x, cy + (y0 * ca - z0 * sa), (y0 * sa + z0 * ca)

    def animer_globe_3d(self):
        if not self.session_active:
            return
        try:
            c = self.canvas_radar
            w, h = c.winfo_width(), c.winfo_height()
            if w > 60 and h > 60:
                c.delete("all")
                cx, cy, r = w / 2, h / 2 - 8, min(w, h) * 0.40
                if self.radar_rot:
                    self.ang_y += 0.035
                c.create_oval(cx - r, cy - r, cx + r, cy + r, fill="#091322", outline="#1e3a5f", width=2)
                for lat in range(-60, 75, 30):
                    pts = []
                    for lon in range(-180, 195, 15):
                        px, py, pz = self._proj3d(lat, lon, r, cx, cy)
                        if pz >= -r * 0.15:
                            pts.extend([px, py])
                        else:
                            if len(pts) >= 4:
                                c.create_line(pts, fill="#152c47", smooth=True)
                            pts = []
                    if len(pts) >= 4:
                        c.create_line(pts, fill="#152c47", smooth=True)
                for lon in range(-180, 180, 30):
                    pts = []
                    for lat in range(-90, 95, 10):
                        px, py, pz = self._proj3d(lat, lon, r, cx, cy)
                        if pz >= -r * 0.15:
                            pts.extend([px, py])
                        else:
                            if len(pts) >= 4:
                                c.create_line(pts, fill="#152c47", smooth=True)
                            pts = []
                    if len(pts) >= 4:
                        c.create_line(pts, fill="#152c47", smooth=True)
                if random.random() < 0.25 or len(self.tirs_3d) < 3:
                    s = random.choice(self.villes_3d)
                    d = random.choice([v for v in self.villes_3d if v != s])
                    a, col = random.choice(self.types_atk)
                    self.tirs_3d.append({"s": s, "d": d, "a": a, "c": col, "ttl": 26})
                    self.cpt_atk += 1
                for nom, lat, lon in self.villes_3d:
                    px, py, pz = self._proj3d(lat, lon, r, cx, cy)
                    if pz > 0:
                        c.create_oval(px - 3, py - 3, px + 3, py + 3, fill="#00ff88", outline="")
                        c.create_text(px, py - 9, text=nom, fill="#94a3b8", font=("Courier", 8))
                actifs, txt, col_t = [], "", "#38bdf8"
                for t in self.tirs_3d:
                    pts = []
                    for st in range(11):
                        k = st / 10.0
                        ax, ay, az = self._proj3d(t["s"][1] + (t["d"][1] - t["s"][1]) * k, t["s"][2] + (t["d"][2] - t["s"][2]) * k, r * (1.0 + 0.24 * math.sin(math.pi * k)), cx, cy)
                        if az > -r * 0.25:
                            pts.extend([ax, ay])
                    if len(pts) >= 4:
                        c.create_line(pts, fill=t["c"], width=2, smooth=True)
                        c.create_oval(pts[-2] - 4, pts[-1] - 4, pts[-2] + 4, pts[-1] + 4, outline=t["c"], width=2)
                        txt, col_t = f"⚠ {t['s'][0]} ➔ {t['d'][0]} [{t['a']}]", t["c"]
                    t["ttl"] -= 1
                    if t["ttl"] > 0:
                        actifs.append(t)
                self.tirs_3d = actifs
                if txt:
                    c.create_text(w / 2, h - 12, text=txt, fill=col_t, font=("Courier", 9, "bold"))
                self.lbl_radar.configure(text=f"🛰 GLOBE 3D ACTIF | Attaques suivies : {self.cpt_atk}")
        except Exception:
            pass
        self.after(60, self.animer_globe_3d)

    def charger_cve_radar(self):
        try:
            res = requests.get("https://cisa.gov", timeout=8).json()
            vulns = res.get("vulnerabilities", [])[-10:]
            vulns.reverse()
            self.after(0, self.afficher_cve_radar, vulns)
        except Exception:
            pass

    def afficher_cve_radar(self, vulns):
        if not self.session_active:
            return
        for v in vulns:
            card = ctk.CTkFrame(self.scroll_radar, fg_color="#1a1f29", corner_radius=6)
            card.pack(fill="x", pady=4, padx=2)
            cve, prod, desc = v.get("cveID", "CVE"), v.get("product", ""), v.get("vulnerabilityName", "")
            ctk.CTkLabel(card, text=f"🔴 {cve}", font=("Courier", 11, "bold"), text_color="#ff6666").pack(anchor="w", padx=8, pady=(4, 0))
            ctk.CTkLabel(card, text=f"{prod} : {desc}", font=("Arial", 10), text_color="#dddddd", wraplength=250, justify="left").pack(anchor="w", padx=8, pady=2)
            msg = f"🚨 [NEXUS RADAR 3D] {cve} ({prod}) : {desc}"
            ctk.CTkButton(card, text="📤 Alerter", height=20, width=90, fg_color="#1f6aa5", font=("Courier", 10, "bold"), command=lambda m=msg: self.alerter_groupe_radar(m)).pack(anchor="e", padx=8, pady=(0, 5))

    def alerter_groupe_radar(self, msg):
        payload = {"msg_id": f"{self.profil['id']}_{int(time.time()*1000)}", "auteur_id": self.profil["id"], "auteur": self.profil["pseudo"], "heure": datetime.now().strftime("%H:%M"), "type": "texte", "contenu": msg}
        threading.Thread(target=self.poster_paquet_chiffre, args=("groupe", payload), daemon=True).start()
        self.tabs.set("💬 GROUPE NEXUS")

    def ouvrir_interface_principale(self):
        self.nettoyer_ecran()
        self.placer_fond()
        self.session_active = True
        self.msgs_groupe_vus.clear()
        self.msgs_prives_vus.clear()
        self.title(f"NEXUS-OPS // {self.profil['pseudo']}")

        # Barre supérieure
        top_bar = ctk.CTkFrame(self, height=58, fg_color="#121417", border_width=1, border_color="#00ff88")
        top_bar.pack(fill="x", padx=15, pady=(10, 6))

        mini_avatar = self.preparer_avatar(FICHIER_AVATAR, (40, 40))
        ctk.CTkLabel(top_bar, text="", image=mini_avatar).pack(side="left", padx=(12, 8), pady=8)
        ctk.CTkLabel(top_bar, text=f"{self.profil['pseudo'].upper()}", font=("Courier", 15, "bold"), text_color="#00ff88").pack(side="left", padx=5)

        ctk.CTkButton(top_bar, text="Verrouiller", width=100, fg_color="#aa3333", hover_color="#882222", command=self.afficher_verrouillage_groupe).pack(side="right", padx=(5, 12))
        ctk.CTkButton(top_bar, text="⚙️ Profil", width=95, fg_color="#2b2b2b", hover_color="#3a3a3a", command=lambda: self.afficher_formulaire_profil(mode_edition=True)).pack(side="right", padx=5)

        # Conteneur principal
        contenu = ctk.CTkFrame(self, fg_color="transparent")
        contenu.pack(expand=True, fill="both", padx=15, pady=(0, 12))

        # --- ZONE GAUCHE : ONGLET GROUPE NEXUS / MESSAGES PRIVÉS / OUTILS ---
        self.tabs = ctk.CTkTabview(contenu, fg_color="#121417", border_width=1, border_color="#2b2b2b")
        self.tabs.pack(side="left", expand=True, fill="both", padx=(0, 8))

        tab_groupe = self.tabs.add("💬 GROUPE NEXUS")
        tab_prive = self.tabs.add("📩 MESSAGES PRIVÉS")
        tab_outils = self.tabs.add("🛠️ OUTILS")
        tab_term = self.tabs.add("💻 TERMINAL")
        tab_radar = self.tabs.add("🌐 NEXUS RADAR")
        self.construire_onglet_nexus_radar(tab_radar)

        # --- ONGLET TERMINAL INTERACTIF COMPLET (LINUX & WINDOWS) ---
        self.historique_cmds = []
        self.index_hist = -1
        self.proc_terminal = None
        self.cwd_terminal = os.path.expanduser("~")

        top_term = ctk.CTkFrame(tab_term, fg_color="#1d2128", height=38)
        top_term.pack(fill="x", padx=6, pady=(6, 4))

        sys_nom = "BASH (KALI / LINUX)" if sys.platform.startswith("linux") else "POWERSHELL (WINDOWS)"
        ctk.CTkLabel(top_term, text=f"💻 {sys_nom}", font=("Courier", 12, "bold"), text_color="#00ff88").pack(side="left", padx=10)

        cmd_net = "ip a" if sys.platform.startswith("linux") else "ipconfig"
        cmd_ports = "ss -tuln" if sys.platform.startswith("linux") else "netstat -ano"
        cmd_sys = "uname -a && whoami" if sys.platform.startswith("linux") else "systeminfo | findstr /B /C:\"OS\""

        ctk.CTkButton(top_term, text="🌐 Réseau", width=80, height=26, fg_color="#2b303a", command=lambda: self.executer_cmd_rapide(cmd_net)).pack(side="left", padx=3, pady=5)
        ctk.CTkButton(top_term, text="📡 Ports", width=75, height=26, fg_color="#2b303a", command=lambda: self.executer_cmd_rapide(cmd_ports)).pack(side="left", padx=3, pady=5)
        ctk.CTkButton(top_term, text="🖥️ Système", width=85, height=26, fg_color="#2b303a", command=lambda: self.executer_cmd_rapide(cmd_sys)).pack(side="left", padx=3, pady=5)
        ctk.CTkButton(top_term, text="🧹 Clear", width=75, height=26, fg_color="#2b303a", command=self.effacer_terminal).pack(side="right", padx=6, pady=5)
        ctk.CTkButton(top_term, text="⛔ Stop", width=70, height=26, fg_color="#882222", hover_color="#aa2222", command=self.stopper_commande_terminal).pack(side="right", padx=3, pady=5)

        self.zone_terminal = ctk.CTkTextbox(tab_term, fg_color="#0a0c0e", text_color="#00ff88", font=("Courier", 12), wrap="word")
        self.zone_terminal.pack(expand=True, fill="both", padx=6, pady=4)
        self.zone_terminal.insert("end", f"[NEXUS SHELL] Environnement {sys_nom} actif.\nRépertoire : {self.cwd_terminal}\nTapez n'importe quelle commande (ls, cd, nmap, ping, curl, python3...)\n\n")
        self.zone_terminal.configure(state="disabled")

        bar_term = ctk.CTkFrame(tab_term, fg_color="#1d2128", height=42)
        bar_term.pack(fill="x", padx=6, pady=(2, 6))

        self.lbl_prompt_term = ctk.CTkLabel(bar_term, text="nexus@shell:~$", font=("Courier", 12, "bold"), text_color="#00ff88")
        self.lbl_prompt_term.pack(side="left", padx=(10, 5))

        self.entry_cmd_term = ctk.CTkEntry(bar_term, placeholder_text="Commande (ex: nmap -F scanme.nmap.org, ls, cd...) + Entrée", font=("Courier", 12), fg_color="#121417", text_color="#ffffff")
        self.entry_cmd_term.pack(side="left", expand=True, fill="x", padx=5, pady=6)
        self.entry_cmd_term.bind("<Return>", lambda e: self.lancer_commande_terminal())
        self.entry_cmd_term.bind("<Up>", self.rappel_cmd_haut)
        self.entry_cmd_term.bind("<Down>", self.rappel_cmd_bas)

        ctk.CTkButton(bar_term, text="Exécuter ▶", width=100, fg_color="#00aa55", hover_color="#008844", font=("Courier", 12, "bold"), command=self.lancer_commande_terminal).pack(side="right", padx=8, pady=6)


        # 1. Construction de l'onglet GROUPE NEXUS
        self.scroll_chat_groupe = ctk.CTkScrollableFrame(tab_groupe, fg_color="#16191e")
        self.scroll_chat_groupe.pack(expand=True, fill="both", padx=6, pady=(6, 6))

        self.lbl_typing_groupe = ctk.CTkLabel(tab_groupe, text="", font=("Courier", 11, "italic"), text_color="#00ff88", height=16)
        self.lbl_typing_groupe.pack(anchor="w", padx=10)
        bar_groupe = ctk.CTkFrame(tab_groupe, fg_color="#1d2128", height=44)
        bar_groupe.pack(fill="x", padx=6, pady=(0, 6))

        ctk.CTkButton(bar_groupe, text="📷", width=36, fg_color="#2b2b2b", hover_color="#3a3a3a", command=lambda: self.envoyer_media("groupe", "photo")).pack(side="left", padx=(6, 3), pady=6)
        ctk.CTkButton(bar_groupe, text="🎥", width=36, fg_color="#2b2b2b", hover_color="#3a3a3a", command=lambda: self.envoyer_media("groupe", "video")).pack(side="left", padx=3, pady=6)
        ctk.CTkButton(bar_groupe, text="😀", width=36, fg_color="#2b2b2b", hover_color="#3a3a3a", command=lambda: self.ouvrir_palette_emojis(self.entry_msg_groupe)).pack(side="left", padx=3, pady=6)
        ctk.CTkButton(bar_groupe, text="📁", width=36, fg_color="#1f6aa5", hover_color="#144870", command=lambda: self.choisir_gros_fichier("groupe")).pack(side="left", padx=3, pady=6)

        self.entry_msg_groupe = ctk.CTkEntry(bar_groupe, placeholder_text="Écrire dans GROUPE NEXUS...", font=("Courier", 12))
        self.entry_msg_groupe.pack(side="left", expand=True, fill="x", padx=5, pady=6)
        self.entry_msg_groupe.bind("<Return>", lambda e: self.envoyer_texte("groupe"))
        self.entry_msg_groupe.bind("<KeyRelease>", lambda e: self.signaler_ecriture("groupe"))

        ctk.CTkButton(bar_groupe, text="Envoyer", width=80, command=lambda: self.envoyer_texte("groupe")).pack(side="right", padx=(3, 6), pady=6)

        # 2. Construction de l'onglet MESSAGES PRIVÉS
        top_prive = ctk.CTkFrame(tab_prive, fg_color="#1d2128", height=40)
        top_prive.pack(fill="x", padx=6, pady=(6, 4))

        ctk.CTkLabel(top_prive, text="Discuter avec :", font=("Courier", 12, "bold")).pack(side="left", padx=(10, 6), pady=6)
        self.combo_destinataire = ctk.CTkComboBox(top_prive, width=220, values=["Aucun autre membre"], command=self.changer_destinataire)
        self.combo_destinataire.pack(side="left", padx=5, pady=6)

        self.scroll_chat_prive = ctk.CTkScrollableFrame(tab_prive, fg_color="#16191e")
        self.scroll_chat_prive.pack(expand=True, fill="both", padx=6, pady=4)

        self.lbl_typing_prive = ctk.CTkLabel(tab_prive, text="", font=("Courier", 11, "italic"), text_color="#00ff88", height=16)
        self.lbl_typing_prive.pack(anchor="w", padx=10)
        bar_prive = ctk.CTkFrame(tab_prive, fg_color="#1d2128", height=44)
        bar_prive.pack(fill="x", padx=6, pady=(0, 6))

        ctk.CTkButton(bar_prive, text="📷", width=36, fg_color="#2b2b2b", hover_color="#3a3a3a", command=lambda: self.envoyer_media("prive", "photo")).pack(side="left", padx=(6, 3), pady=6)
        ctk.CTkButton(bar_prive, text="🎥", width=36, fg_color="#2b2b2b", hover_color="#3a3a3a", command=lambda: self.envoyer_media("prive", "video")).pack(side="left", padx=3, pady=6)
        ctk.CTkButton(bar_prive, text="😀", width=36, fg_color="#2b2b2b", hover_color="#3a3a3a", command=lambda: self.ouvrir_palette_emojis(self.entry_msg_prive)).pack(side="left", padx=3, pady=6)
        ctk.CTkButton(bar_prive, text="📁", width=36, fg_color="#1f6aa5", hover_color="#144870", command=lambda: self.choisir_gros_fichier("prive")).pack(side="left", padx=3, pady=6)

        self.entry_msg_prive = ctk.CTkEntry(bar_prive, placeholder_text="Message privé chiffré...", font=("Courier", 12))
        self.entry_msg_prive.pack(side="left", expand=True, fill="x", padx=5, pady=6)
        self.entry_msg_prive.bind("<Return>", lambda e: self.envoyer_texte("prive"))
        self.entry_msg_prive.bind("<KeyRelease>", lambda e: self.signaler_ecriture("prive"))

        ctk.CTkButton(bar_prive, text="Envoyer", width=80, command=lambda: self.envoyer_texte("prive")).pack(side="right", padx=(3, 6), pady=6)

        # 3. Construction de l'onglet OUTILS
        ctk.CTkLabel(tab_outils, text="OUTILS OPÉRATIONNELS", font=("Courier", 16, "bold")).pack(pady=15)
        self.btn_pass = ctk.CTkButton(tab_outils, text="Générer Clé Sécurisée (24 car.)", command=self.generer_mdp)
        self.btn_pass.pack(pady=8)
        self.entry_pass = ctk.CTkEntry(tab_outils, width=360, justify="center")
        self.entry_pass.pack(pady=5)
        self.btn_ip = ctk.CTkButton(tab_outils, text="Afficher IP Publique Actuelle", command=self.verifier_ip)
        self.btn_ip.pack(pady=12)
        self.console = ctk.CTkTextbox(tab_outils, width=480, height=220, font=("Courier", 11))
        self.console.pack(pady=10, padx=12)
        self.log(f"Session opérationnelle prête pour {self.profil['pseudo']}.")

        # --- ZONE DROITE : LISTE DES MEMBRES EN LIGNE / HORS LIGNE ---
        right_card = ctk.CTkFrame(contenu, width=265, fg_color="#121417", border_width=1, border_color="#00ff88")
        right_card.pack(side="right", fill="y", padx=(8, 0))
        right_card.pack_propagate(False)

        self.lbl_compteur = ctk.CTkLabel(right_card, text="MEMBRES : CHARGEMENT...", font=("Courier", 12, "bold"), text_color="#00ff88")
        self.lbl_compteur.pack(pady=(12, 6))

        self.scroll_membres = ctk.CTkScrollableFrame(right_card, fg_color="#181b20")
        self.scroll_membres.pack(expand=True, fill="both", padx=8, pady=(0, 8))

        threading.Thread(target=self.boucle_synchronisation_globale, daemon=True).start()

    def get_canal_prive(self):
        if not self.destinataire_prive_id or not self.profil:
            return None
        ids_tries = sorted([self.profil["id"], self.destinataire_prive_id])
        return f"{ids_tries[0]}_{ids_tries[1]}"

    def changer_destinataire(self, choix):
        for mid, info in self.membres_cache.items():
            if info.get("pseudo") == choix:
                self.destinataire_prive_id = mid
                self.msgs_prives_vus.clear()
                for w in self.scroll_chat_prive.winfo_children():
                    w.destroy()
                break

    def signaler_ecriture(self, mode):
        maintenant = time.time()
        if maintenant - self.dernier_typing < 2.0:
            return
        self.dernier_typing = maintenant
        threading.Thread(target=self._envoyer_etat_typing, args=(mode, maintenant), daemon=True).start()

    def _envoyer_etat_typing(self, mode, ts):
        try:
            if mode == "groupe":
                url = f"{FIREBASE_URL}/typing/groupe/{self.profil['id']}.json"
            else:
                canal = self.get_canal_prive()
                if not canal:
                    return
                url = f"{FIREBASE_URL}/typing/prive/{canal}/{self.profil['id']}.json"
            requests.put(url, json={"pseudo": self.profil["pseudo"], "ts": ts}, timeout=3)
        except Exception:
            pass

    def ouvrir_palette_emojis(self, champ_cible):
        pop = ctk.CTkToplevel(self)
        pop.title("Emojis")
        pop.geometry("310x210")
        pop.resizable(False, False)
        pop.attributes("-topmost", True)

        emojis = [
            "😀", "😂", "🤣", "😎", "😉", "🤔",
            "🔥", "💀", "👻", "👾", "🤖", "💻",
            "🔒", "🔑", "🛡️", "⚠️", "✅", "❌",
            "👍", "👎", "👏", "🙏", "💪", "🚀"
        ]

        grille = ctk.CTkFrame(pop, fg_color="transparent")
        grille.pack(expand=True, fill="both", padx=10, pady=10)

        for idx, em in enumerate(emojis):
            r, c = divmod(idx, 6)
            btn = ctk.CTkButton(
                grille, text=em, width=42, height=38, font=("Arial", 18),
                fg_color="#22262e", hover_color="#333945",
                command=lambda e=em: self.inserer_emoji(champ_cible, e, pop)
            )
            btn.grid(row=r, column=c, padx=3, pady=3)

    def inserer_emoji(self, champ_cible, emoji, fenetre_pop):
        champ_cible.insert("end", emoji)
        champ_cible.focus()
        fenetre_pop.destroy()

    def formater_taille(self, octets):
        for unite in ["o", "Ko", "Mo", "Go", "To"]:
            if octets < 1024:
                return f"{octets:.2f} {unite}"
            octets /= 1024
        return f"{octets:.2f} To"

    def choisir_gros_fichier(self, mode):
        if mode == "prive" and not self.destinataire_prive_id:
            return
        fichier = filedialog.askopenfilename(
            title="Sélectionner un logiciel (.exe, .deb), une archive ou un .iso",
            filetypes=[("Tous les fichiers", "*.*"), ("Logiciels & ISO", "*.exe *.deb *.iso *.zip *.rar *.7z *.tar.gz *.apk")]
        )
        if not fichier:
            return
        threading.Thread(target=self.uploader_gros_fichier, args=(mode, fichier), daemon=True).start()

    def uploader_gros_fichier(self, mode, chemin_fichier):
        lbl_statut = self.lbl_typing_groupe if mode == "groupe" else self.lbl_typing_prive
        nom_fichier = os.path.basename(chemin_fichier)
        taille_str = self.formater_taille(os.path.getsize(chemin_fichier))

        self.after(0, lambda: lbl_statut.configure(text=f"⏳ Envoi de {nom_fichier} ({taille_str}) en cours... Ne fermez pas."))
        try:
            # 1. Trouver le meilleur serveur disponible sur Gofile
            srv_res = requests.get("https://gofile.io", timeout=10).json()
            serveur = srv_res["data"]["servers"][0]["name"]

            # 2. Envoyer le fichier en streaming (supporte plusieurs Go sans saturer la RAM)
            with open(chemin_fichier, "rb") as f:
                up_res = requests.post(
                    f"https://{serveur}.gofile.io/contents/uploadfile",
                    files={"file": (nom_fichier, f)},
                    timeout=3600
                ).json()

            if up_res.get("status") == "ok":
                lien_page = up_res["data"]["downloadPage"]
                payload = {
                    "msg_id": f"{self.profil['id']}_{int(time.time()*1000)}",
                    "auteur_id": self.profil["id"],
                    "auteur": self.profil["pseudo"],
                    "heure": datetime.now().strftime("%H:%M"),
                    "type": "fichier_lourd",
                    "nom_fichier": nom_fichier,
                    "taille": taille_str,
                    "lien": lien_page
                }
                self.poster_paquet_chiffre(mode, payload)
                self.after(0, lambda: lbl_statut.configure(text=""))
            else:
                self.after(0, lambda: lbl_statut.configure(text="❌ Échec de l'envoi du fichier."))
        except Exception:
            conteneur = self.scroll_chat_groupe if mode == "groupe" else self.scroll_chat_prive
            payload_err = {
                "msg_id": f"{self.profil['id']}_{int(time.time()*1000)}",
                    "auteur_id": self.profil["id"],
                "auteur": self.profil["pseudo"],
                "heure": datetime.now().strftime("%H:%M"),
                "type": "texte",
                "contenu": f"📁 {nom_fichier} ({taille_str})"
            }
            self.after(0, lambda: lbl_statut.configure(text=""))
            self.after(0, self.ajouter_bulle_message, conteneur, payload_err, None, None, True)

    def envoyer_texte(self, mode):
        entry = self.entry_msg_groupe if mode == "groupe" else self.entry_msg_prive
        texte = entry.get().strip()
        if not texte:
            return
        entry.delete(0, "end")

        payload = {
            "msg_id": f"{self.profil['id']}_{int(time.time()*1000)}",
                    "auteur_id": self.profil["id"],
            "auteur": self.profil["pseudo"],
            "heure": datetime.now().strftime("%H:%M"),
            "type": "texte",
            "contenu": texte
        }
        threading.Thread(target=self.poster_paquet_chiffre, args=(mode, payload), daemon=True).start()

    def envoyer_media(self, mode, type_media):
        if mode == "prive" and not self.destinataire_prive_id:
            return
        if type_media == "photo":
            fichier = filedialog.askopenfilename(title="Choisir une photo", filetypes=[("Images", "*.png *.jpg *.jpeg *.webp")])
        else:
            fichier = filedialog.askopenfilename(title="Choisir une vidéo (max 8 Mo)", filetypes=[("Vidéos", "*.mp4 *.mkv *.avi *.webm *.mov")])

        if not fichier:
            return

        taille_mo = os.path.getsize(fichier) / (1024 * 1024)
        if type_media == "video" and taille_mo > 8.5:
            self.log("Vidéo trop lourde (limite 8 Mo pour l'envoi rapide).")
            self.tabs.set("🛠️ OUTILS")
            return

        threading.Thread(target=self.traiter_et_envoyer_media, args=(mode, type_media, fichier), daemon=True).start()

    def traiter_et_envoyer_media(self, mode, type_media, chemin_fichier):
        try:
            nom_fichier = os.path.basename(chemin_fichier)
            if type_media == "photo":
                img = Image.open(chemin_fichier).convert("RGB")
                img.thumbnail((650, 650), Image.Resampling.LANCZOS)
                tampon = io.BytesIO()
                img.save(tampon, format="JPEG", quality=80)
                b64_data = base64.b64encode(tampon.getvalue()).decode("utf-8")
            else:
                with open(chemin_fichier, "rb") as f:
                    b64_data = base64.b64encode(f.read()).decode("utf-8")

            payload = {
                "msg_id": f"{self.profil['id']}_{int(time.time()*1000)}",
                    "auteur_id": self.profil["id"],
                "auteur": self.profil["pseudo"],
                "heure": datetime.now().strftime("%H:%M"),
                "type": type_media,
                "nom_fichier": nom_fichier,
                "contenu": b64_data
            }
            self.poster_paquet_chiffre(mode, payload)
        except Exception as e:
            print("Erreur media:", e)

    def poster_paquet_chiffre(self, mode, payload_dict):
        conteneur = self.scroll_chat_groupe if mode == "groupe" else self.scroll_chat_prive
        try:
            json_clair = json.dumps(payload_dict).encode("utf-8")
            token_chiffre = cipher.encrypt(json_clair).decode("utf-8")
            if mode == "groupe":
                url = f"{FIREBASE_URL}/chat_groupe.json"
            else:
                canal = self.get_canal_prive()
                if not canal:
                    self.after(0, self.ajouter_bulle_message, conteneur, payload_dict, None, None, True)
                    return
                url = f"{FIREBASE_URL}/chat_prive/{canal}.json"
            resp = requests.post(url, json={"blob": token_chiffre}, timeout=8)
            if resp.status_code != 200:
                self.after(0, self.ajouter_bulle_message, conteneur, payload_dict, None, None, True)
        except Exception:
            self.after(0, self.ajouter_bulle_message, conteneur, payload_dict, None, None, True)

    def boucle_synchronisation_globale(self):
        self.publier_profil_annuaire()
        compteur_presence = 0
        while self.session_active:
            try:
                # 0. Vérification des mises à jour disponibles
                if time.time() >= self.prochain_rappel_maj and not self.fenetre_maj_ouverte:
                    try:
                        res_upd = requests.get(f"{FIREBASE_URL}/config_update.json", timeout=5).json()
                        if res_upd and isinstance(res_upd, dict):
                            v_distante = str(res_upd.get("version", VERSION_ACTUELLE))
                            if v_distante != VERSION_ACTUELLE:
                                lien_maj = res_upd.get("url_linux", "") if sys.platform.startswith("linux") else res_upd.get("url_windows", res_upd.get("url_linux", ""))
                                notes_maj = res_upd.get("notes", "Nouvelles fonctionnalités et améliorations de sécurité.")
                                self.after(0, self.afficher_alerte_mise_a_jour, v_distante, lien_maj, notes_maj)
                    except Exception:
                        pass

                # 1. Toutes les 9 secondes : présence + annuaire
                if compteur_presence % 3 == 0:
                    if self.profil and "id" in self.profil:
                        requests.patch(f"{FIREBASE_URL}/membres/{self.profil['id']}.json", json={"last_seen": time.time()}, timeout=5)
                    res_m = requests.get(f"{FIREBASE_URL}/membres.json", timeout=6).json()
                    if res_m and self.session_active:
                        self.membres_cache = res_m
                        self.after(0, self.afficher_liste_membres, res_m)

                # 2. Messages du GROUPE NEXUS
                res_g = requests.get(f"{FIREBASE_URL}/chat_groupe.json?orderBy=\"$key\"&limitToLast=25", timeout=6).json()
                if self.session_active:
                    cles_actives_g = set(res_g.keys()) if isinstance(res_g, dict) else set()
                    for ancien_mid in list(self.msgs_groupe_vus):
                        if ancien_mid not in cles_actives_g and ancien_mid in self.widgets_messages:
                            w = self.widgets_messages.pop(ancien_mid, None)
                            if w:
                                self.after(0, w.destroy)
                if res_g and self.session_active:
                    for mid, val in res_g.items():
                        vu_par = val.get("vu_par", {})
                        if mid not in self.msgs_groupe_vus:
                            self.msgs_groupe_vus.add(mid)
                            self.decoder_et_afficher(val.get("blob", ""), self.scroll_chat_groupe, "groupe", None, mid, vu_par)
                        else:
                            self.after(0, self.maj_coches_visuelles, mid, vu_par)

                # Vérifier qui écrit dans GROUPE NEXUS
                res_tg = requests.get(f"{FIREBASE_URL}/typing/groupe.json", timeout=4).json()
                self.after(0, self.maj_indicateur_typing, self.lbl_typing_groupe, res_tg)

                # 3. Messages PRIVÉS du destinataire sélectionné
                canal = self.get_canal_prive()
                if canal:
                    res_p = requests.get(f"{FIREBASE_URL}/chat_prive/{canal}.json?orderBy=\"$key\"&limitToLast=25", timeout=6).json()
                    if self.session_active:
                        cles_actives_p = set(res_p.keys()) if isinstance(res_p, dict) else set()
                        for ancien_mid in list(self.msgs_prives_vus):
                            if ancien_mid not in cles_actives_p and ancien_mid in self.widgets_messages:
                                w = self.widgets_messages.pop(ancien_mid, None)
                                if w:
                                    self.after(0, w.destroy)
                    if res_p and self.session_active:
                        for mid, val in res_p.items():
                            vu_par = val.get("vu_par", {})
                            if mid not in self.msgs_prives_vus:
                                self.msgs_prives_vus.add(mid)
                                self.decoder_et_afficher(val.get("blob", ""), self.scroll_chat_prive, "prive", canal, mid, vu_par)
                            else:
                                self.after(0, self.maj_coches_visuelles, mid, vu_par)

                    # Vérifier qui écrit en PRIVÉ
                    res_tp = requests.get(f"{FIREBASE_URL}/typing/prive/{canal}.json", timeout=4).json()
                    self.after(0, self.maj_indicateur_typing, self.lbl_typing_prive, res_tp)

            except Exception:
                pass
            compteur_presence += 1
            time.sleep(2)

    def maj_indicateur_typing(self, label_widget, typing_dict):
        if not self.session_active:
            return
        if not typing_dict or not isinstance(typing_dict, dict):
            label_widget.configure(text="")
            return
        maintenant = time.time()
        ecrivains = []
        for uid, info in typing_dict.items():
            if self.profil and uid != self.profil.get("id"):
                if maintenant - info.get("ts", 0) < 4.5:
                    ecrivains.append(info.get("pseudo", "Quelqu'un"))
        if ecrivains:
            noms = ", ".join(ecrivains)
            verbe = "sont en train d'écrire..." if len(ecrivains) > 1 else "est en train d'écrire..."
            label_widget.configure(text=f"✍️ {noms} {verbe}")
        else:
            label_widget.configure(text="")

    def marquer_comme_vu(self, mode, canal, msg_id):
        if not self.profil:
            return
        try:
            uid = self.profil["id"]
            if mode == "groupe":
                url = f"{FIREBASE_URL}/chat_groupe/{msg_id}/vu_par/{uid}.json"
            else:
                url = f"{FIREBASE_URL}/chat_prive/{canal}/{msg_id}/vu_par/{uid}.json"
            requests.put(url, json=True, timeout=4)
        except Exception:
            pass

    def maj_coches_visuelles(self, msg_id, vu_par):
        if msg_id not in self.labels_coches:
            return
        lbl = self.labels_coches[msg_id]
        # Vérifier si au moins une personne autre que moi a lu le message
        lecteurs = [uid for uid in (vu_par or {}).keys() if self.profil and uid != self.profil.get("id")]
        if lecteurs:
            lbl.configure(text="✓✓", text_color="#38bdf8")
        else:
            lbl.configure(text="✓", text_color="#888888")

    def decoder_et_afficher(self, blob, conteneur_scroll, mode="groupe", canal=None, msg_id=None, vu_par=None):
        if not blob:
            return
        try:

            clair = cipher.decrypt(blob.encode("utf-8")).decode("utf-8")
            data = json.loads(clair)
            if self.profil and data.get("auteur_id") != self.profil.get("id") and msg_id:
                threading.Thread(target=self.marquer_comme_vu, args=(mode, canal, msg_id), daemon=True).start()
            self.after(0, self.ajouter_bulle_message, conteneur_scroll, data, msg_id, vu_par)
        except Exception:
            pass

    def ajouter_bulle_message(self, conteneur, data, msg_id=None, vu_par=None, echec_envoi=False):
        id_unique = msg_id or data.get('msg_id') or str(hash(str(data)))
        if id_unique in self.messages_masques_locaux:
            return
        if not self.session_active:
            return
        est_moi = (self.profil and data.get("auteur_id") == self.profil.get("id"))
        if echec_envoi:
            couleur_fond = "#3b1b1b"
        else:
            couleur_fond = "#1b3b2b" if est_moi else "#22262e"
        alignement = "e" if est_moi else "w"

        bulle = ctk.CTkFrame(conteneur, fg_color=couleur_fond, corner_radius=10, border_width=1 if echec_envoi else 0, border_color="#ff4444")
        bulle.pack(anchor=alignement, pady=4, padx=8)
        bulle.bind("<Button-3>", lambda e, b=bulle, d=data, mid=(data.get("msg_id") or str(hash(str(data)))): self.ouvrir_menu_suppression(b, d, mid, None, None))

        self.widgets_messages[id_unique] = bulle
        self.widgets_messages[id_unique] = bulle
        header_frame = ctk.CTkFrame(bulle, fg_color="transparent")
        header_frame.pack(fill="x", padx=10, pady=(5, 2))
        ctk.CTkButton(header_frame, text="🗑️", width=24, height=20, fg_color="transparent", hover_color="#333333", text_color="#cccccc", font=("Arial", 12), command=lambda b=bulle, d=data, mid=id_unique: self.ouvrir_menu_suppression(b, d, mid, None, None)).pack(side="right", padx=(6, 0))

        en_tete = f"{data.get('auteur', 'Agent')} • {data.get('heure', '')}"
        ctk.CTkLabel(header_frame, text=en_tete, font=("Courier", 10, "bold"), text_color="#ff6666" if echec_envoi else ("#00ff88" if est_moi else "#8ab4f8")).pack(side="left")

        if echec_envoi:
            ctk.CTkLabel(header_frame, text="⚠️ Non envoyé", font=("Courier", 10, "bold"), text_color="#ff4444").pack(side="right", padx=(10, 0))
        elif est_moi and msg_id:
            lecteurs = [uid for uid in (vu_par or {}).keys() if uid != self.profil.get("id")]
            txt_coche = "✓✓" if lecteurs else "✓"
            col_coche = "#38bdf8" if lecteurs else "#888888"
            lbl_coche = ctk.CTkLabel(header_frame, text=txt_coche, font=("Arial", 12, "bold"), text_color=col_coche)
            lbl_coche.pack(side="right", padx=(10, 0))
            self.labels_coches[msg_id] = lbl_coche

        t_msg = data.get("type", "texte")
        if t_msg == "texte":
            ctk.CTkLabel(bulle, text=data.get("contenu", ""), font=("Arial", 13), text_color="#ffffff", wraplength=360, justify="left").pack(anchor="w", padx=10, pady=(0, 7))

        elif t_msg == "photo":
            try:
                raw = base64.b64decode(data.get("contenu", ""))
                pil_img = Image.open(io.BytesIO(raw))
                pil_img.thumbnail((260, 260), Image.Resampling.LANCZOS)
                ctk_img = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=pil_img.size)
                ctk.CTkLabel(bulle, text="", image=ctk_img).pack(padx=10, pady=(2, 8))
            except Exception:
                ctk.CTkLabel(bulle, text="[Image illisible]", text_color="#ff4444").pack(padx=10, pady=5)

        elif t_msg == "fichier_lourd":
            nom_f = data.get("nom_fichier", "logiciel.bin")
            taille_f = data.get("taille", "")
            lien_f = data.get("lien", "")
            cadre_f = ctk.CTkFrame(bulle, fg_color="#16191e", corner_radius=8)
            cadre_f.pack(padx=10, pady=(4, 8), fill="x")
            ctk.CTkLabel(cadre_f, text=f"📦 {nom_f}", font=("Courier", 12, "bold"), text_color="#ffffff").pack(anchor="w", padx=10, pady=(6, 2))
            ctk.CTkLabel(cadre_f, text=f"Taille : {taille_f} • Transfert Haute Vitesse", font=("Courier", 10), text_color="#aaaaaa").pack(anchor="w", padx=10, pady=(0, 6))
            ctk.CTkButton(
                cadre_f,
                text="⬇️ Télécharger le fichier",
                fg_color="#00aa55",
                hover_color="#008844",
                command=lambda u=lien_f: __import__("webbrowser").open(u)
            ).pack(padx=10, pady=(0, 8), fill="x")

        elif t_msg == "video":
            nom_v = data.get("nom_fichier", "video.mp4")
            chemin_local = os.path.join(DOSSIER_MEDIAS, f"{secrets.token_hex(4)}_{nom_v}")
            try:
                with open(chemin_local, "wb") as f:
                    f.write(base64.b64decode(data.get("contenu", "")))
                ctk.CTkButton(
                    bulle,
                    text=f"▶️ Lire la vidéo ({nom_v[:18]})",
                    fg_color="#1f6aa5",
                    command=lambda p=chemin_local: self.ouvrir_video_systeme(p)
                ).pack(padx=10, pady=(4, 8))
            except Exception:
                ctk.CTkLabel(bulle, text="[Erreur vidéo]", text_color="#ff4444").pack(padx=10, pady=5)

        # Défiler automatiquement vers le bas
        conteneur._parent_canvas.yview_moveto(1.0)

    def ouvrir_video_systeme(self, chemin):
        try:
            if sys.platform.startswith("linux"):
                subprocess.Popen(["xdg-open", chemin])
            elif sys.platform == "win32":
                os.startfile(chemin)
        except Exception:
            pass

    def afficher_liste_membres(self, membres_dict):
        if not self.session_active:
            return
        for w in self.scroll_membres.winfo_children():
            w.destroy()

        total = len(membres_dict)
        maintenant = time.time()
        en_ligne_count = 0
        autres_pseudos = []

        membres_tries = sorted(
            membres_dict.items(),
            key=lambda item: (maintenant - item[1].get("last_seen", 0)) < 25,
            reverse=True
        )

        for mid, info in membres_tries:
            est_en_ligne = (maintenant - info.get("last_seen", 0)) < 25
            if est_en_ligne:
                en_ligne_count += 1

            pseudo = info.get("pseudo", "Inconnu")
            if self.profil and mid != self.profil.get("id"):
                autres_pseudos.append(pseudo)

            carte = ctk.CTkFrame(self.scroll_membres, fg_color="#22262e", corner_radius=8)
            carte.pack(fill="x", pady=4, padx=3)

            avatar = self.preparer_avatar(info.get("avatar", ""), taille=(38, 38), est_base64=True)
            ctk.CTkLabel(carte, text="", image=avatar).pack(side="left", padx=(8, 6), pady=6)

            infos_frame = ctk.CTkFrame(carte, fg_color="transparent")
            infos_frame.pack(side="left", fill="both", expand=True, pady=4)




            ligne_nom = ctk.CTkFrame(infos_frame, fg_color="transparent")
            ligne_nom.pack(fill="x")

            couleur_pastille = "#00ff66" if est_en_ligne else "#6e7681"
            ctk.CTkLabel(ligne_nom, text="●", font=("Arial", 14, "bold"), text_color=couleur_pastille).pack(side="left", padx=(0, 5))

            nom_affiche = f"{pseudo} (Vous)" if (self.profil and mid == self.profil.get("id")) else pseudo
            ctk.CTkLabel(ligne_nom, text=nom_affiche, font=("Courier", 12, "bold"), text_color="#ffffff", anchor="w").pack(side="left")

            statut_texte = "En ligne" if est_en_ligne else f"Inscrit le {info.get('date', 'N/A')}"
            couleur_statut = "#00ff66" if est_en_ligne else "#999999"
            ctk.CTkLabel(infos_frame, text=statut_texte, font=("Courier", 10), text_color=couleur_statut, anchor="w").pack(fill="x")

        self.lbl_compteur.configure(text=f"👥 MEMBRES : {total} ({en_ligne_count} en ligne)")

        if autres_pseudos:
            actuel = self.combo_destinataire.get()
            self.combo_destinataire.configure(values=autres_pseudos)
            if actuel not in autres_pseudos:
                self.combo_destinataire.set(autres_pseudos[0])
                self.changer_destinataire(autres_pseudos[0])
        else:
            self.combo_destinataire.configure(values=["Aucun autre membre"])
            self.combo_destinataire.set("Aucun autre membre")

    def nettoyer_ecran(self):
        for widget in self.winfo_children():
            widget.destroy()

    def log(self, message):
        self.console.insert("end", f"[*] {message}\n")
        self.console.see("end")

    def generer_mdp(self):
        alphabet = string.ascii_letters + string.digits + "!@#$%^&*"
        mdp = ''.join(secrets.choice(alphabet) for _ in range(24))
        self.entry_pass.delete(0, "end")
        self.entry_pass.insert(0, mdp)
        self.log("Nouvelle clé cryptographique générée.")

    def verifier_ip(self):
        self.log("Recherche de l'adresse IP externe...")
        try:
            ip = urllib.request.urlopen("https://ipify.org", timeout=5).read().decode("utf-8")
            self.log(f"IP Publique détectée : {ip}")
        except Exception as e:
            self.log(f"Erreur réseau : {e}")

if __name__ == "__main__":
    app = CyberToolApp()
    app.mainloop()
