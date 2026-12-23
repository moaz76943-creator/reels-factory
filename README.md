# Reels Factory 🎬

مصنع ريلز: دليل + قوالب + سكربتات + أفضل المشاريع المفتوحة المصدر لإنتاج فيديوهات قصيرة (Reels / Shorts / TikTok).

> ⚠️ لا أحد يضمن ملايين المشاهدات. هذا المستودع يرفع جودتك وسرعة إنتاجك وعدد محاولاتك، والانتشار يأتي من الاستمرار والاختبار.

## النظام
ابدأ بـ [SYSTEM.md](SYSTEM.md): حلقة سياسات ← بوابات ← قياس ← تعلم. CLI: `python3 -m factory.cli {check,qa,learn,tools,status}`.

## المحتوى
| المجلد | الوصف |
|---|---|
| [playbook/viral-playbook.md](playbook/viral-playbook.md) | قواعد الهوك، الإيقاع، الكابشن، النشر |
| [playbook/hooks.md](playbook/hooks.md) | 40 قالب هوك جاهز |
| [playbook/content-calendar.md](playbook/content-calendar.md) | خطة 30 يوم + قائمة مراجعة قبل النشر |
| [templates/reel-script.md](templates/reel-script.md) | قالب سكربت |
| [templates/short.example.json](templates/short.example.json) | مشهد JSON جاهز للأدوات |
| [scripts/new_reel.py](scripts/new_reel.py) | يولّد ملف سكربت جديد من القالب |
| [scripts/analyze.py](scripts/analyze.py) | يحلل CSV الأداء ويحدد أفضل هوك |
| [LESSONS_FROM_OWNER_REPOS.md](LESSONS_FROM_OWNER_REPOS.md) | قواعد وأخطاء مستخلصة من مستودعاتك |
| [vendor/from-owner-repos](vendor/from-owner-repos) | محلل ريلز، قوالب HTML، QA gate منسوخة من مستودعاتك |
| [RESOURCES.md](RESOURCES.md) | مشاريع GitHub المفتوحة + قوالب جاهزة |

## البدء السريع
```bash
python3 scripts/new_reel.py "موضوع الريل"
python3 scripts/analyze.py examples/performance.csv
```
ثم اختر أداة من [RESOURCES.md](RESOURCES.md) (مثل MoneyPrinterTurbo أو Remotion) لتحويل السكربت إلى فيديو.
