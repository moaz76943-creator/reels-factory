# اختصر العمل الآلي، ولا توقف الدفعة القديمة (Dot 2026-12-31)
## ما أصبح آليًا
- ملكية قائمة السكربتات: preflight (stdlib فقط) يتحقق من الكل دون AI أو توكنز؛ لا يعدّ نصاً كفيديو.
- حفظ البصمات والنتائج: render_once يفحص مصدر HTML وملفات الأصول الفعلية والبصمات والفريمات؛ يرفض أي اختلاف. preview عند30fps ثم فحص بصري إبداعي إلزامي، full فقط بعد passing preview مطابق ومراجعة فعلية. إذا لم تتغير المدخلات يعيد استعمال raw بدل الرندر مرة أخرى. تغيير الكابشن وحده لا يوجب إعادة الخام.
- tick: قفل flock على طابور jobs، إذا دورة جديدة والأساسية شغالة تُرجع BUSY_CONTINUE_OLD ولا تقتلها ولا تبدأ فيديو جديد. إذا توقف البرنامج وأصبح القفل متاحًا يعطي EXPORTING أولوية للاستئناف، ويستعمل cache review_export المقيدة بالبصمات. الملف الفاشل يعزل وحده، والمهام الناقصة تنتظر مدخلاتها دون إعادة التوليد. state.json محفوظ ذريًا.
- export: يحيل إلى محرك Dot الفعلي، يتأكد من QA الخام، الصوت والكابشن ثم النسخة الصغيرة والـASR المصدَّر. لا نشر نهائيًا: REVIEW_READY فقط. نجاح النشر يحتاج اعتماداً منفصلاً.
## تشغيل محلي على Linux CPU (كل 15 دقيقة متى كانت الموارد متاحة)
من live-engine/automation:
```sh
python3 reel_cycle.py preflight --registry ../../script-queue/TOPIC-ALLOCATION.json --queue ../../script-queue/MY-SCRIPTS.json --repo <REPO>
python3 -m unittest discover -s . -p 'test*.py'
```
يدخل الوكيل مصدره الفعلي الموثق في مكانه داخل الاستوديو وفق README_AR.md الأصلي. جهز قائمة asset manifest من [{"path":"relative/path.png","sha256":"actual hash"}] داخل جذر الاستوديو. استدعِ:
```sh
python3 render_once.py --studio <studio-root> --html <scene.html> --assets <assets-manifest.json> --job <job-folder> --frames <actual> --stage preview
# افتح preview فعلياً وراجع 3 هوكات والصورة والصوت، إذا نجح فقط:
python3 render_once.py --studio <studio-root> --html <scene.html> --assets <assets-manifest.json> --job <job-folder> --frames <actual> --stage full --creative-reviewed
```
ضع raw/voice/ass/word times/source/script/hook/preview inputs داخل مجلد مستقل jobs/<job-id>، املأ JOB.template.json بالبصمات الحقيقية واسم job.json. source-report يجب أن يضم verified:true وrights_verified:true وsources حقيقية. لا تضع ادعاء موافقة في الملف دون تحقق. ثم:
```sh
python3 reel_cycle.py tick --jobs <jobs-dir> --registry ../../script-queue/TOPIC-ALLOCATION.json --repo <REPO>
python3 reel_cycle.py tick --jobs <jobs-dir> --registry ../../script-queue/TOPIC-ALLOCATION.json --repo <REPO> --engine <studio-root> --model <whisper-dir> --execute
```
الأول dry-run، والثاني ينفذ فقط بعد وجود مدخلات حقيقية. شغّل الدورة من العامل نفسه كل ربع ساعة أو كرر بعد انتهاء المرحلة؛ لا تحجز 12 عملية ثقيلة على نفس الجهاز. لا تستخدم قفلاً عالميًا بين الأجهزة المختلفة؛ قسّم الموضوعات والعمال حسب الحجز. Job states منفصلة. رفض job لا يعطل باقي القائمة. لا تنتج 800 بلا قياس. 
## اختبار فعلي
11 اختبارًا سالبًا/موجبًا (busy lock، resume priority، rejection isolation، path escape، changed input، exact receipt reuse والملكية). على ريلز #25 الحقيقي تحققت بصمات مدخلات ومخرجات النسخة السابقة في 0.574 ثانية بدلاً من تكرار مراحل 8.670 + 34.451 + 14.169 + 32.294 = 89.584 ثانية التي استغرقتها لأول مرة. هذا توفير عند تطابق المدخلات فقط، وليس سرعة إنشاء ريلز جديد. 
## GitHub Actions
قالب preflight المحلي/السحابي كفحص خفيف على الفروع المعزولة. لا secrets، لا نشر، لا رفع artifacts، لا رسوم. المجدول السحابي في المستودع العام فقط على standard ubuntu-latest؛ لا نفعل جدولة مدفوعة في المستودعات الخاصة. جدولة GitHub تعتمد على الفرع الافتراضي؛ أي نسخة workflow في فرع معزول تبقى قالبًا، لا نَدعي تشغيلها مجدولاً قبل إيصال فعلي. لا يحتاج preflight نماذج صوت ولا متصفح. التنفيذ المحلي للرندر يعمل من التبعيات المثبتة، وليس من قالب preflight وحده.

## بوابة الحركة الصارمة الجديدة
بعد مراجعة ثلاث نسخ فعلية لريلز ضغط المياه (767 فريمًا)، رفضنا freeze-burst حتى لو سمح الفحص الأساسي بحد 3. النسخ: V1 = 2 دورات، V2 = 1، V3 = 0 في الـpreview والـmaster. عولج السبب بتسلسل حركة كاميرا مستمر قبل القطع وإضافة لقطة ماكرو أصلية مستقلة، لا بإخفاء القياس. `strict_motion_gate.py` يفشل عند غياب الدليل أو عدم اتساق قياس النوافذ أو أي دورة. `render_once.py` يشترط نجاحه في preview وfull، ويعيد استخدام الملف القديم فقط إذا كان SHA مطابقًا وكانت نتيجة الحركة صفرًا. هذا يقيس عيب freeze-burst المرصود وليس كل جودة المونتاج؛ لا يحل محل المراجعة البصرية أو Gemini. لا تعِد رندر فيديو قديم نجح بالفعل أو تغير حالة النشر السابقة.
