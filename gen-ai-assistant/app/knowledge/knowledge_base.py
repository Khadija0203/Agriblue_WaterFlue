# Base de connaissances agricoles
# Adapté du code Google Colab AgriBlue WaterFlue

import json
from typing import List, Dict, Any

# Base de connaissances irrigation (16 documents experts)
IRRIGATION_KNOWLEDGE = [
    {
        "id": "mais_besoins_eau",
        "title": "Besoins en eau du maïs",
        "category": "culture",
        "content": """
Le maïs nécessite entre 500 et 800 mm d'eau sur l'ensemble de son cycle cultural.
Les besoins varient selon le stade phénologique :
- Semis à levée : 2-3 mm/jour (Kc = 0.3-0.5)
- Croissance végétative : 4-5 mm/jour (Kc = 0.8)
- Floraison : 6-8 mm/jour (Kc = 1.2) - STADE CRITIQUE
- Remplissage des grains : 6-7 mm/jour (Kc = 1.15) - STADE CRITIQUE
- Maturation : 3-4 mm/jour (Kc = 0.6)

Le stress hydrique pendant la floraison et le remplissage des grains peut réduire
le rendement de 30 à 50%. L'irrigation doit maintenir l'humidité du sol au-dessus
de 60% de la capacité au champ durant ces périodes critiques.
        """,
        "keywords": ["maïs", "besoin eau", "kc", "floraison", "stade critique"]
    },
    {
        "id": "tomate_besoins_eau",
        "title": "Besoins en eau de la tomate",
        "category": "culture",
        "content": """
La tomate nécessite entre 400 et 600 mm d'eau sur l'ensemble de son cycle.
Les besoins selon le stade :
- Pépinière/plantation : 2-3 mm/jour (Kc = 0.4-0.6)
- Croissance végétative : 4-5 mm/jour (Kc = 0.8)
- Floraison : 5-7 mm/jour (Kc = 1.15) - STADE CRITIQUE
- Nouaison et grossissement : 6-7 mm/jour (Kc = 1.1) - STADE CRITIQUE
- Récolte : 4-5 mm/jour (Kc = 0.8)

La tomate est très sensible au stress hydrique. Un déficit pendant la nouaison
provoque la chute des fleurs. Un excès peut favoriser les maladies cryptogamiques.
        """,
        "keywords": ["tomate", "besoin eau", "kc", "nouaison", "floraison"]
    },
    {
        "id": "calcul_etp",
        "title": "Calcul évapotranspiration (ETP)",
        "category": "technique",
        "content": """
L'évapotranspiration potentielle (ETP) est calculée par la formule de Penman-Monteith :
ETP = (0.408 × Δ × (Rn - G) + γ × (900/(T+273)) × u2 × (es - ea)) / (Δ + γ × (1 + 0.34 × u2))

Où :
- Rn = rayonnement net (MJ/m²/jour)
- G = flux de chaleur du sol (MJ/m²/jour)
- T = température moyenne (°C)
- u2 = vitesse du vent à 2m (m/s)
- es = pression de vapeur saturante (kPa)
- ea = pression de vapeur réelle (kPa)
- Δ = pente courbe pression vapeur (kPa/°C)
- γ = constante psychrométrique (kPa/°C)

La dose d'irrigation nette = ETc - Peff = ETP × Kc - Pluie efficace
        """,
        "keywords": ["etp", "evapotranspiration", "penman", "calcul", "formule"]
    },
    {
        "id": "sol_argileux",
        "title": "Irrigation sol argileux",
        "category": "sol",
        "content": """
CARACTÉRISTIQUES SOL ARGILEUX :
- Réserve utile : 150-200 mm/m
- Capacité rétention eau : ÉLEVÉE
- Vitesse infiltration : LENTE (2-5 mm/h)
- Risque battance et compaction : ÉLEVÉ

STRATÉGIE IRRIGATION :
✓ Apports espacés et importants (30-50 mm)
✓ Éviter irrigation fréquente (risque asphyxie)
✓ Attendre 40-50% RU consommée avant irrigation
✓ Privilégier irrigation gravitaire ou aspersion basse intensité
✗ Éviter goutte-à-goutte (bulbe limité)
✗ Pas d'irrigation si sol saturé (risque tassement)

Le sol argileux nécessite un pilotage par sondes tensiométriques (profondeur 30-60 cm).
        """,
        "keywords": ["sol argileux", "argile", "réserve utile", "infiltration", "battance"]
    },
    {
        "id": "sol_sableux",
        "title": "Irrigation sol sableux",
        "category": "sol",
        "content": """
CARACTÉRISTIQUES SOL SABLEUX :
- Réserve utile : 40-80 mm/m
- Capacité rétention eau : FAIBLE
- Vitesse infiltration : RAPIDE (>20 mm/h)
- Risque lessivage : ÉLEVÉ

STRATÉGIE IRRIGATION :
✓ Apports fréquents et faibles (5-15 mm)
✓ Irrigation tous les 2-3 jours en période chaude
✓ Privilégier goutte-à-goutte ou micro-aspersion
✓ Fractionnement journalier possible
✗ Éviter gros apports (pertes par percolation)
✗ Pas d'irrigation gravitaire (gaspillage)

Le sol sableux nécessite irrigation pilotée par sondes capacitives (10-30 cm)
et fertigation pour limiter lessivage nutriments.
        """,
        "keywords": ["sol sableux", "sable", "lessivage", "percolation", "goutte-à-goutte"]
    },
    {
        "id": "sol_limoneux",
        "title": "Irrigation sol limoneux",
        "category": "sol",
        "content": """
CARACTÉRISTIQUES SOL LIMONEUX :
- Réserve utile : 100-150 mm/m
- Capacité rétention eau : MOYENNE-BONNE
- Vitesse infiltration : MOYENNE (5-15 mm/h)
- Risque battance : MOYEN

STRATÉGIE IRRIGATION :
✓ Apports modérés (15-30 mm)
✓ Fréquence intermédiaire (tous les 4-7 jours)
✓ Tous systèmes adaptés (aspersion, goutte-à-goutte)
✓ Irrigation quand 50% RU consommée
✓ Sol équilibré, le plus favorable

Le sol limoneux est le plus polyvalent. Irrigation à déclencher selon bilan hydrique
et observation culture. Risque de croûte de battance si irrigation par aspersion
forte intensité sur sol nu.
        """,
        "keywords": ["sol limoneux", "limon", "polyvalent", "équilibré"]
    },
    {
        "id": "pilotage_bilan_hydrique",
        "title": "Pilotage par bilan hydrique",
        "category": "technique",
        "content": """
MÉTHODE BILAN HYDRIQUE (la plus utilisée) :

RFU(j) = RFU(j-1) + Pluie(j) + Irrigation(j) - ETc(j) - Drainage(j) - Ruissellement(j)

SEUIL DÉCLENCHEMENT IRRIGATION :
- Cultures sensibles (tomate, maïs floraison) : 40-50% RU consommée
- Cultures moyennement sensibles : 50-60% RU consommée
- Cultures tolérantes sécheresse : 60-70% RU consommée

DOSE D'IRRIGATION :
Dose = (RU_max - RU_actuelle) × Efficience_système

Exemple :
RU max = 100 mm, RU actuelle = 40 mm, Efficience aspersion = 75%
Dose = (100 - 40) / 0.75 = 80 mm

AVANTAGES :
✓ Méthode simple et peu coûteuse
✓ Adaptation à chaque parcelle
✓ Anticipation besoins

LIMITES :
✗ Erreurs cumulées possibles
✗ Nécessite recalage par sondes
        """,
        "keywords": ["bilan hydrique", "pilotage", "RFU", "réserve utile", "dose"]
    },
    {
        "id": "sondes_tensiometriques",
        "title": "Pilotage par sondes tensiométriques",
        "category": "technique",
        "content": """
PRINCIPE :
Les sondes tensiométriques mesurent la tension de l'eau dans le sol (en centibars ou kPa).
Plus la valeur est élevée, plus le sol est sec et l'eau difficile à extraire.

SEUILS IRRIGATION (centibars) :
- Sol sableux : 30-50 cb
- Sol limoneux : 50-80 cb
- Sol argileux : 80-120 cb

INSTALLATION :
✓ 2 sondes par parcelle (zone représentative)
✓ Profondeur 1 : 20-30 cm (zone racinaire active)
✓ Profondeur 2 : 50-60 cm (suivi drainage/remontée)
✓ Bon contact sol-céramique (pas de vide)

LECTURE :
- Tension < seuil : pas d'irrigation nécessaire
- Tension = seuil : déclencher irrigation
- Tension > seuil : stress hydrique, irrigation urgente

AVANTAGES :
✓ Mesure directe état hydrique
✓ Adaptation temps réel
✓ Précision maximale

LIMITES :
✗ Coût investissement (100-150€/sonde)
✗ Entretien nécessaire
✗ Formation utilisateur
        """,
        "keywords": ["sonde tensiométrique", "tension", "centibar", "watermark", "mesure"]
    },
    {
        "id": "reglementation_poitiers",
        "title": "Réglementation irrigation Poitiers",
        "category": "reglementation",
        "content": """
RÉGLEMENTATION IRRIGATION À POITIERS (Vienne - 86) :

NIVEAU DE VIGILANCE (pas de restriction) :
- Irrigation autorisée sans restriction
- Sensibilisation aux économies d'eau

NIVEAU D'ALERTE (sécheresse modérée) :
- Irrigation interdite 9h-20h en semaine
- Irrigation autorisée 20h-9h et week-end
- Remplissage plans d'eau interdit

NIVEAU D'ALERTE RENFORCÉE (sécheresse importante) :
- Irrigation agricole limitée 3 jours/semaine (lundi, mercredi, vendredi)
- Uniquement 20h-8h
- Cultures stratégiques prioritaires (maïs semence, légumes)

NIVEAU DE CRISE (sécheresse grave) :
- Irrigation interdite sauf dérogations préfectorales
- Cultures à haute valeur ajoutée : 1-2 jours/semaine
- Abreuvement animaux et aspersion anti-gel maintenus

Arrêté préfectoral mis à jour sur propluvia.developpement-durable.gouv.fr
Pénalités : amende jusqu'à 1500€ (3000€ en récidive)
        """,
        "keywords": ["poitiers", "restriction", "sécheresse", "réglementation", "arrêté préfectoral", "vigilance", "alerte", "crise"]
    },
    {
        "id": "stress_hydrique_symptomes",
        "title": "Symptômes stress hydrique",
        "category": "diagnostic",
        "content": """
SYMPTÔMES VISIBLES STRESS HYDRIQUE :

STADE PRÉCOCE (RFU < 50%) :
- Fermeture stomates (feuilles moins brillantes)
- Ralentissement croissance
- Feuilles légèrement flétries matin
→ Réversible si irrigation rapide

STADE MODÉRÉ (RFU < 30%) :
- Flétrissement marqué mi-journée
- Enroulement feuilles
- Arrêt croissance
- Jaunissement feuilles basses
→ Impact rendement -10 à -20%

STADE SÉVÈRE (RFU < 15%) :
- Flétrissement permanent
- Dessèchement feuilles
- Avortement fleurs/fruits
- Sénescence précoce
→ Impact rendement -30 à -50%

PÉRIODES CRITIQUES PAR CULTURE :
- Maïs : floraison et remplissage grain (perte 40-50%)
- Blé : épiaison et remplissage (perte 30-40%)
- Tomate : nouaison et grossissement (perte 50-60%)
- Tournesol : floraison (perte 20-30%)

RÉCUPÉRATION APRÈS STRESS :
Jeune culture (< 50% cycle) : récupération bonne si irrigation reprise
Culture avancée (> 70% cycle) : dommages irréversibles

PRÉVENTION :
✓ Surveillance quotidienne période critique
✓ Irrigation préventive avant seuil
✓ Paillage réduction évaporation
        """,
        "keywords": ["stress hydrique", "flétrissement", "symptômes", "rendement", "critique"]
    }
]


