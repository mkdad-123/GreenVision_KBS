from fastapi import APIRouter, HTTPException
from ..models.disease_token import CNNIds, CNNDiagnoseRequest
from ..models.response import DiagnoseResponse, ScoreItem
from ..services.registry import resolve_by_id_or_409, DISEASE_REGISTRY
from ..services.diagnosis import suggest_symptoms_for_selection, compute_scores, dedup_results, level_from_score

router = APIRouter()

@router.post("/symptoms", response_model=list[str])
def cnn_symptoms(req: CNNIds):
    # حلّ الـIDs إلى مفاتيح فريدة مع كشف التعارض
    names: list[str] = []
    seen = set()
    for did in req.ids[: req.max_diseases]:
        key = resolve_by_id_or_409(did)
        if key not in seen:
            seen.add(key)
            names.append(key)
    if not names:
        raise HTTPException(status_code=400, detail="لم يتمكن النظام من مطابقة أي ID")
    return suggest_symptoms_for_selection(names)



@router.post("/diagnose", response_model=DiagnoseResponse)
def cnn_diagnose(req: CNNDiagnoseRequest):
    names: list[str] = []
    seen = set()
    for did in req.ids:
        key = resolve_by_id_or_409(did)
        if key not in seen:
            seen.add(key)
            names.append(key)
    if not names:
        raise HTTPException(status_code=400, detail="لم يتمكن النظام من مطابقة أي ID")
    results = compute_scores(names, req.observations)
    results = dedup_results(results)
    if not results:
        return DiagnoseResponse(results=[], top=[])
    out: list[ScoreItem] = []
    for d, s, k, total in results:
        info = DISEASE_REGISTRY[d]
        out.append(
            ScoreItem(
                disease = d,
                score=s,
                matched=k,
                total=total,
                level=level_from_score(s),
                plant=info["plant"],
                cause=info.get("cause", ""),
                treatment=info.get("treatment", []),
            )
        )
    top_score = out[0].score
    top = [r for r in out if r.score == top_score]
    return DiagnoseResponse(results=out, top=top)
