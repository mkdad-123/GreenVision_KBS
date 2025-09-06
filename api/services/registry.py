from fastapi import HTTPException
from typing import  Dict, Any
from typing import  Optional, Dict, Any

from ..utils.import_rules import PLANT_RULE_MODULES

# 2) مُحمِّل قواعد النباتات. نستخدمه إن كان صالحًا، وإلا سنبني السجل يدويًا
DISEASE_REGISTRY: Dict[str, Dict[str, Any]] = {}
DISEASE_NAME_BY_ID: Dict[int, str] = {}
NAME_TO_KEYS: Dict[str, list[str]] = {}  # canonical lower name -> list of unique keys
DUPLICATE_IDS: Dict[int, list[str]] = {}  # نفس الرقم مستخدم لأكثر من مرض
PLANT_TO_DISEASES: Dict[str, list[str]] = {}

def normalize_entry(entry: Any) -> tuple[Optional[int], list[str], str, list[str]]:
    """يوحِّد الشكل سواء كانت DISEASES قيَمها dict حديث أو list قديم."""
    if isinstance(entry, dict):
        did = entry.get("id")
        symptoms = list(dict.fromkeys(entry.get("symptoms", [])))
        cause = entry.get("cause", "")
        treatment = entry.get("treatment", [])
    else:
        did, cause, treatment = None, "", []
        symptoms = list(dict.fromkeys(entry))
    return did, symptoms, cause, treatment

def build_registry() -> None:
    global DISEASE_REGISTRY, DISEASE_NAME_BY_ID, PLANT_TO_DISEASES, DUPLICATE_IDS, NAME_TO_KEYS
    DISEASE_REGISTRY = {}
    DISEASE_NAME_BY_ID = {}
    NAME_TO_KEYS = {}
    DUPLICATE_IDS = {}
    PLANT_TO_DISEASES = {}

    used_ids: Dict[int, str] = {}

    for mod_name, cls_name in PLANT_RULE_MODULES:
        mod = None
        for candidate in (mod_name, f"plants.{mod_name}"):
            try:
                mod = __import__(candidate, fromlist=[cls_name])
                break
            except Exception:
                continue
        if mod is None:
            continue
        PlantClass = getattr(mod, cls_name, None)
        if PlantClass is None:
            continue

        plant_name: str = getattr(PlantClass, "PLANT_NAME", "غير معروف")
        diseases: Dict[str, Any] = getattr(PlantClass, "DISEASES", {})

        for disease_name, payload in diseases.items():
            did, symptoms, cause, treatment = normalize_entry(payload)

            # اصنع مفتاحًا فريدًا في السجل حتى لو تكرر الاسم بين نباتات/أIDs مختلفة
            base_key = disease_name
            unique_key = base_key
            if unique_key in DISEASE_REGISTRY:
                # لو الاسم مكرر، ألحق الـID لو موجود، وإلا رقم تسلسلي
                if did is not None:
                    unique_key = f"{base_key} [id={did}]"
                else:
                    suffix = 2
                    while f"{base_key} [{suffix}]" in DISEASE_REGISTRY:
                        suffix += 1
                    unique_key = f"{base_key} [{suffix}]"

            DISEASE_REGISTRY[unique_key] = {
                "plant": plant_name,
                "id": did,
                "symptoms": symptoms,
                "cause": cause,
                "treatment": treatment,
                "canonical": disease_name,
            }

            # فهرس الاسم السفلي -> قائمة المفاتيح المطابقة
            NAME_TO_KEYS.setdefault(disease_name.lower(), []).append(unique_key)

            if did is not None:
                if did in used_ids and used_ids[did] != unique_key:
                    DUPLICATE_IDS.setdefault(did, [used_ids[did]]).append(unique_key)
                else:
                    used_ids[did] = unique_key
                    DISEASE_NAME_BY_ID[did] = unique_key

    # plant -> list[unique_keys]
    for key, info in DISEASE_REGISTRY.items():
        PLANT_TO_DISEASES.setdefault(info["plant"], []).append(key)

def resolve_by_id_or_409(did: int) -> str:
    if did in DUPLICATE_IDS:
        raise HTTPException(status_code=409, detail={
            "message": "تعارض في رقم المرض — مُعرّف مستخدم لأكثر من مرض",
            "id": did,
            "matches": DUPLICATE_IDS[did],
        })
    key = DISEASE_NAME_BY_ID.get(did)
    if not key:
        raise HTTPException(status_code=404, detail="المرض غير موجود")
    return key

# استدعاء عند التحميل
build_registry()
