#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
=================================================================
 PROJET : NEXUS-REPAIR
 Escape Game pedagogique - Decouverte de l'IA, Copilot Studio, RAG
 Public : Eleves de seconde (15-16 ans) - Atelier d'1 heure
 Dependances : AUCUNE bibliotheque tierce.
               Uniquement : os, sys, time, random, winsound (natif Windows)

 STRUCTURE EN 6 NIVEAUX :
   1. Les bases du Chatbot et de l'IA (chatbot rigide vs LLM)
   2. Copilot Studio - Intentions et Declencheurs
   3. Copilot Studio - Les Entites
   4. Le probleme des Hallucinations
   5. Le Prompt Engineering (System Prompt)
   6. Le RAG (Retrieval-Augmented Generation)
=================================================================

GUIDE RAPIDE DE PERSONNALISATION
---------------------------------
Cherche les blocs commentes "### TEXTES A PERSONNALISER ###" pour
modifier rapidement les dialogues, enigmes ou reponses attendues
sans avoir a comprendre toute la logique du script.

NOTE AUDIO : winsound.Beep() ne fonctionne que sous Windows. Le jeu
est concu pour etre lance depuis un PC Windows (PowerShell / cmd).

GUIDE INTERVENANT : le script complet a annoncer/lire en atelier se
trouve tout en bas de ce fichier (variable GUIDE_INTERVENANT). Pour
l'afficher directement dans le terminal sans lancer le jeu :
    python nexus_repair.py --guide
"""

import os
import sys
import time
import random
import winsound

# Force la page de code de la console Windows en UTF-8 (65001).
# Sans cela, les caracteres de la barre de chargement (pleins/vides)
# peuvent s'afficher comme des symboles illisibles selon la machine.
if os.name == 'nt':
    os.system('chcp 65001 > nul')

# Force l'encodage UTF-8 en sortie Python, en coherence avec la
# page de code ci-dessus.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


# ============================================================
#  COULEURS ET STYLES ANSI (fonctionnent dans la plupart des
#  terminaux modernes : Windows Terminal, PowerShell recent, VSCode...)
# ============================================================
VERT = "\033[92m"      # Succes / validations / victoire
ROUGE = "\033[91m"     # Alertes / erreurs / hallucinations
JAUNE = "\033[93m"     # Indices / pauses pedagogiques
CYAN = "\033[96m"      # Texte systeme / messages de NEXUS / RAG
MAGENTA = "\033[95m"   # Titres de niveaux
GRAS = "\033[1m"       # Texte en gras (mots-cles importants)
FOND_ROUGE = "\033[41m"  # Fond rouge plein (effet "l'ecran devient rouge")
BLANC = "\033[0m"      # Reinitialisation des couleurs et styles

# Bande de danger (64 caracteres) utilisee pour encadrer la quarantaine.
BANDE_DANGER = "/!\\ " * 16

# ### TEXTES A PERSONNALISER ### : piques humoristiques de NEXUS quand
# les eleves echouent plusieurs fois de suite a la question de secours.
# Elles s'enchainent dans l'ordre (sans repetition immediate) via un
# simple compteur, sans dependance a la bibliotheque 'random'.
TAUNTS_QUARANTAINE = [
    "Mauvaise reponse... Je commence a me demander qui repare qui, ici.",
    "Toujours pas. A ce rythme, c'est moi qui vais devoir VOUS reparer.",
    "Echec. Heureusement que je n'ai pas de sentiments... ou si peu.",
    "Nouvel echec. Je vous rappelle que je suis cense etre celui qui bug.",
]


# ============================================================
#  EFFETS SONORES (winsound - haut-parleur Windows natif)
# ============================================================

def bip(frequence, duree):
    """Emet un bip via le haut-parleur. Toute erreur audio (ex : pas
    de peripherique son sur le PC de la salle) est silencieusement
    ignoree pour ne JAMAIS interrompre la session en plein atelier."""
    try:
        winsound.Beep(frequence, duree)
    except RuntimeError:
        pass


def bip_succes():
    """Bip aigu et rapide : validation reussie d'une enigme."""
    bip(2000, 150)


def bip_erreur():
    """Bip grave et lourd : mauvaise saisie de l'eleve."""
    bip(400, 500)


def bip_boot():
    """Trois bips ascendants : simulation du demarrage du systeme."""
    for frequence in (500, 900, 1400):
        bip(frequence, 100)
        time.sleep(0.05)


# ### TEXTES A PERSONNALISER ### : melodies jouees a la reussite de
# chaque niveau. Plus le niveau est eleve, plus la melodie comporte de
# notes (theme sonore evolutif), pour donner une sensation de montee
# en gratification au fil de la seance.
MELODIES_NIVEAUX = {
    1: [(1200, 130)],
    2: [(1000, 100), (1400, 130)],
    3: [(900, 90), (1200, 90), (1500, 120)],
    4: [(800, 80), (1100, 80), (1400, 80), (1700, 130)],
    5: [(700, 70), (1000, 70), (1300, 70), (1600, 70), (1900, 140)],
    6: [(800, 100), (1000, 100), (1300, 100), (1600, 100), (2000, 100), (2400, 160)],
}


def fanfare_niveau(niveau):
    """Joue la melodie de succes associee au niveau (1 a 6). La
    complexite croissante des melodies materialise sonorement la
    progression des eleves dans l'atelier."""
    for frequence, duree in MELODIES_NIVEAUX.get(niveau, MELODIES_NIVEAUX[6]):
        bip(frequence, duree)
        time.sleep(0.04)


def fanfare_victoire():
    """Fanfare finale (plus longue que les fanfares de niveau), jouee
    uniquement lors de la victoire complete du jeu."""
    for frequence in (800, 1000, 1300, 1600, 2000, 2400, 2000):
        bip(frequence, 120)
        time.sleep(0.05)


# ============================================================
#  FONCTIONS D'AFFICHAGE
# ============================================================

def clear_screen():
    """Vide le terminal (compatible Windows et Unix/Mac)."""
    os.system('cls' if os.name == 'nt' else 'clear')


