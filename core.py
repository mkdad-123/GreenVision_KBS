# core.py
from experta import Fact, KnowledgeEngine, Rule, MATCH

class Symptom(Fact):
    pass  # fields: name, cf

class InputComplete(Fact):
    # fields:
    #   selected_diseases: list[str]
    #   disease_symptoms: dict[disease -> list[str]]
    #   disease_info: dict[disease -> {"cause": str, "treatment": list[str]}]
    pass

class PlantDiagnosisEngine(KnowledgeEngine):
    def _compute_scores(self, disease_symptoms, selected_diseases, facts):
        from collections import defaultdict
        observed = defaultdict(list)
        for f in facts.values():
            if isinstance(f, Symptom):
                observed[f['name']].append(int(f['cf']))

        results = []
        for disease in selected_diseases:
            req = disease_symptoms[disease]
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

    @Rule(InputComplete(selected_diseases=MATCH.sel, disease_symptoms=MATCH.dmap, disease_info=MATCH.info))
    def finalize(self, sel, dmap, info):
        results = self._compute_scores(dmap, sel, self.facts)
        if not results:
            print("\n❌ لا توجد معطيات كافية لإصدار تشخيص.")
            self.halt(); return

        top = results[0][1]
        best = [r for r in results if r[1] == top]

        print("\n🔎 النتائج:")
        for d, s, k, total in results:
            lvl = "✅ قوي" if s >= 70 else ("⚠️ مبدئي" if s >= 50 else "❗ ضعيف")
            print(f"- {d}: {s}/100 ({lvl}) — مطابقة {k}/{total}")

        print("\n🏁 التشخيص النهائي:")
        if len(best) == 1:
            d, s, k, total = best[0]
            print(f"➡️ {d} بدرجة {s}/100 (مطابقة {k}/{total}).")
            cause = info.get(d, {}).get("cause", "")
            treatment = info.get(d, {}).get("treatment", [])
            if cause or treatment:
                if cause:
                    print("\n📌 المسبب:")
                    print(f"- {cause}")
                if treatment:
                    print("\n💡 العلاج المقترح:")
                    for i, step in enumerate(treatment, 1):
                        print(f"{i}. {step}")
        else:
            names = "، ".join(d for d, *_ in best)
            print(f"➡️ تعادل بين: {names} بدرجة {top}/100.")
            # عرض سبب/علاج لكل المتعادِلين
            for d, s, k, total in best:
                cause = info.get(d, {}).get("cause", "")
                treatment = info.get(d, {}).get("treatment", [])
                print(f"\n— {d}:")
                if cause:
                    print("  📌 المسبب:")
                    print(f"  - {cause}")
                if treatment:
                    print("  💡 العلاج:")
                    for i, step in enumerate(treatment, 1):
                        print(f"  {i}. {step}")
        self.halt()
