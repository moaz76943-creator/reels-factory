# نظام Reels Factory

## الفكرة
نظام حلقة مغلقة: **سياسات واحدة ← إنتاج ← بوابات جودة ← اعتماد المالك ← قياس ← تعلم ← تحديث السياسات/القوالب**. لا نغرق في التفاصيل: كل تفصيلة تُحوَّل إلى (بوابة آلية + اختبار) أو تُهمل.

```mermaid
flowchart LR
  P[policies.json] --> B[Brief/Spec JSON]
  B --> C{rf check}
  C -- fail --> B
  C -- pass --> R[Render: HyperFrames/Pillow]
  R --> Q{rf qa}
  Q -- fail --> R
  Q -- pass --> O[اعتماد المالك]
  O --> M[نشر + مقاييس 24/72h]
  M --> L[rf learn]
  L --> K[knowledge/WINNING_PATTERNS.md]
  K --> B
  H[(Capabilities Hub)] -. rf tools .-> R
```

## الطبقات
| الطبقة | الملف | دورها |
|---|---|---|
| القواعد | `policies.json` | مصدر الحقيقة الوحيد لقواعدك |
| البوابات | `factory/policy.py`, `vendor/.../reels_analyzer.py` | رفض آلي قبل أن يراها إنسان |
| المعرفة | `knowledge/` | أنماط رابحة تُولَّد من البيانات |
| الأدوات | `factory/tools.py` ← الكتالوج | اكتشاف أدوات مرخّصة فقط |
| التحقق | `tests/`, CI | كل تعديل ذاتي يمر باختبارات |

## بروتوكول التعديل الذاتي
1. كل أسبوع: ضع مقاييس الريلز في CSV ← `python3 -m factory.cli learn data.csv`.
2. اقرأ `WINNING_PATTERNS.md`؛ عدّل القوالب/الهوكات فقط للأنماط ذات n≥5.
3. خطأ جديد؟ أضف قاعدة إلى `policies.json` + اختبارًا في `tests/` (بدل ملاحظة نصية).
4. أداة جديدة؟ مرّرها عبر `rf tools` ثم تجربة صغيرة؛ المحظور لا يدخل.
5. لا تُحسب النتيجة نجاحًا إن كانت UNKNOWN. لا نشر بلا موافقة.
6. التغييرات في commit صغير واضح؛ CI يجب أن ينجح.