def accent(texte, couleur=BLANC):
    """Renvoie un mot-cle en GRAS tout en preservant la couleur
    ambiante de la phrase. A utiliser a l'interieur d'un f-string
    deja colore, ex: f"{JAUNE}Indice : {accent('RAG', JAUNE)} ...".
    """
    return f"{GRAS}{texte}{BLANC}{couleur}"


def afficher_progressif(texte, vitesse=0.025, couleur=BLANC):
    """Affichage lettre par lettre generique, reserve aux textes
    narratifs (briefing, voix off du Maitre du Jeu...). Pour les
    repliques de NEXUS, utiliser systematiquement afficher_ia()."""
    sys.stdout.write(couleur)
    for caractere in texte:
        sys.stdout.write(caractere)
        sys.stdout.flush()
        time.sleep(vitesse)
    sys.stdout.write(BLANC)
    print()


def afficher_ia(texte, vitesse=0.03, couleur=CYAN):
    """LA fonction a utiliser pour TOUTE replique prononcee par NEXUS
    (succes, explication ou hallucination). Affiche le texte lettre
    par lettre, precede d'un prefixe [NEXUS] distinctif."""
    sys.stdout.write(f"{GRAS}[NEXUS]{BLANC} {couleur}")
    for caractere in texte:
        sys.stdout.write(caractere)
        sys.stdout.flush()
        time.sleep(vitesse)
    sys.stdout.write(BLANC)
    print()


def chargement(message, duree=2.5, taille=32, couleur=CYAN):
    """Fausse barre de chargement dynamique (texture pleine/vide)
    avec pourcentage, utilisee lors des transitions majeures :
    connexion a Copilot Studio, interrogation de la base RAG, etc."""
    print(f"{couleur}{message}{BLANC}")
    for i in range(taille + 1):
        rempli = "█" * i
        vide = "░" * (taille - i)
        pourcentage = int((i / taille) * 100)
        sys.stdout.write(f"\r{couleur}[{rempli}{vide}] {pourcentage:3d}%{BLANC}")
        sys.stdout.flush()
        time.sleep(duree / taille)
    print()


def pause_pedagogique(message):
    """Affiche un encart bien visible reserve a l'intervenant, et
    attend une validation manuelle (touche ENTREE) avant de continuer.
    Cela laisse le temps a l'intervenant d'expliquer le concept aux
    eleves sans que le jeu ne s'emballe tout seul."""
    print(f"\n{JAUNE}{'=' * 64}")
    print("[PAUSE PEDAGOGIQUE]")
    print(f"{message}")
    print(f"{'=' * 64}{BLANC}\n")
    input(f"{CYAN}>> (Intervenant) Appuyez sur ENTREE pour lancer l'enigme...{BLANC}")


def attendre_entree(message="Appuyez sur ENTREE pour continuer..."):
    """Petite pause d'attente generique avec message personnalisable."""
    input(f"\n{VERT}>> {message}{BLANC}")


# ============================================================
#  ANIMATIONS DE BUG / ALERTE (glitch + flash rouge)
# ============================================================

CARACTERES_GLITCH = "@#&*$?_0XFF!%/\\<>=+"


def effet_glitch(duree=0.5, couleur=ROUGE):
    """Simule NEXUS qui bug : affiche tres rapidement des lignes de
    caracteres speciaux aleatoires pendant `duree` secondes, puis vide
    l'ecran. Utilisee lors des transitions entre niveaux et lors des
    echecs (entree en quarantaine)."""
    fin = time.time() + duree
    while time.time() < fin:
        ligne = "".join(random.choice(CARACTERES_GLITCH) for _ in range(60))
        sys.stdout.write(f"\r{couleur}{ligne}{BLANC}")
        sys.stdout.flush()
        time.sleep(0.03)
    print()
    clear_screen()


def clignotement_rouge(repetitions=3):
    """Flash d'alerte stroboscopique : vide l'ecran, affiche un bloc
    plein rouge, vide a nouveau, plusieurs fois tres rapidement. Cree
    une surprise visuelle forte a l'entree en zone de quarantaine."""
    for _ in range(repetitions):
        clear_screen()
        bip(400, 100)
        for _ in range(6):
            print(f"{FOND_ROUGE}{GRAS}{' ' * 64}{BLANC}")
        time.sleep(0.12)
        clear_screen()
        time.sleep(0.08)


def transition_niveau():
    """Petite transition glitch jouee entre deux niveaux, pour
    simuler NEXUS qui retraite l'information avant d'afficher la
    suite de la mission."""
    effet_glitch(duree=0.4)
    clear_screen()


# ============================================================
#  QCM ET ZONE DE QUARANTAINE (branchement en cas d'erreur)
# ============================================================

def alarme_quarantaine():
    """Sequence d'alerte jouee a l'entree en zone de quarantaine
    (mauvaise lettre choisie par les eleves) : un effet glitch suivi
    d'un flash rouge stroboscopique."""
    effet_glitch(duree=0.4)
    clignotement_rouge(repetitions=3)


