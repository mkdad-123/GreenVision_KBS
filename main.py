import collections
import collections.abc
collections.Mapping = collections.abc.Mapping
import uvicorn
from api.server import app
from core import Symptom, InputComplete, PlantDiagnosisEngine
from plants import (
    DISEASE_REGISTRY,
    list_all_diseases_with_ids,
    list_all_plants,
    find_plants_by_name,
    get_diseases_for_plant,
    select_diseases_by_tokens,
    get_symptoms_for,
)

PLANT_PREFIXES = ("plant:", "نبات:", "@plant", "@نبات")

def is_plant_mode(raw: str) -> bool:
    return raw.strip().lower().startswith(PLANT_PREFIXES)

def parse_plant_name(raw: str) -> str:
    low = raw.strip().lower()
    for p in PLANT_PREFIXES:
        if low.startswith(p):
            return raw.strip()[len(p):].strip()
    # fallback (لو المستخدم كتب فقط اسم النبات بدون prefix سنحاول لاحقًا)
    return raw.strip()

def ask_cf_for(symptoms):
    print("\n📝 أدخل الأعراض التي تراها مع درجة الثقة (0-100).")
    print("   الصيغة: رقم=قيمة (مثال: 1=80)")
    print("   اكتب كل عرض في سطر جديد، واضغط Enter على سطر فارغ لإنهاء.\n")

    # عرض الأعراض مرقمة
    for i, s in enumerate(symptoms, 1):
        print(f"{i}. {s}")

    chosen = []
    while True:
        raw = input("➡️ ").strip()
        if raw == "":
            break
        if "=" in raw:
            idx_str, cf_str = raw.split("=", 1)
            try:
                idx = int(idx_str)
                cf = max(0, min(100, int(cf_str)))
                if 1 <= idx <= len(symptoms):
                    chosen.append((symptoms[idx-1], cf))
            except:
                pass
    return chosen



if __name__ == "__main__":
    # # عرض الأمراض (مع الأرقام إن وجدت) + عرض النباتات المتاحة
    # print("\n📋 الأمراض المتاحة (رقم • الاسم — [النبات]):")
    # for did, name, plant in list_all_diseases_with_ids():
    #     tag = f"{did}" if did is not None else "-"
    #     print(f"{tag:>4} • {name} — [{plant}]")
    #
    # print("\n🌿 النباتات المتاحة:")
    # for p in list_all_plants():
    #     print(f"- {p}")

    raw = input(
        # "\n🧪 اكتب أحد الأنماط التالية:\n"
        # "  • أسماء/أرقام الأمراض (حتى 3) مفصولة بفواصل\n"
        # "  • أو 'plant: اسم النبات' لعرض كل أمراضه وأعراضها\n"
        "ادخال: "
    ).strip()

    selected = []

    # وضع النبات (prefix واضح)
    if is_plant_mode(raw):
        plant_query = parse_plant_name(raw)
        matches = find_plants_by_name(plant_query)
        if not matches:
            print("❌ لم يتم العثور على نبات مطابق. تأكد من الاسم.")
            raise SystemExit(0)
        plant = matches[0]  # نأخذ أول مطابق
        selected = get_diseases_for_plant(plant)
        if not selected:
            print(f"❌ لا توجد أمراض مسجّلة للنبات: {plant}")
            raise SystemExit(0)
        print(f"\n✅ تم اختيار النبات: {plant}")
        # print("🩺 الأمراض التي سيتم تحليلها:")
        # for n in selected:
        #     did = DISEASE_REGISTRY[n]["id"]
        #     tag = f"#{did}" if did is not None else ""
        #     print(f"- {n} {tag}")
    else:
        # محاولة ذكية: إذا أدخل المستخدم اسم نبات فقط بدون prefix
        # نجرب نطابقه كنبات؛ إن وجد، نعتبره وضع نبات.
        fallback_matches = find_plants_by_name(raw)
        if len(fallback_matches) == 1 and "," not in raw and not any(ch.isdigit() for ch in raw.translate(_AR_DIGITS)):
            plant = fallback_matches[0]
            selected = get_diseases_for_plant(plant)
            print(f"\n✅ تم التعرف على الإدخال كنبات: {plant}")
            # print("🩺 الأمراض التي سيتم تحليلها:")
            # for n in selected:
            #     did = DISEASE_REGISTRY[n]["id"]
            #     tag = f"#{did}" if did is not None else ""
            #     print(f"- {n} {tag}")
        else:
            # الوضع المعتاد: اختيار أمراض بالأسماء/الأرقام (حتى 3)
            selected = select_diseases_by_tokens(raw)

    if not selected:
        print("❌ لم يتم التعرف على أي مرض/نبات. تأكد من الإدخال.")
        raise SystemExit(0)

    # تجميع الأعراض من الأمراض المختارة (بدون تكرار)
    agg, seen, unique = [], set(), []
    for d in selected:
        agg.extend(get_symptoms_for(d))
    for s in agg:
        if s not in seen:
            seen.add(s); unique.append(s)

    print("\n📝 الأعراض المحتملة للأمراض المختارة:")
    for i, s in enumerate(unique, 1):
        print(f"{i}. {s}")

    # إدخال CFs وتشغيل المحرك
    engine = PlantDiagnosisEngine()
    engine.reset()

    chosen = ask_cf_for(unique)
    for s, cf in chosen:
        engine.declare(Symptom(name=s, cf=cf))

    # تمرير خرائط الأمراض (بما فيها السبب/العلاج)
    disease_symptoms = {d: DISEASE_REGISTRY[d]["symptoms"] for d in selected}
    disease_info = {
        d: {
            "cause": DISEASE_REGISTRY[d]["cause"],
            "treatment": DISEASE_REGISTRY[d]["treatment"],
        }
        for d in selected
    }

    engine.declare(InputComplete(
        selected_diseases=selected,
        disease_symptoms=disease_symptoms,
        disease_info=disease_info
    ))

    print("\n🔬 جاري التحليل...")
    engine.run()


    uvicorn.run(app, host="127.0.0.1", port=9000)
