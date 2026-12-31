# تهيئة البيئة مرة واحدة — Dot CPU Linux
## لماذا؟
المحرك المفكوك كامل، لكن لم نضع نماذج كبيرة أو مفاتيح API في Git. هذا المُهيّئ يثبت 8 ملفات من المصدر الرسمي بإصدار/رابط ثابت وبصمة SHA256 ومقاس ثابتين، نحو 442 MB تُنزّل مرة واحدة خارج المستودع. يحمي المحركات من اختلاف الإصدار أو أحدث ملف عشوائي. لا تحتاج GPU أو اشتراكًا مدفوعًا ولا رموزًا سرية.
## الاستخدام
من مجلد live-engine/bootstrap على Linux x86_64 (لا هاتف):
```sh
CACHE="$HOME/.dot-reels-runtime"
python3 bootstrap.py --cache "$CACHE" --report runtime-check.json
# إذا كانت الملفات ناقصة: تثبيت محلي واضح من المصادر المثبتة، لا كتابة داخل Git.
python3 bootstrap.py --cache "$CACHE" --install --install-deps --report runtime-check.json
```
التثبيت يحافظ على أي نسخة موجودة ببصمة مختلفة ويوقفها بدل استبدالها؛ لا يكمل على تنزيل ناقص. إذا اختلاف Node v24.24.0 / FFmpeg 7.1.6-0+deb13u1 / Python 3.12.16، جهّز الإصدارات الأصلية المذكورة في README_AR.md ثم تحقق. pip نُسخه محددة، لا latest، لكن لا ندّعي بصمات كل wheel على منصات متعددة؛ تثبت النسخة بعد التثبيت وتُختبر. 
```sh
export DOT_DEPS="$CACHE/deps"
export DOT_CHROMIUM_ARCHIVE="$CACHE/renderer-runtime-cache/sparticuz-chromium-141.0.0.tgz"
export DOT_WHISPER_MODEL="$CACHE/models/whisper-tiny-en"
export DOT_KOKORO_RUNTIME="$CACHE/kokoro-native-lab"
cd ../dot-muse-repro-starter
python3 studio.py check
python3 studio.py reference oven proof-clean-host
```
لاحظ اسم runtime في وصفة الصوت: مرر مجلد DOT_KOKORO_RUNTIME إلى --runtime-dir إذا طلبه الأمر. تحقق من SHA المرجع، لا تقبل «تم التنزيل» كإثبات اعتماد. 
## الأدلة
فُحصت الملفات الثمانية وإصدار Node/FFmpeg/Python وعشر مكتبات بايثون والمشغل في بيئة Dot الفعلية: PASS. أربع اختبارات (بصمة، إعادة استخدام، رفض مسار هارب، رفض رابط غير موثوق). **لم ندّع تنزيل 442 MB مرة أخرى أو اختبار تثبيت جديد على أجهزة Muse**؛ خطوة التحقق والمرجع على جهازه هي التي تثبت الجاهزية. المراجع: llama.cpp release b13368، ggml-org/Kokoro-82M-GGUF، Systran/faster-whisper-tiny.en، @sparticuz/chromium.
