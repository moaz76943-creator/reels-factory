# المساران البصريان: Meta Imagine + Dot / الطريقة الحالية + Dot
**الهدف:** جودة أعلى وسرعة أكبر، لا حصر كل الوكلاء في مزوّد واحد. لا تعيد هندسة محرك Dot؛ بدّل الأصول، وليس اختباراتنا.
## A: Meta AI Imagine
1. اقرأ MY-SCRIPTS الخاص بك واحجز topic_id. حدد ما الذي يتغير مرئيًا (مستوى الماء، باب يفتح، حرارة تنتقل، جسم يتحرك)، لا تنتج 10 صور عشوائية.
2. ولّد صورة مرجعية واقعية، عمودية 9:16 أو أصل أكبر قصه مناسب، مساحة آمنة للكابشن، موضوع واضح. لا بشر أو وجوه أو أيدٍ أو كائنات حية أو عناصر ممنوعة، لا نص داخل الصورة.
3. استعمل ميزة **Edit على الصورة المرجعية نفسها**، لا prompt جديد من الصفر. احتفظ بالكاميرا والأبعاد والخلفية والإضاءة وهندسة العنصر، وغيّر الحالة المقصودة فقط. ولّد clean plate عند الحاجة (إزالة العنصر المتحرك فقط)، وصورة macro ذات معلومة جديدة لكل beat، لا تكرر الصورة نفسها.
4. سجّل المصدر والوقت والبرومبت، احتفظ بالصور الأصلية، وافحص كل نسخة. لا تستخدم كلمات مرور أو رموز داخل GitHub. إذا لم تتطابق الصورة المرجعية بعد تعديلين، غيّر فكرة المشهد بدل تكرار المحاولة.
5. يقرأ محرك Dot أصول before/after/clean ويُحرك العنصر فقط بالطبقات والقص والأقنعة والـtimeline؛ لا slideshow/zoom وحده. اعمل 3 هوكات متباينة فعلية، preview 30fps، ثم الرندر الكامل والصوت والكابشن والفحص. لا نشر من هذا الدليل.
## B: الطريقة الحالية أو مزوّد آخر مناسب
نفس النص والحقائق، زوايا المشاهد ومدة الفيديو، نفس محرك Dot ونفس إجراءات الجودة. يمكن استعمال توليد Dot أو أصول أخرى موثقة. لا يلزم استخدام Meta لكل فكرة، ولا توليدها مرتين حين نجحت الجودة. الأصول الخاصة بموضوع جديد لا تعني نسخ ريلز قديم.
## صيغة أمر الصورة
Before:
"Photoreal vertical editorial shot, [physical subject], [realistic environment], camera at [angle], [fixed lighting], no humans/animals/living beings, no logos, no baked text, no sharp objects. Keep room for transparent captions."
After (Edit):
"Use this exact reference. Keep camera, lens, dimensions, all static geometry, color palette, light and background exactly the same. Change ONLY [observable physical state] from [A] to [B]. No additional objects or text."
Clean plate:
"Use exact reference. Remove ONLY [moving subject]. Reconstruct the background it covered while preserving the same camera, lighting and geometry. No additional objects."
## الآلة: فحص الصورة المرتبطة قبل الرندر
من live-engine/assets-handoff:
```sh
python3 -m unittest discover -s . -p 'test*.py'
python3 asset_pair_gate.py pair --root <project-work-folder> --manifest <PAIR.json> --out matched-pair-result.json
```
اختر منطقتين واضحتين ثابتتين خارج الجسم المتغير، بعدد بكسلات كافٍ. يجب نفس الأبعاد ونفس البصمات الموثقة وSSIM >=0.92 لكل منطقة. لا تستخدم جزءًا فارغًا ضيقًا أو تغش الأقنعة. النجاح لا يثبت الدقة الفيزيائية أو الإبداع؛ افتح الصور بنفسك، افحص الحواف/الظلال/الجسم.
**مثال حقيقي من Dot:** صورتا غرف التدفئة قبل وبعد: 1086×1448، منطقتان ثابتتان SSIM .984203 و.981552 → PASS. صورة رادياتير أخرى غير مطابقة بنفس الأبعاد .860267 و.732780 → FAIL. لا ادعاء بأن Meta حققت هذه النتائج؛ هذه عينة Dot الفعلية فقط.
## اختبار A/B فعلي لاختيار الأنسب
عند موضوع مناسب أو تطوير نموذج، جهّز لقطة 2.7 ثانية أو ريلز مرشح فعلي لكل مسار، نفس السكربت والمدة والفريمات وإصدار المحرك. اقرأ مخرجات الملفين؛ سجّل SHA الأصول والمقاطع، زمن التوليد والرندر، اختبار الهوك، الصوت، المحتوى والميكانيكي، وscore_100 تحريري حقيقي لا توقع مشاهدات.
```sh
python3 asset_pair_gate.py compare --a <actual-meta-candidate.json> --b <actual-native-candidate.json>
```
إذا واحد فشل الجودة يُعزل وحده؛ إذا كلاهما نجح وفرق الجودة >=3 نقاط اختر الأعلى؛ إذا الجودة متقاربة اختر الوقت الأقل. لا تعتمد الدرجات غير المقاسة، لا نشر تلقائياً. 6 اختبارات مقارنة سالب/موجب بالإضافة إلى الاختبار الفعلي أعلاه. الأداة لا تستدعي Meta ولا تجبر الحساب على اشتراك أو تسجيل دخول؛ يولّد Muse بأداته المتاحة ثم يستورد الصورة إلى نفس pipeline.
مراجع: https://www.meta.ai/ai-image-generator/ وREADME_AR.md للاستوديو.
