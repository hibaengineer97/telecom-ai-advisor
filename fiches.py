"""Fiches tarifaires relevées à la main dans les 3 PDF (avec la page), ajoutées aux extraits trouvés par la recherche.

La mise en page des catalogues (tableaux, doubles pages) fait parfois manquer des offres à la recherche vectorielle.
"""
DOC = {"inwi": "Brochure tarifaire inwi B2C", "Maroc Telecom": "Catalogue Entreprises Maroc Telecom 2026",
       "Orange": "Grille Orange Pro"}

# (thème, opérateur, page, type, texte)
FICHES = [
    ("mobile", "inwi", 32, "Mobile",
     "Forfaits mobiles grand public inwi (DH/mois) : 4h + 2 Go à 49 DH ; 11 Go + 1h à 49 DH ; 25 Go + 1h à 99 DH ; "
     "18 Go + 5h à 99 DH ; 33 Go + 3h à 149 DH ; appels nationaux illimités + 25 Go à 199 DH."),
    ("mobile", "inwi", 33, "Mobile",
     "Forfaits mobiles grand public inwi (DH/mois) : 44 Go + 4h à 199 DH ; appels nationaux illimités + 50 Go à 249 DH ; "
     "appels nationaux et Zone 1 illimités + 100 Go à 499 DH."),
    ("mobile", "Maroc Telecom", 12, "Mobile",
     "Forfaits entreprises FIE, DH TTC/mois avec engagement 24 mois : 300 min + 6 Go à 49 DH ; 660 min + 11 Go à 69 DH."),
    ("mobile", "Maroc Telecom", 8, "Mobile",
     "Forfait Optimis plafonné, DH TTC/mois avec engagement 24 mois : 900 min + 15 Go à 89 DH ; 1200 min + 25 Go à 133 DH ; "
     "3000 min + 40 Go à 245 DH. Forfait 5G : 600 min + 30 Go à 119 DH."),
    ("mobile", "Maroc Telecom", 14, "Mobile",
     "Illimité National 5G, DH TTC/mois avec engagement 24 mois : appels nationaux illimités, 50 Go, 1000 SMS à 220 DH."),
    ("mobile", "Orange", 1, "Mobile",
     "Forfaits mobiles professionnels, DH TTC/mois. Orange Pro : 6h + 6 Go à 59 DH ; 15h + 15 Go à 99 DH ; 22h + 22 Go à 149 DH ; "
     "31h + 31 Go à 199 DH. Pro Connect : 1h + 11 Go à 59 DH ; 2h + 25 Go à 99 DH ; 4h + 40 Go à 149 DH ; 10h + 50 Go à 199 DH. "
     "Illimité Pro National (25 Go) à 199 DH ; Illimité Pro Silver (65 Go) à 399 DH."),
    ("data", "inwi", 57, "Internet mobile 4G/5G",
     "Internet 4G, brochure GRAND PUBLIC (aucune offre entreprise dans ce document), DH/mois : 6 Go à 49 DH ; 15 Go à 99 DH ; "
     "20 Go à 149 DH ; 30 Go à 199 DH ; 60 Go à 399 DH."),
    ("data", "Maroc Telecom", 23, "Internet mobile 4G/5G",
     "Forfaits Data Only entreprises, DH TTC/mois avec engagement 24 mois : 30 Go à 72 DH ; 60 Go à 139 DH ; 90 Go à 207 DH ; "
     "135 Go à 307 DH (60 minutes incluses). Box 4G+ : 70 Go + 1h à 199 DH ; 90 Go + 2h à 350 DH."),
    ("data", "Orange", 2, "Internet mobile 4G/5G",
     "Business Box 4G+ à 249 DH TTC/mois (70 Go jusqu'à 12 Mbps, débit ensuite selon l'horaire). "
     "Business Box 4G Premium à 349 DH TTC/mois (illimité jusqu'à 30 Mbps)."),
    ("fixe", "inwi", 49, "Fibre et ADSL",
     "Fibre optique, brochure GRAND PUBLIC, engagement 12 mois, DH/mois : 50 Mbps 3 mois puis 20 Mbps à 249 DH ; "
     "100 Mbps 3 mois puis 20 Mbps à 349 DH ; 200 Mbps 3 mois puis 20 Mbps à 449 DH ; 200 Mbps permanents à 649 DH."),
    ("fixe", "Maroc Telecom", 22, "Fibre et ADSL",
     "Fibre optique, DH TTC/mois : 100 Mbps à 400 DH ; 200 Mbps à 500 DH ; 500 Mbps à 800 DH ; 1 Gbps à 1000 DH. "
     "ADSL : 8 Mb/s à 149 DH ; 12 Mb/s à 199 DH ; 20 Mb/s à 399 DH."),
    ("fixe", "Orange", 2, "Fibre et ADSL",
     "Business Box Fibre, DH TTC/mois : 20 Mbps à 249 DH ; 50 Mbps à 349 DH ; 100 Mbps à 449 DH ; 200 Mbps à 649 DH "
     "(installation 150 DH). Business Box Fixe (jusqu'à 12 Mbps) à 249 DH ; Fixe+ (jusqu'à 30 Mbps) à 349 DH."),
    ("services", "Maroc Telecom", 28, "Services entreprises",
     "Google Workspace, DH HT/utilisateur/mois : Business Starter à 85 DH ; Business Standard à 165 DH."),
    ("services", "Maroc Telecom", 29, "Services entreprises",
     "Microsoft 365, DH HT/utilisateur/mois : Business Essentiel à 60 DH ; Business Premium à 120 DH."),
    ("services", "Orange", 4, "Services entreprises",
     "Google Workspace, DH HT/utilisateur/mois : Business Starter à 59 DH ; Business Standard à 115 DH ; Business Plus à 175 DH."),
]


def fiches(ops=None, types=None):
    """Toutes les fiches (elles sont courtes), limitées aux filtres choisis par l'utilisateur."""
    return [(text, {"operateur": op, "document": DOC[op], "page": page, "type_service": typ})
            for _, op, page, typ, text in FICHES if (not ops or op in ops) and (not types or typ in types)]