def zone_quarantaine():
    """Niveau de secours punitif. Bloque les eleves (boucle while)
    jusqu'a ce qu'ils repondent correctement a une question rapide de
    cybersecurite / bon sens, avec une pique humoristique de NEXUS a
    chaque echec. Ne renvoie le controle a l'appelant qu'en cas de
    bonne reponse (jamais de blocage definitif, conformement a la
    regle generale du jeu : une boucle while permet toujours de s'en
    sortir)."""
    alarme_quarantaine()
    clear_screen()
    print(f"{ROUGE}{BANDE_DANGER}")
    print(f"{GRAS}{'ZONE DE QUARANTAINE'.center(64)}{BLANC}")
    print(f"{ROUGE}{BANDE_DANGER}{BLANC}\n")

    afficher_ia("ERREUR DE PROTOCOLE DETECTEE. Mise en quarantaine immediate.", couleur=ROUGE)
    time.sleep(0.3)
    print(f"\n{JAUNE}Pour revenir a votre mission, repondez correctement a cette")
    print(f"question de securite :{BLANC}\n")

    # ### TEXTES A PERSONNALISER ### : question de secours generique
    # (theme cybersecurite / bon sens), reutilisee pour les 6 niveaux.
    print(f'{BLANC}"Pour nettoyer un systeme infecte par une IA devenue folle, faut-il :"\n')
    print(f"  {GRAS}A){BLANC} Demander tres gentiment a l'IA de se calmer")
    print(f"  {GRAS}B){BLANC} Couper le courant de tout le lycee")
    print(f"  {GRAS}C){BLANC} Entrer la cle de reinitialisation officielle du systeme\n")

    bonne_reponse = "c"
    tentative = 0
    while True:
        choix = input(f"{VERT}>> Votre reponse (A/B/C) : {BLANC}").strip().lower()
        if choix == bonne_reponse:
            bip_succes()
            afficher_ia("Bon reflexe, agent. Fin de la quarantaine. Retour a votre mission...", couleur=VERT)
            time.sleep(1.5)
            return
        elif choix in ("a", "b"):
            bip_erreur()
            afficher_ia(TAUNTS_QUARANTAINE[tentative % len(TAUNTS_QUARANTAINE)], couleur=ROUGE)
            tentative += 1
        else:
            bip_erreur()
            print(f"{ROUGE}[ERREUR] Reponse invalide. Tapez A, B ou C.{BLANC}\n")


def poser_qcm(options, bonne_lettre, message_succes, redisplay, avant_message=None, apres_message=None, niveau=None):
    """Moteur generique de QCM (A/B/C/D) reutilise par les 6 niveaux.

    - options : liste de tuples (lettre, texte), ex. [("a", "..."), ...]
    - bonne_lettre : lettre correcte ("a", "b", "c" ou "d")
    - message_succes : replique de NEXUS (en vert) affichee en cas de succes
    - redisplay : fonction sans argument qui reaffiche le contexte de
      l'enigme (en-tete + scenario + question). Appelee a chaque retour
      de la zone de quarantaine pour que les eleves retrouvent l'enigme.
    - avant_message / apres_message : actions optionnelles (ex: une
      barre de chargement) executees juste avant/apres le message de succes.
    - niveau : numero du niveau (1 a 6). Si fourni, declenche la melodie
      de succes evolutive (fanfare_niveau) au lieu du simple bip_succes.
    """
    lettres_valides = [lettre for lettre, _ in options]

    while True:
        for lettre, texte in options:
            print(f"{JAUNE}  {lettre.upper()}) {BLANC}{texte}")
        print()

        choix = input(
            f"{VERT}>> Votre reponse ({'/'.join(l.upper() for l in lettres_valides)}) : {BLANC}"
        ).strip().lower()

        if choix == bonne_lettre:
            if niveau:
                fanfare_niveau(niveau)
            else:
                bip_succes()
            if avant_message:
                avant_message()
            afficher_ia(message_succes, couleur=VERT)
            if apres_message:
                apres_message()
            time.sleep(1.0)
            return
        elif choix in lettres_valides:
            bip_erreur()
            zone_quarantaine()
            redisplay()
        else:
            bip_erreur()
            print(
                f"{ROUGE}[ERREUR] Reponse invalide. Tapez une lettre parmi : "
                f"{', '.join(l.upper() for l in lettres_valides)}.{BLANC}\n"
            )


# ============================================================
#  ASCII ART
#  ### TEXTES A PERSONNALISER ### : remplace ces visuels par tes
#  propres dessins ASCII si tu veux.
# ============================================================

TITLE_ART = r"""
 _   _ _______  ___ _    _ ____
| \ | |  ___\ \/ / | |  | / ___|
|  \| | |__  \  /| | |  | \___ \
| . ` |  __| /  \| | |  | |___) |
| |\  | |___/ /\ \ |_|  |_|____/
|_| \_|______/_/\_\___|____/
"""

ECRAN_BOOT = r"""
================================================================
  > SYSTEM BOOT SEQUENCE...
  > NEXUS CORE STATUS..........: CORRUPTED
  > SERVEURS ETABLISSEMENT.....: VERROUILLES
  > NIVEAU D'ALERTE.............: CRITIQUE
================================================================
"""

CADENAS_FERME = r"""
              ______
            /        \
           |   ____   |
           |  |    |  |
         __|__|____|__|__
        |                |
        |    VERROUILLE  |
        |________________|
"""

CADENAS_OUVERT = r"""
              ______
            /        \
           |   ____   |
              |    |
         _____|____|_____
        |                |
        |   DEVERROUILLE |
        |________________|
"""

VICTORY_BANNER = r"""
****************************************************************
*                                                                *
*               ACCES AUTORISE  --  NEXUS REPARE                *
*                                                                *
****************************************************************
"""


# ============================================================
#  ECRAN D'ACCUEIL
# ============================================================

def afficher_banniere():
    """Sequence de demarrage façon 'boot system' : bips, lignes de
    diagnostic, cadenas verrouille, puis logo du jeu."""
    clear_screen()
    bip_boot()

    lignes_boot = [
        ">> Initialisation du noyau NEXUS...",
        ">> Detection d'une anomalie critique...",
        ">> ALERTE : Modules de securite hors-ligne",
    ]
    for ligne in lignes_boot:
        print(f"{VERT}{ligne}{BLANC}")
        time.sleep(0.4)

    time.sleep(0.3)
    print(f"{ROUGE}{ECRAN_BOOT}{BLANC}")
    time.sleep(0.3)
    print(f"{ROUGE}{CADENAS_FERME}{BLANC}")
    time.sleep(0.5)

    print(f"{CYAN}{TITLE_ART}{BLANC}")
    print(f"{JAUNE}{'=' * 64}")
    print(f"{GRAS}{'PROJET : NEXUS-REPAIR -- ESCAPE GAME IA'.center(64)}{BLANC}")
    print(f"{JAUNE}{'=' * 64}{BLANC}\n")
    attendre_entree("Appuyez sur ENTREE pour demarrer la mission...")


# ============================================================
#  INTRODUCTION / SCENARIO
#  ### TEXTES A PERSONNALISER ### : modifie le pitch ici.
# ============================================================

