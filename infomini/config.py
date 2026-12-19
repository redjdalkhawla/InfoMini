"""Configuration du langage.

TOUS les mots du langage sont définis ici. Pour créer VOTRE propre langage
(le sujet l'exige), modifiez simplement les valeurs de droite : le lexer,
le parser et l'analyse sémantique s'adaptent automatiquement.
"""

NOM_LANGAGE = "InfoMini"

MOTS = {
    "DECLARER": "var",
    "T_ENTIER": "entier",
    "T_REEL": "reel",
    "T_BOOLEEN": "booleen",
    "T_CHAINE": "chaine",
    "LIRE": "read",
    "ECRIRE": "write",
    "SI": "si",
    "SINON": "sinon",
    "TANTQUE": "tantque",
    "VRAI": "vrai",
    "FAUX": "faux",
    "ET": "et",
    "OU": "ou",
    "NON": "non",
}

# Ensemble des mots réservés (utilisé par le lexer)
MOTS_CLES = set(MOTS.values())

# Mot-type du langage -> nom canonique du type (utilisé par le sémantique)
TYPES = {
    MOTS["T_ENTIER"]: "entier",
    MOTS["T_REEL"]: "reel",
    MOTS["T_BOOLEEN"]: "booleen",
    MOTS["T_CHAINE"]: "chaine",
}