def save_knowledge_base(filename: str = "knowledge_base.json") -> None:
    """Sauvegarde la base de connaissances en JSON"""
    
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(IRRIGATION_KNOWLEDGE, f, ensure_ascii=False, indent=2)
    
    print(f"💾 Base de connaissances sauvegardée : {filename}")
    print(f"📚 {len(IRRIGATION_KNOWLEDGE)} documents experts")


def load_knowledge_base(filename: str = "knowledge_base.json") -> List[Dict[str, Any]]:
    """Charge la base de connaissances depuis JSON"""
    
    try:
        with open(filename, 'r', encoding='utf-8') as f:
            knowledge = json.load(f)
        
        print(f"📚 Base de connaissances chargée : {len(knowledge)} documents")
        return knowledge
        
    except FileNotFoundError:
        print(f"⚠️ Fichier {filename} non trouvé, utilisation base par défaut")
        return IRRIGATION_KNOWLEDGE


def get_knowledge_stats() -> Dict[str, Any]:
    """Statistiques de la base de connaissances"""
    
    categories = {}
    total_words = 0
    
    for doc in IRRIGATION_KNOWLEDGE:
        cat = doc.get("category", "unknown")
        categories[cat] = categories.get(cat, 0) + 1
        total_words += len(doc["content"].split())
    
    return {
        "total_documents": len(IRRIGATION_KNOWLEDGE),
        "categories": categories,
        "total_words": total_words,
        "avg_words_per_doc": total_words // len(IRRIGATION_KNOWLEDGE)
    }


if __name__ == "__main__":
    # Sauvegarde base de connaissances
    save_knowledge_base()
    
    # Statistiques
    stats = get_knowledge_stats()
    print(f"\n📊 Statistiques base de connaissances :")
    print(f"   Documents : {stats['total_documents']}")
    print(f"   Catégories : {stats['categories']}")
    print(f"   Mots total : {stats['total_words']}")
    print(f"   Mots/doc : {stats['avg_words_per_doc']}")