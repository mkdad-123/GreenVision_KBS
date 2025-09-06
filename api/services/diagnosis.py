from typing import List, Tuple, Dict
from ..models.observation import Observation
from .registry import DISEASE_REGISTRY

def suggest_symptoms_for_selection(names: List[str]) -> List[str]:
    seen, out = set(), []
    for d in names:
        for s in DISEASE_REGISTRY[d]["symptoms"]:
            if s not in seen:
                seen.add(s)
                out.append(s)
    return out

def compute_scores(selected_names: List[str], observations: List[Observation]) -> List[Tuple[str, int, int, int]]:
    """نفس منطق حساب النقاط المستخدم داخل PlantDiagnosisEngine._compute_scores."""
    # نبني observed: symptom -> [cfs]
    observed: Dict[str, List[int]] = {}
    for ob in observations:
        observed.setdefault(ob.symptom, []).append(int(ob.cf))

    results: List[Tuple[str, int, int, int]] = []
    for disease in selected_names:
        req = DISEASE_REGISTRY[disease]["symptoms"]
        cfs = [max(observed[s]) for s in req if s in observed]
        k = len(cfs)
        if k == 0:
            continue
        total = len(req)
        w = 0.85 if (k >= 3 or k == total) else (0.65 if k == 2 else 0.45)
        score = round(min(cfs) * w)
        results.append((disease, score, k, total))
    results.sort(key=lambda t: (t[1], t[2]), reverse=True)
    return results

def dedup_results(results: List[Tuple[str, int, int, int]]) -> List[Tuple[str, int, int, int]]:
    """يحذف أي تكرار لنفس المرض مع الحفاظ على أول نتيجة (الأعلى بعد الفرز)."""
    seen = set()
    out: List[Tuple[str, int, int, int]] = []
    for d, s, k, total in results:
        if d in seen:
            continue
        seen.add(d)
        out.append((d, s, k, total))
    return out

def level_from_score(s: int) -> str:
    return "✅ قوي" if s >= 70 else ("⚠️ مبدئي" if s >= 50 else "❗ ضعيف")