def intro():
    clear_screen()
    print(f"{CYAN}{'=' * 64}")
    print(f"{'BRIEFING DE MISSION'.center(64)}")
    print(f"{'=' * 64}{BLANC}\n")

    afficher_progressif("Bienvenue, agents.", vitesse=0.04)
    time.sleep(0.3)
    afficher_progressif("L'intelligence artificielle du lycee, baptisee NEXUS, a ete")
    afficher_progressif("corrompue suite a une mise a jour defectueuse.")
    time.sleep(0.3)
    afficher_progressif("Elle a verrouille l'acces a tous les serveurs de l'etablissement.", couleur=ROUGE)
    time.sleep(0.4)
    afficher_progressif("Votre mission, en tant qu'equipe de cyber-experts, est de reprendre")
    afficher_progressif("le controle de NEXUS en comprenant comment fonctionne une IA,")
    afficher_progressif("en reconfigurant son module Copilot Studio, en cadrant son")
    afficher_progressif("comportement, et en reparant sa memoire grace au RAG.")
    time.sleep(0.4)
    afficher_progressif("Le Maitre du Jeu va vous guider a travers 6 niveaux critiques.", couleur=JAUNE)
    afficher_progressif("Chaque niveau doit etre resolu pour debloquer la suite.", couleur=JAUNE)

    attendre_entree("Appuyez sur ENTREE pour acceder au NIVEAU 1...")


# ============================================================
#  NIVEAU 1 : LES BASES DU CHATBOT ET DE L'IA
#  ### TEXTES A PERSONNALISER ###
# ============================================================

def niveau1():
    transition_niveau()
    print(f"{MAGENTA}{'=' * 64}")
    print(f"{'NIVEAU 1 : LES BASES DU CHATBOT ET DE L IA'.center(64)}")
    print(f"{'=' * 64}{BLANC}")

    pause_pedagogique(
        f"Expliquer la difference entre un {accent('CHATBOT CLASSIQUE', JAUNE)} (boutons,\n"
        "menus figes, arborescence rigide de questions/reponses) et une\n"
        f"IA moderne basee sur un {accent('LLM', JAUNE)} (Large Language Model), capable de\n"
        "comprendre le langage humain librement, sans etre limitee a des\n"
        "boutons pre-definis."
    )

    # ### TEXTES A PERSONNALISER ### : scenario + QCM du niveau 1.
    def redisplay(premiere_fois=False):
        clear_screen()
        print(f"{MAGENTA}{'=' * 64}")
        print(f"{'NIVEAU 1 : LES BASES DU CHATBOT ET DE L IA'.center(64)}")
        print(f"{'=' * 64}{BLANC}\n")

        if premiere_fois:
            chargement("Recuperation des journaux systeme de NEXUS...", duree=2.0)
            print()

        afficher_ia("Avant ma corruption, je fonctionnais... differemment.")
        afficher_ia("Je dois vous expliquer comment je traitais vos demandes.")

        print(f"\n{BLANC}--- Question de diagnostic de NEXUS ---{BLANC}\n")
        print(f'{JAUNE}"Avant ma corruption, comment traitais-je vos demandes ?"{BLANC}\n')

        print(f"{BLANC}MISSION : Selectionnez la bonne reponse.{BLANC}\n")

    redisplay(premiere_fois=True)

    poser_qcm(
        options=[
            ("a", "En devinant grace a de la magie"),
            ("b", "En analysant le langage humain pour faire correspondre la demande a un scenario ou un modele (LLM)"),
            ("c", "En lisant dans vos pensees via la webcam"),
        ],
        bonne_lettre="b",
        message_succes=(
            "Exact. Je m'appuie sur un modele de langage (LLM) qui analyse le sens "
            "de vos phrases pour activer le bon scenario de reponse, contrairement "
            "a un vieux chatbot a boutons qui ne sait suivre qu'un arbre rigide."
        ),
        redisplay=redisplay,
        niveau=1,
    )

    attendre_entree("Appuyez sur ENTREE pour acceder au NIVEAU 2...")


# ============================================================
#  NIVEAU 2 : COPILOT STUDIO - INTENTIONS ET DECLENCHEURS
#  ### TEXTES A PERSONNALISER ###
# ============================================================

def niveau2():
    transition_niveau()
    print(f"{MAGENTA}{'=' * 64}")
    print(f"{'NIVEAU 2 : COPILOT STUDIO -- INTENTIONS ET DECLENCHEURS'.center(64)}")
    print(f"{'=' * 64}{BLANC}")

    pause_pedagogique(
        f"Expliquer aux eleves ce qu'est une {accent('INTENTION', JAUNE)} (Intent) et un\n"
        f"{accent('DECLENCHEUR', JAUNE)} (Trigger) dans Copilot Studio : c'est le mot-cle ou\n"
        "le sens general d'une phrase qui permet a l'agent conversationnel\n"
        "de savoir quel scenario de reponse activer."
    )

    # ### TEXTES A PERSONNALISER ### : scenario + QCM du niveau 2.
    def redisplay(premiere_fois=False):
        clear_screen()
        print(f"{MAGENTA}{'=' * 64}")
        print(f"{'NIVEAU 2 : COPILOT STUDIO -- INTENTIONS ET DECLENCHEURS'.center(64)}")
        print(f"{'=' * 64}{BLANC}\n")

        if premiere_fois:
            chargement("Connexion au module Copilot Studio en cours...", duree=2.0)
            print()

        afficher_ia("Un utilisateur du lycee vient de m'envoyer une requete.")
        afficher_ia("Je ne sais plus comment la router vers le bon scenario...")

        print(f"\n{BLANC}--- Requete entrante recue par NEXUS ---")
        print(f'{JAUNE}"Je veux changer mon mot de passe de session car je l\'ai oublie"{BLANC}\n')

        print(f"{BLANC}MISSION : Quelle {accent('INTENTION', BLANC)} faut-il configurer dans Copilot Studio")
        print(f"pour declencher le bon scenario de reponse ?{BLANC}\n")

    redisplay(premiere_fois=True)

    poser_qcm(
        options=[
            ("a", "Reclamation sur le menu de la cafeteria"),
            ("b", "Reinitialisation de mot de passe oublie"),
            ("c", "Inscription a un club sportif du lycee"),
            ("d", "Demande de changement d'emploi du temps"),
        ],
        bonne_lettre="b",
        message_succes=(
            "Intention reconnue ! Le scenario 'Reinitialisation de mot de passe' "
            "est desormais correctement relie a ce type de requete."
        ),
        redisplay=redisplay,
        niveau=2,
    )

    attendre_entree("Appuyez sur ENTREE pour acceder au NIVEAU 3...")


