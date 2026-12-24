"""Identités fictives : noms ouest-africains et numéros impossibles à attribuer."""

from faker import Faker
from faker.providers import BaseProvider

# Les régions du Sénégal et leur poids approximatif dans l'activité simulée.
REGION_WEIGHTS = {
    "Dakar": 0.30,
    "Thiès": 0.14,
    "Diourbel": 0.12,
    "Saint-Louis": 0.07,
    "Kaolack": 0.07,
    "Louga": 0.06,
    "Tambacounda": 0.05,
    "Fatick": 0.04,
    "Kolda": 0.04,
    "Ziguinchor": 0.04,
    "Matam": 0.02,
    "Kaffrine": 0.02,
    "Sédhiou": 0.02,
    "Kédougou": 0.01,
}
REGIONS = tuple(REGION_WEIGHTS)

FIRST_NAMES = (
    "Abdoulaye", "Adama", "Aïcha", "Alioune", "Aminata", "Amadou", "Assane", "Astou",
    "Awa", "Babacar", "Bineta", "Boubacar", "Cheikh", "Coumba", "Daouda", "Dieynaba",
    "El Hadji", "Fanta", "Fatoumata", "Fatou", "Ibrahima", "Idrissa", "Issa", "Khadija",
    "Khady", "Lamine", "Mamadou", "Mariama", "Marième", "Modou", "Moussa", "Ndeye",
    "Ousmane", "Oumar", "Oumou", "Pape", "Ramatoulaye", "Rokhaya", "Saliou", "Seynabou",
    "Sokhna", "Souleymane", "Yacine", "Yaye",
)  # fmt: skip

LAST_NAMES = (
    "Ba", "Badji", "Camara", "Cissé", "Cissokho", "Coly", "Coulibaly", "Dia", "Diagne",
    "Diallo", "Diatta", "Diop", "Diouf", "Dramé", "Fall", "Faye", "Gaye", "Gueye",
    "Kane", "Keïta", "Konaté", "Koné", "Ly", "Mané", "Mbaye", "Mbengue", "Mendy",
    "Ndiaye", "Ndour", "Niang", "Sagna", "Sall", "Samb", "Sané", "Sarr", "Seck", "Sène",
    "Seye", "Sow", "Sy", "Thiam", "Touré", "Traoré", "Wade",
)  # fmt: skip


class WestAfricanProvider(BaseProvider):
    """Complète Faker, qui ne propose pas de noms sénégalais."""

    def west_african_first_name(self) -> str:
        return self.random_element(FIRST_NAMES)

    def west_african_last_name(self) -> str:
        return self.random_element(LAST_NAMES)


def make_faker(seed: int) -> Faker:
    faker = Faker("fr_FR")
    faker.add_provider(WestAfricanProvider)
    faker.seed_instance(seed)
    return faker


def fictitious_phone(role_digit: int, number: int) -> str:
    """Numéro au format sénégalais, mais dont la partie nationale commence par 00.

    Les vrais numéros nationaux commencent par 3 ou 7 : aucun abonné ne peut donc
    correspondre. `role_digit` évite toute collision entre clients et agents.
    """
    return f"+22100{role_digit}{number:06d}"
