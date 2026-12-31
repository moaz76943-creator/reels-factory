---
name: film-scene-method
description: Plan a short film/Reel scene before spending render or generation time (hook, @refs with fixed identity, shots with start/end timing, camera, semantic change), make a grey previz proxy first, and diagnose a bad take with the least-change repair instead of rewriting everything. Use before generating or rendering any scene. Do not use to guarantee views.
license: MIT (original content of this repository; method adapted in our own words, no copied prompt text)
compatibility: Python 3.10+; ffmpeg/ffprobe for take-check and grey previz.
metadata:
  version: "1.0.0"
  category: reels
  status: TESTED (simulation scope only, see benchmarks)
---
# Film Scene Method — تخطيط مشهد ومعاينة رمادية وتشخيص أقل تغيير

## الفكرة
أغلى خطأ هو التوليد/الرندر قبل الخطة. الترتيب: خطة ← مراجع ثابتة الهوية ← معاينة رمادية رخيصة ← تنفيذ ببدائل مجانية مفتوحة ← تشخيص أقل تغيير.

## الخطوات
1. **خطة قبل الصرف**: هوك ≤9 كلمات، لقطات متصلة التوقيت (بداية/نهاية كل لقطة)، ما يتغير معناه كل ≤2.5 ثانية، كاميرا وإضاءة لكل لقطة، وقائمة مراجع `@hero/@place/@prop` ثابتة الهوية بين الزوايا. تحقق: `python3 scripts/scene_method.py plan.json`.
2. **مراجع**: صورة مرجعية واحدة لكل عنصر (زاوية أساسية وعكسية للمكان، ورقة عنصر للبطل) من بدائلنا المجانية، لا توليد مدفوع بالكريديتس. ثبّت الاسم والوصف نفسه في كل لقطة.
3. **برومبت/تنفيذ اللقطة**: سياق ومكان، لقطات بتوقيت وحالة بداية ونهاية، حركة كاميرا، إضاءة، صوت نظيف بلا موسيقى. نفّذ بـffmpeg/Manim/GSAP/Wan المفتوح حسب القسم، لا خدمة مدفوعة.
4. **معاينة رمادية (previz)**: نسخة رمادية مبسطة تحفظ الحركة والكاميرا والقطع قبل النهائي؛ إن فشلت الحركة رمادياً لن ينقذها التلوين.
5. **تشخيص أقل تغيير**: `python3 scripts/scene_method.py --take-check take.mp4` — افصل العيب الظاهر عن سببه، أصلح السطر/العنصر المسؤول فقط، أعد القياس، ولا تعيد كتابة الخطة كلها. قرارات: أعد المحاولة، غيّر المرجع، قصّر أو اقسم اللقطة.
6. **تصميم عنصر رئيسي بمراحل**: بطاقة شكل ← نموذج رمادي يثبت الكتلة ← خامات ← لقطة نهائية، ونقطة مراجعة قبل كل مرحلة. اختياري إن لم يوجد عنصر خاص.

## حدودنا
لا نساء/وجوه/موسيقى في أمثلتنا، لا نسخ محتوى محمي، لا اعتماد توليد مدفوع، والدرجة بروكسي محاكاة لا احتفاظ جمهور.