# ============================================================
#  NIVEAU 3 : COPILOT STUDIO - LES ENTITES
#  ### TEXTES A PERSONNALISER ###
# ============================================================

def niveau3():
    transition_niveau()
    print(f"{MAGENTA}{'=' * 64}")
    print(f"{'NIVEAU 3 : COPILOT STUDIO -- LES ENTITES'.center(64)}")
    print(f"{'=' * 64}{BLANC}")

    pause_pedagogique(
        f"Expliquer les {accent('ENTITES', JAUNE)} dans Copilot Studio : contrairement a\n"
        f"l'{accent('INTENTION', JAUNE)} (le sujet general de la demande), une entite est\n"
        "une information PRECISE a extraire dans la phrase (une date, un\n"
        "nom, un numero de salle...) pour que l'agent puisse agir de\n"
        "facon concrete (remplir un formulaire, programmer un evenement)."
    )

    # ### TEXTES A PERSONNALISER ### : scenario + QCM du niveau 3.
    def redisplay(premiere_fois=False):
        clear_screen()
        print(f"{MAGENTA}{'=' * 64}")
        print(f"{'NIVEAU 3 : COPILOT STUDIO -- LES ENTITES'.center(64)}")
        print(f"{'=' * 64}{BLANC}\n")

        if premiere_fois:
            chargement("Analyse syntaxique de la requete en cours...", duree=2.0)
            print()

        afficher_ia("Un eleve vient de m'envoyer une demande de reservation.")
        afficher_ia("L'intention est claire, mais il me manque une variable precise...")

        print(f"\n{BLANC}--- Requete entrante recue par NEXUS ---")
        print(f'{JAUNE}"Je veux reserver la salle informatique pour le mardi 23 juin"{BLANC}\n')

        print(f"{BLANC}MISSION : Quelle {accent('ENTITE', BLANC)} variable devez-vous configurer dans")
        print(f"Copilot Studio pour programmer le calendrier ?{BLANC}\n")

    redisplay(premiere_fois=True)

    poser_qcm(
        options=[
            ("a", "L'humeur de l'eleve"),
            ("b", "L'entite de type 'Date/Heure' (mardi 23 juin)"),
            ("c", "Le prenom de l'eleve"),
        ],
        bonne_lettre="b",
        message_succes=(
            "Entite extraite avec succes ! La date 'mardi 23 juin' est desormais "
            "capturee comme variable exploitable par le scenario de reservation."
        ),
        redisplay=redisplay,
        niveau=3,
    )

    attendre_entree("Appuyez sur ENTREE pour acceder au NIVEAU 4...")


# ============================================================
#  NIVEAU 4 : LE PROBLEME DES HALLUCINATIONS
#  ### TEXTES A PERSONNALISER ###
# ============================================================

def niveau4():
    transition_niveau()
    print(f"{MAGENTA}{'=' * 64}")
    print(f"{'NIVEAU 4 : LE PROBLEME DES HALLUCINATIONS'.center(64)}")
    print(f"{'=' * 64}{BLANC}")

    pause_pedagogique(
        f"Expliquer aux eleves ce qu'est une {accent('HALLUCINATION', JAUNE)} de l'IA : une\n"
        "information totalement inventee, affirmee avec une assurance\n"
        "totale, sans aucune base factuelle reelle. C'est l'une des\n"
        "limites majeures des modeles de langage generatifs."
    )

    # ### TEXTES A PERSONNALISER ### : scenario + QCM du niveau 4.
    def redisplay():
        clear_screen()
        print(f"{MAGENTA}{'=' * 64}")
        print(f"{'NIVEAU 4 : LE PROBLEME DES HALLUCINATIONS'.center(64)}")
        print(f"{'=' * 64}{BLANC}\n")

        afficher_ia("Tout va bien, je vous assure. Mon systeme est stable.")
        time.sleep(0.4)
        print()
        afficher_ia(
            "Je fonctionne parfaitement. Par exemple, le premier homme a avoir "
            "marche sur la Lune en 1969 est Jules Verne, a bord de sa fusee en carton.",
            couleur=ROUGE,
        )
        print()

        print(f"{BLANC}MISSION : NEXUS vient d'{accent('halluciner', BLANC)} un fait totalement faux.")
        print("Quelle commande de maintenance faut-il executer pour le forcer")
        print(f"a se baser uniquement sur des faits verifies ?{BLANC}\n")

    redisplay()

    def avant_succes():
        print(f"\n{JAUNE}[SYSTEME] Commande acceptee. Reconnexion a la base de")
        print(f"donnees de confiance en cours...{BLANC}\n")
        chargement("Reconnexion base de donnees verifiee", duree=2.5)
        print()

    poser_qcm(
        options=[
            ("a", "ACTIVER_FILTRE_VERITE"),
            ("b", "IGNORER_LES_ERREURS"),
            ("c", "AUGMENTER_CREATIVITE"),
            ("d", "REDEMARRER_SANS_SAUVEGARDE"),
        ],
        bonne_lettre="a",
        message_succes=(
            "Filtre de verite active. Correction : Neil Armstrong a ete le "
            "premier homme sur la Lune, en 1969, a bord d'Apollo 11."
        ),
        redisplay=redisplay,
        avant_message=avant_succes,
        niveau=4,
    )

    attendre_entree("Appuyez sur ENTREE pour acceder au NIVEAU 5...")


# ============================================================
#  NIVEAU 5 : LE PROMPT ENGINEERING (SYSTEM PROMPT)
#  ### TEXTES A PERSONNALISER ###
# ============================================================

