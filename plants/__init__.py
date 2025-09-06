# plants/__init__.py
from .tomato_rules import TomatoRules
from .potato_rules import PotatoRules
from .apple_rules import AppleRules
from .cherry_rules import CherryRules
from .corn_rules import CornRules
from .grape_rules import GrapeRules
from .citrus_rules import CitrusRules
from .peach_rules import PeachRules
from .pepper_rules import PepperRules
from .strawberry_rules import StrawberryRules
from .squash_rules import SquashRules
from .blueberry_rules import BlueberryRules
from .raspberry_rules import RaspberryRules
from .soybean_rules import SoybeanRules

ALL_PLANTS = [
    TomatoRules,
    PotatoRules,
    AppleRules,
    CherryRules,
    CornRules,
    GrapeRules,
    CitrusRules,
    PeachRules,
    PepperRules,
    StrawberryRules,
    SquashRules,
    BlueberryRules,
    RaspberryRules,
    SoybeanRules
]

_AR_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")

def normalize_number_token(tok: str) -> str:
    """يحويل الأرقام العربية إلى إنجليزية ويزيل # والمسافات."""
    t = tok.strip().translate(_AR_DIGITS)
    if t.startswith("#"):
        t = t[1:].strip()
    return t


# ---------- التطبيع: يدعم list القديمة و dict (مع/بدون id) ----------
def _normalize_entry(entry):
    """يرجع (id_or_none, symptoms, cause, treatment)."""
    if isinstance(entry, dict):
        did = entry.get("id", None)
        symptoms = list(dict.fromkeys(entry.get("symptoms", [])))
        cause = entry.get("cause", "")
        treatment = entry.get("treatment", [])
    else:
        did = None
        symptoms = list(dict.fromkeys(entry))
        cause, treatment = "", []
    return did, symptoms, cause, treatment

# ---------- بناء السجل الرئيسي ----------
# name -> {plant, id, symptoms, cause, treatment}
DISEASE_REGISTRY = {}

# فهارس اختيارية للأرقام اليدوية
DISEASE_NAME_BY_ID = {}   # id -> name
DISEASE_ID_BY_NAME = {}   # name -> id

_used_ids = set()
_errors = []

for PlantClass in ALL_PLANTS:
    plant_name = getattr(PlantClass, "PLANT_NAME", "غير معروف")
    for disease, data in getattr(PlantClass, "DISEASES", {}).items():
        did, symptoms, cause, treatment = _normalize_entry(data)
        DISEASE_REGISTRY[disease] = {
            "plant": plant_name,
            "id": did,
            "symptoms": symptoms,
            "cause": cause,
            "treatment": treatment,
        }
        if did is not None:
            if did in _used_ids:
                _errors.append(f"❌ رقم مكرر: id={did} للمرض '{disease}'")
            else:
                _used_ids.add(did)
                DISEASE_NAME_BY_ID[did] = disease
                DISEASE_ID_BY_NAME[disease] = did

if _errors:
    print("\n".join(_errors))

# ---------- فهرس النباتات ----------
# plant -> [disease names...]
PLANT_TO_DISEASES = {}
for name, info in DISEASE_REGISTRY.items():
    PLANT_TO_DISEASES.setdefault(info["plant"], []).append(name)

# ــــــــــــــ أدوات العرض والاختيار ــــــــــــــ

def _norm_text(s: str) -> str:
    return " ".join(s.strip().lower().split())

def _norm_plant_map():
    return {_norm_text(p): p for p in list_all_plants()}


def list_all_diseases():
    return list(DISEASE_REGISTRY.keys())

def list_all_diseases_with_ids():
    """[(id_or_None, name, plant)] — يُظهر المرقّمين أولاً حسب id ثم غير المرقّمين بالاسم."""
    with_id = sorted(
        [(info["id"], name, info["plant"])
         for name, info in DISEASE_REGISTRY.items() if info["id"] is not None],
        key=lambda x: x[0]
    )
    without_id = sorted(
        [(None, name, info["plant"])
         for name, info in DISEASE_REGISTRY.items() if info["id"] is None],
        key=lambda x: x[1]
    )
    return with_id + without_id

def list_all_plants():
    """أسماء كل النباتات الموجودة."""
    return sorted(PLANT_TO_DISEASES.keys())

def find_plants_by_name(raw_input: str):
    """
    إرجاع قائمة نباتات مطابقة (تامة ثم جزئية) لعبارة البحث.
    يدعم العربية/الإنجليزية والبحث الجزئي.
    """
    if not raw_input:
        return []
    q = raw_input.strip().lower()
    plants = list_all_plants()
    exact = [p for p in plants if p.lower() == q]
    if exact:
        return exact
    partial = [p for p in plants if q in p.lower()]
    return partial

def get_diseases_for_plant(plant_name: str):
    """كل أمراض النبات بالاسم."""
    return PLANT_TO_DISEASES.get(plant_name, [])

def get_symptoms_for(disease_name):
    return DISEASE_REGISTRY[disease_name]["symptoms"]

def get_info_for(disease_name):
    d = DISEASE_REGISTRY[disease_name]
    return d["cause"], d["treatment"]

def select_diseases_by_tokens(raw_input: str, max_n: int = 3):
    if not raw_input:
        return []
    tokens = [t.strip() for t in raw_input.split(",") if t.strip()]
    chosen = []

    for t in tokens:
        nt = normalize_number_token(t)
        if nt.isdigit():
            did = int(nt)
            name = DISEASE_NAME_BY_ID.get(did)
            if name and name not in chosen:
                chosen.append(name)
                if len(chosen) >= max_n:
                    return chosen

    # أسماء (مطابقة تامة ثم جزئية)
    names = list_all_diseases()
    lowered = [t.lower() for t in tokens if not t.isdigit()]

    # تامة
    for q in lowered:
        matches = [n for n in names if n.lower() == q]
        for m in matches:
            if m not in chosen:
                chosen.append(m)
                if len(chosen) >= max_n:
                    return chosen

    # جزئية
    for q in lowered:
        matches = [n for n in names if q in n.lower()]
        for m in matches:
            if m not in chosen:
                chosen.append(m)
                if len(chosen) >= max_n:
                    return chosen

    return chosen[:max_n]
