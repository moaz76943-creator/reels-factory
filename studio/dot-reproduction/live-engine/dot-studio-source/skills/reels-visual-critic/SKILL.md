---
name: reels-visual-critic
description: Critique a short vertical Reel/video for weak hook, static or fake-motion shots, repetition, pacing and phone readability using measured frame analysis plus viewer-perspective review. Use before approving or scheduling a Reel, or when comparing two cuts. Do not use to guarantee views or virality.
license: MIT (original content of this repository)
compatibility: Python 3.10+ and ffmpeg/ffprobe on PATH for the analyzer script; the checklist works without them.
metadata:
  version: "1.0.0"
  category: reels
  status: APPROVED (tested scope only, see benchmarks)
---
# Reels Visual Critic — نقد بصري وإبداعي للريلزات

## المشكلة
ريلزات تجتاز فحوصاً تقنية ثم يرفضها المشاهد: هوك ضعيف، مشاهد جامدة/تحريك وهمي، تكرار، إيقاع ممل. هذه المهارة تفرض قياساً + مشاهدة فعلية قبل أي اعتماد.

## متى تُستخدم / لا تُستخدم
تُستخدم: قبل اعتماد/جدولة ريلز، مقارنة نسختين، تشخيص ملل/تكرار. لا تُستخدم: ضمان انتشار، بديل عن حكم بشري/مشاهدة، أو تجاوز قيود المشروع (لا موسيقى، قيود بصرية/صوتية وحقوق، لا نشر دون موافقة المالك).

## الخطوات
1. شغّل القياس: `python3 scripts/analyze_reel.py VIDEO.mp4` (JSON: مدة/أبعاد/حركة لكل نصف ثانية/مقاطع جامدة/تغيرات بصرية/صوت).
2. شاهد الفيديو فعلياً بصوت وبدونه، على مقاس هاتف. القياس لا يرى الجمال ولا وضوح الفكرة.
3. احكم بترتيب المشاهد: أول ثانية (هل توقف الإبهام؟) → أول 3 ثوانٍ (سؤال/مفارقة واضحة؟) → كل ~2.5 ثانية تغير بصري حقيقي → نهاية تعيد للبداية (loop) + سؤال تعليق.
4. خطوط حمراء فورية: مقطع جامد >2.5s، مدة <25s لعلمي/ثقافي (الهدف 30–40s)، لا صوت، نص مزدحم/غير مقروء على الهاتف، حركة عنصر رئيسي وهمية (زوم بطيء على صورة ثابتة ليس حركة).
5. اكتب العيوب أولاً، بأزمنتها (ثانية كذا)، وسببها الجذري وإصلاحه في القالب لا في هذا الفيديو فقط. قارن بالنسخة السابقة إن وجدت.
6. لا تعتمد بناءً على درجتك الذاتية وحدها؛ سجّل ما لم تستطع التحقق منه (مثلاً: وجود موسيقى لا يكشفه السكربت = UNKNOWN).

## المخرجات
تقرير: قياسات، عيوب مرقمة بالأزمنة، حكم هوك/إيقاع/وضوح، قرار (اعتماد/إصلاح/رفض) وسبب. أمثلة فاشلة: «الفيديو جميل» دون زمن؛ درجة 94 دون مشاهدة؛ اعتبار قصّات جافة انتقالات سينمائية.