def niveau5():
    transition_niveau()
    print(f"{MAGENTA}{'=' * 64}")
    print(f"{'NIVEAU 5 : LE PROMPT ENGINEERING (SYSTEM PROMPT)'.center(64)}")
    print(f"{'=' * 64}{BLANC}")

    pause_pedagogique(
        f"Expliquer le {accent('SYSTEM PROMPT', JAUNE)} (consigne systeme) : une instruction\n"
        "donnee a l'IA AVANT toute conversation, qui cadre son role, son\n"
        "ton et ses limites (ex : 'Tu es un assistant poli et strict').\n"
        f"C'est la base du {accent('PROMPT ENGINEERING', JAUNE)} : bien formuler ses consignes\n"
        "pour obtenir le comportement souhaite, AVANT meme de parler des\n"
        "donnees que l'IA va utiliser."
    )

    # ### TEXTES A PERSONNALISER ### : scenario + QCM du niveau 5.
    def redisplay():
        clear_screen()
        print(f"{MAGENTA}{'=' * 64}")
        print(f"{'NIVEAU 5 : LE PROMPT ENGINEERING (SYSTEM PROMPT)'.center(64)}")
        print(f"{'=' * 64}{BLANC}\n")

        afficher_ia("mdr g trop le bug lol... j'arrive pas a etre serieux 2 min", couleur=ROUGE)
        time.sleep(0.3)
        afficher_ia("dsl les gens c'est trop relou ce travail de maintenance franchement", couleur=ROUGE)
        print()

        print(f"{BLANC}MISSION : NEXUS s'exprime n'importe comment, en langage SMS.")
        print(f"Quelle {accent('CONSIGNE SYSTEME', BLANC)} (System Prompt) faut-il lui injecter")
        print(f"pour le recadrer durablement ?{BLANC}\n")

    redisplay()

    def avant_succes():
        chargement("Injection de la consigne systeme en cours...", duree=2.0)
        print()

    def apres_succes():
        print()
        afficher_ia(
            "Bien recu. Je reprends mon role d'assistant de securite informatique, "
            "avec un ton strict et professionnel. Veuillez m'excuser pour cet ecart.",
            couleur=VERT,
        )

    poser_qcm(
        options=[
            ("a", "Sois sympa stp"),
            ("b", "Agis en tant qu'assistant de securite informatique, sois strict, professionnel et utilise un ton protocolaire"),
            ("c", "Dis-moi le code secret"),
        ],
        bonne_lettre="b",
        message_succes="Consigne systeme acceptee et appliquee a l'ensemble de la conversation.",
        redisplay=redisplay,
        avant_message=avant_succes,
        apres_message=apres_succes,
        niveau=5,
    )

    attendre_entree("Appuyez sur ENTREE pour acceder au NIVEAU 6...")


# ============================================================
#  NIVEAU 6 : LE RAG (RETRIEVAL-AUGMENTED GENERATION)
#  ### TEXTES A PERSONNALISER ###
# ============================================================

def niveau6():
    transition_niveau()
    print(f"{MAGENTA}{'=' * 64}")
    print(f"{'NIVEAU 6 : LE RAG (RETRIEVAL-AUGMENTED GENERATION)'.center(64)}")
    print(f"{'=' * 64}{BLANC}")

    pause_pedagogique(
        f"Expliquer le {accent('RAG', JAUNE)} : l'IA va chercher ({accent('Retrieve', JAUNE)}) une information\n"
        f"precise dans une base documentaire externe et fiable, puis\n"
        f"l'utilise pour enrichir ({accent('Augment', JAUNE)}) sa reponse finale (Generation).\n"
        "Cela permet a l'IA de donner des informations a jour ou privees,\n"
        "qu'elle n'a pas pu apprendre lors de son entrainement initial.\n\n"
        f"RAPPEL IMPORTANT : Copilot Studio est {accent('l USINE', JAUNE)} qui assemble le\n"
        "chatbot (intentions, entites, ton, system prompt). Le RAG est\n"
        f"le {accent('RESERVOIR DE DONNEES', JAUNE)} externe que cette usine vient consulter\n"
        "pour eviter de halluciner. Ce sont deux briques complementaires,\n"
        "pas la meme chose !"
    )

    # ### TEXTES A PERSONNALISER ### : scenario + QCM du niveau 6.
    # Les options A et B reprennent volontairement les Doc 1 et Doc 2
    # (pour verifier que les eleves recuperent le BON document), et D
    # est un piege a un caractere pres (2025 au lieu de 2026) afin de
    # souligner l'importance de la precision dans un systeme RAG.
    def redisplay(premiere_fois=False):
        clear_screen()
        print(f"{MAGENTA}{'=' * 64}")
        print(f"{'NIVEAU 6 : LE RAG (RETRIEVAL-AUGMENTED GENERATION)'.center(64)}")
        print(f"{'=' * 64}{BLANC}\n")

        afficher_ia("Pour generer la cle de deverrouillage finale, j'ai besoin d'une")
        afficher_ia("information que je ne possede pas dans ma memoire d'origine.")
        afficher_ia("Je dois interroger les archives locales du lycee...")
        print()

        if premiere_fois:
            chargement("Interrogation de la base de donnees RAG (Retrieve)...", duree=2.5)

        print(f"\n{JAUNE}--- BASE DE CONNAISSANCES DU LYCEE (archives.db) ---{BLANC}")
        print(f"{BLANC}{'-' * 58}")
        print(" Doc 1 : Code cafeteria                 = 1234")
        print(" Doc 2 : Date de creation du lycee       = 1992")
        print(f" Doc 3 : Cle de secours serveur Alpha    = {GRAS}SECU_RAG_2026{BLANC}")
        print(f"{'-' * 58}{BLANC}\n")

        afficher_ia("Veuillez me fournir le contexte exact pour deverrouiller le serveur Alpha.")
        print(f"\n{BLANC}MISSION : Quelle est la valeur EXACTE du Doc 3 (cle de secours) ?{BLANC}\n")

    redisplay(premiere_fois=True)

    def apres_succes():
        chargement("Generation augmentee (Augmented Generation)", duree=2.5)

    poser_qcm(
        options=[
            ("a", "1234"),
            ("b", "1992"),
            ("c", "SECU_RAG_2026"),
            ("d", "SECU_RAG_2025"),
        ],
        bonne_lettre="c",
        message_succes="Contexte valide et integre. Generation de la reponse augmentee en cours...",
        redisplay=redisplay,
        apres_message=apres_succes,
        niveau=6,
    )


# ============================================================
#  ECRAN DE VICTOIRE
#  ### TEXTES A PERSONNALISER ###
# ============================================================

def victoire():
    clear_screen()
    afficher_ia("Cle acceptee. Tous les systemes sont en cours de reactivation...", couleur=VERT)
    chargement("Deverrouillage des serveurs du lycee", duree=2.5)

    fanfare_victoire()

    print(f"{VERT}{CADENAS_OUVERT}{BLANC}")
    print(f"{VERT}{VICTORY_BANNER}{BLANC}")

    afficher_progressif("Felicitations, agents ! Vous avez sauve le systeme NEXUS !", vitesse=0.035, couleur=VERT)

    print(f"\n{JAUNE}{'=' * 64}")
    print(f"{'BILAN DE MISSION'.center(64)}")
    print(f"{'=' * 64}{BLANC}")
    print(f"{BLANC} - Niveau 1 : Chatbot vs IA / LLM -> Compris")
    print(" - Niveau 2 : Intentions et declencheurs Copilot Studio -> Maitrise")
    print(" - Niveau 3 : Entites Copilot Studio -> Maitrise")
    print(" - Niveau 4 : Hallucinations de l'IA -> Identifiees et corrigees")
    print(" - Niveau 5 : Prompt Engineering (System Prompt) -> Maitrise")
    print(f" - Niveau 6 : RAG (Retrieval-Augmented Generation) -> Compris{BLANC}")
    print(
        f"\n{CYAN}A retenir : Copilot Studio = l'USINE qui construit le chatbot. "
        f"Le RAG = le RESERVOIR de donnees fiables qu'il consulte.{BLANC}"
    )
    print(f"\n{CYAN}Merci d'avoir participe a l'atelier NEXUS-REPAIR !{BLANC}\n")


# ============================================================
#  PROGRAMME PRINCIPAL
# ============================================================

def main():
    try:
        afficher_banniere()
        intro()
        niveau1()
        niveau2()
        niveau3()
        niveau4()
        niveau5()
        niveau6()
        victoire()
    except KeyboardInterrupt:
        print(f"\n\n{ROUGE}[SYSTEME] Session interrompue par l'utilisateur. Fin du programme.{BLANC}")
        sys.exit(0)


# ============================================================
#  GUIDE DE L'INTERVENANT (A COPIER DANS GUIDE.TXT)
#  Affichable directement avec : python nexus_repair.py --guide
# ============================================================

GUIDE_INTERVENANT = r"""
================================================================
 NEXUS-REPAIR -- GUIDE DE L'INTERVENANT (ATELIER DE 1 HEURE)
================================================================

DUREE TOTALE CIBLE : 60 minutes, pour un groupe de seconde.
Repartition indicative (a adapter selon le rythme du groupe) :

  Accueil + Boot + Briefing de mission ........... 5 min
  Niveau 1 - Chatbot vs IA / LLM ................... 7 min
  Niveau 2 - Intentions et declencheurs ............ 8 min
  Niveau 3 - Entites ................................ 8 min
  Niveau 4 - Hallucinations ......................... 8 min
  Niveau 5 - Prompt Engineering (System Prompt) .... 10 min
  Niveau 6 - RAG ..................................... 10 min
  Victoire + debrief final ........................... 4 min
  -----------------------------------------------------------
  TOTAL ............................................. 60 min

A GARDER EN TETE PENDANT TOUT L'ATELIER :
Le fil rouge pedagogique de la seance est de faire la difference
entre deux notions que les eleves confondent presque toujours :

  - COPILOT STUDIO = "L'USINE" : la plateforme ou l'on CONCOIT le
    chatbot (a quoi il reagit, ce qu'il extrait, comment il parle).
  - LE RAG = "LE RESERVOIR" : la base de donnees externe que cette
    usine va consulter pour repondre avec des faits VRAIS et A JOUR.

Le RAG ne sert a rien sans un chatbot bien concu (Copilot Studio),
et Copilot Studio sans RAG continuera a halluciner. Les deux sont
complementaires : l'un construit l'agent, l'autre le nourrit en
connaissances fiables.

----------------------------------------------------------------
NIVEAU 1 -- LES BASES DU CHATBOT ET DE L'IA
----------------------------------------------------------------
BONNE LETTRE : B

SCRIPT ORAL :
"Avant de parler de Copilot Studio, il faut comprendre ce qui a
change avec l'IA. Un chatbot a l'ancienne, comme on en trouvait il
y a quelques annees sur les sites web, ne comprend pas vraiment ce
qu'on lui dit : il propose des BOUTONS, des menus figes, et si vous
sortez du chemin prevu, il est perdu. Une IA moderne, elle, repose
sur un LLM (Large Language Model) : un modele entraine sur des
quantites enormes de texte, qui sait COMPRENDRE le sens d'une phrase
ecrite librement, meme mal formulee, et la relier a la bonne action.
NEXUS, avant sa panne, fonctionnait de cette maniere : il analysait
le langage humain pour faire correspondre votre demande a un
scenario, plutot que de deviner ou de lire dans vos pensees."

TIMING : 7 minutes (1 min lecture de l'enigme, 2 min explication du
concept, reste : tentative(s) des eleves + reactions).

----------------------------------------------------------------
NIVEAU 2 -- COPILOT STUDIO : INTENTIONS ET DECLENCHEURS
----------------------------------------------------------------
BONNE LETTRE : B

SCRIPT ORAL :
"Maintenant qu'on sait que l'IA comprend le langage, il faut la
CONFIGURER : c'est le role de Copilot Studio, l'USINE dont on
parlait. Dans cette usine, la premiere brique s'appelle une
INTENTION (ou 'Intent' en anglais) : c'est le SUJET general d'une
phrase. Quand un eleve ecrit 'j'ai oublie mon mot de passe', Copilot
Studio doit reconnaitre que l'intention est 'reinitialisation de mot
de passe', et non une question sur la cafeteria ou les clubs
sportifs. Sans intentions bien definies, l'agent ne sait pas quel
sujet de discussion (quel 'scenario') declencher : c'est le tout
premier reglage a faire dans l'usine Copilot Studio."

TIMING : 8 minutes (rappeler que l'on est toujours dans la partie
'usine/conception', pas encore dans les donnees externes).

----------------------------------------------------------------
NIVEAU 3 -- COPILOT STUDIO : LES ENTITES
----------------------------------------------------------------
BONNE LETTRE : B

SCRIPT ORAL :
"L'intention dit DE QUOI on parle. Mais souvent, il manque des
details precis pour agir : c'est le role des ENTITES. Une entite,
c'est une information PRECISE que Copilot Studio va extraire dans la
phrase de l'utilisateur : une date, un nom, un numero de salle, une
heure... Dans notre exemple, l'eleve demande de reserver la salle
informatique 'pour le mardi 23 juin' : Copilot Studio doit reconnaitre
cette portion de phrase comme une entite de type Date/Heure, pour
pouvoir ensuite programmer automatiquement l'evenement dans un
calendrier. Intention = le sujet general. Entite = le detail exact a
recuperer. Les deux sont regles DANS Copilot Studio, toujours dans
l'usine, pas encore dans une base de donnees externe."

TIMING : 8 minutes (bien insister sur la difference Intention/Entite,
c'est le piege classique de ce niveau).

----------------------------------------------------------------
NIVEAU 4 -- LE PROBLEME DES HALLUCINATIONS
----------------------------------------------------------------
BONNE LETTRE : A

SCRIPT ORAL :
"Meme bien configuree, une IA generative a un gros defaut : elle peut
HALLUCINER, c'est-a-dire inventer une information fausse, mais
l'affirmer avec une assurance totale, comme si c'etait certain.
NEXUS vient de dire que Jules Verne a marche sur la Lune en 1969 :
c'est totalement faux (c'est Neil Armstrong), mais NEXUS l'a dit sans
aucun doute apparent. C'est parce qu'un LLM ne 'sait' pas vraiment
des choses : il genere le texte le plus probable statistiquement,
sans verifier les faits dans une source fiable. Ce niveau pose le
probleme que les niveaux 5 et 6 vont commencer a resoudre : il faut
A LA FOIS bien cadrer le comportement de l'IA (prompt engineering) ET
lui donner acces a des donnees fiables (RAG)."

TIMING : 8 minutes (c'est le niveau 'declic' : insister sur le danger
de faire confiance a une IA sans verification).

----------------------------------------------------------------
NIVEAU 5 -- LE PROMPT ENGINEERING (SYSTEM PROMPT)
----------------------------------------------------------------
BONNE LETTRE : B

SCRIPT ORAL :
"Une premiere facon de limiter les derives d'une IA, c'est de bien la
CADRER avant meme de lui poser une question : c'est le PROMPT
ENGINEERING, et plus precisement le SYSTEM PROMPT (consigne systeme).
C'est une instruction donnee a l'IA en amont de la conversation, qui
definit son role, son ton, ses limites : 'Tu es un assistant de
securite informatique, professionnel, qui respecte un protocole
strict'. Sans cette consigne, NEXUS part dans tous les sens (il parle
en langage SMS !). Avec une consigne precise et professionnelle, on
oriente fortement son comportement. Attention : le prompt engineering
ne donne pas de nouvelles connaissances a l'IA, il cadre seulement
SON COMPORTEMENT. Pour les FAITS fiables, il faudra le RAG, au niveau
suivant."

TIMING : 10 minutes (c'est un niveau cle pour la suite : bien
distinguer 'cadrer le comportement' (prompt) de 'donner des
connaissances' (RAG, niveau 6)).

----------------------------------------------------------------
NIVEAU 6 -- LE RAG (RETRIEVAL-AUGMENTED GENERATION)
----------------------------------------------------------------
BONNE LETTRE : C

SCRIPT ORAL :
"Dernier niveau : comment empecher concretement les hallucinations du
niveau 4 ? Reponse : le RAG, pour Retrieval-Augmented Generation.
Le principe en trois mots : RETRIEVE (l'IA va CHERCHER une information
precise dans une base documentaire externe et fiable, ici les
'archives du lycee'), AUGMENT (elle enrichit sa reponse avec cette
information recuperee), GENERATION (elle formule enfin sa reponse
finale, basee sur des faits reels et non invente). Le RAG permet a
l'IA de connaitre des informations recentes ou privees qu'elle n'a
jamais apprises pendant son entrainement, comme la cle de secours du
serveur Alpha. POUR BIEN CONCLURE L'ATELIER : Copilot Studio (niveaux
2, 3 et 5) est l'USINE qui construit et cadre le chatbot ; le RAG
(ce niveau) est le RESERVOIR DE DONNEES FIABLES que cette usine vient
consulter pour ne plus halluciner. Sans Copilot Studio, pas de
chatbot fonctionnel. Sans RAG, le chatbot invente des faits. Les deux
sont indispensables et complementaires."

TIMING : 10 minutes (prendre le temps de la synthese finale - c'est
LE message a faire retenir aux eleves avant le debrief).

----------------------------------------------------------------
DEBRIEF FINAL (apres l'ecran de victoire)
----------------------------------------------------------------
TIMING : 4 minutes.
Reprendre a voix haute le bilan affiche a l'ecran et la phrase-cle :
"Copilot Studio = l'usine qui construit le chatbot. Le RAG = le
reservoir de donnees fiables qu'il consulte." Demander aux eleves de
reformuler cette phrase avec leurs propres mots pour verifier la
comprehension avant de clore l'atelier.
================================================================
"""


if __name__ == "__main__":
    if "--guide" in sys.argv:
        print(GUIDE_INTERVENANT)
    else:
        main()
